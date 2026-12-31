"""Testes do visualizador de codigo com widgets falsos e Pillow local."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


VisualizadorCodigoTk = importlib.import_module("01_sistema.dialogos_tk").VisualizadorCodigoTk
ROOT = Path(__file__).resolve().parents[1]


class TclErrorFake(Exception):
    pass


class JanelaFake:
    def __init__(self):
        self.destruida = False
        self.geometria = None
        self.after_callbacks = []
        self.configuracao = {}

    def winfo_exists(self):
        return not self.destruida

    def destroy(self):
        self.destruida = True

    def overrideredirect(self, valor):
        self.sem_borda = valor

    def attributes(self, nome, valor):
        self.atributos = getattr(self, "atributos", [])
        self.atributos.append((nome, valor))

    def geometry(self, valor):
        self.geometria = valor

    def configure(self, **kwargs):
        self.configuracao.update(kwargs)

    def after(self, milissegundos, callback):
        self.after_callbacks.append((milissegundos, callback))


class CanvasFake:
    def __init__(self, janela, **kwargs):
        self.janela = janela
        self.kwargs = kwargs
        self.configuracao = {}
        self.imagens = []
        self.empacotado = False

    def yview(self, *args):
        return None

    def configure(self, **kwargs):
        self.configuracao.update(kwargs)

    def pack(self, **kwargs):
        self.empacotado = True

    def create_image(self, *args, **kwargs):
        self.imagens.append((args, kwargs))


class ScrollbarFake:
    def __init__(self, janela, **kwargs):
        self.janela = janela
        self.kwargs = kwargs
        self.empacotado = False

    def set(self, *args):
        return None

    def pack(self, **kwargs):
        self.empacotado = True


class BotaoFake:
    def __init__(self, janela, **kwargs):
        self.janela = janela
        self.kwargs = kwargs
        self.empacotado = False

    def pack(self, **kwargs):
        self.empacotado = True


class ToolkitFake:
    TclError = TclErrorFake

    def __init__(self):
        self.canvas = None
        self.scrollbar = None
        self.botao = None

    def Canvas(self, janela, **kwargs):
        self.canvas = CanvasFake(janela, **kwargs)
        return self.canvas

    def Scrollbar(self, janela, **kwargs):
        self.scrollbar = ScrollbarFake(janela, **kwargs)
        return self.scrollbar

    def Button(self, janela, **kwargs):
        self.botao = BotaoFake(janela, **kwargs)
        return self.botao


class TestVisualizadorCodigoTk(unittest.TestCase):
    def criar_visualizador(self):
        toolkit = ToolkitFake()
        janelas = []

        def criar_janela():
            janela = JanelaFake()
            janelas.append(janela)
            return janela

        visualizador = VisualizadorCodigoTk(
            toolkit,
            criar_janela,
            Image,
            ImageDraw,
            lambda imagem: imagem.copy(),
            lambda tamanho, negrito=False: ImageFont.load_default(),
            lambda codigo: codigo.splitlines() or [""],
            lambda: (1920, 1080),
            lambda: (500, 200),
            280,
        )
        info = {
            "nome": "while",
            "exemplo": "while contador < 5:\n    contador += 1",
            "como": "repete enquanto a condicao for verdadeira",
            "erro_comum": "esquecer de atualizar o contador",
        }
        return visualizador, toolkit, janelas, info

    def test_mostrar_cria_janela_canvas_e_timer(self):
        visualizador, toolkit, janelas, info = self.criar_visualizador()

        visualizador.mostrar(info)

        self.assertEqual(len(janelas), 1)
        self.assertEqual(janelas[0].geometria, "540x350+792+200")
        self.assertTrue(janelas[0].sem_borda)
        self.assertIn(("-topmost", True), janelas[0].atributos)
        self.assertTrue(toolkit.canvas.empacotado)
        self.assertTrue(toolkit.scrollbar.empacotado)
        self.assertTrue(toolkit.botao.empacotado)
        self.assertEqual(janelas[0].after_callbacks[0][0], 45000)
        self.assertIsNotNone(visualizador.foto)

    def test_fechar_destroi_janela_e_libera_foto(self):
        visualizador, _, janelas, info = self.criar_visualizador()
        visualizador.mostrar(info)

        visualizador.fechar()

        self.assertTrue(janelas[0].destruida)
        self.assertIsNone(visualizador.janela)
        self.assertIsNone(visualizador.foto)

    def test_timer_antigo_nao_fecha_visualizador_novo(self):
        visualizador, _, janelas, info = self.criar_visualizador()
        visualizador.mostrar(info)
        callback_antigo = janelas[0].after_callbacks[0][1]

        visualizador.mostrar(info)
        callback_antigo()

        self.assertEqual(len(janelas), 2)
        self.assertFalse(janelas[1].destruida)

    def test_timer_atual_fecha_visualizador(self):
        visualizador, _, janelas, info = self.criar_visualizador()
        visualizador.mostrar(info)

        janelas[0].after_callbacks[0][1]()

        self.assertTrue(janelas[0].destruida)
        self.assertIsNone(visualizador.janela)

    def test_importacao_nao_carrega_tkinter_ou_pillow(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.dialogos_tk'); "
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
