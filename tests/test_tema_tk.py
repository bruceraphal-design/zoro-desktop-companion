"""Testes do tema visual central e do posicionamento dentro da tela."""
import importlib
import unittest

TEMA = importlib.import_module("01_sistema.tema_tk")


class TestTemaTk(unittest.TestCase):
    def test_tema_tem_cores_fontes_e_espacos(self):
        for chave in ("fundo", "painel", "cartao", "destaque", "texto", "secundario"):
            self.assertTrue(TEMA.CORES[chave].startswith("#"), chave)
        for chave in ("titulo", "corpo", "botao", "codigo"):
            self.assertIn(chave, TEMA.FONTES)
        self.assertGreater(TEMA.ESPACOS["card"], TEMA.ESPACOS["item"])

    def test_limitar_posicao_mantem_janela_na_tela(self):
        self.assertEqual(TEMA.limitar_posicao(750, 580, 420, 150, 800, 600), (372, 442))
        self.assertEqual(TEMA.limitar_posicao(-50, -50, 420, 150, 800, 600), (8, 8))
        self.assertEqual(TEMA.limitar_posicao(100, 100, 420, 150, 800, 600), (100, 100))

    def test_caixa_conversa_sobe_quando_nao_cabe_abaixo(self):
        x, y = TEMA.posicao_caixa_conversa(100, 100, 800, 600)
        self.assertEqual((x, y), (100, 8))
        x, y = TEMA.posicao_caixa_conversa(750, 580, 800, 600)
        self.assertLessEqual(x + 420, 800)
        self.assertLessEqual(y + 150, 600)

    def test_placeholder_nunca_e_mensagem(self):
        self.assertEqual(TEMA.texto_real(TEMA.PLACEHOLDER_CONVERSA), "")
        self.assertEqual(TEMA.texto_real("  oi Zoro  "), "oi Zoro")
        self.assertEqual(TEMA.texto_real(""), "")


if __name__ == "__main__":
    unittest.main()
