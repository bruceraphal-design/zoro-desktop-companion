"""Testes do contrato de importação segura do ponto de entrada do Zoro."""
import ast
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class TestImportacaoSeguraRobo(unittest.TestCase):
    def test_modulo_so_executa_main_na_guarda_principal(self):
        arvore = ast.parse((ROOT / "robo.py").read_text(encoding="utf-8"))
        self.assertEqual(
            [type(no) for no in arvore.body],
            [ast.Expr, ast.FunctionDef, ast.If],
        )
        guarda = arvore.body[-1]
        self.assertIsInstance(guarda.test, ast.Compare)
        self.assertIsInstance(guarda.test.left, ast.Name)
        self.assertEqual(guarda.test.left.id, "__name__")
        self.assertIsInstance(guarda.test.comparators[0], ast.Constant)
        self.assertEqual(guarda.test.comparators[0].value, "__main__")
        chamada = guarda.body[0]
        self.assertIsInstance(chamada, ast.Expr)
        self.assertIsInstance(chamada.value, ast.Call)
        self.assertIsInstance(chamada.value.func, ast.Name)
        self.assertEqual(chamada.value.func.id, "main")

    def test_aplicacao_pode_ser_importada_sem_iniciar_runtime(self):
        codigo = (
            "import sys, importlib; "
            "sys.dont_write_bytecode = True; "
            "importlib.import_module('01_sistema.aplicacao'); "
            "assert 'tkinter' not in sys.modules; "
            "assert 'PIL' not in sys.modules; "
            "assert 'requests' not in sys.modules; "
            "assert 'runtime_guard' not in sys.modules; "
            "assert 'robo' not in sys.modules"
        )
        resultado = subprocess.run(
            [sys.executable, "-c", codigo],
            cwd=ROOT,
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

    def test_modulo_expoe_ponto_de_entrada_sem_iniciar_o_aplicativo(self):
        codigo = (
            "import sys; "
            "sys.dont_write_bytecode = True; "
            "import robo; "
            "assert callable(robo.main); "
            "assert 'tkinter' not in sys.modules; "
            "assert 'PIL' not in sys.modules; "
            "assert 'requests' not in sys.modules; "
            "assert 'runtime_guard' not in sys.modules; "
            "assert '01_sistema' not in sys.modules; assert '01_sistema.aplicacao' not in sys.modules"
        )
        resultado = subprocess.run(
            [sys.executable, "-c", codigo],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(
            resultado.returncode,
            0,
            msg=f"stdout: {resultado.stdout}\nstderr: {resultado.stderr}",
        )
        self.assertEqual(resultado.stdout, "")
        self.assertEqual(resultado.stderr, "")


if __name__ == "__main__":
    unittest.main()
