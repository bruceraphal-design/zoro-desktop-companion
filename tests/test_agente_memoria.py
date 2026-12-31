"""Testes do comportamento seguro do agente de memoria."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENTE_PATH = ROOT / "01_sistema" / "agentes" / "agente4_memoria" / "agente4.py"
SPEC = importlib.util.spec_from_file_location("agente4_memoria_testado", AGENTE_PATH)
AGENTE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AGENTE)


class TestAgenteMemoria(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        AGENTE.ARQUIVO_MEMORIA = Path(self.pasta.name) / "memoria.json"

    def tearDown(self):
        self.pasta.cleanup()

    def test_arquivo_ausente_usa_nivel_um(self):
        self.assertEqual(AGENTE.nivel_atual(), 1)

    def test_json_corrompido_usa_nivel_um(self):
        AGENTE.ARQUIVO_MEMORIA.write_text("{invalido", encoding="utf-8")
        self.assertEqual(AGENTE.nivel_atual(), 1)

    def test_nivel_valido_e_convertido(self):
        AGENTE.ARQUIVO_MEMORIA.write_text(
            json.dumps({"nivel": "3"}), encoding="utf-8"
        )
        self.assertEqual(AGENTE.nivel_atual(), 3)

    def test_nivel_invalido_nao_fica_abaixo_de_um(self):
        AGENTE.ARQUIVO_MEMORIA.write_text(
            json.dumps({"nivel": -5}), encoding="utf-8"
        )
        self.assertEqual(AGENTE.nivel_atual(), 1)


if __name__ == "__main__":
    unittest.main()
