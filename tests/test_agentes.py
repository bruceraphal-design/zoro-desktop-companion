"""Testes de integracao dos agentes que consultam o manual."""
import importlib
import unittest

BASE = importlib.import_module("01_sistema.agentes.base")
CORRETOR = importlib.import_module("01_sistema.agentes.agente1_corretor.agente1")
PROFESSOR = importlib.import_module("01_sistema.agentes.agente2_professor.agente2")
EXEMPLOS = importlib.import_module("01_sistema.agentes.agente3_exemplos.agente3")
SUPERVISOR = importlib.import_module("01_sistema.agentes.agente5_supervisor.agente5")


class TestAgentes(unittest.TestCase):
    def setUp(self):
        self.comando = {
            "nivel": 2,
            "serve": "decidir entre varios caminhos",
            "como": "testa condicoes em ordem",
            "exemplo": "if total > 10:\\n    print('alto')",
            "erro_comum": "esquecer a indentacao",
        }
        self.buscar_original = {
            modulo: modulo.buscar_comando
            for modulo in (CORRETOR, PROFESSOR, EXEMPLOS, SUPERVISOR)
        }
        self.nivel_original = {
            modulo: modulo.nivel_atual
            for modulo in (PROFESSOR, EXEMPLOS)
        }
        for modulo in self.buscar_original:
            modulo.buscar_comando = lambda termo, item=self.comando: ("if_elif_else", item)
        for modulo in self.nivel_original:
            modulo.nivel_atual = lambda: 1

    def tearDown(self):
        for modulo, funcao in self.buscar_original.items():
            modulo.buscar_comando = funcao
        for modulo, funcao in self.nivel_original.items():
            modulo.nivel_atual = funcao

    def test_servico_central_bloqueia_topico_nao_liberado(self):
        servico_original = BASE._SERVICO_APRENDIZADO
        carregar_original = BASE.carregar_comandos

        class ServicoFalso:
            def topico_liberado(self, topico_id):
                return False

            def resumo(self):
                return {
                    "nivel": 1, "dominados": 0, "total_topicos": 59,
                    "revisoes": (), "proximos": ("print",),
                    "dificuldades": (),
                }

        try:
            BASE.carregar_comandos = lambda: {"if_elif_else": self.comando}
            BASE.configurar_servico_aprendizado(ServicoFalso())
            self.assertFalse(BASE.pode_mostrar(self.comando))
            self.assertIn("Proximos topicos liberados: print.", BASE.contexto_aprendizado())
        finally:
            BASE.configurar_servico_aprendizado(servico_original)
            BASE.carregar_comandos = carregar_original

    def test_corretor_retorna_erro_documentado(self):
        self.assertIn("indentacao", CORRETOR.responder("if_elif_else"))

    def test_professor_respeita_nivel(self):
        self.assertIn("Ainda nao", PROFESSOR.responder("if_elif_else"))

    def test_exemplos_respeita_nivel(self):
        self.assertIn("nao posso mostrar", EXEMPLOS.responder("if_elif_else"))

    def test_supervisor_rota_correcao_para_corretor(self):
        self.assertEqual(SUPERVISOR.selecionar_agente("corrigir meu codigo"), "corretor")

    def test_supervisor_rota_progresso_para_memoria(self):
        self.assertEqual(SUPERVISOR.selecionar_agente("ver meu progresso"), "memoria")

    def test_corretor_detecta_sintaxe_invalida_sem_executar(self):
        resposta = CORRETOR.analisar_codigo("if True print('erro')")
        self.assertIn("erro de sintaxe", resposta)

    def test_corretor_nao_confunde_sintaxe_com_logica(self):
        resposta = CORRETOR.analisar_codigo("total = 10")
        self.assertIn("não garante que a lógica", resposta)

    def test_supervisor_nao_libera_conteudo_acima_do_nivel(self):
        self.assertIn("Nivel atual: 1", SUPERVISOR.responder("if_elif_else"))


if __name__ == "__main__":
    unittest.main()
