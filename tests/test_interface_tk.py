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
        self.protocolos = []
        self.bindings = []
        self.oculta = False

    def withdraw(self):
        self.oculta = True

    def bind(self, evento, callback, add=None):
        self.bindings.append((evento, callback, add))

    def destruir_com_evento(self, widget=None):
        self.fechada = True
        evento = type("EventoFake", (), {"widget": widget or self})()
        for nome, callback, _add in self.bindings:
            if nome == "<Destroy>":
                callback(evento)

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

    def protocol(self, nome, callback):
        self.protocolos.append((nome, callback))

    def mainloop(self):
        self.loop_iniciado = True

    def destroy(self):
        self.destruir_com_evento()


class CanvasFake:
    def __init__(self, parent, **kwargs):
        self.parent = parent
        self.kwargs = kwargs
        self.empacotado = False
        self.bindings = []

    def bind(self, evento, callback):
        self.bindings.append((evento, callback))

    def pack(self):
        self.empacotado = True


class ToolkitFake:
    TclError = RuntimeError

    def __init__(self):
        self.janela = JanelaFake()
        self.canvas = None
        self.janela_auxiliar = None

    def Tk(self):
        return self.janela

    def Toplevel(self, parent):
        self.janela_auxiliar = JanelaFake()
        self.janela_auxiliar.parent = parent
        return self.janela_auxiliar

    def Canvas(self, parent, **kwargs):
        self.canvas = CanvasFake(parent, **kwargs)
        return self.canvas


class TestInterfaceTk(unittest.TestCase):
    def setUp(self):
        self.toolkit = ToolkitFake()
        self.interface = InterfaceTk(self.toolkit)

    def test_cria_janela_oculta_sem_boneco(self):
        janela = self.interface.criar_janela_oculta()
        self.assertTrue(janela.oculta)

    def test_cria_janela_auxiliar_com_janela_principal_como_pai(self):
        principal = self.interface.criar_janela_oculta()

        auxiliar = self.interface.criar_janela_auxiliar()

        self.assertIs(auxiliar, self.toolkit.janela_auxiliar)
        self.assertIs(auxiliar.parent, principal)

    def test_registra_callback_de_fechamento_na_janela(self):
        janela = self.interface.criar_janela_oculta()
        callback = lambda: None

        self.interface.registrar_fechamento(callback)

        self.assertEqual(janela.protocolos, [("WM_DELETE_WINDOW", callback)])

    def test_nao_inicia_loop_ate_chamada_explicita(self):
        janela = self.interface.criar_janela_oculta()

        self.assertFalse(janela.loop_iniciado)
        self.interface.executar()
        self.assertTrue(janela.loop_iniciado)

    def test_fecha_janela_por_metodo_proprio(self):
        janela = self.interface.criar_janela_oculta()

        self.interface.fechar()

        self.assertTrue(janela.fechada)

    def test_fecha_janelas_auxiliares_e_principal_apenas_uma_vez(self):
        principal = self.interface.criar_janela_oculta()
        auxiliar = self.interface.criar_janela_auxiliar()

        self.assertTrue(self.interface.fechar())
        self.assertFalse(self.interface.fechar())

        self.assertTrue(auxiliar.fechada)
        self.assertTrue(principal.fechada)
        self.assertTrue(self.interface.fechada)
        self.assertIsNone(self.interface.janela)

    def test_remove_janela_auxiliar_da_lista_ao_ser_destruida(self):
        self.interface.criar_janela_oculta()
        auxiliar = self.interface.criar_janela_auxiliar()

        self.assertEqual(self.interface.janelas_auxiliares, [auxiliar])

        auxiliar.destroy()

        self.assertEqual(self.interface.janelas_auxiliares, [])

    def test_destroy_de_widget_filho_nao_remove_janela_auxiliar(self):
        self.interface.criar_janela_oculta()
        auxiliar = self.interface.criar_janela_auxiliar()
        evento_filho = type("EventoFake", (), {"widget": object()})()

        callbacks = [
            callback
            for nome, callback, _add in auxiliar.bindings
            if nome == "<Destroy>"
        ]
        callbacks[0](evento_filho)

        self.assertEqual(self.interface.janelas_auxiliares, [auxiliar])

    def test_nao_cria_janela_auxiliar_depois_do_encerramento(self):
        self.interface.criar_janela_oculta()
        self.interface.fechar()

        with self.assertRaises(RuntimeError):
            self.interface.criar_janela_auxiliar()

    def test_exige_janela_antes_de_loop(self):
        with self.assertRaises(RuntimeError):
            self.interface.criar_janela_auxiliar()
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
