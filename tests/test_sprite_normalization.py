"""Testes de escala comum e ancora estavel para sequencias de sprites."""
import unittest
from PIL import Image

from sprite_utils import preparar_sequencia


class TestNormalizacaoSprites(unittest.TestCase):
    def test_todos_os_quadros_usam_a_mesma_escala(self):
        primeiro = Image.new("RGBA", (520, 680), (20, 80, 160, 255))
        segundo = Image.new("RGBA", (260, 340), (20, 80, 160, 255))

        quadros = preparar_sequencia(
            [primeiro, segundo], 260, 340, (280, 360)
        )

        caixas = [quadro.getchannel("A").getbbox() for quadro in quadros]
        larguras = [caixa[2] - caixa[0] for caixa in caixas]
        alturas = [caixa[3] - caixa[1] for caixa in caixas]

        self.assertEqual(larguras, [260, 130])
        self.assertEqual(alturas, [340, 170])

    def test_quadros_ficam_ancorados_no_chao_e_centralizados(self):
        imagens = [
            Image.new("RGBA", (520, 680), (20, 80, 160, 255)),
            Image.new("RGBA", (400, 680), (20, 80, 160, 255)),
        ]

        quadros = preparar_sequencia(imagens, 260, 340, (280, 360))
        caixas = [quadro.getchannel("A").getbbox() for quadro in quadros]

        self.assertTrue(all(caixa[3] == 360 for caixa in caixas))
        self.assertTrue(all((caixa[0] + caixa[2]) // 2 == 140 for caixa in caixas))

    def test_celulas_fixadas_nao_sao_reancoradas_por_brilhos_nas_bordas(self):
        primeiro = Image.new("RGBA", (20, 30), (0, 0, 0, 0))
        segundo = Image.new("RGBA", (20, 30), (0, 0, 0, 0))
        primeiro.putpixel((0, 5), (255, 255, 255, 64))
        segundo.putpixel((19, 5), (255, 255, 255, 64))
        primeiro.putpixel((8, 10), (255, 0, 0, 255))
        segundo.putpixel((8, 10), (255, 0, 0, 255))

        quadros = preparar_sequencia(
            [primeiro, segundo], 260, 340, (280, 360),
            recortar_alpha=False,
        )

        # O marcador do personagem permanece na mesma coordenada da celula,
        # mesmo quando o brilho semitransparente toca bordas opostas.
        self.assertEqual(quadros[0].getpixel((138, 340)), (255, 0, 0, 255))
        self.assertEqual(quadros[1].getpixel((138, 340)), (255, 0, 0, 255))

    def test_sequencia_vazia_ou_totalmente_transparente(self):
        transparente = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        self.assertEqual(preparar_sequencia([], 260, 340, (280, 360)), [])
        quadros = preparar_sequencia([transparente], 260, 340, (280, 360))
        self.assertEqual(len(quadros), 1)
        self.assertIsNone(quadros[0].getchannel("A").getbbox())


if __name__ == "__main__":
    unittest.main()
