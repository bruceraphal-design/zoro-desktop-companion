"""Regressoes da auditoria profunda da logica de aprendizagem (Etapa 2).

Cada teste reproduz um caso-limite que quebrava uma regra: dominio, revisao
adaptativa, dificuldade/BKT, avaliador, oficina, migracao, persistencia,
pre-requisitos, diagnostico, sessao mista e leech.
"""
import json
import tempfile
import threading
import unittest
from datetime import date
from importlib import import_module
from pathlib import Path

M = import_module("01_sistema.aprendizado.modelo")
E = import_module("01_sistema.aprendizado.estrategias")
AV = import_module("01_sistema.aprendizado.avaliador")
R = import_module("01_sistema.aprendizado.repositorio")
O = import_module("01_sistema.aprendizado.oficina")
REC = import_module("01_sistema.aprendizado.recomendador")
Servico = import_module("01_sistema.aprendizado.servico").ServicoAprendizado


def ev(topico, questao, habilidade, correta, dia, sessao=None, **flags):
    return M.EvidenciaAprendizado(
        topico, questao, habilidade, correta, date(2027, 1, dia),
        sessao or f"s{dia}", codigo_executado=flags.pop("codigo_executado", True), **flags,
    )


class TestModeloERevisao(unittest.TestCase):
    def test_revisao_antecipada_nao_avanca_agenda(self):
        progresso = M.ProgressoTopico(
            "t", estado=M.EstadoTopico.DOMINADO,
            proxima_revisao=date(2027, 1, 10), estabilidade_dias=1.0,
        )
        for i in range(6):
            progresso = M.registrar_evidencia(
                progresso, ev("t", f"q{i}", "h", True, 2, revisao=True)
            )
        self.assertEqual(progresso.proxima_revisao, date(2027, 1, 10))
        self.assertEqual(progresso.indice_intervalo_revisao, 0)
        self.assertEqual(len(progresso.evidencias), 6)

    def test_dominado_sem_agenda_ganha_agenda_ao_carregar(self):
        registro = {"estado": "dominado", "evidencias": [{
            "topico_id": "t", "questao_id": "q1", "habilidade_id": "h",
            "correta": True, "data": "2027-01-01", "sessao_id": "s1",
        }]}
        progresso = R.registro_para_progresso("t", registro)
        self.assertEqual(progresso.proxima_revisao, date(2027, 1, 2))
        self.assertTrue(M.revisao_vencida(progresso, date(2027, 1, 2)))

    def test_ids_com_espacos_sao_a_mesma_identidade(self):
        evidencia = ev(" t ", " q1 ", " h ", True, 1, sessao=" s1 ")
        self.assertEqual(
            (evidencia.topico_id, evidencia.questao_id,
             evidencia.habilidade_id, evidencia.sessao_id),
            ("t", "q1", "h", "s1"),
        )

    def test_erros_antigos_nao_bloqueiam_dominio_para_sempre(self):
        evidencias = [ev("t", f"q{i % 3}", "h", False, 1) for i in range(10)]
        evidencias += [ev("t", f"q{i % 3}", "h", True, 2) for i in range(5)]
        # Ainda nao: janela recente tem 5 erros + 5 acertos.
        self.assertFalse(M.criterio_dominio_atingido(evidencias))
        evidencias += [ev("t", f"q{i % 3}", "h", True, 3) for i in range(5)]
        self.assertTrue(M.criterio_dominio_atingido(evidencias))

    def test_quase_correta_e_contradicao(self):
        with self.assertRaises(ValueError):
            ev("t", "q1", "h", True, 1, quase=True)


