"""Regressao da auditoria profunda do catalogo da Etapa 2 (59 topicos, 245 exercicios)."""
import ast
import importlib
import json
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOGO = json.loads(
    (ROOT / "02_estudo" / "manual_python" / "comandos.json").read_text(encoding="utf-8")
)
AVALIADOR = importlib.import_module("01_sistema.aprendizado.avaliador")


class TestAuditoriaCatalogo(unittest.TestCase):
    def test_contagens_e_ordem_de_pre_requisitos(self):
        self.assertEqual(len(CATALOGO), 59)
        exercicios = [e for t in CATALOGO.values() for e in t["exercicios"]]
        self.assertEqual(len(exercicios), 246)
        self.assertEqual(len({e["id"] for e in exercicios}), 246)
        posicao = {topico: i for i, topico in enumerate(CATALOGO)}
        for topico, dados in CATALOGO.items():
            independentes = [
                e for e in dados["exercicios"] if e["tipo_resposta"] != "guiada"
            ]
            self.assertGreaterEqual(len(independentes), 3, topico)
            for pre in dados["pre_requisitos"]:
                self.assertLess(posicao[pre], posicao[topico], f"{pre} depois de {topico}")

    def test_exemplo_for_nao_antecipa_listas(self):
        dados = CATALOGO["for"]
        self.assertIn("tipos", dados["pre_requisitos"])
        self.assertIn("variaveis", dados["pre_requisitos"])
        self.assertNotIn("listas", dados["pre_requisitos"])
        self.assertIn("texto = 'oi'", dados["exemplo_comentado"])
        self.assertNotIn("servicos = [", dados["exemplo_comentado"])
        self.assertIn("caracteres de um texto", dados["mini_projeto"])
        exercicio = next(item for item in dados["exercicios"] if item["id"] == "for_01")
        self.assertIn("letra", exercicio["enunciado"])
        self.assertEqual(exercicio["resposta_esperada"], "Uma letra do texto")
        self.assertNotIn("servico", exercicio["enunciado"])

    def test_if_elif_else_tem_rastreamento_pratico(self):
        exercicio = next(
            item for item in CATALOGO["if_elif_else"]["exercicios"]
            if item["id"] == "if_elif_else_05"
        )
        self.assertEqual(exercicio["tipo_exercicio"], "pratica")
        self.assertEqual(exercicio["resposta_esperada"], "5% de desconto")
        conceito = next(
            item for item in CATALOGO["if_elif_else"]["exercicios"]
            if item["id"] == "if_elif_else_01"
        )
        self.assertEqual(conceito["tipo_exercicio"], "conceito")
        self.assertEqual(exercicio["tipo_exercicio"], "pratica")
        self.assertTrue(
            AVALIADOR._resposta_correta(
                exercicio["tipo_resposta"],
                exercicio["resposta_esperada"],
                exercicio["resposta_esperada"],
                Decimal("0.01"),
                respostas_aceitas=exercicio.get("respostas_aceitas", []),
            )
        )
        self.assertFalse(
            AVALIADOR._resposta_correta(
                exercicio["tipo_resposta"],
                "10% de desconto",
                exercicio["resposta_esperada"],
                Decimal("0.01"),
                respostas_aceitas=exercicio.get("respostas_aceitas", []),
            )
        )

    def test_exemplo_comentado_compila_e_tem_comentario(self):
        for topico, dados in CATALOGO.items():
            with self.subTest(topico=topico):
                compile(dados["exemplo_comentado"], f"<{topico}>", "exec")
                self.assertIn("#", dados["exemplo_comentado"])
                self.assertNotIn("`", dados["explicacao"])

    def test_gabarito_e_variantes_sao_aceitos_pelo_avaliador(self):
        for dados in CATALOGO.values():
            for exercicio in dados["exercicios"]:
                if exercicio["tipo_resposta"] == "guiada":
                    continue
                with self.subTest(exercicio=exercicio["id"]):
                    aceitas = exercicio.get("respostas_aceitas", [])
                    for resposta in [exercicio["resposta_esperada"], *aceitas]:
                        self.assertTrue(
                            AVALIADOR._resposta_correta(
                                exercicio["tipo_resposta"],
                                resposta,
                                exercicio["resposta_esperada"],
                                Decimal("0.01"),
                                respostas_aceitas=aceitas,
                            ),
                            f"{exercicio['id']}: {resposta!r} recusada",
                        )

    def test_codigo_compila_sem_placeholder_e_texto_longo_tem_variantes(self):
        for dados in CATALOGO.values():
            for exercicio in dados["exercicios"]:
                with self.subTest(exercicio=exercicio["id"]):
                    if exercicio["tipo_resposta"] == "codigo":
                        ast.parse(exercicio["resposta_esperada"])
                        self.assertNotIn("...", exercicio["resposta_esperada"])
                        self.assertTrue(exercicio.get("stub", "").strip())
                    if (
                        exercicio["tipo_resposta"] == "texto"
                        and len(exercicio["resposta_esperada"].split()) >= 4
                    ):
                        self.assertTrue(
                            exercicio.get("respostas_aceitas"),
                            "frase longa em texto exige variantes aceitas",
                        )

    def test_correcoes_pontuais_da_auditoria(self):
        exercicios = {
            e["id"]: e for t in CATALOGO.values() for e in t["exercicios"]
        }
        # Saida real de list(range(...)) tem colchetes.
        self.assertEqual(exercicios["range_01"]["resposta_esperada"], "[2, 3, 4]")
        self.assertEqual(exercicios["range_02"]["resposta_esperada"], "[0, 1, 2]")
        # Quebra de linha de verdade, nao barra literal.
        self.assertEqual(
            exercicios["expressoes_regulares_03"]["resposta_esperada"], "True\nFalse"
        )
        self.assertNotIn("\\n", exercicios["expressoes_regulares_01"]["stub"])
        self.assertEqual(exercicios["expressoes_regulares_04"]["resposta_esperada"], "Não")
        # Gabaritos com placeholder nao sao codigo de AST exato.
        for exercicio_id in ("input_02", "compreensao_01", "lambda_01"):
            self.assertEqual(exercicios[exercicio_id]["tipo_resposta"], "texto")
        self.assertEqual(exercicios["tkinter_01"]["resposta_esperada"], "janela.mainloop()")
        # Sem duplicatas de enunciado dentro do topico.
        for topico, dados in CATALOGO.items():
            enunciados = [e["enunciado"].casefold() for e in dados["exercicios"]]
            self.assertEqual(len(enunciados), len(set(enunciados)), topico)


if __name__ == "__main__":
    unittest.main()
