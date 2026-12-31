"""Testes do controlador de movimento sem janela ou personagem visual."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


MOVIMENTO = importlib.import_module("01_sistema.movimento")
FISICA = importlib.import_module("physics_math")
ROOT = Path(__file__).resolve().parents[1]


def criar_controlador(config=None):
    return MOVIMENTO.MovementController(
        800,
        600,
        300,
        200,
        config if config is not None else {"velocidade": 1.0},
        FISICA.integrar_velocidade_alvo,
        FISICA.integrar_gravidade,
    )


class TestMovementController(unittest.TestCase):
    def test_inicializa_posicao_e_chao_com_dimensoes_injetadas(self):
        movimento = criar_controlador()

        self.assertEqual(movimento.x, 440.0)
        self.assertEqual(movimento.chao_y, 360.0)
        self.assertEqual(movimento.y, 360.0)
        self.assertTrue(movimento.no_chao)

    def test_caminhada_move_personagem_na_direcao_atual(self):
        movimento = criar_controlador()
        movimento.x = 100.0

        movimento.atualizar(0.1, "WALK")

        self.assertLess(movimento.x, 100.0)
        self.assertEqual(movimento.alvo_x, -95.0)

    def test_corrida_tem_alvo_de_velocidade_maior_que_caminhada(self):
        caminhada = criar_controlador()
        corrida = criar_controlador()
        caminhada.x = corrida.x = 400.0

        caminhada.atualizar(0.1, "WALK")
        corrida.atualizar(0.1, "RUN")

        self.assertLess(corrida.x, caminhada.x)
        self.assertEqual(corrida.alvo_x, -190.0)

    def test_colisao_com_borda_corrige_posicao_e_inverte_retorno(self):
        movimento = criar_controlador()
        movimento.x = 0.0

        bateu, evento = movimento.atualizar(0.1, "WALK")

        self.assertEqual(bateu, 1)
        self.assertIsNone(evento)
        self.assertEqual(movimento.x, 0.0)
        self.assertEqual(movimento.velocidade_x, 0.0)

    def test_arrastar_interrompe_pulo_e_queda(self):
        movimento = criar_controlador()
        movimento.no_chao = False
        movimento.pulo_y = -12.0
        movimento.velocidade_y = -80.0
        movimento.velocidade_queda = 25.0

        retorno = movimento.atualizar(0.1, "RUN", arrastando=True)

        self.assertEqual(retorno, (None, None))
        self.assertEqual(movimento.pulo_y, 0.0)
        self.assertEqual(movimento.velocidade_y, 0.0)
        self.assertEqual(movimento.velocidade_queda, 0.0)
        self.assertTrue(movimento.no_chao)

    def test_pulo_retorna_evento_ao_tocar_o_chao(self):
        movimento = criar_controlador()
        movimento.no_chao = False
        movimento.pulo_y = -1.0
        movimento.velocidade_y = 0.0

        bateu, evento = movimento.atualizar(0.1, "IDLE")

        self.assertIsNone(bateu)
        self.assertEqual(evento, "aterrissou")
        self.assertEqual(movimento.pulo_y, 0.0)
        self.assertTrue(movimento.no_chao)

    def test_queda_ate_o_chao_da_janela_retorna_evento_proprio(self):
        movimento = criar_controlador()
        movimento.y = movimento.chao_y - 1.0

        bateu, evento = movimento.atualizar(0.1, "IDLE")

        self.assertIsNone(bateu)
        self.assertEqual(evento, "aterrissou_janela")
        self.assertEqual(movimento.y, movimento.chao_y)
        self.assertEqual(movimento.velocidade_queda, 0.0)

    def test_importacao_nao_carrega_tkinter_ou_pillow(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.movimento'); "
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
