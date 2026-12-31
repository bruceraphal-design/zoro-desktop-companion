"""Testes de integracao dos agentes que consultam o manual."""
import importlib
import unittest

BASE = importlib.import_module("01_sistema.agentes.base")
CORRETOR = importlib.import_module("01_sistema.agentes.agente1_corretor.agente1")
PROFESSOR = importlib.import_module("01_sistema.agentes.agente2_professor.agente2")
BONECO = importlib.import_module("01_sistema.agentes.agente3_boneco.agente3")
SUPERVISOR = importlib.import_module("01_sistema.agentes.agente5_supervisor.agente5")


class TestAgentes(unittest.TestCase):
    def setUp(self):
        self.comandos_original = BASE.carregar_comandos
        self.nivel_original = BASE.nivel_atual
        BASE.carregar_comandos = lambda: {
            "if_elif_else": {
                "nivel": 2,
                "serve": "decidir entre varios caminhos",
                "como": "testa condicoes em ordem",
                "exemplo": "if total > 10:\\n    print('alto')",
                "erro_comum": "esquecer a indentacao",
            }
        }
        BASE.nivel_atual = lambda: 1

    def tearDown(self):
        BASE.carregar_comandos = self.comandos_original
        BASE.nivel_atual = self.nivel_original

    def test_corretor_retorna_erro_documentado(self):
        self.assertIn("indentacao", CORRETOR.responder("if_elif_else"))

    def test_professor_respeita_nivel(self):
        self.assertIn("Ainda nao", PROFESSOR.responder("if_elif_else"))

    def test_boneco_respeita_nivel(self):
        self.assertIn("nao posso mostrar", BONECO.responder("if_elif_else"))

    def test_supervisor_nao_libera_conteudo_acima_do_nivel(self):
        self.assertIn("Nivel atual: 1", SUPERVISOR.responder("if_elif_else"))


if __name__ == "__main__":
    unittest.main()
