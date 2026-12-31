"""Testes para o cache de estado e coordenadas do Canvas."""
import unittest

from canvas_cache import coordenadas_mudaram, estado_mudou


class TestCanvasCache(unittest.TestCase):
    def test_estado_so_muda_na_primeira_chamada_ou_na_transicao(self):
        cache = {}
        self.assertTrue(estado_mudou(cache, 1, "hidden"))
        self.assertFalse(estado_mudou(cache, 1, "hidden"))
        self.assertTrue(estado_mudou(cache, 1, "normal"))
        self.assertFalse(estado_mudou(cache, 1, "normal"))

    def test_coordenadas_ignoram_variacao_menor_que_um_pixel(self):
        cache = {}
        self.assertTrue(coordenadas_mudaram(cache, 2, (10.1, 20.2), precisao=1))
        self.assertFalse(coordenadas_mudaram(cache, 2, (10.4, 20.3), precisao=1))
        self.assertTrue(coordenadas_mudaram(cache, 2, (11.1, 20.3), precisao=1))

    def test_precisao_customizada(self):
        cache = {}
        self.assertTrue(coordenadas_mudaram(cache, 3, (1.01, 2.01), precisao=0.1))
        self.assertFalse(coordenadas_mudaram(cache, 3, (1.02, 2.02), precisao=0.1))


if __name__ == "__main__":
    unittest.main()
