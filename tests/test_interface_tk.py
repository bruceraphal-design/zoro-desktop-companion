"""Testes da fronteira Tk com toolkit falso, sem abrir janela real."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


InterfaceTk = importlib.import_module("01_sistema.interface_tk").InterfaceTk
ROOT = Path(__file__).resolve().parents[1]


class JanelaFake:
    def __init__(self):
        self.chamadas = []
        self.loop_iniciado = False
        self.fechada = False

    def overrideredirect(self, valor):
        self.chamadas.append(("overrideredirect", valor))

    def attributes(self, nome, valor):
        self.chamadas.append(("attributes", nome, valor))

    def configure(self, **kwargs):
        self.chamadas.append(("configure", kwargs))

    def winfo_screenwidth(self):
        return 1920

    def winfo_screenheight(self):
        return 1080

    def mainloop(self):
        self.loop_iniciado = True

    def destroy(self):
        self.fechada = True


class CanvasFake:
    def __init__(self, parent, **kwargs):
        self.parent = parent
        self.kwargs = kwargs
        self.empacotado = False

    def pack(self):
        self.empacotado = True


class ToolkitFake:
    def __init__(self):
        self.janela = JanelaFake()
        self.canvas = None

    def Tk(self):
        return self.janela

    def Canvas(self, parent, **kwargs):
        self.canvas = CanvasFake(parent, **kwargs)
        return self.canvas


class TestInterfaceTk(unittest.TestCase):
    def setUp(self):
        self.toolkit = ToolkitFake()
        self.interface = InterfaceTk(self.toolkit)

    def test_cria_janela_com_transparencia_e_topmost(self):
        janela = self.interface.criar_janela("#010203")

        self.assertIs(janela, self.toolkit.janela)
        self.assertIn(("overrideredirect", True), janela.chamadas)
        self.assertIn(("attributes", "-topmost", True), janela.chamadas)
        self.assertIn(("attributes", "-transparentcolor", "#010203"), janela.chamadas)
        self.assertIn(("configure", {"bg": "#010203"}), janela.chamadas)

    def test_cria_canvas_com_dimensoes_e_empacota(self):
        janela = self.interface.criar_janela("#010203")

        canvas = self.interface.criar_canvas(320, 480, "#010203")

        self.assertIs(canvas.parent, janela)
        self.assertEqual(canvas.kwargs["width"], 320)
        self.assertEqual(canvas.kwargs["height"], 480)
        self.assertEqual(canvas.kwargs["highlightthickness"], 0)
        self.assertTrue(canvas.empacotado)

    def test_nao_inicia_loop_ate_chamada_explicita(self):
        janela = self.interface.criar_janela("#010203")

        self.assertFalse(janela.loop_iniciado)
        self.interface.executar()
        self.assertTrue(janela.loop_iniciado)

    def test_fecha_janela_por_metodo_proprio(self):
        janela = self.interface.criar_janela("#010203")

        self.interface.fechar()

        self.assertTrue(janela.fechada)

    def test_exige_janela_antes_de_canvas_ou_loop(self):
        with self.assertRaises(RuntimeError):
            self.interface.criar_canvas(320, 480, "#010203")
        with self.assertRaises(RuntimeError):
            self.interface.executar()

    def test_importacao_nao_carrega_tkinter(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.interface_tk'); "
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
