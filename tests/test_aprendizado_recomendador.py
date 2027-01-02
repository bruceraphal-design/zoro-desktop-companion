"""Testes de grafo, validacao e recomendacao do sistema de aprendizagem."""
import unittest
from datetime import date
from importlib import import_module

M = import_module("01_sistema.aprendizado.modelo")
R = import_module("01_sistema.aprendizado.recomendador")


class TestRecomendadorAprendizado(unittest.TestCase):
    def setUp(self):
        self.catalogo = {
            "base": {"nivel": 1, "pre_requisitos": []},
            "ramo_b": {"nivel": 1, "pre_requisitos": ["base"]},
            "ramo_a": {"nivel": 2, "pre_requisitos": ["base"]},
            "avancado": {"nivel": 3, "pre_requisitos": ["ramo_a", "ramo_b"]},
        }

    def dominado(self, topico_id, revisao=None, evidencias=()):
        return M.ProgressoTopico(
            topico_id=topico_id,
            estado=M.EstadoTopico.DOMINADO,
            evidencias=tuple(evidencias),
            proxima_revisao=revisao,
        )

    def evidencia(self, topico_id, numero, correta, habilidade="logica"):
        return M.EvidenciaAprendizado(
            topico_id=topico_id,
            questao_id=f"q{numero}",
            habilidade_id=habilidade,
            correta=correta,
            data=date(2027, 1, numero),
            sessao_id=f"s{numero}",
        )

    def test_catalogo_atual_e_aceito(self):
        import json
        from pathlib import Path

        raiz = Path(__file__).resolve().parents[1]
        caminho = raiz / "02_estudo" / "manual_python" / "comandos.json"
        catalogo = json.loads(caminho.read_text(encoding="utf-8"))
        self.assertEqual(len(R.validar_catalogo(catalogo)), 59)

    def test_pre_requisito_precisa_estar_dominado_nao_basta_estudado(self):
        progresso = {
            "base": M.ProgressoTopico("base", M.EstadoTopico.ESTUDADO),
        }
        resultado = R.recomendar_topicos(self.catalogo, progresso, date(2027, 1, 10))
        self.assertEqual(resultado.proximos_topicos, ("base",))

        progresso["base"] = self.dominado("base")
        resultado = R.recomendar_topicos(self.catalogo, progresso, date(2027, 1, 10))
        self.assertEqual(resultado.proximos_topicos, ("ramo_b",))

    def test_topico_avancado_fica_bloqueado_ate_todos_os_requisitos_dominados(self):
        progresso = {"base": self.dominado("base"), "ramo_a": self.dominado("ramo_a")}
        resultado = R.recomendar_topicos(self.catalogo, progresso, date(2027, 1, 10))
        self.assertNotIn("avancado", resultado.proximos_topicos)
        progresso["ramo_b"] = self.dominado("ramo_b")
        resultado = R.recomendar_topicos(self.catalogo, progresso, date(2027, 1, 10))
        self.assertIn("avancado", resultado.proximos_topicos)

    def test_topicos_sao_ordenados_por_nivel_e_id_estavel(self):
        catalogo = {
            "z_nivel_2": {"nivel": 2, "pre_requisitos": []},
            "b_nivel_1": {"nivel": 1, "pre_requisitos": []},
            "a_nivel_1": {"nivel": 1, "pre_requisitos": []},
        }
        resultado = R.recomendar_topicos(catalogo, {}, date(2027, 1, 10))
        # So a proxima aula da trilha: nivel menor primeiro, ordem
        # do catalogo dentro do nivel, e nada alem dela liberado.
        self.assertEqual(resultado.proximos_topicos, ("b_nivel_1",))

    def test_nivel_e_derivado_de_topicos_dominados_nao_de_leitura(self):
        progresso = {
            "base": M.ProgressoTopico("base", M.EstadoTopico.ESTUDADO),
            "ramo_b": M.ProgressoTopico("ramo_b", M.EstadoTopico.PRATICANDO),
            "ramo_a": self.dominado("ramo_a"),
        }
        resultado = R.recomendar_topicos(self.catalogo, progresso, date(2027, 1, 10))
        self.assertEqual(resultado.nivel_atual, 2)
        self.assertNotIn("avancado", resultado.proximos_topicos)

    def test_nivel_inicial_quando_ainda_nao_ha_dominio(self):
        resultado = R.recomendar_topicos(self.catalogo, {}, date(2027, 1, 10))
        self.assertEqual(resultado.nivel_atual, 1)

    def test_revisao_vencida_aparece_separada_e_antes_dos_novos_topicos(self):
        progresso = {
            "base": self.dominado("base", revisao=date(2027, 1, 9)),
        }
        resultado = R.recomendar_topicos(self.catalogo, progresso, date(2027, 1, 10))
        self.assertEqual(resultado.topicos_revisao, ("base",))
        self.assertEqual(resultado.proximos_topicos, ("ramo_b",))

    def test_dificuldade_nao_pula_a_fila_da_trilha(self):
        erros = (
            self.evidencia("a_nivel_1", 1, False, "condicao"),
            self.evidencia("a_nivel_1", 2, False, "condicao"),
        )
        catalogo = {
            "z_nivel_1": {"nivel": 1, "pre_requisitos": []},
            "a_nivel_1": {"nivel": 1, "pre_requisitos": []},
        }
        progresso = {"a_nivel_1": M.ProgressoTopico(
            "a_nivel_1", M.EstadoTopico.PRATICANDO, evidencias=erros
        )}
        resultado = R.recomendar_topicos(catalogo, progresso, date(2027, 1, 10))
        self.assertEqual(resultado.proximos_topicos, ("z_nivel_1",))
        self.assertEqual(resultado.dificuldades, (("a_nivel_1", ("condicao",)),))

    def test_empate_preserva_ordem_de_insercao_do_catalogo(self):
        catalogo = {
            "segundo_no_caminho": {"nivel": 1, "pre_requisitos": []},
            "primeiro_no_caminho": {"nivel": 1, "pre_requisitos": []},
        }
        resultado = R.recomendar_topicos(catalogo, {}, date(2027, 1, 10))
        self.assertEqual(
            resultado.proximos_topicos, ("segundo_no_caminho",))

    def test_print_dominado_libera_so_comentarios_nao_variaveis(self):
        # Achado do Codex no PR #15: com print dominado, comentarios e
        # variaveis satisfazem os pre-requisitos, mas uma aula de cada
        # vez libera somente comentarios (a proxima da trilha).
        import json
        from pathlib import Path

        raiz = Path(__file__).resolve().parents[1]
        catalogo = json.loads(
            (raiz / "02_estudo" / "manual_python" / "comandos.json")
            .read_text(encoding="utf-8"))
        resultado = R.recomendar_topicos(
            catalogo, {"print": self.dominado("print")},
            date(2027, 1, 10))
        self.assertEqual(resultado.proximos_topicos, ("comentarios",))

    def test_pre_requisito_inexistente_e_recusado(self):
        catalogo = {"a": {"nivel": 1, "pre_requisitos": ["nao_existe"]}}
        with self.assertRaises(R.CatalogoAprendizadoInvalido):
            R.validar_catalogo(catalogo)

    def test_pre_requisito_com_tipo_invalido_e_recusado(self):
        catalogo = {"a": {"nivel": 1, "pre_requisitos": [["b"]]}}
        with self.assertRaises(R.CatalogoAprendizadoInvalido):
            R.validar_catalogo(catalogo)

    def test_pre_requisito_que_aponta_para_topico_invalido_e_recusado(self):
        catalogo = {
            "a": {"nivel": 1, "pre_requisitos": ["b"]},
            "b": None,
        }
        with self.assertRaises(R.CatalogoAprendizadoInvalido):
            R.validar_catalogo(catalogo)

    def test_ciclo_e_recusado(self):
        catalogo = {
            "a": {"nivel": 1, "pre_requisitos": ["b"]},
            "b": {"nivel": 1, "pre_requisitos": ["a"]},
        }
        with self.assertRaises(R.CatalogoAprendizadoInvalido):
            R.validar_catalogo(catalogo)

    def test_pre_requisito_em_nivel_superior_e_recusado(self):
        catalogo = {
            "base": {"nivel": 2, "pre_requisitos": []},
            "inicial": {"nivel": 1, "pre_requisitos": ["base"]},
        }
        with self.assertRaises(R.CatalogoAprendizadoInvalido):
            R.validar_catalogo(catalogo)

    def test_bool_nao_e_aceito_como_nivel(self):
        catalogo = {"a": {"nivel": True, "pre_requisitos": []}}
        with self.assertRaises(R.CatalogoAprendizadoInvalido):
            R.validar_catalogo(catalogo)

    def test_progresso_de_topico_que_nao_existe_e_recusado(self):
        with self.assertRaises(ValueError):
            R.recomendar_topicos(
                self.catalogo,
                {"fantasma": M.ProgressoTopico("fantasma")},
                date(2027, 1, 10),
            )

    def test_data_invalida_e_recusada(self):
        with self.assertRaises(TypeError):
            R.recomendar_topicos(self.catalogo, {}, "2027-01-10")


if __name__ == "__main__":
    unittest.main()
