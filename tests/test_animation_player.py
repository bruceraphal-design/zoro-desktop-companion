"""Testes do AnimationPlayer sem iniciar a interface Tk."""
import importlib
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ANIMACAO = importlib.import_module("01_sistema.animacao")
ROOT = Path(__file__).resolve().parents[1]
REGISTRO = {
    "idle": (1.36, True, None),
    "walk": (0.64, True, None),
    "run": (0.42, True, None),
    "blink": (0.12, False, "idle"),
    "land": (0.36, False, "idle"),
    "sword": (0.33, False, "idle"),
}


def criar_player():
    return ANIMACAO.AnimationPlayer(REGISTRO)


class TestAnimationPlayer(unittest.TestCase):
    def test_fase_do_ciclo_acompanha_tempo_do_estado(self):
        player = criar_player()
        player.trocar("walk", reiniciar=True)
        player.atualizar(0.24)
        self.assertAlmostEqual(player.fase_ciclo(11.5), 0.24 / 0.64 * 2 * math.pi)

    def test_estado_desconhecido_volta_para_idle(self):
        player = criar_player()
        player.trocar("nao_existe", reiniciar=True)
        self.assertEqual(player.estado, "idle")

    def test_golpe_mantem_efeito_procedural_sem_imagem(self):
        player = criar_player()
        player.trocar("sword", reiniciar=True)
        player.atualizar(0.10)
        self.assertNotEqual(player.movimento()[2], 0.0)

    def test_piscada_respeita_duracao(self):
        player = criar_player()
        player.trocar("blink", reiniciar=True)
        player.atualizar(0.04)
        self.assertFalse(player.terminou)
        player.atualizar(0.04)
        self.assertFalse(player.terminou)
        player.atualizar(0.05)
        self.assertTrue(player.terminou)

    def test_estado_de_loop_nao_termina_e_reinicia_ciclo(self):
        player = criar_player()
        for _ in range(20):
            player.atualizar(0.10)
        self.assertFalse(player.terminou)
        self.assertLess(player.tempo, 1.36)

    def test_estado_nao_loop_termina_no_tempo(self):
        player = criar_player()
        player.trocar("land", reiniciar=True)
        player.atualizar(0.35)
        self.assertFalse(player.terminou)
        player.atualizar(0.02)
        self.assertTrue(player.terminou)
        self.assertEqual(player.tempo, 0.36)

    def test_importacao_nao_carrega_tkinter_nem_pillow(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.animacao'); "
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
