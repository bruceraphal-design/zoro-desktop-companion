"""Valida o esquema didatico dos topicos iniciais do manual Python."""
import ast
import json
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CAMINHO = RAIZ / "02_estudo" / "manual_python" / "comandos.json"


class TestBaseConhecimentoInicial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manual = json.loads(CAMINHO.read_text(encoding="utf-8"))
        cls.iniciais = {
            chave: topico for chave, topico in cls.manual.items()
            if topico.get("nivel") in (1, 2, 3, 4, 5)
        }

    def test_base_contem_os_59_topicos_python(self):
        self.assertEqual(len(self.iniciais), 59)

    def test_campos_didaticos_obrigatorios_e_campos_legados(self):
        obrigatorios = {
            "assunto", "nivel", "serve", "como", "exemplo", "erro_comum",
            "pre_requisitos", "objetivo", "explicacao", "exemplo_comentado",
            "erros_comuns", "exercicios",
        }
        for topico_id, topico in self.iniciais.items():
            with self.subTest(topico=topico_id):
                self.assertTrue(obrigatorios.issubset(topico))
                self.assertTrue(topico["objetivo"].strip())
                self.assertTrue(topico["explicacao"].strip())
                self.assertTrue(topico["exemplo_comentado"].strip())
                self.assertGreaterEqual(len(topico["erros_comuns"]), 2)
                self.assertGreaterEqual(len(topico["exercicios"]), 3)
                for erro in topico["erros_comuns"]:
                    self.assertTrue(erro["equivoco"].strip())
                    self.assertTrue(erro["causa"].strip())

    def test_exemplos_comentados_compilam_como_python(self):
        for topico_id, topico in self.iniciais.items():
            with self.subTest(topico=topico_id):
                compile(topico["exemplo_comentado"], f"<{topico_id}>", "exec")

    def test_pre_requisitos_existem_e_nao_formam_ciclos(self):
        grafo = {
            chave: topico["pre_requisitos"]
            for chave, topico in self.iniciais.items()
        }
        for topico_id, requisitos in grafo.items():
            for requisito in requisitos:
                self.assertIn(requisito, self.manual)
                self.assertLessEqual(
                    self.manual[requisito]["nivel"], self.manual[topico_id]["nivel"]
                )
        visitados = set()
        pilha = set()

        def visitar(no):
            self.assertNotIn(no, pilha, f"ciclo encontrado em {no}")
            if no in visitados:
                return
            pilha.add(no)
            for requisito in grafo[no]:
                if requisito in grafo:
                    visitar(requisito)
            pilha.remove(no)
            visitados.add(no)

        for no in grafo:
            visitar(no)

    def test_ids_de_exercicios_sao_estaveis_e_unicos(self):
        ids = []
        for topico_id, topico in self.iniciais.items():
            for exercicio in topico["exercicios"]:
                for campo in (
                    "id", "habilidade", "enunciado",
                    "resposta_esperada", "explicacao",
                ):
                    self.assertTrue(exercicio[campo].strip())
                ids.append(exercicio["id"])
                self.assertTrue(exercicio["id"].startswith(topico_id + "_"))
                self.assertIn(
                    exercicio["tipo_resposta"],
                    {"texto", "numero", "codigo", "saida", "guiada"},
                )
        self.assertGreaterEqual(len(ids), 245)
        self.assertEqual(len(ids), len(set(ids)))

    def test_todo_topico_tem_tres_questoes_independentes_para_dominio(self):
        tipos_independentes = {"texto", "numero", "codigo", "saida"}
        for topico_id, topico in self.iniciais.items():
            with self.subTest(topico=topico_id):
                independentes = [
                    exercicio for exercicio in topico["exercicios"]
                    if exercicio["tipo_resposta"] in tipos_independentes
                ]
                self.assertGreaterEqual(
                    len(independentes), 3,
                    f"{topico_id} precisa de pelo menos 3 questoes independentes",
                )

    def test_respostas_aceitas_sao_sinonimos_curto_texto(self):
        for topico_id, topico in self.iniciais.items():
            for exercicio in topico["exercicios"]:
                with self.subTest(questao=exercicio["id"]):
                    aceitas = exercicio.get("respostas_aceitas", [])
                    self.assertIsInstance(aceitas, list)
                    self.assertTrue(
                        all(isinstance(item, str) and item.strip() for item in aceitas)
                    )
                    if aceitas:
                        self.assertEqual(exercicio["tipo_resposta"], "texto")
                        normalizadas = [item.casefold().strip() for item in aceitas]
                        self.assertEqual(len(normalizadas), len(set(normalizadas)))
                        self.assertNotIn(
                            exercicio["resposta_esperada"].casefold().strip(),
                            normalizadas,
                        )

    def test_catalogo_identifica_tipos_de_resposta_que_nao_sao_texto_simples(self):
        tipos = {
            exercicio.get("tipo_resposta")
            for topico in self.iniciais.values()
            for exercicio in topico["exercicios"]
        }
        self.assertTrue({"guiada", "numero", "codigo", "saida"}.issubset(tipos))


if __name__ == "__main__":
    unittest.main()
