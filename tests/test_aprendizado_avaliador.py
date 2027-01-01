"""Testes do avaliador deterministico da Etapa 2.3."""
import tempfile
import unittest
from datetime import date
from importlib import import_module
from pathlib import Path

AV = import_module("01_sistema.aprendizado.avaliador")
REPO = import_module("01_sistema.aprendizado.repositorio")
MODELO = import_module("01_sistema.aprendizado.modelo")


class TestAvaliadorAprendizado(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repositorio = REPO.RepositorioAprendizado(
            Path(self.temp.name) / "progresso_aprendizado.json"
        )
        self.data = date(2027, 1, 5)
        self.sessao = "execucao_teste_01"
        self.questao = {
            "id": "variaveis_01",
            "habilidade": "atribuicao",
            "enunciado": "Quanto vale valor?",
            "resposta_esperada": "10",
            "explicacao": "A expressao da direita e calculada antes da atribuicao.",
        }

    def tearDown(self):
        self.temp.cleanup()

    def avaliar(self, resposta, **kwargs):
        return AV.avaliar_tentativa(
            self.repositorio, "variaveis", self.questao, resposta,
            self.sessao, self.data, **kwargs
        )

    def test_resposta_curta_normaliza_caixa_acentos_e_espacos(self):
        questao = dict(self.questao, resposta_esperada="Lado direito")
        resultado = AV.avaliar_tentativa(
            self.repositorio, "variaveis", questao, "  LÁDO   DIREITO ",
            self.sessao, self.data
        )
        self.assertEqual(resultado.status, "correta")

    def test_nao_aceita_resposta_correta_contida_em_texto_maior(self):
        resultado = self.avaliar("A resposta e 10, mas tambem pode ser 100")
        self.assertEqual(resultado.status, "incorreta")

    def test_resposta_numerica_usa_tolerancia_explicita(self):
        resultado = self.avaliar("10,005", tipo_resposta="numero")
        self.assertTrue(resultado.correta)
        resultado = self.avaliar("10,02", tipo_resposta="numero")
        self.assertFalse(resultado.correta)

    def test_resposta_numerica_rejeita_texto_que_contem_numero(self):
        resultado = self.avaliar("o total e 10", tipo_resposta="numero")
        self.assertFalse(resultado.correta)

    def test_texto_aceita_sinonimos_exatos_configurados(self):
        questao = dict(
            self.questao,
            resposta_esperada="Quando nenhuma condicao anterior foi verdadeira",
            respostas_aceitas=["nenhuma condicao anterior verdadeira", "todas as anteriores sao falsas"],
        )
        for resposta in (
            "Quando nenhuma condicao anterior foi verdadeira",
            "nenhuma condicao anterior verdadeira",
            "todas as anteriores sao falsas",
        ):
            resultado = AV.avaliar_tentativa(
                self.repositorio, "variaveis", questao, resposta,
                self.sessao, self.data, tipo_resposta="texto"
            )
            self.assertEqual(resultado.status, "correta")

    def test_sinonimo_nao_aceita_substring_nem_resposta_adicional(self):
        questao = dict(
            self.questao,
            resposta_esperada="nenhuma condicao anterior verdadeira",
            respostas_aceitas=["todas as anteriores sao falsas"],
        )
        resultado = AV.avaliar_tentativa(
            self.repositorio, "variaveis", questao,
            "a resposta e todas as anteriores sao falsas",
            self.sessao, self.data, tipo_resposta="texto"
        )
        self.assertEqual(resultado.status, "incorreta")

    def test_respostas_aceitas_invalidas_sao_rejeitadas(self):
        questao = dict(self.questao, respostas_aceitas="dez")
        with self.assertRaises(ValueError):
            AV.avaliar_tentativa(
                self.repositorio, "variaveis", questao, "10",
                self.sessao, self.data, tipo_resposta="texto"
            )

    def test_codigo_compara_estrutura_ast_sem_executar_codigo(self):
        questao = dict(self.questao, resposta_esperada="total = preco + taxa")
        resultado = AV.avaliar_tentativa(
            self.repositorio, "variaveis", questao, "total=preco+taxa",
            self.sessao, self.data, tipo_resposta="codigo"
        )
        self.assertTrue(resultado.correta)

    def test_codigo_invalido_e_incorreto(self):
        resultado = self.avaliar("if:", tipo_resposta="codigo")
        self.assertFalse(resultado.correta)

    def test_saida_compara_linhas_sem_aceitar_trecho(self):
        questao = dict(self.questao, resposta_esperada="Total: 10\nPago")
        resultado = AV.avaliar_tentativa(
            self.repositorio, "variaveis", questao, "Total: 10\nPago",
            self.sessao, self.data, tipo_resposta="saida"
        )
        self.assertTrue(resultado.correta)
        resultado = AV.avaliar_tentativa(
            self.repositorio, "variaveis", questao, "Total: 10",
            self.sessao, self.data, tipo_resposta="saida"
        )
        self.assertFalse(resultado.correta)

    def test_questao_conceitual_guiada_e_assistida_mesmo_com_autoavaliacao(self):
        resultado = self.avaliar(
            "Acho que entendi", tipo_resposta="guiada", autoavaliacao=True
        )
        self.assertEqual(resultado.status, "guiada")
        self.assertTrue(resultado.correta)
        self.assertTrue(resultado.assistida)
        evidencia = resultado.progresso.evidencias[-1]
        self.assertTrue(evidencia.avaliacao_guiada)
        self.assertFalse(evidencia.independente)

    def test_revelar_resposta_marca_tentativa_como_assistida(self):
        resultado = self.avaliar("10", resposta_revelada=True)
        self.assertEqual(resultado.status, "assistida")
        self.assertFalse(resultado.progresso.evidencias[-1].independente)

    def test_revelacao_bloqueia_evidencia_independente_da_mesma_questao_na_sessao(self):
        primeira = self.avaliar("10", resposta_revelada=True)
        segunda = self.avaliar("10")
        self.assertEqual(segunda.status, "assistida")
        self.assertTrue(segunda.progresso.evidencias[-1].resposta_revelada)
        self.assertEqual(len(segunda.progresso.evidencias), 2)

    def test_revelacao_em_outro_dia_nao_bloqueia_nova_evidencia(self):
        # Auditoria logica: outra sessao no MESMO dia continua assistida
        # (fechar/reabrir nao apaga o gabarito visto); em outro dia, lembrar
        # e retencao e volta a contar como evidencia independente.
        from datetime import timedelta

        self.avaliar("10", resposta_revelada=True)
        mesmo_dia = AV.avaliar_tentativa(
            self.repositorio, "variaveis", self.questao, "10",
            "execucao_teste_02", self.data
        )
        self.assertEqual(mesmo_dia.status, "assistida")
        resultado = AV.avaliar_tentativa(
            self.repositorio, "variaveis", self.questao, "10",
            "execucao_teste_03", self.data + timedelta(days=1)
        )
        self.assertEqual(resultado.status, "correta")

    def test_dica_forte_exclui_tentativa_do_dominio(self):
        resultado = self.avaliar("10", dica_forte=True)
        self.assertEqual(resultado.status, "assistida")
        self.assertFalse(resultado.progresso.evidencias[-1].independente)

    def test_feedback_retorna_explicacao_da_questao(self):
        resultado = self.avaliar("10")
        self.assertEqual(resultado.explicacao, self.questao["explicacao"])
        self.assertIsNone(resultado.resposta_esperada)

    def test_gabarito_so_e_devolvido_quando_revelado(self):
        resultado = self.avaliar("10", resposta_revelada=True)
        self.assertEqual(resultado.resposta_esperada, "10")

    def test_tentativa_e_persistida_e_reconstruida(self):
        self.avaliar("resposta", tipo_resposta="guiada", autoavaliacao=True)
        carregado = self.repositorio.carregar_progresso("variaveis")
        self.assertTrue(carregado.evidencias[0].avaliacao_guiada)
        self.assertFalse(carregado.evidencias[0].independente)

    def test_sessao_e_data_sao_obrigatorias_e_injetadas(self):
        with self.assertRaises(ValueError):
            AV.avaliar_tentativa(
                self.repositorio, "variaveis", self.questao, "10", "", self.data
            )
        with self.assertRaises(TypeError):
            AV.avaliar_tentativa(
                self.repositorio, "variaveis", self.questao, "10",
                self.sessao, "2027-01-05"
            )

    def test_tipo_de_resposta_desconhecido_e_rejeitado(self):
        with self.assertRaises(ValueError):
            self.avaliar("10", tipo_resposta="adivinhacao")


if __name__ == "__main__":
    unittest.main()
