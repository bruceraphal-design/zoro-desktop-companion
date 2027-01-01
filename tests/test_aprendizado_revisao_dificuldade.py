"""Testes da agenda de revisao e dos sinais derivados de dificuldade."""
import tempfile
import unittest
from datetime import date
from importlib import import_module
from pathlib import Path

M = import_module("01_sistema.aprendizado.modelo")
R = import_module("01_sistema.aprendizado.repositorio")


class TestRevisaoEDificuldade(unittest.TestCase):
    def evidencia(self, numero, correta=True, dia=1, habilidade="if_else", revisao=False, **flags):
        return M.EvidenciaAprendizado(
            topico_id="if_elif_else",
            questao_id=f"q{numero % 3}",
            habilidade_id=habilidade,
            correta=correta,
            data=date(2027, 1, dia),
            sessao_id=f"s{dia}",
            revisao=revisao,
            codigo_executado=flags.pop('codigo_executado', True),
            **flags,
        )

    def progresso_dominado(self):
        evidencias = (
            self.evidencia(1, True, 1),
            self.evidencia(2, True, 1),
            self.evidencia(3, True, 1),
            self.evidencia(4, True, 2),
            self.evidencia(5, False, 2),
        )
        return M.ProgressoTopico(
            "if_elif_else",
            estado=M.EstadoTopico.DOMINADO,
            evidencias=evidencias,
            proxima_revisao=date(2027, 1, 3),
            indice_intervalo_revisao=0,
        )

    def test_primeiro_dominio_agenda_revisao_para_um_dia(self):
        progresso = M.ProgressoTopico("if_elif_else")
        for evidencia in (
            self.evidencia(1, True, 1),
            self.evidencia(2, True, 1),
            self.evidencia(3, True, 1),
            self.evidencia(4, True, 2),
            self.evidencia(5, False, 2),
        ):
            progresso = M.registrar_evidencia(progresso, evidencia)
        self.assertEqual(progresso.estado, M.EstadoTopico.DOMINADO)
        self.assertEqual(progresso.proxima_revisao, date(2027, 1, 3))
        self.assertEqual(progresso.indice_intervalo_revisao, 0)

    def test_revisao_so_vence_na_data_exata_sem_mudar_estado(self):
        progresso = self.progresso_dominado()
        self.assertFalse(M.revisao_vencida(progresso, date(2027, 1, 2)))
        self.assertTrue(M.revisao_vencida(progresso, date(2027, 1, 3)))
        self.assertEqual(progresso.estado, M.EstadoTopico.DOMINADO)

    def test_acertos_de_revisao_avancam_intervalos_3_7_14_e_estacionam(self):
        progresso = self.progresso_dominado()
        esperados = (
            (date(2027, 1, 6), 1),
            (date(2027, 1, 13), 2),
            (date(2027, 1, 27), 3),
            (date(2027, 2, 10), 3),
        )
        dia = 3
        for indice, (proxima, esperado_indice) in enumerate(esperados, start=6):
            evidencia = self.evidencia(
                indice, True, dia, revisao=True, habilidade="revisao"
            )
            progresso = M.registrar_evidencia(progresso, evidencia)
            self.assertEqual(progresso.estado, M.EstadoTopico.DOMINADO)
            self.assertEqual(progresso.proxima_revisao, proxima)
            self.assertEqual(progresso.indice_intervalo_revisao, esperado_indice)
            dia += (3, 7, 14, 14)[indice - 6]

    def test_erro_independente_em_revisao_retorna_a_pratica_e_limpa_agenda(self):
        progresso = self.progresso_dominado()
        progresso = M.registrar_evidencia(
            progresso, self.evidencia(6, False, 3, revisao=True)
        )
        self.assertEqual(progresso.estado, M.EstadoTopico.PRATICANDO)
        self.assertIsNone(progresso.proxima_revisao)
        self.assertEqual(progresso.indice_intervalo_revisao, 0)
        self.assertEqual(progresso.inicio_ciclo_dominio, len(progresso.evidencias))

    def test_erro_assistido_em_revisao_nao_retira_dominio(self):
        progresso = self.progresso_dominado()
        agenda = progresso.proxima_revisao
        progresso = M.registrar_evidencia(
            progresso,
            self.evidencia(6, False, 3, revisao=True, resposta_revelada=True),
        )
        self.assertEqual(progresso.estado, M.EstadoTopico.DOMINADO)
        self.assertEqual(progresso.proxima_revisao, agenda)

    def test_dificuldade_aparece_com_erros_repetidos_na_mesma_habilidade(self):
        evidencias = (
            self.evidencia(1, False, 1, habilidade="while"),
            self.evidencia(2, True, 1, habilidade="if"),
            self.evidencia(3, False, 2, habilidade="while"),
            self.evidencia(4, True, 2, habilidade="if"),
        )
        self.assertEqual(
            M.habilidades_com_dificuldade(evidencias),
            ("while",),
        )

    def test_tentativas_assistidas_nao_ativam_dificuldade(self):
        evidencias = (
            self.evidencia(1, False, 1, habilidade="while", resposta_revelada=True),
            self.evidencia(2, False, 2, habilidade="while", dica_forte=True),
        )
        self.assertEqual(M.habilidades_com_dificuldade(evidencias), ())

    def test_dificuldade_desaparece_quando_erros_saem_da_janela_recente(self):
        evidencias = [
            self.evidencia(1, False, 1, habilidade="while"),
            self.evidencia(2, False, 2, habilidade="while"),
        ]
        self.assertEqual(M.habilidades_com_dificuldade(evidencias), ("while",))
        evidencias.extend(
            self.evidencia(i, True, 3 + i, habilidade="if")
            for i in range(3, 8)
        )
        self.assertEqual(M.habilidades_com_dificuldade(evidencias), ())

    def test_criterio_dificuldade_valida_limites_e_rejeita_bool(self):
        with self.assertRaises(ValueError):
            M.CriterioDificuldade(minimo_erros=True)
        with self.assertRaises(ValueError):
            M.CriterioDificuldade(minimo_erros=4, janela_evidencias=3)

    def test_agenda_persiste_e_registros_antigos_usam_padrao(self):
        progresso = self.progresso_dominado()
        registro = R.progresso_para_registro(progresso)
        reconstruido = R.registro_para_progresso("if_elif_else", registro)
        self.assertEqual(reconstruido.proxima_revisao, date(2027, 1, 3))
        self.assertEqual(reconstruido.indice_intervalo_revisao, 0)

        antigo = {
            "estado": "estudado",
            "inicio_ciclo_dominio": 0,
            "evidencias": [],
        }
        reconstruido_antigo = R.registro_para_progresso("if_elif_else", antigo)
        self.assertIsNone(reconstruido_antigo.proxima_revisao)
        self.assertEqual(reconstruido_antigo.indice_intervalo_revisao, 0)

    def test_repositorio_grava_e_recarrega_agenda(self):
        with tempfile.TemporaryDirectory() as pasta:
            repositorio = R.RepositorioAprendizado(
                Path(pasta) / "progresso_aprendizado.json"
            )
            progresso = self.progresso_dominado()
            repositorio.salvar_progresso(progresso)
            carregado = repositorio.carregar_progresso("if_elif_else")
            self.assertEqual(carregado.proxima_revisao, date(2027, 1, 3))
            self.assertEqual(carregado.indice_intervalo_revisao, 0)


if __name__ == "__main__":
    unittest.main()
