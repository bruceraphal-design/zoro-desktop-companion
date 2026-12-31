"""Testes de persistencia do observador."""
import importlib
import json
import tempfile
import unittest
from pathlib import Path

BASE = importlib.import_module("01_sistema.agentes.base")
OBSERVADOR = importlib.import_module("01_sistema.agentes.observador")


class TestObservador(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.original = BASE.OBSERVER_FILE
        BASE.OBSERVER_FILE = Path(self.pasta.name) / "observador.json"

    def tearDown(self):
        BASE.OBSERVER_FILE = self.original
        self.pasta.cleanup()

    def test_registra_e_consulta_pergunta(self):
        resposta = OBSERVADOR.registrar("if elif else")
        item = BASE.consultar_observacao("if elif else")
        self.assertIn("1x", resposta)
        self.assertEqual(item["vezes"], 1)

    def test_incrementa_repeticao(self):
        OBSERVADOR.registrar("while")
        OBSERVADOR.registrar("while")
        item = BASE.consultar_observacao("while")
        self.assertEqual(item["vezes"], 2)

    def test_json_corrompido_e_recuperado_com_estrutura_vazia(self):
        BASE.OBSERVER_FILE.write_text("{invalido", encoding="utf-8")
        resposta = OBSERVADOR.registrar("for")
        self.assertIn("1x", resposta)
        dados = json.loads(BASE.OBSERVER_FILE.read_text(encoding="utf-8"))
        self.assertEqual(dados["for"]["vezes"], 1)


if __name__ == "__main__":
    unittest.main()
