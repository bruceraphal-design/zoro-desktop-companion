"""Testes do controlador de visibilidade sem janela Tk real."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ControladorVisibilidadeTk = importlib.import_module(
    "01_sistema.visibilidade_tk"
).ControladorVisibilidadeTk
ROOT = Path(__file__).resolve().parents[1]


class TclErrorFake(Exception):
    pass


class JanelaFake:
    def __init__(self):
        self.estado = "normal"
        self.chamadas = []
        self.erros = {}

    def _registrar(self, nome, *args):
        self.chamadas.append((nome, args))
        if nome in self.erros:
            raise self.erros[nome]

    def withdraw(self):
        self._registrar("withdraw")

    def deiconify(self):
        self._registrar("deiconify")

    def attributes(self, *args):
        self._registrar("attributes", *args)

    def lift(self):
        self._registrar("lift")

    def focus_force(self):
        self._registrar("focus_force")

    def state(self):
        self._registrar("state")
        return self.estado


class TestControladorVisibilidadeTk(unittest.TestCase):
    def criar_controlador(self):
        janela = JanelaFake()
        logs = []
        controlador = ControladorVisibilidadeTk(
            janela,
            TclErrorFake,
            lambda *args: logs.append(args),
        )
        return controlador, janela, logs

    def test_ocultar_chama_withdraw(self):
        controlador, janela, _ = self.criar_controlador()

        controlador.ocultar()

        self.assertEqual(janela.chamadas, [("withdraw", ())])

    def test_mostrar_restaura_topmost_e_foco(self):
        controlador, janela, _ = self.criar_controlador()

        controlador.mostrar()

        self.assertEqual(
            janela.chamadas,
            [
                ("deiconify", ()),
                ("attributes", ("-topmost", True)),
                ("lift", ()),
                ("focus_force", ()),
            ],
        )

    def test_alternar_mostra_quando_janela_esta_oculta(self):
        controlador, janela, _ = self.criar_controlador()
        janela.estado = "withdrawn"

        controlador.alternar()

        self.assertEqual(janela.chamadas[0], ("state", ()))
        self.assertEqual(janela.chamadas[1][0], "deiconify")
        self.assertEqual(janela.chamadas[-1][0], "focus_force")

    def test_alternar_oculta_quando_janela_esta_visivel(self):
        controlador, janela, _ = self.criar_controlador()

        controlador.alternar()

        self.assertEqual(
            janela.chamadas,
            [("state", ()), ("withdraw", ())],
        )

    def test_falha_ao_ocultar_e_ignorada(self):
        controlador, janela, logs = self.criar_controlador()
        janela.erros["withdraw"] = TclErrorFake("janela encerrada")

        controlador.ocultar()

        self.assertEqual(logs, [])

    def test_falha_ao_mostrar_ou_alternar_e_registrada(self):
        controlador, janela, logs = self.criar_controlador()
        janela.erros["deiconify"] = TclErrorFake("janela encerrada")

        controlador.mostrar()
        self.assertIn("Não consegui mostrar o Zoro:", logs[0][0])

        janela.erros["state"] = TclErrorFake("janela encerrada")
        controlador.alternar()
        self.assertIn("Falha ao alternar visibilidade do Zoro:", logs[1][0])

    def test_importacao_nao_carrega_tkinter_ou_pillow(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.visibilidade_tk'); "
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
