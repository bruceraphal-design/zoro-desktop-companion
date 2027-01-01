"""Testes da sala de aulas e da simulação segura de exemplos."""
import importlib
import json
import tempfile
import unittest
from pathlib import Path

AULAS = importlib.import_module("01_sistema.aulas")


class TestSalaAulas(unittest.TestCase):
    def test_leitura_json_ausente_ou_corrompido_usa_padrao(self):
        with tempfile.TemporaryDirectory() as diretorio:
            caminho = Path(diretorio) / "progresso.json"
            padrao = {"aulas": {}}

            self.assertEqual(AULAS.ler_json(caminho, padrao), padrao)
            caminho.write_text("{invalido", encoding="utf-8")
            self.assertEqual(AULAS.ler_json(caminho, padrao), padrao)

    def test_gravacao_json_da_aula_usa_arquivo_atomico(self):
        with tempfile.TemporaryDirectory() as diretorio:
            caminho = Path(diretorio) / "subpasta" / "progresso.json"
            dados = {"aulas": {"if": {"tentativas": 2}}}

            AULAS.salvar_json(caminho, dados)

            self.assertEqual(json.loads(caminho.read_text(encoding="utf-8")), dados)
            self.assertFalse(caminho.with_suffix(".json.tmp").exists())

    def test_simula_saida_do_if_elif_else_sem_executar_codigo(self):
        codigo = (
            "total = 75\n"
            "if total >= 100:\n"
            "    print('10% de desconto')\n"
            "elif total >= 60:\n"
            "    print('5% de desconto')\n"
            "else:\n"
            "    print('sem desconto')"
        )
        self.assertEqual(AULAS.simular_saida(codigo), "5% de desconto")

    def test_simulador_nao_executa_entrada_do_usuario(self):
        resultado = AULAS.simular_saida("nome = input('Nome: ')")
        self.assertIn("não simulada", resultado)

    def test_explica_linha_condicional(self):
        self.assertIn("condição", AULAS.explicar_linha("if idade >= 18:"))

    def test_explica_regex_em_linha_de_codigo(self):
        self.assertIn("dígito", AULAS.explicar_linha(r"padrao = r'\\d{11}'"))
        self.assertIn("texto inteiro", AULAS.explicar_linha("re.fullmatch(padrao, telefone)"))

    def test_exercicio_respeita_assunto_do_manual(self):
        pergunta, resposta, explicacao = AULAS.exercicio_para(
            "if_elif_else",
            {"serve": "Escolher caminho", "como": "else pega o restante"}
        )
        self.assertIn("total = 50", pergunta)
        self.assertEqual(resposta, "sem desconto")
        self.assertTrue(explicacao)


if __name__ == "__main__":
    unittest.main()
