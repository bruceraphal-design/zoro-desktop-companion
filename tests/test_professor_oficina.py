"""O professor consulta a taxonomia local de erros da oficina."""
import importlib
import unittest

BASE = importlib.import_module("01_sistema.agentes.base")
PROFESSOR = importlib.import_module("01_sistema.agentes.agente2_professor.agente2")


class TestProfessorOficina(unittest.TestCase):
    def test_base_localiza_erro_por_nome_tecnico_e_explicacao(self):
        erro = BASE.consultar_erro_python("Como resolver NameError?")
        self.assertIsNotNone(erro)
        self.assertEqual(erro["nome"], "Nome não definido")
        self.assertTrue(erro["primeiro_passo"])

    def test_professor_responde_com_orientacao_de_depuração(self):
        resposta = PROFESSOR.responder("Estou recebendo ValueError no Python")
        self.assertIn("Valor inválido", resposta)
        self.assertIn("Primeiro passo", resposta)


if __name__ == "__main__":
    unittest.main()
