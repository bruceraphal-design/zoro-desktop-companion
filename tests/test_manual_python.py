"""Testes estruturais do manual de Python do Zoro."""
import json
import re
import sys
import unittest
import importlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANUAL = ROOT / "02_estudo" / "manual_python" / "comandos.json"
SERVICOS = importlib.import_module("01_sistema.agentes.base")



import tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SERVICO = importlib.import_module("01_sistema.aprendizado.servico").ServicoAprendizado

def _configurar_servico_real(modulo_base):
    pasta = tempfile.TemporaryDirectory()
    servico = SERVICO(ROOT / "02_estudo" / "manual_python" / "comandos.json", Path(pasta.name) / "progresso.json")
    original = modulo_base._SERVICO_APRENDIZADO
    modulo_base.configurar_servico_aprendizado(servico)
    return pasta, original

class TestManualPython(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.comandos = json.loads(MANUAL.read_text(encoding="utf-8"))
        cls._pasta, cls._original = _configurar_servico_real(SERVICOS)

    @classmethod
    def tearDownClass(cls):
        SERVICOS.configurar_servico_aprendizado(cls._original)
        cls._pasta.cleanup()

    def test_estrutura_dos_comandos(self):
        campos = {"assunto", "nivel", "serve", "como", "exemplo", "erro_comum"}
        self.assertGreater(len(self.comandos), 0)
        for nome, comando in self.comandos.items():
            with self.subTest(comando=nome):
                self.assertIsInstance(comando, dict)
                self.assertTrue(campos.issubset(comando))
                self.assertIsInstance(comando["nivel"], int)
                self.assertIsInstance(comando["exemplo"], str)
                self.assertTrue(comando["exemplo"].strip())

    def test_todos_exercicios_tem_tipo_conceito_ou_pratica(self):
        for topico_id, topico in self.comandos.items():
            independentes = [
                item for item in topico.get("exercicios", [])
                if item.get("tipo_resposta") in {"texto", "numero", "codigo", "saida"}
            ]
            self.assertGreaterEqual(len(independentes), 3, topico_id)
            for exercicio in topico.get("exercicios", []):
                self.assertIn(exercicio.get("tipo_exercicio"), {"conceito", "pratica"})
                if exercicio.get("tipo_resposta") == "codigo":
                    self.assertTrue(exercicio.get("stub", "").strip(), exercicio["id"])

    def test_topico_regex_basico_tem_conteudo_e_suficiencia(self):
        topico = self.comandos["expressoes_regulares"]
        self.assertEqual(topico["nivel"], 4)
        self.assertIn("metodos_str", topico["pre_requisitos"])
        self.assertGreaterEqual(sum(
            item.get("tipo_resposta") in {"texto", "numero", "codigo", "saida"}
            for item in topico["exercicios"]
        ), 3)
        compile(topico["exemplo"], "<regex:exemplo>", "exec")
        compile(topico["exemplo_comentado"], "<regex:comentado>", "exec")

    def test_regex_basica_valida_formato_sem_prometer_existencia(self):
        telefone = r"\d{11}"
        email = r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}"
        self.assertIsNotNone(re.fullmatch(telefone, "81987654321"))
        self.assertIsNone(re.fullmatch(telefone, "81 98765-4321"))
        self.assertIsNotNone(re.fullmatch(email, "cliente@example.com"))
        self.assertIsNone(re.fullmatch(email, "cliente@"))

    def test_busca_aceita_pergunta_em_linguagem_natural(self):
        nome, comando = SERVICOS.buscar_comando("me explica if elif else")
        self.assertEqual(nome, "if_elif_else")
        self.assertIsInstance(comando, dict)

    def test_formatador_preserva_quebras_e_indentacao(self):
        linhas = SERVICOS.formatar_linhas_codigo(
            "if total >= 10:\n    print('alto')\nelse:\n    print('baixo')"
        )
        self.assertEqual(linhas[0], "if total >= 10:")
        self.assertEqual(linhas[1], "    print('alto')")
        self.assertEqual(linhas[2], "else:")
        self.assertEqual(linhas[3], "    print('baixo')")

    def test_busca_nao_inventa_comando(self):
        nome, comando = SERVICOS.buscar_comando("assunto que nao existe")
        self.assertIsNone(nome)
        self.assertIsNone(comando)

    def test_exemplos_compostos_tem_sintaxe_valida(self):
        exemplos = [
            "indentacao",
            "if_elif_else",
            "varios_if",
            "while_true_break",
            "continue",
            "else_no_laco",
            "try_except",
            "erros_comuns",
        ]
        if sys.version_info >= (3, 10):
            exemplos.append("match_case")

        for nome in exemplos:
            with self.subTest(comando=nome):
                codigo = self.comandos[nome]["exemplo"]
                compile(codigo, f"<manual:{nome}>", "exec")


if __name__ == "__main__":
    unittest.main()
