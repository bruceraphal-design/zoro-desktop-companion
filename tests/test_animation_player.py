"""Testes unitarios do AnimationPlayer sem iniciar a janela Tk do robo.py.

O ponto de entrada cria a interface ao ser importado. Por isso, extraimos
somente a classe com AST para testar a logica de tempo sem abrir uma janela.
"""
import ast
import math
import unittest
from collections import OrderedDict
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO_ROBO = RAIZ / "robo.py"


def carregar_animation_player():
    arvore = ast.parse(ARQUIVO_ROBO.read_text(encoding="utf-8"))
    classe = next(
        no for no in arvore.body
        if isinstance(no, ast.ClassDef) and no.name == "AnimationPlayer"
    )
    modulo = ast.Module(body=[classe], type_ignores=[])
    namespace = {
        "ANIMATION_REGISTRY": {
            "idle": (0.34, True, None),
            "blink": (0.12, False, "idle"),
            "land": (0.12, False, "idle"),
        },
        "OrderedDict": OrderedDict,
        "math": math,
    }
    exec(compile(modulo, str(ARQUIVO_ROBO), "exec"), namespace)
    return namespace["AnimationPlayer"]


class TestAnimationPlayer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.AnimationPlayer = carregar_animation_player()

    def test_cache_de_poses_sobrevive_a_troca_de_estado(self):
        player = self.AnimationPlayer({"idle": [object()], "blink": [object()]})
        marcador = object()
        player._cache["pose_idle"] = marcador

        player.trocar("blink", reiniciar=True)

        self.assertIs(player._cache["pose_idle"], marcador)

    def test_piscada_com_um_quadro_respeita_duracao(self):
        player = self.AnimationPlayer({"idle": [object()], "blink": [object()]})
        player.trocar("blink", reiniciar=True)

        player.atualizar(0.04)
        self.assertFalse(player.terminou)
        player.atualizar(0.04)
        self.assertFalse(player.terminou)
        player.atualizar(0.05)
        self.assertTrue(player.terminou)

    def test_estado_de_loop_com_um_quadro_nao_termina(self):
        player = self.AnimationPlayer({"idle": [object()]})
        for _ in range(20):
            player.atualizar(0.10)
        self.assertFalse(player.terminou)
        self.assertEqual(player.indice, 0)

    def test_estado_nao_loop_com_um_quadro_termina_no_tempo(self):
        player = self.AnimationPlayer({"idle": [object()], "land": [object()]})
        player.trocar("land", reiniciar=True)

        player.atualizar(0.11)
        self.assertFalse(player.terminou)
        player.atualizar(0.02)
        self.assertTrue(player.terminou)


if __name__ == "__main__":
    unittest.main()
