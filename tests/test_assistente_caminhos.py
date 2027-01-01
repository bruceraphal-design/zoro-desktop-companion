"""Testes do Zoro Path Assistant: diagnostico somente leitura."""
import importlib
import tempfile
import unittest
from pathlib import Path

ASSISTENTE = importlib.import_module("01_sistema.assistente_caminhos")


class TestAssistenteCaminhos(unittest.TestCase):
    def setUp(self):
        self._pasta = tempfile.TemporaryDirectory()
        self.raiz = Path(self._pasta.name)
        (self.raiz / "robo.py").write_text("# robo\n", encoding="utf-8")
        (self.raiz / "organizador.py").write_text("# organizador\n", encoding="utf-8")
        (self.raiz / "01_sistema").mkdir()
        (self.raiz / "01_sistema" / "caminhos.py").write_text("# caminhos\n", encoding="utf-8")
        (self.raiz / ".venv").mkdir()
        (self.raiz / ".venv" / "caminhos.py").write_text("# ignorado\n", encoding="utf-8")

    def tearDown(self):
        self._pasta.cleanup()

    def test_encontra_raiz_subindo_das_subpastas(self):
        self.assertEqual(ASSISTENTE.encontrar_raiz(self.raiz / "01_sistema"), self.raiz)

    def test_sem_marcadores_nao_inventa_raiz(self):
        with tempfile.TemporaryDirectory() as outra:
            self.assertIsNone(ASSISTENTE.encontrar_raiz(outra))

    def test_diagnostico_terminal_dentro_e_fora(self):
        dentro = ASSISTENTE.diagnosticar(self.raiz, ambiente_virtual="")
        self.assertTrue(dentro["terminal_na_pasta_certa"])
        self.assertEqual(dentro["comando_para_rodar"], "python robo.py")
        fora = ASSISTENTE.diagnosticar(self.raiz.parent, ambiente_virtual="")
        self.assertFalse(fora["terminal_na_pasta_certa"])

    def test_localizar_ignora_venv_e_respeita_limite(self):
        achados = ASSISTENTE.localizar("caminhos.py", self.raiz)
        self.assertEqual(achados, [self.raiz / "01_sistema" / "caminhos.py"])
        self.assertEqual(len(ASSISTENTE.localizar("py", self.raiz, limite=2)), 2)

    def test_formatar_declara_somente_leitura(self):
        texto = ASSISTENTE.formatar(ASSISTENTE.diagnosticar(self.raiz, ambiente_virtual=""))
        self.assertIn("somente leitura", texto)
        self.assertIn("Nada foi apagado, movido ou modificado.", texto)


if __name__ == "__main__":
    unittest.main()
