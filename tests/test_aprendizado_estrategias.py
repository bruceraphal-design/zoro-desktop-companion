"""Testes das estrategias adaptativas da Etapa 2.8."""
import unittest
from datetime import date, timedelta
from importlib import import_module

M = import_module("01_sistema.aprendizado.modelo")
E = import_module("01_sistema.aprendizado.estrategias")


def evidencia(topico, questao, habilidade, correta, dia=1, **flags):
    return M.EvidenciaAprendizado(
        topico, questao, habilidade, correta,
        date(2027, 1, dia), f"s{dia}", **flags
    )


class TestEstrategiasAdaptativas(unittest.TestCase):
    def test_bkt_sobe_com_acertos_e_cai_com_erros(self):
        acertos = M.ProgressoTopico("a", evidencias=tuple(
            evidencia("a", f"q{i}", "if", True, i + 1) for i in range(5)
        ))
        erros = M.ProgressoTopico("b", evidencias=tuple(
            evidencia("b", f"q{i}", "while", False, i + 1) for i in range(5)
        ))
        resultado = E.estimar_dominio_habilidades({"a": acertos, "b": erros})
        # Chave (topico, habilidade): rotulos repetidos entre topicos nao se misturam.
        self.assertGreater(resultado[("a", "if")], E.BKT_INICIAL)
        self.assertLess(resultado[("b", "while")], E.BKT_INICIAL)

    def test_bkt_ignora_tentativas_assistidas_e_quase(self):
        progresso = M.ProgressoTopico("a", evidencias=(
            evidencia("a", "q1", "if", True, 1, dica_forte=True),
            evidencia("a", "q2", "if", False, 2, quase=True),
        ))
        self.assertEqual(E.estimar_dominio_habilidades({"a": progresso}), {})

    def test_transferencia_mista_aparece_para_topico_dominado_sem_revisao_vencida(self):
        catalogo = {"a": {"pre_requisitos": [], "exercicios": [
            {"id": "q1", "habilidade": "if", "tipo_resposta": "texto"}
        ]}}
        progresso = M.ProgressoTopico(
            "a", estado=M.EstadoTopico.DOMINADO,
            proxima_revisao=date(2027, 1, 20)
        )
        fila = E.montar_fila_mista(
            catalogo, {"a": progresso}, date(2027, 1, 1)
        )
        self.assertEqual(fila[0]["tipo"], "transferencia")
        self.assertTrue(fila[0]["transferencia"])

    def test_sessao_mista_prefere_pratica_na_transferencia_e_conceito_no_topico_novo(self):
        catalogo = {
            "dominado": {"pre_requisitos": [], "exercicios": [
                {"id": "d1", "habilidade": "if", "tipo_resposta": "texto",
                 "tipo_exercicio": "conceito"},
                {"id": "d2", "habilidade": "if", "tipo_resposta": "codigo",
                 "tipo_exercicio": "pratica"},
            ]},
            "novo": {"pre_requisitos": [], "exercicios": [
                {"id": "n1", "habilidade": "for", "tipo_resposta": "texto",
                 "tipo_exercicio": "conceito"},
                {"id": "n2", "habilidade": "for", "tipo_resposta": "codigo",
                 "tipo_exercicio": "pratica"},
            ]},
        }
        dominado = M.ProgressoTopico(
            "dominado", estado=M.EstadoTopico.DOMINADO,
            proxima_revisao=date(2027, 1, 20)
        )
        fila = E.montar_fila_mista(
            catalogo, {"dominado": dominado}, date(2027, 1, 1),
            limite_total=5
        )
        transferencia = next(item for item in fila if item["tipo"] == "transferencia")
        novo = next(item for item in fila if item["tipo"] == "novo")
        self.assertEqual(transferencia["questao"]["id"], "d2")
        self.assertEqual(transferencia["tipo_exercicio"], "pratica")
        self.assertEqual(novo["questao"]["id"], "n1")
        self.assertEqual(novo["tipo_exercicio"], "conceito")

    def test_leech_exige_tres_erros_independentes_em_cinco(self):
        progresso = M.ProgressoTopico("a", evidencias=(
            evidencia("a", "q1", "if", False, 1),
            evidencia("a", "q1", "if", False, 2),
            evidencia("a", "q1", "if", False, 3),
            evidencia("a", "q1", "if", True, 4),
            evidencia("a", "q1", "if", True, 5),
        ))
        self.assertIn(("a", "q1"), E.questoes_problematicas({"a": progresso}))

    def test_leech_nao_conta_erros_assistidos(self):
        progresso = M.ProgressoTopico("a", evidencias=tuple(
            evidencia("a", "q1", "if", False, i, dica_forte=True)
            for i in range(1, 4)
        ))
        self.assertEqual(E.questoes_problematicas({"a": progresso}), frozenset())

    def test_constancia_conta_dias_sem_streak(self):
        progresso = M.ProgressoTopico("a", evidencias=(
            evidencia("a", "q1", "if", True, 1),
            evidencia("a", "q2", "if", True, 1),
            evidencia("a", "q3", "if", True, 4),
        ))
        resultado = E.progresso_de_constancia({"a": progresso})
        self.assertEqual(resultado["dias_estudados"], 2)
        self.assertEqual(resultado["ultima_atividade"], date(2027, 1, 4))

    def test_diagnostico_retorna_so_questoes_corrigiveis(self):
        catalogo = {"a": {"exercicios": [
            {"id": "q1", "tipo_resposta": "texto"},
            {"id": "q2", "tipo_resposta": "guiada"},
            {"id": "q3", "tipo_resposta": "numero"},
            {"id": "q4", "tipo_resposta": "codigo"},
        ]}}
        self.assertEqual(
            [q["id"] for q in E.diagnostico_topico(catalogo, "a")],
            ["q1", "q3", "q4"]
        )

    def test_fila_intercala_revisao_reforco_e_topico_novo(self):
        catalogo = {
            "base": {"pre_requisitos": [], "exercicios": [
                {"id": "b1", "habilidade": "if", "tipo_resposta": "texto"}
            ]},
            "pratica": {"pre_requisitos": [], "exercicios": [
                {"id": "p1", "habilidade": "while", "tipo_resposta": "texto"}
            ]},
            "novo": {"pre_requisitos": [], "exercicios": [
                {"id": "n1", "habilidade": "for", "tipo_resposta": "texto"}
            ]},
        }
        revisao = M.ProgressoTopico(
            "base", estado=M.EstadoTopico.DOMINADO,
            proxima_revisao=date(2027, 1, 1)
        )
        pratica = M.ProgressoTopico(
            "pratica", estado=M.EstadoTopico.PRATICANDO,
            dificuldade_revisao=0.8
        )
        fila = E.montar_fila_mista(
            catalogo, {"base": revisao, "pratica": pratica},
            date(2027, 1, 1), revisoes_diarias=5, limite_total=10
        )
        tipos = [item["tipo"] for item in fila]
        self.assertIn("revisao", tipos)
        self.assertIn("reforco", tipos)
        # Coerencia com a etapa: "novo" e aula futura enquanto "pratica"
        # e a aula atual; treino misto nao pula de etapa.
        self.assertNotIn("novo", tipos)

    def test_fila_com_backlog_nao_adiciona_topico_novo(self):
        catalogo = {
            "rev1": {"pre_requisitos": [], "exercicios": [{"id": "r1", "habilidade": "x"}]},
            "rev2": {"pre_requisitos": [], "exercicios": [{"id": "r2", "habilidade": "x"}]},
            "novo": {"pre_requisitos": [], "exercicios": [{"id": "n1", "habilidade": "x"}]},
        }
        progressos = {
            nome: M.ProgressoTopico(
                nome, estado=M.EstadoTopico.DOMINADO,
                proxima_revisao=date(2027, 1, 1)
            )
            for nome in ("rev1", "rev2")
        }
        fila = E.montar_fila_mista(
            catalogo, progressos, date(2027, 1, 1),
            revisoes_diarias=1
        )
        self.assertEqual(len(fila), 1)
        self.assertEqual(fila[0]["tipo"], "revisao")
        self.assertNotIn("novo", [item["topico_id"] for item in fila])

    def test_teto_diario_reduz_revisoes_ja_feitas_no_dia(self):
        # Teto conta topicos distintos revisados hoje (auditoria logica):
        # duas revisoes em topicos diferentes consomem o teto de 2.
        progressos = {}
        catalogo = {}
        for nome in ("a", "b", "c"):
            historico = (
                (evidencia(nome, "q0", "if", True, 1, revisao=True),)
                if nome != "c" else ()
            )
            progressos[nome] = M.ProgressoTopico(
                nome, estado=M.EstadoTopico.DOMINADO,
                evidencias=historico, proxima_revisao=date(2027, 1, 1)
            )
            catalogo[nome] = {"pre_requisitos": [], "exercicios": [
                {"id": "q3", "habilidade": "if", "tipo_resposta": "texto"}
            ]}
        fila = E.montar_fila_mista(
            catalogo, progressos, date(2027, 1, 1),
            revisoes_diarias=2
        )
        self.assertFalse(any(item["tipo"] == "revisao" for item in fila))

    def test_leech_sai_da_fila_e_recomenda_reforco_do_pre_requisito(self):
        catalogo = {
            "base": {"pre_requisitos": [], "exercicios": [
                {"id": "b1", "habilidade": "if", "tipo_resposta": "texto"}
            ]},
            "avancado": {"pre_requisitos": ["base"], "exercicios": [
                {"id": "a1", "habilidade": "while", "tipo_resposta": "texto"}
            ]},
        }
        historico = tuple(
            evidencia("avancado", "a1", "while", False, dia)
            for dia in (1, 2, 3)
        )
        progresso = M.ProgressoTopico(
            "avancado", estado=M.EstadoTopico.PRATICANDO,
            evidencias=historico
        )
        fila = E.montar_fila_mista(
            catalogo, {"avancado": progresso}, date(2027, 1, 4)
        )
        self.assertFalse(any(item["questao"]["id"] == "a1" for item in fila))
        self.assertTrue(any(
            item["topico_id"] == "base"
            and item["motivo"] == "reforco_pre_requisito"
            for item in fila
        ))


if __name__ == "__main__":
    unittest.main()
