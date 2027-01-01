"""Testes do modelo de estado do personagem sem interface."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


Zoro = importlib.import_module("01_sistema.personagem").Zoro
ROOT = Path(__file__).resolve().parents[1]


class MovimentoFake:
    def __init__(self):
        self.direcao = -1
        self.no_chao = True
        self.y = 100.0
        self.chao_y = 100.0
        self.pulo_y = 0.0
        self.velocidade_x = 0.0
        self.velocidade_y = 0.0


class AnimacaoFake:
    def __init__(self):
        self.trocas = []

    def trocar(self, estado, reiniciar=False):
        self.trocas.append((estado, reiniciar))


class RelogioFake:
    def __init__(self, agora=100.0):
        self.agora = agora

    def __call__(self):
        return self.agora


class AleatorioFake:
    def uniform(self, inicio, fim):
        return (inicio + fim) / 2


class TestZoroModel(unittest.TestCase):
    def criar_zoro(self, estado="IDLE"):
        movimento = MovimentoFake()
        animacao = AnimacaoFake()
        zoro = Zoro(
            movimento,
            animacao,
            {"WAKE", "LAND", "JUMP", "FALL"},
            {
                "IDLE": {"IDLE", "TALK", "JUMP", "DRAGGING"},
                "TALK": {"IDLE", "HAPPY"},
                "WAKE": {"IDLE"},
            },
            {"TALK": "talk", "JUMP": "jump", "IDLE": "idle"},
            monotonic=RelogioFake(),
            random_module=AleatorioFake(),
        )
        zoro.estado = estado
        return zoro, movimento, animacao

    def test_inicializa_estado_e_temporizadores(self):
        zoro, _, _ = self.criar_zoro()

        self.assertEqual(zoro.estado, "IDLE")
        self.assertEqual(zoro.proxima_acao, 102.0)
        self.assertEqual(zoro.proxima_piscada, 105.0)
        self.assertEqual(zoro.energia, 0.8)
        self.assertEqual(zoro.tedio, 0.0)
        self.assertEqual(zoro.ultimas_acoes.maxlen, 3)

    def test_propriedades_delegam_ao_controlador_de_movimento(self):
        zoro, movimento, _ = self.criar_zoro()

        zoro.direcao = 1
        movimento.pulo_y = -20.0
        movimento.velocidade_x = 42.0

        self.assertEqual(movimento.direcao, 1)
        self.assertEqual(zoro.pulo_y, -20.0)
        self.assertEqual(zoro.velocidade_x, 42.0)
        self.assertTrue(zoro.no_chao)

        movimento.y = 90.0
        self.assertFalse(zoro.no_chao)

    def test_estado_protegido_guarda_transicao_pendente_ao_acordar(self):
        zoro, _, animacao = self.criar_zoro("WAKE")

        resultado = zoro.ir("TALK", duracao=3.0)

        self.assertFalse(resultado)
        self.assertEqual(zoro.pendente_apos_acordar, "TALK")
        self.assertEqual(animacao.trocas, [])

    def test_transicao_invalida_e_rejeitada(self):
        zoro, _, animacao = self.criar_zoro("IDLE")

        resultado = zoro.ir("ATTACK")

        self.assertFalse(resultado)
        self.assertEqual(zoro.estado, "IDLE")
        self.assertEqual(animacao.trocas, [])

    def test_transicao_valida_troca_animacao_e_define_duracao(self):
        zoro, _, animacao = self.criar_zoro("IDLE")

        resultado = zoro.ir("TALK", duracao=3.0)

        self.assertTrue(resultado)
        self.assertEqual(zoro.estado, "TALK")
        self.assertEqual(animacao.trocas, [("talk", True)])
        self.assertEqual(zoro.fim_estado, 103.0)

    def test_mesmo_estado_sem_reiniciar_nao_troca_animacao(self):
        zoro, _, animacao = self.criar_zoro("IDLE")

        resultado = zoro.ir("IDLE", duracao=2.0)

        self.assertTrue(resultado)
        self.assertEqual(animacao.trocas, [])
        self.assertEqual(zoro.fim_estado, 102.0)

    def test_pular_aplica_forca_e_impulso_quando_no_chao(self):
        zoro, movimento, animacao = self.criar_zoro("IDLE")

        zoro.pular(-650.0, 45.0)

        self.assertEqual(zoro.estado, "JUMP")
        self.assertEqual(movimento.velocidade_y, -650.0)
        self.assertEqual(movimento.velocidade_x, 45.0)
        self.assertFalse(movimento.no_chao)
        self.assertEqual(animacao.trocas, [("jump", True)])

    def test_pular_nao_faz_nada_se_personagem_ja_esta_no_ar(self):
        zoro, movimento, animacao = self.criar_zoro("IDLE")
        movimento.no_chao = False

        zoro.pular()

        self.assertEqual(zoro.estado, "IDLE")
        self.assertEqual(animacao.trocas, [])
        self.assertEqual(movimento.velocidade_y, 0.0)

    def test_importacao_nao_carrega_tkinter_ou_pillow(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.personagem'); "
                "assert 'tkinter' not in sys.modules; "
                "assert 'PIL' not in sys.modules; "
                "assert list(Path.cwd().iterdir()) == []"
            )
            resultado = subprocess.run(
                [sys.executable, "-c", codigo],
                cwd=diretorio,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(
                resultado.returncode,
                0,
                msg=f"stdout: {resultado.stdout}\\nstderr: {resultado.stderr}",
            )
            self.assertEqual(resultado.stdout, "")
            self.assertEqual(resultado.stderr, "")


if __name__ == "__main__":
    unittest.main()
