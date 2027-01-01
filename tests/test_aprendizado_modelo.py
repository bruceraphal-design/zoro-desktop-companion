"""Testes do modelo puro de dominio de aprendizagem."""
import importlib
import unittest
from datetime import date

MODELO = importlib.import_module("01_sistema.aprendizado.modelo")
CriterioDominio = MODELO.CriterioDominio
EstadoTopico = MODELO.EstadoTopico
EvidenciaAprendizado = MODELO.EvidenciaAprendizado
ProgressoTopico = MODELO.ProgressoTopico
TransicaoAprendizadoInvalida = MODELO.TransicaoAprendizadoInvalida
abrir_topico = MODELO.abrir_topico
criterio_dominio_atingido = MODELO.criterio_dominio_atingido
evidencias_independentes = MODELO.evidencias_independentes
marcar_estudado = MODELO.marcar_estudado
registrar_evidencia = MODELO.registrar_evidencia


class TestModeloAprendizado(unittest.TestCase):
    def evidencia(self, numero, correta=True, dia=1, questao=None, sessao_id=None, **opcoes):
        return EvidenciaAprendizado(
            topico_id="if_elif_else",
            questao_id=questao or f"questao_{numero % 3 + 1}",
            habilidade_id=f"habilidade_{numero % 3 + 1}",
            correta=correta,
            data=date(2027, 1, dia),
            sessao_id=sessao_id or f"sessao_{dia}",
            codigo_executado=opcoes.pop('codigo_executado', True),
            **opcoes,
        )

    def cinco_evidencias_validas(self):
        return (
            self.evidencia(1, True, 1),
            self.evidencia(2, True, 1),
            self.evidencia(3, True, 1),
            self.evidencia(4, True, 2),
            self.evidencia(5, False, 2),
        )

    def test_abrir_e_marcar_estudado_nao_concede_dominio(self):
        progresso = ProgressoTopico("if_elif_else")
        aberto = abrir_topico(progresso)
        estudado = marcar_estudado(aberto)

        self.assertEqual(aberto.estado, EstadoTopico.ESTUDANDO)
        self.assertEqual(estudado.estado, EstadoTopico.ESTUDADO)
        self.assertEqual(estudado.evidencias, ())
        self.assertIs(marcar_estudado(estudado), estudado)

    def test_marcar_sem_abrir_e_transicao_invalida(self):
        with self.assertRaises(TransicaoAprendizadoInvalida):
            marcar_estudado(ProgressoTopico("if_elif_else"))

    def test_abertura_nao_regride_estado_mais_avancado(self):
        progresso = ProgressoTopico("if_elif_else", EstadoTopico.ESTUDADO)
        self.assertIs(abrir_topico(progresso), progresso)

    def test_dominio_exige_cinco_evidencias_independentes(self):
        quatro = self.cinco_evidencias_validas()[:4]
        self.assertFalse(criterio_dominio_atingido(quatro))

    def test_dominio_exige_80_por_cento_de_acerto(self):
        evidencias = list(self.cinco_evidencias_validas())
        evidencias[3] = self.evidencia(4, False, 2)
        self.assertFalse(criterio_dominio_atingido(evidencias))

    def test_dominio_exige_tres_questoes_distintas(self):
        evidencias = tuple(
            self.evidencia(i, True, 1 if i < 4 else 2, questao="mesma_questao")
            for i in range(5)
        )
        self.assertFalse(criterio_dominio_atingido(evidencias))

    def test_dominio_exige_dois_dias_distintos(self):
        evidencias = tuple(self.evidencia(i, True, 1) for i in range(5))
        self.assertFalse(criterio_dominio_atingido(evidencias))

    def test_sessoes_diferentes_no_mesmo_dia_nao_substituem_dois_dias(self):
        evidencias = tuple(
            self.evidencia(i, True, 1, sessao_id=f"execucao_{i}")
            for i in range(5)
        )
        self.assertFalse(criterio_dominio_atingido(evidencias))

    def test_dominio_aceita_limite_exato_de_80_por_cento(self):
        self.assertTrue(criterio_dominio_atingido(self.cinco_evidencias_validas()))

    def test_respostas_reveladas_ou_com_dica_forte_nao_contam(self):
        evidencias = self.cinco_evidencias_validas() + (
            self.evidencia(6, True, 2, resposta_revelada=True),
            self.evidencia(7, True, 2, dica_forte=True),
        )
        validas = evidencias_independentes(evidencias)
        self.assertEqual(len(validas), 5)
        self.assertTrue(criterio_dominio_atingido(evidencias))

    def test_tentativa_assistida_fica_no_historico_mas_nao_concede_dominio(self):
        progresso = ProgressoTopico("if_elif_else")
        for evidencia in self.cinco_evidencias_validas()[:4]:
            progresso = registrar_evidencia(progresso, evidencia)
        assistida = self.evidencia(5, True, 2, resposta_revelada=True)
        progresso = registrar_evidencia(progresso, assistida)

        self.assertEqual(len(progresso.evidencias), 5)
        self.assertEqual(progresso.estado, EstadoTopico.PRATICANDO)

    def test_evidencia_de_outro_topico_e_rejeitada(self):
        progresso = ProgressoTopico("if_elif_else")
        evidencia = EvidenciaAprendizado(
            topico_id="while", questao_id="q1", habilidade_id="h1",
            correta=True, data=date(2027, 1, 1), sessao_id="sessao_1",
        )
        with self.assertRaises(ValueError):
            registrar_evidencia(progresso, evidencia)

    def test_cinco_evidencias_validas_movem_para_dominado(self):
        progresso = ProgressoTopico("if_elif_else")
        for evidencia in self.cinco_evidencias_validas():
            progresso = registrar_evidencia(progresso, evidencia)
        self.assertEqual(progresso.estado, EstadoTopico.DOMINADO)
        self.assertEqual(len(progresso.evidencias), 5)

    def test_erro_em_revisao_reabre_pratica_sem_apagar_historico(self):
        progresso = ProgressoTopico("if_elif_else", evidencias=self.cinco_evidencias_validas())
        progresso = ProgressoTopico(
            topico_id=progresso.topico_id,
            estado=EstadoTopico.DOMINADO,
            evidencias=progresso.evidencias,
        )
        erro = self.evidencia(6, False, 3, revisao=True)
        progresso = registrar_evidencia(progresso, erro)

        self.assertEqual(progresso.estado, EstadoTopico.PRATICANDO)
        self.assertEqual(len(progresso.evidencias), 6)
        self.assertEqual(progresso.inicio_ciclo_dominio, 6)

        # Evidencias antigas nao podem conceder dominio imediatamente outra vez.
        progresso = registrar_evidencia(progresso, self.evidencia(7, True, 3))
        self.assertEqual(progresso.estado, EstadoTopico.PRATICANDO)

    def test_novo_ciclo_pode_recuperar_dominio_com_novas_evidencias(self):
        progresso = ProgressoTopico(
            topico_id="if_elif_else",
            estado=EstadoTopico.DOMINADO,
            evidencias=self.cinco_evidencias_validas(),
        )
        progresso = registrar_evidencia(
            progresso, self.evidencia(6, False, 3, revisao=True)
        )
        novas = (
            self.evidencia(7, True, 3, questao="nova_1"),
            self.evidencia(8, True, 3, questao="nova_2"),
            self.evidencia(9, True, 3, questao="nova_3"),
            self.evidencia(10, True, 4, questao="nova_1"),
            self.evidencia(11, True, 4, questao="nova_2"),
        )
        for evidencia in novas:
            progresso = registrar_evidencia(progresso, evidencia)
        self.assertEqual(progresso.estado, EstadoTopico.DOMINADO)
        self.assertEqual(len(progresso.evidencias), 11)

    def test_criterios_sao_configuraveis(self):
        criterio = CriterioDominio(
            minimo_evidencias=3,
            aproveitamento_minimo_percentual=100,
            minimo_questoes_distintas=2,
            minimo_dias_distintos=2,
        )
        evidencias = (
            self.evidencia(1, True, 1),
            self.evidencia(2, True, 2),
            self.evidencia(3, True, 2),
        )
        self.assertTrue(criterio_dominio_atingido(evidencias, criterio))

    def test_validacoes_rejeitam_identificadores_vazios_e_datas_invalidas(self):
        with self.assertRaises(ValueError):
            EvidenciaAprendizado(
                topico_id=" ", questao_id="q1", habilidade_id="h1",
                correta=True, data=date(2027, 1, 1), sessao_id="s1",
            )
        with self.assertRaises(TypeError):
            EvidenciaAprendizado(
                topico_id="if", questao_id="q1", habilidade_id="h1",
                correta=True, data="2027-01-01", sessao_id="s1",
            )


    def test_questoes_e_dias_distintos_contam_apenas_acertos_independentes(self):
        evidencias = (
            self.evidencia(1, False, 1, questao="erro_a"),
            self.evidencia(2, False, 1, questao="erro_b"),
        ) + tuple(
            self.evidencia(i, True, 2, questao="mesma_questao")
            for i in range(3, 11)
        )
        self.assertFalse(criterio_dominio_atingido(evidencias))

    def test_revisao_errada_assistida_nao_retira_dominio(self):
        progresso = ProgressoTopico(
            topico_id="if_elif_else",
            estado=EstadoTopico.DOMINADO,
            evidencias=self.cinco_evidencias_validas(),
        )
        assistida = self.evidencia(
            6, False, 3, revisao=True, resposta_revelada=True
        )
        resultado = registrar_evidencia(progresso, assistida)
        self.assertEqual(resultado.estado, EstadoTopico.DOMINADO)
        self.assertEqual(len(resultado.evidencias), 6)
        self.assertEqual(resultado.inicio_ciclo_dominio, 0)

    def test_criterio_rejeita_bool_em_todos_os_limites_inteiros(self):
        campos = (
            "minimo_evidencias",
            "aproveitamento_minimo_percentual",
            "minimo_questoes_distintas",
            "minimo_dias_distintos",
        )
        for campo in campos:
            with self.subTest(campo=campo):
                with self.assertRaises(ValueError):
                    CriterioDominio(**{campo: True})

    def test_inicio_ciclo_rejeita_bool(self):
        with self.assertRaises(TypeError):
            ProgressoTopico("if_elif_else", inicio_ciclo_dominio=True)


if __name__ == "__main__":
    unittest.main()
