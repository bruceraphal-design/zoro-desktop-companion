"""Testes da sala de aulas e da simulação segura de exemplos."""
import importlib
import unittest

AULAS = importlib.import_module("01_sistema.aulas")


class TestSalaAulas(unittest.TestCase):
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
