"""Verifica se os estados animados possuem quadros visuais distintos.

O teste não exige interface gráfica e roda no CI em Windows/Linux.
"""
import hashlib
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
PASTA_SPRITES = RAIZ / "sprites" / "zoro"
ESTADOS_ANIMADOS = (
    "idle", "walk", "run", "jump", "fall", "land", "sleep",
    "wake", "think", "happy", "angry", "surprised", "training", "sword",
)


class TestSprites(unittest.TestCase):
    def test_estados_animados_tem_pelo_menos_dois_quadros_distintos(self):
        """Evita declarar como animação uma pasta com imagens repetidas."""
        problemas = []
        for estado in ESTADOS_ANIMADOS:
            pasta = PASTA_SPRITES / estado
            arquivos = sorted(pasta.glob("*.png")) if pasta.is_dir() else []
            hashes = {
                hashlib.sha256(arquivo.read_bytes()).digest()
                for arquivo in arquivos
            }
            if len(hashes) < 2:
                problemas.append(f"{estado}: {len(hashes)} quadro(s) distinto(s)")
        self.assertFalse(
            problemas,
            "Estados sem quadros suficientes para animar: " + "; ".join(problemas),
        )

    def test_folha_de_animacoes_opcional_tem_formato_e_transparencia(self):
        """Valida o pacote corporal quando ele estiver instalado localmente."""
        folha = PASTA_SPRITES / "animacoes.webp"
        if not folha.is_file():
            self.skipTest("Pacote opcional animacoes.webp ainda nao instalado.")
        from PIL import Image
        with Image.open(folha) as imagem:
            self.assertEqual(imagem.size, (880, 840))
            self.assertIn(imagem.mode, ("RGBA", "LA"))
            self.assertEqual(imagem.getchannel("A").getextrema()[0], 0)

    def test_sprite_de_piscada_existe(self):
        """A piscada pode ser uma pose única exibida por um curto intervalo."""
        pasta = PASTA_SPRITES / "blink"
        self.assertTrue(
            any(pasta.glob("*.png")),
            "Falta o quadro de olhos fechados usado na piscada.",
        )


if __name__ == "__main__":
    unittest.main()
