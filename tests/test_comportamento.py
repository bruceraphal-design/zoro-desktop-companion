"""Testes do controlador de comportamento com personagem falso."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from collections import deque
from pathlib import Path


BehaviorController = importlib.import_module("01_sistema.comportamento").BehaviorController
ROOT = Path(__file__).resolve().parents[1]


class FrameFake:
    def __init__(self, terminou=False):
        self.terminou = terminou


class ZoroFake:
    def __init__(self, estado="IDLE"):
        self.estado = estado
        self.energia = 0.8
        self.tedio = 0.2
        self.arrastando = False
        self.frame = FrameFake()
        self.pendente_apos_acordar = None
        self.ultima_interacao = 0.0
        self.velocidade_x = 0.0
        self.direcao = -1
        self.no_chao = True
        self.fim_estado = 0.0
        self.olhando_desde = 0.0
        self.seguir_cursor_ate = 0.0
        self.pulo_y = 0.0
        self.proxima_acao = 999.0
        self.proxima_piscada = 999.0
        self.ultimas_acoes = deque(maxlen=3)
        self.chamadas_ir = []
        self.chamadas_pular = []

    def ir(self, estado, *args, **kwargs):
        self.chamadas_ir.append((estado, args, kwargs))
        self.estado = estado

    def pular(self, velocidade, impulso):
        self.chamadas_pular.append((velocidade, impulso))


class RandomFake:
    def __init__(self, escolha=None, valor=0.5):
        self.escolha = escolha
        self.valor = valor

    def choices(self, opcoes, weights=None, k=1):
        return [self.escolha if self.escolha in opcoes else opcoes[0]]

    def uniform(self, inicio, fim):
        return (inicio + fim) / 2

    def random(self):
        return self.valor

    def choice(self, opcoes):
        return opcoes[0]


class TestBehaviorController(unittest.TestCase):
    def criar_controlador(
        self,
        zoro=None,
        texto_protegido=None,
        random_module=None,
        acoes=None,
    ):
        zoro = zoro or ZoroFake()
        estado_ui = {"ocupado": False}
        falas = []
        controlador = BehaviorController(
            zoro,
            estado_ui,
            {"WAKE", "LAND", "JUMP", "FALL"},
            {"HAPPY", "ANGRY", "SURPRISED", "TRAINING", "ATTACK", "THINK", "TALK", "BLINK"},
            acoes or [("HAPPY", "Ola", 2.0)],
            200,
            100,
            lambda: (100.0, 100.0),
            texto_protegido or (lambda: False),
            falas.append,
            random_module=random_module,
        )
        return controlador, zoro, estado_ui, falas

    def test_escolher_evitar_ultimas_acoes(self):
        zoro = ZoroFake()
        zoro.ultimas_acoes.extend(("andar", "correr", "acao"))
        controlador, _, _, _ = self.criar_controlador(
            zoro,
            random_module=RandomFake(),
        )

        escolha = controlador.escolher(
            ("andar", "correr", "acao", "pular"),
            (1, 1, 1, 1),
        )

        self.assertEqual(escolha, "pular")
        self.assertEqual(list(zoro.ultimas_acoes), ["correr", "acao", "pular"])

    def test_energia_e_tedio_sao_atualizados_por_estado(self):
        zoro = ZoroFake("IDLE")
        controlador, _, _, _ = self.criar_controlador(zoro)

        controlador.atualizar(1.0, 1.0, 1000, 1000)

        self.assertAlmostEqual(zoro.energia, 0.798)
        self.assertAlmostEqual(zoro.tedio, 0.21)

    def test_dormindo_recupera_energia_e_zera_tedio(self):
        zoro = ZoroFake("SLEEP")
        zoro.fim_estado = 50.0
        controlador, _, _, _ = self.criar_controlador(zoro)

        controlador.atualizar(1.0, 1.0, 1000, 1000)

        self.assertAlmostEqual(zoro.energia, 0.82)
        self.assertEqual(zoro.tedio, 0.0)

    def test_animacao_terminada_transiciona_para_idle(self):
        zoro = ZoroFake("ATTACK")
        zoro.frame.terminou = True
        controlador, _, _, _ = self.criar_controlador(zoro)

        controlador.atualizar(1.0, 0.1, 1000, 1000)

        self.assertEqual(zoro.chamadas_ir[0][0], "IDLE")

    def test_texto_protegido_interrompe_caminhada(self):
        zoro = ZoroFake("WALK")
        controlador, _, _, _ = self.criar_controlador(
            zoro,
            texto_protegido=lambda: True,
        )

        controlador.atualizar(10.0, 0.1, 1000, 1000)

        self.assertEqual(zoro.chamadas_ir[0][0], "IDLE")
        self.assertEqual(zoro.ultima_interacao, 10.0)

    def test_inatividade_leva_personagem_ao_sono(self):
        zoro = ZoroFake("IDLE")
        zoro.ultima_interacao = 0.0
        controlador, _, _, _ = self.criar_controlador(zoro)

        controlador.atualizar(50.0, 0.1, 1000, 1000)

        self.assertEqual(zoro.chamadas_ir[0][0], "SLEEP")
        self.assertTrue(zoro.chamadas_ir[0][2]["forcar"])

    def test_personagem_vira_para_cursor_proximo(self):
        zoro = ZoroFake("IDLE")
        zoro.proxima_acao = 0.0
        controlador, _, _, _ = self.criar_controlador(zoro)

        controlador.atualizar(10.0, 0.1, 250, 160)

        self.assertEqual(zoro.direcao, 1)
        self.assertEqual(zoro.olhando_desde, 10.0)
        self.assertGreaterEqual(zoro.proxima_acao, 10.5)

    def test_acao_espontanea_chama_fala_e_transicao(self):
        zoro = ZoroFake("IDLE")
        zoro.proxima_acao = 0.0
        controlador, _, _, falas = self.criar_controlador(
            zoro,
            random_module=RandomFake(escolha="acao"),
            acoes=[("HAPPY", "Ola", 2.0)],
        )

        controlador.atualizar(1.0, 0.1, 1000, 1000)

        self.assertEqual(falas, ["Ola"])
        self.assertEqual(zoro.chamadas_ir[0][0], "HAPPY")
        self.assertEqual(zoro.ultimas_acoes[-1], "Ola")

    def test_importacao_nao_carrega_tkinter_ou_pillow(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.comportamento'); "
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
