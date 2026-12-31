"""Testes do AnimationPlayer sem iniciar a interface Tk."""
import importlib
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image


ANIMACAO = importlib.import_module("01_sistema.animacao")
ROOT = Path(__file__).resolve().parents[1]
REGISTRO = {
    "idle": (0.34, True, None),
    "walk": (0.16, True, None),
    "run": (0.105, True, None),
    "blink": (0.12, False, "idle"),
    "land": (0.12, False, "idle"),
}


def criar_player(clips):
    return ANIMACAO.AnimationPlayer(
        clips,
        REGISTRO,
        (8, 8),
        Image,
        lambda imagem: imagem.copy(),
    )


class TestAnimationPlayer(unittest.TestCase):
    def test_fase_do_movimento_acompanha_quadro_real(self):
        player = criar_player({"idle": [object()], "walk": [object() for _ in range(4)]})
        player.trocar("walk", reiniciar=True)
        player.indice = 1
        player.acumulado = 0.08

        self.assertAlmostEqual(player.fase_ciclo(11.5), 3 * math.pi / 4)

    def test_fase_usa_frequencia_de_reserva_sem_sprite_animado(self):
        player = criar_player({"idle": [object()], "walk": [object()]})
        player.trocar("walk", reiniciar=True)
        player.atualizar(0.2)

        self.assertAlmostEqual(player.fase_ciclo(11.5), 2.3)

    def test_golpe_real_nao_recebe_rotacao_procedural_exagerada(self):
        player = criar_player({
            "idle": [object()],
            "sword": [object() for _ in range(4)],
        })
        player.trocar("sword", reiniciar=True)
        player.atualizar(0.22)

        desloca_x, desloca_y, angulo, escala_x, escala_y = player.movimento()

        self.assertEqual(desloca_x, 0.0)
        self.assertEqual(angulo, 0.0)
        self.assertEqual(escala_x, 1.0)
        self.assertEqual(escala_y, 1.0)
        self.assertLessEqual(abs(desloca_y), 3.0)

    def test_golpe_sem_sprite_mantem_efeito_procedural(self):
        player = criar_player({"idle": [object()], "sword": [object()]})
        player.trocar("sword", reiniciar=True)
        player.atualizar(0.10)

        self.assertNotEqual(player.movimento()[2], 0.0)

    def test_cache_de_poses_sobrevive_a_troca_de_estado(self):
        player = criar_player({"idle": [object()], "blink": [object()]})
        marcador = object()
        player._cache["pose_idle"] = marcador

        player.trocar("blink", reiniciar=True)

        self.assertIs(player._cache["pose_idle"], marcador)

    def test_cache_lru_fica_limitado_a_72_poses(self):
        quadro = Image.new("RGBA", (8, 8), (255, 255, 255, 255))
        player = criar_player({"idle": [quadro]})

        for angulo in range(0, 200, 2):
            player.foto(-1, angulo, 1.0, 1.0)

        self.assertEqual(len(player._cache), 72)
        self.assertNotIn((id(quadro), -1, 0, 50, 50), player._cache)
        self.assertIn((id(quadro), -1, 99, 50, 50), player._cache)

    def test_piscada_com_um_quadro_respeita_duracao(self):
        player = criar_player({"idle": [object()], "blink": [object()]})
        player.trocar("blink", reiniciar=True)

        player.atualizar(0.04)
        self.assertFalse(player.terminou)
        player.atualizar(0.04)
        self.assertFalse(player.terminou)
        player.atualizar(0.05)
        self.assertTrue(player.terminou)

    def test_estado_de_loop_com_um_quadro_nao_termina(self):
        player = criar_player({"idle": [object()]})
        for _ in range(20):
            player.atualizar(0.10)
        self.assertFalse(player.terminou)
        self.assertEqual(player.indice, 0)

    def test_estado_nao_loop_com_um_quadro_termina_no_tempo(self):
        player = criar_player({"idle": [object()], "land": [object()]})
        player.trocar("land", reiniciar=True)

        player.atualizar(0.11)
        self.assertFalse(player.terminou)
        player.atualizar(0.02)
        self.assertTrue(player.terminou)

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
