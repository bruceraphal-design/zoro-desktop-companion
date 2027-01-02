"""Testes do comportamento seguro do servico de memoria."""
import importlib
import json
import tempfile
import unittest
from pathlib import Path

BASE = importlib.import_module("01_sistema.agentes.base")


class TestAgenteMemoria(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.arquivo_original = BASE.MEMORY_FILE
        self.servico_original = BASE._SERVICO_APRENDIZADO
        BASE.configurar_servico_aprendizado(None)
        BASE.MEMORY_FILE = Path(self.pasta.name) / "memoria.json"

    def tearDown(self):
        BASE.MEMORY_FILE = self.arquivo_original
        BASE.configurar_servico_aprendizado(self.servico_original)
        self.pasta.cleanup()

    def test_arquivo_ausente_usa_nivel_um(self):
        self.assertEqual(BASE.nivel_atual(), 1)

    def test_json_corrompido_usa_nivel_um(self):
        BASE.MEMORY_FILE.write_text("{invalido", encoding="utf-8")
        self.assertEqual(BASE.nivel_atual(), 1)

    def test_nivel_legado_nao_sobrepoe_o_servico_central(self):
        BASE.MEMORY_FILE.write_text(
            json.dumps({"nivel": "3"}), encoding="utf-8"
        )
        self.assertEqual(BASE.nivel_atual(), 1)

    def test_nivel_configurado_vem_do_servico_central(self):
        class ServicoFalso:
            def nivel_atual(self):
                return 3

        BASE.configurar_servico_aprendizado(ServicoFalso())
        self.assertEqual(BASE.nivel_atual(), 3)

    def test_nivel_invalido_nao_fica_abaixo_de_um(self):
        BASE.MEMORY_FILE.write_text(
            json.dumps({"nivel": -5}), encoding="utf-8"
        )
        self.assertEqual(BASE.nivel_atual(), 1)


if __name__ == "__main__":
    unittest.main()
