"""Testes do analisador estático gentil; o código nunca é executado."""
import unittest
from importlib import import_module

A = import_module("01_sistema.aprendizado.analisador")


class TestAnalisadorCodigo(unittest.TestCase):
    def test_identifica_antipadroes_sem_reprovar_codigo(self):
        codigo = (
            "def mostrar(ativo):\n"
            "    for preco in [10, 20]:\n"
            "        total = 0\n"
            "        total += preco\n"
            "    if ativo == True:\n"
            "        print(ativo)\n"
            "    temporaria = 5\n"
        )
        achados = A.analisar_codigo(codigo, nivel=4)
        codigos = {item["codigo"] for item in achados}
        self.assertIn("acumulador_reiniciado", codigos)
        self.assertIn("comparacao_booleano", codigos)
        self.assertIn("variavel_nao_usada", codigos)
        self.assertIn("print_no_lugar_return", codigos)

    def test_nivel_filtra_sugestoes_avancadas(self):
        codigo = "def mostrar():\n    print('oi')\nif ativo == True:\n    pass"
        basico = {item["codigo"] for item in A.analisar_codigo(codigo, nivel=1)}
        avancado = {item["codigo"] for item in A.analisar_codigo(codigo, nivel=4)}
        self.assertNotIn("comparacao_booleano", basico)
        self.assertNotIn("print_no_lugar_return", basico)
        self.assertIn("comparacao_booleano", avancado)
        self.assertIn("print_no_lugar_return", avancado)

    def test_nao_executa_codigo_e_sintaxe_invalida_e_reportada_pelo_parser(self):
        with self.assertRaises(SyntaxError):
            A.analisar_codigo("if True")

    def test_texto_vazio_nao_gera_sugestoes(self):
        self.assertEqual(A.analisar_codigo("  "), ())


if __name__ == "__main__":
    unittest.main()