class TestAvaliador(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repo = R.RepositorioAprendizado(Path(self.temp.name) / "p.json")
        self.questao = {
            "id": "q1", "habilidade": "h", "resposta_esperada": "10",
            "explicacao": "x", "tipo_resposta": "numero",
        }

    def tearDown(self):
        self.temp.cleanup()

    def avaliar(self, resposta, questao=None, sessao="s1", dia=1, **kw):
        return AV.avaliar_tentativa(
            self.repo, "t", questao or self.questao, resposta,
            sessao, date(2027, 1, dia), **kw,
        )

    def test_resposta_nao_texto_nao_vira_acerto(self):
        questao = dict(self.questao, resposta_esperada="None",
                       tipo_resposta="texto")
        with self.assertRaises(TypeError):
            self.avaliar(None, questao)

    def test_override_nao_rebaixa_guiada(self):
        questao = dict(self.questao, resposta_esperada="sim",
                       tipo_resposta="guiada")
        with self.assertRaises(ValueError):
            self.avaliar("sim", questao, tipo_resposta="texto")

    def test_numero_milhar_pt_br(self):
        questao = dict(self.questao, resposta_esperada="1234.56")
        self.assertTrue(self.avaliar("R$ 1.234,56", questao).correta)

    def test_quase_codigo_saida_e_sinonimo(self):
        codigo = dict(self.questao, tipo_resposta="codigo",
                      resposta_esperada="total = preco + taxa")
        self.assertEqual(
            self.avaliar("total = preco - taxa", codigo).status, "quase")
        saida = dict(self.questao, id="q2", tipo_resposta="saida",
                     resposta_esperada="Olá Zoro")
        self.assertEqual(self.avaliar("Ola Zoro", saida).status, "quase")
        texto = dict(
            self.questao, id="q3", tipo_resposta="texto",
            resposta_esperada="nenhuma condicao anterior verdadeira",
            respostas_aceitas=["todas as anteriores sao falsas"],
        )
        self.assertEqual(
            self.avaliar("todas as anteriores sao falsa", texto).status,
            "quase",
        )


class TestEstrategias(unittest.TestCase):
    def test_bkt_nao_mistura_topicos_nem_depende_da_sessao(self):
        def estimativa(sessao_erro, sessao_acerto):
            progresso = M.ProgressoTopico("a", evidencias=(
                ev("a", "q1", "uso", False, 1, sessao=sessao_erro),
                ev("a", "q2", "uso", True, 1, sessao=sessao_acerto),
            ))
            return E.estimar_dominio_habilidades({"a": progresso})[("a", "uso")]

        self.assertEqual(estimativa("aaa", "zzz"), estimativa("zzz", "aaa"))
        acertos = M.ProgressoTopico("a", evidencias=tuple(
            ev("a", f"q{i}", "uso", True, i + 1) for i in range(5)))
        erros = M.ProgressoTopico("b", evidencias=tuple(
            ev("b", f"q{i}", "uso", False, i + 1) for i in range(5)))
        resultado = E.estimar_dominio_habilidades({"a": acertos, "b": erros})
        self.assertGreater(resultado[("a", "uso")], resultado[("b", "uso")])

    def test_fila_nunca_escolhe_guiada(self):
        catalogo = {"a": {"pre_requisitos": [], "exercicios": [
            {"id": "g1", "habilidade": "h", "tipo_resposta": "guiada",
             "tipo_exercicio": "conceito"},
            {"id": "t1", "habilidade": "h", "tipo_resposta": "texto",
             "tipo_exercicio": "conceito"},
        ]}}
        fila = E.montar_fila_mista(catalogo, {}, date(2027, 1, 1))
        self.assertEqual(fila[0]["questao"]["id"], "t1")

    def test_fila_leech_de_topico_fora_do_catalogo_nao_quebra(self):
        catalogo = {"a": {"pre_requisitos": [], "exercicios": [
            {"id": "t1", "habilidade": "h", "tipo_resposta": "texto"}]}}
        fora = M.ProgressoTopico("fora", evidencias=tuple(
            ev("fora", "q1", "h", False, dia) for dia in (1, 2, 3)))
        fila = E.montar_fila_mista(
            catalogo, {"fora": fora}, date(2027, 1, 4))
        self.assertTrue(fila)

    def test_diagnostico_prefere_habilidades_distintas(self):
        catalogo = {"a": {"exercicios": [
            {"id": "q1", "habilidade": "x", "tipo_resposta": "texto"},
            {"id": "q2", "habilidade": "x", "tipo_resposta": "texto"},
            {"id": "q3", "habilidade": "y", "tipo_resposta": "texto"},
            {"id": "q4", "habilidade": "z", "tipo_resposta": "texto"},
        ]}}
        ids = [q["id"] for q in E.diagnostico_topico(catalogo, "a")]
        self.assertEqual(ids, ["q1", "q3", "q4"])


class TestCatalogoERepositorio(unittest.TestCase):
    def test_catalogo_longo_sem_recursao_e_exercicio_duplicado(self):
        catalogo = {}
        for i in range(1500):
            catalogo[f"t{i}"] = {
                "nivel": 1,
                "pre_requisitos": [f"t{i - 1}"] if i else [],
            }
        REC.validar_catalogo(catalogo)
        catalogo["t0"]["exercicios"] = [
            {"id": "q1", "tipo_resposta": "texto"},
            {"id": "q1", "tipo_resposta": "texto"},
        ]
        with self.assertRaises(REC.CatalogoAprendizadoInvalido):
            REC.validar_catalogo(catalogo)

    def test_contestacao_valida_data_e_nao_duplica(self):
        with tempfile.TemporaryDirectory() as pasta:
            repo = R.RepositorioAprendizado(Path(pasta) / "p.json")
            with self.assertRaises(TypeError):
                repo.registrar_contestacao("t", "q", "motivo", None)
            repo.registrar_contestacao("t", "q", "motivo", date(2027, 1, 1))
            total = repo.registrar_contestacao(
                "t", "q", "motivo", date(2027, 1, 1))
            self.assertEqual(total, 1)

    def test_documento_com_bom_carrega(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "p.json"
            caminho.write_bytes(
                b"\xef\xbb\xbf" + json.dumps(R.documento_vazio()).encode())
            self.assertEqual(
                R.RepositorioAprendizado(caminho).carregar_documento()
                ["topicos"], {})

    def test_migracao_normaliza_chave_e_valida_data(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            legado = raiz / "leg.json"
            legado.write_text(json.dumps(
                {"aulas": {" base ": {"concluida": True}}}), encoding="utf-8")
            with self.assertRaises(TypeError):
                R.migrar_dados_legados(
                    raiz / "d.json", legado, data_migracao="ontem")
            documento = R.migrar_dados_legados(
                raiz / "d.json", legado, data_migracao="2027-01-01")
            self.assertIn("base", documento["topicos"])

    def test_escritas_concorrentes_nao_se_apagam(self):
        with tempfile.TemporaryDirectory() as pasta:
            repo = R.RepositorioAprendizado(Path(pasta) / "p.json")

            def salvar(topico):
                for i in range(20):
                    with repo.travado():
                        progresso = repo.carregar_progresso(topico)
                        repo.salvar_progresso(M.registrar_evidencia(
                            progresso,
                            ev(topico, f"q{i}", "h", True, 1)))

            threads = [threading.Thread(target=salvar, args=(t,))
                       for t in ("a", "b", "c")]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            documento = repo.carregar_documento()
            self.assertEqual(
                {k: len(v["evidencias"])
                 for k, v in documento["topicos"].items()},
                {"a": 20, "b": 20, "c": 20},
            )


class TestOficinaEServico(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.temp.name)

        def exercicios(tid):
            return [{
                "id": f"{tid}_{i}", "habilidade": "h", "enunciado": "?",
                "resposta_esperada": "1", "explicacao": "e",
                "tipo_resposta": "texto",
            } for i in range(5)]

        self.catalogo = {
            "print": {"assunto": "Basico", "nivel": 1, "pre_requisitos": [],
                     "exercicios": exercicios("print")},
            "comentarios": {"assunto": "Basico", "nivel": 2,
                     "pre_requisitos": ["print"],
                     "exercicios": exercicios("comentarios")},
        }
        self.catalogo_path = self.raiz / "c.json"
        self.catalogo_path.write_text(
            json.dumps(self.catalogo), encoding="utf-8")
        self.hoje = date(2027, 1, 1)
        self.servico = self._servico("s1")

    def _servico(self, sessao):
        return Servico(
            self.catalogo_path, self.raiz / "p.json",
            data_provider=lambda: self.hoje,
            session_factory=lambda: sessao,
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_testar_conserto_sem_casos_nao_aprova(self):
        with self.assertRaises(ValueError):
            O.testar_conserto(
                {"testes_visiveis": [], "testes_ocultos": []}, "print(1)")

    def test_listagem_oficina_nao_expoe_gabarito(self):
        desafio = self.servico.listar_desafios_conserto("print")[0]
        for chave in ("codigo_referencia", "testes_ocultos",
                      "dicas", "explicacao"):
            self.assertNotIn(chave, desafio)
        self.assertIn("codigo_defeituoso", desafio)
        self.assertIn("testes_visiveis", desafio)

    def test_dica_conserto_sobrevive_a_reabertura_no_mesmo_dia(self):
        desafio = self.servico.listar_desafios_conserto("print")[0]
        self.servico.avaliar_conserto(
            "print", desafio["id"], desafio["codigo_defeituoso"])
        self.servico.dica_conserto("print", desafio["id"], 1)
        referencia = next(
            item["codigo_referencia"]
            for item in O.construir_desafios(self.catalogo, "print")
            if item["id"] == desafio["id"])
        outra_execucao = self._servico("s2")
        resultado = outra_execucao.avaliar_conserto(
            "print", desafio["id"], referencia)
        self.assertTrue(resultado["correto"])
        self.assertTrue(resultado["assistida"])

    def test_diagnostico_so_aceita_conjunto_de_test_out(self):
        fora = self.servico.catalogo["comentarios"]["exercicios"][4]
        with self.assertRaises(ValueError):
            self.servico.avaliar("comentarios", fora, "1", diagnostico=True)
        dentro = self.servico.diagnosticar("comentarios")[0]
        self.assertTrue(self.servico.avaliar(
            "comentarios", dentro, "1", diagnostico=True).correta)

    def test_dica_apos_quase_e_liberada(self):
        questao = self.servico.catalogo["print"]["exercicios"][0]
        progresso = self.servico.carregar_progresso("print")
        quase = ev("print", questao["id"], "h", False, 1, quase=True)
        self.servico.repositorio.salvar_progresso(
            M.registrar_evidencia(progresso, quase))
        resultado = self.servico.usar_dica("print", questao, 1)
        self.assertEqual(resultado.status, "assistida")

    def test_pratica_antecipada_em_dominado_nao_e_revisao(self):
        progresso = M.ProgressoTopico(
            "print", estado=M.EstadoTopico.DOMINADO,
            proxima_revisao=date(2027, 1, 10))
        self.servico.repositorio.salvar_progresso(progresso)
        questao = self.servico.catalogo["print"]["exercicios"][0]
        resultado = self.servico.avaliar("print", questao, "errado")
        self.assertEqual(resultado.progresso.estado, M.EstadoTopico.DOMINADO)
        self.assertFalse(resultado.progresso.evidencias[-1].revisao)
        self.assertEqual(
            resultado.progresso.proxima_revisao, date(2027, 1, 10))


if __name__ == "__main__":
    unittest.main()
