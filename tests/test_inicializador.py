"""Testes do inicializador com diagnostico automatico."""
import importlib
import tempfile
import unittest
from pathlib import Path

INICIALIZADOR = importlib.import_module("01_sistema.inicializador")


class TestInicializador(unittest.TestCase):
    def test_diagnostica_modulo_ausente_no_mesmo_pacote(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            (raiz / "01_sistema").mkdir()
            (raiz / "01_sistema" / "aplicacao_constantes.py").write_text(
                "VALOR = 1", encoding="utf-8"
            )
            stderr = (
                'Traceback (most recent call last):\n'
                '  File "' + str(raiz / "01_sistema" / "aplicacao.py") + '", line 1, in <module>\n'
                "ModuleNotFoundError: No module named 'aplicacao_constantes'"
            )
            diagnostico = INICIALIZADOR.diagnosticar_falha(stderr, raiz)
            self.assertIn("provavel_import_relativo", diagnostico)
            self.assertIn("from .aplicacao_constantes import", diagnostico)

    def test_erro_que_nao_e_module_not_found_nao_gera_diagnostico(self):
        self.assertIsNone(
            INICIALIZADOR.diagnosticar_falha("RuntimeError: falha generica")
        )


if __name__ == "__main__":
    unittest.main()
