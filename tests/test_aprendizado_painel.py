"""Testes da projecao de dados do painel de progresso.""" 
import unittest
from datetime import date
from types import SimpleNamespace
from importlib import import_module

M = import_module("01_sistema.aprendizado.modelo")
montar_dados_painel = import_module(
    "01_sistema.aprendizado.painel"
).montar_dados_painel


class ServicoFalso:
    def __init__(self, catalogo, progressos, recomendacao):
        self.catalogo = catalogo
        self.progressos = progressos
        self.resultado = recomendacao

    def carregar_progressos(self):
        return self.progressos

    def recomendacao(self):
        return self.resultado


class TestPainelAprendizado(unittest.TestCase):
    def setUp(self):
        self.catalogo = {
            "variaveis": {"assunto": "Variáveis", "nivel": 1},
            "condicoes": {"assunto": "Condições", "nivel": 1},
            "lacos": {"assunto": "Laços", "nivel": 2},
        }
        evidencia = M.EvidenciaAprendizado(
            "variaveis", "q1", "atribuicao", True,
            date(2027, 1, 1), "sessao-1"
        )
        self.progressos = {
            "variaveis": M.ProgressoTopico(
                "variaveis", estado=M.EstadoTopico.DOMINADO,
                evidencias=(evidencia,), proxima_revisao=date(2027, 1, 2)
            ),
            "condicoes": M.ProgressoTopico(
                "condicoes", estado=M.EstadoTopico.ESTUDADO
            ),
        }
        self.recomendacao = SimpleNamespace(
            nivel_atual=1,
            topicos_revisao=("variaveis",),
            proximos_topicos=("condicoes",),
            dificuldades=(("condicoes", ("elif", "validacao")),),
        )
        self.servico = ServicoFalso(
            self.catalogo, self.progressos, self.recomendacao
        )

    def test_contagens_consideram_todos_os_topicos_e_estados_vazios(self):
        dados = montar_dados_painel(self.servico)
        self.assertEqual(dados["total_topicos"], 3)
        self.assertEqual(dados["dominados"], 1)
        self.assertEqual(dados["contagens"]["dominado"], 1)
        self.assertEqual(dados["contagens"]["estudado"], 1)
        self.assertEqual(dados["contagens"]["nao_iniciado"], 1)
        self.assertEqual(len(dados["por_estado"]["nao_iniciado"]), 1)

    def test_leitura_nao_e_contada_como_dominio(self):
        dados = montar_dados_painel(self.servico)
        self.assertEqual(dados["dominados"], 1)
        self.assertEqual(
            dados["por_estado"]["estudado"][0]["id"], "condicoes"
        )

    def test_revisao_dificuldade_e_proximo_topico_vem_da_recomendacao(self):
        dados = montar_dados_painel(self.servico)
        self.assertEqual(dados["revisoes"][0]["id"], "variaveis")
        self.assertEqual(dados["revisoes"][0]["data"], date(2027, 1, 2))
        self.assertEqual(
            dados["dificuldades"][0]["habilidades"], ("elif", "validacao")
        )
        self.assertEqual(dados["proximo_topico"]["id"], "condicoes")

    def test_estado_vazio_e_apresentado_sem_inventar_revisoes(self):
        servico = ServicoFalso(
            self.catalogo, {},
            SimpleNamespace(
                nivel_atual=1, topicos_revisao=(),
                proximos_topicos=("variaveis",), dificuldades=()
            )
        )
        dados = montar_dados_painel(servico)
        self.assertEqual(dados["revisoes"], [])
        self.assertEqual(dados["dificuldades"], [])
        self.assertEqual(dados["dominados"], 0)
        self.assertEqual(dados["proximo_topico"]["id"], "variaveis")


if __name__ == "__main__":
    unittest.main()
