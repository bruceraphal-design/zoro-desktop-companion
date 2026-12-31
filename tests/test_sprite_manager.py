"""Testes do carregamento de sprites sem iniciar o aplicativo."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image


SpriteManager = importlib.import_module("01_sistema.sprites").SpriteManager
preparar_sequencia = importlib.import_module("sprite_utils").preparar_sequencia
ROOT = Path(__file__).resolve().parents[1]


class TestSpriteManager(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.raiz = Path(self.pasta.name)
        self.logs = []
        self.gerenciador = SpriteManager(
            self.raiz / "sprites",
            ("idle", "walk"),
            6,
            6,
            (8, 8),
            Image,
            preparar_sequencia,
            logger=lambda *args: self.logs.append(args),
        )

    def tearDown(self):
        self.pasta.cleanup()

    def test_prepara_imagem_corta_transparencia_e_ancora_no_chao(self):
        imagem = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
        for x in range(3, 7):
            for y in range(3, 8):
                imagem.putpixel((x, y), (255, 0, 0, 255))

        quadro = self.gerenciador.preparar_imagem(imagem)

        self.assertEqual(quadro.size, (8, 8))
        self.assertEqual(quadro.getchannel("A").getbbox(), (2, 3, 6, 8))

    def test_remove_fundo_conectado_as_bordas_sem_apagar_personagem(self):
        imagem = Image.new("RGBA", (10, 10), (8, 8, 8, 255))
        for x in range(3, 7):
            for y in range(3, 7):
                imagem.putpixel((x, y), (220, 20, 20, 255))

        resultado = self.gerenciador._remover_fundo_bordas(imagem)

        self.assertEqual(resultado.getpixel((0, 0))[3], 0)
        self.assertEqual(resultado.getpixel((4, 4)), (220, 20, 20, 255))

    def test_sem_pastas_usa_sprite_base_e_registra_estados_sem_animacao(self):
        base = Image.new("RGBA", (8, 8), (0, 180, 0, 255))

        resultado = self.gerenciador.carregar(base)

        self.assertEqual(resultado["idle"], [base])
        self.assertIs(resultado["walk"], resultado["idle"])
        self.assertEqual(self.gerenciador.sem_sprite, {"idle", "walk"})

    def test_carrega_quadros_numericos_em_ordem(self):
        pasta = self.raiz / "sprites" / "walk"
        pasta.mkdir(parents=True)
        for nome, cor in (("10.png", (255, 0, 0, 255)), ("2.png", (0, 255, 0, 255))):
            Image.new("RGBA", (4, 4), cor).save(pasta / nome)
        base = Image.new("RGBA", (8, 8), (0, 0, 255, 255))

        resultado = self.gerenciador.carregar(base)

        self.assertEqual(len(resultado["walk"]), 2)
        self.assertNotIn("walk", self.gerenciador.sem_sprite)
        primeiro = resultado["walk"][0].getpixel((4, 7))
        segundo = resultado["walk"][1].getpixel((4, 7))
        self.assertEqual(primeiro[:3], (0, 255, 0))
        self.assertEqual(segundo[:3], (255, 0, 0))

    def test_importacao_nao_carrega_pillow_nem_tkinter(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.sprites'); "
                "assert 'PIL' not in sys.modules; "
                "assert 'tkinter' not in sys.modules; "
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
