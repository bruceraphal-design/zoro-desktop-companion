"""Testes do contrato de importação segura do ponto de entrada do Zoro."""
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class TestImportacaoSeguraRobo(unittest.TestCase):
    def test_modulo_expoe_ponto_de_entrada_sem_iniciar_o_aplicativo(self):
        codigo = (
            "import sys; "
            "sys.dont_write_bytecode = True; "
            "import robo; "
            "assert callable(robo.main); "
            "assert 'tkinter' not in sys.modules; "
            "assert 'PIL' not in sys.modules; "
            "assert 'requests' not in sys.modules"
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
