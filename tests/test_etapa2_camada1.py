"""Camada 1 da reforma da Etapa 2: ordem, mapa coerente e suficiência."""
import importlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOGO = json.loads(
    (ROOT / "02_estudo" / "manual_python" / "comandos.json").read_text(encoding="utf-8")
)
BASE = importlib.import_module("01_sistema.aulas_base")


class TestEtapa2Camada1(unittest.TestCase):
    def test_nenhum_pre_requisito_depois_do_topico(self):
        posicao = {topico: i for i, topico in enumerate(CATALOGO)}
        for topico, dados in CATALOGO.items():
            for pre in dados.get("pre_requisitos", ()):
                self.assertLess(posicao[pre], posicao[topico], f"{pre} depois de {topico}")

    def test_comeco_de_iniciante(self):
        self.assertEqual(
            list(CATALOGO)[:6],
            ["print", "comentarios", "variaveis", "tipos", "input", "conversao"],
        )

    def test_if_antes_dos_avancados(self):
        ordem = list(CATALOGO)
        self.assertEqual(ordem.index("if_elif_else"), 12)
        for avancado in ("and_or_not", "ternario", "morsa", "while"):
            self.assertLess(ordem.index("if_elif_else"), ordem.index(avancado))

    def test_nada_perdido(self):
        self.assertEqual(len(CATALOGO), 59)
        exercicios = [e["id"] for t in CATALOGO.values() for e in t.get("exercicios", ())]
        self.assertEqual(len(exercicios), 246)
        self.assertEqual(len(set(exercicios)), 246)

    def test_todos_tem_titulo_claro(self):
        for topico, dados in CATALOGO.items():
            self.assertTrue(dados.get("titulo", "").strip(), topico)

    def test_erro_comum_preenchido_em_todos(self):
        for topico, dados in CATALOGO.items():
            self.assertTrue(str(dados.get("erro_comum", "")).strip(), topico)

    def test_conceitos_nivel_1_e_2_fortalecidos(self):
        for topico, dados in CATALOGO.items():
            if dados["nivel"] <= 2:
                self.assertGreaterEqual(len(dados["explicacao"]), 200, topico)
        self.assertGreaterEqual(len(CATALOGO["if_elif_else"]["explicacao"]), 500)

    def test_mapa_sem_generico_de_outro_assunto(self):
        for topico, dados in CATALOGO.items():
            mapa = str(BASE.mapa_visual(dados) or "")
            exemplo = dados.get("exemplo_comentado", "")
            if "idade" not in exemplo:
                self.assertNotIn("idade", mapa, topico)
            if "frutas" not in exemplo:
                self.assertNotIn("frutas", mapa, topico)

    def test_mapa_deriva_do_exemplo_do_topico(self):
        mapa = str(BASE.mapa_visual(CATALOGO["variaveis"]) or "")
        self.assertTrue(mapa.strip())

    def test_mapa_if_elif_else_mostra_a_escada_de_condicoes(self):
        mapa = BASE.mapa_visual(CATALOGO["if_elif_else"])
        self.assertEqual(mapa["tipo"], "decisao")
        self.assertTrue(mapa["ramos"][0][0].startswith("Se "))
        self.assertTrue(mapa["ramos"][1][0].startswith("Senão, se "))
        self.assertEqual(mapa["ramos"][-1][0], "Senão")

    def test_exemplo_if_elif_else_simula_o_ramo_correto(self):
        saida = BASE.simular_saida(CATALOGO["if_elif_else"]["exemplo_comentado"])
        self.assertEqual(saida, "5% de desconto")

    def test_ordem_termina_nos_avancados(self):
        self.assertEqual(list(CATALOGO)[-1], "tkinter")
        self.assertGreater(list(CATALOGO).index("morsa"), 40)


if __name__ == "__main__":
    unittest.main()
