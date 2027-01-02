"""Coerencia por etapa: aula, oficina e treino so com o ja ensinado.

Regra do Raphael na revisao no PC: se a aula e Print, tudo nela e
baseado em print. Exemplo, exercicio, oficina e treino misto nao podem
usar assunto de aula futura na ordem da trilha.
"""
import ast
import importlib
import json
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOGO = json.loads(
    (ROOT / "02_estudo" / "manual_python" / "comandos.json").read_text(encoding="utf-8")
)
ORDEM = list(CATALOGO)
OFICINA = importlib.import_module("01_sistema.aprendizado.oficina")
ESTRATEGIAS = importlib.import_module("01_sistema.aprendizado.estrategias")
MODELO = importlib.import_module("01_sistema.aprendizado.modelo")
BASE = importlib.import_module("01_sistema.aulas_base")

# Construcao -> aula que a ensina. So o que da para provar por AST.
CHAMADAS = {
    "print": "print", "input": "input", "int": "conversao",
    "float": "conversao", "str": "conversao", "range": "range",
    "len": "funcoes_nativas", "min": "funcoes_nativas",
    "max": "funcoes_nativas", "sum": "funcoes_nativas",
    "sorted": "funcoes_nativas", "enumerate": "enumerate_zip",
    "zip": "enumerate_zip", "open": "open_with",
}
METODOS = {}
for _metodo in ("upper", "lower", "strip", "replace", "split", "join",
                "startswith", "endswith", "title", "capitalize"):
    METODOS[_metodo] = "metodos_str"
for _metodo in ("append", "remove", "pop", "insert", "sort", "reverse",
                "extend", "copy"):
    METODOS[_metodo] = "metodos_list"
for _metodo in ("keys", "values", "items", "get", "update", "setdefault"):
    METODOS[_metodo] = "metodos_dict"
for _metodo in ("add", "discard", "union", "intersection", "difference"):
    METODOS[_metodo] = "metodos_set"

NOS = [
    (ast.AugAssign, "acumular"), (ast.BinOp, "contas"),
    (ast.JoinedStr, "fstring"), (ast.Compare, "comparacoes"),
    (ast.If, "if_elif_else"), (ast.BoolOp, "and_or_not"),
    (ast.While, "while"), (ast.For, "for"), (ast.Break, "while_true_break"),
    (ast.Continue, "continue"), (ast.Pass, "pass"), (ast.Try, "try_except"),
    (ast.Match, "match_case"), (ast.IfExp, "ternario"),
    (ast.Subscript, "indice_fatia"), (ast.List, "listas"),
    (ast.Tuple, "tuplas"), (ast.Set, "conjuntos"), (ast.Dict, "dicionarios"),
    (ast.ListComp, "compreensao"), (ast.FunctionDef, "def_return"),
    (ast.Lambda, "lambda"), (ast.Raise, "raise_assert"),
    (ast.Assert, "raise_assert"), (ast.Import, "import"),
    (ast.ImportFrom, "import"), (ast.With, "open_with"),
    (ast.ClassDef, "classes_objetos"), (ast.NamedExpr, "morsa"),
]


def assuntos_usados(codigo):
    try:
        arvore = ast.parse(codigo)
    except SyntaxError:
        return set()
    usados = set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.Call):
            if isinstance(no.func, ast.Name) and no.func.id in CHAMADAS:
                usados.add(CHAMADAS[no.func.id])
            if isinstance(no.func, ast.Attribute) and no.func.attr in METODOS:
                usados.add(METODOS[no.func.attr])
            if isinstance(no.func, ast.Name) and no.func.id == "print" and any(
                k.arg in ("sep", "end") for k in no.keywords
            ):
                usados.add("print_sep_end")
        if isinstance(no, (ast.Assign, ast.AnnAssign)):
            usados.add("variaveis")
        for tipo, assunto in NOS:
            if isinstance(no, tipo):
                usados.add(assunto)
    return usados


class TestCoerenciaAulas(unittest.TestCase):
    def test_exemplo_nao_usa_assunto_futuro(self):
        for topico, dados in CATALOGO.items():
            permitidos = set(ORDEM[:ORDEM.index(topico) + 1])
            if topico == "indentacao":
                # Excecao enquadrada na explicacao: o if e so a moldura
                # do bloco; a aula ensina o recuo, nao a decisao.
                permitidos |= {"comparacoes", "if_elif_else"}
                self.assertIn("olhe só o recuo", dados["explicacao"])
            usados = assuntos_usados(dados["exemplo_comentado"])
            futuros = {u for u in usados if u in CATALOGO and u not in permitidos}
            self.assertEqual(futuros, set(), f"{topico}: exemplo usa {futuros}")
            self.assertNotIn("print_sep_end", usados, topico)

    def test_aula_print_so_print(self):
        dados = CATALOGO["print"]
        self.assertEqual(assuntos_usados(dados["exemplo_comentado"]), {"print"})
        texto = json.dumps(dados, ensure_ascii=False)
        for proibido in ("sep=", "end=", "variável", "total ="):
            self.assertNotIn(proibido, dados["exemplo_comentado"])
        self.assertNotIn("sep=", texto.split("exercicios")[1])

    def test_exercicios_sem_marcador_futuro(self):
        marcadores = {
            "sep=": "print", ".strip": "metodos_str", ".replace": "metodos_str",
            ".split": "metodos_str", ".join": "metodos_str",
            ".append": "metodos_list", "sorted(": "funcoes_nativas",
            "len(": "funcoes_nativas", ".add(": "metodos_set",
            ".get(": "metodos_dict", ".items(": "metodos_dict",
            "+=": "acumular",
        }
        for topico, dados in CATALOGO.items():
            for exercicio in dados["exercicios"]:
                texto = exercicio["enunciado"] + " " + str(
                    exercicio["resposta_esperada"])
                for marcador, assunto in marcadores.items():
                    if marcador in texto:
                        self.assertLessEqual(
                            ORDEM.index(assunto), ORDEM.index(topico),
                            f"{exercicio['id']} usa {marcador} de {assunto}",
                        )

    def test_oficina_respeita_etapa(self):
        for topico in CATALOGO:
            permitidos = {topico}
            fila = [topico]
            while fila:
                atual = fila.pop()
                for req in CATALOGO[atual]["pre_requisitos"]:
                    if req not in permitidos:
                        permitidos.add(req)
                        fila.append(req)
            desafios = OFICINA.construir_desafios(
                CATALOGO, topico, progressos=set(CATALOGO))
            self.assertEqual(len(desafios), 2, topico)
            for desafio in desafios:
                # Aula atual so avalia o proprio topico; reforco de
                # pre-requisito so aparece com parametro explicito.
                self.assertEqual(desafio["topico_avaliado"], topico)
                self.assertEqual(desafio["modo"], "aula_atual")
                for campo in ("codigo_referencia", "codigo_defeituoso"):
                    usados = assuntos_usados(desafio[campo])
                    futuros = {
                        u for u in usados
                        if u in CATALOGO and ORDEM.index(u) > ORDEM.index(topico)
                    }
                    self.assertEqual(
                        futuros, set(),
                        f"oficina de {topico} usa futuro {futuros} em {campo}",
                    )
        print_desafios = OFICINA.construir_desafios(CATALOGO, "print")
        self.assertTrue(print_desafios)
        for desafio in print_desafios:
            self.assertNotIn("input", desafio["codigo_defeituoso"])
            self.assertNotIn("if ", desafio["codigo_defeituoso"])

    def test_treino_misto_nao_pula_etapa(self):
        # Aluno na aula 1: treino so pode trazer print.
        fila = ESTRATEGIAS.montar_fila_mista(CATALOGO, {}, date(2027, 1, 1))
        self.assertTrue(fila)
        self.assertEqual({item["topico_id"] for item in fila}, {"print"})
        # Print dominado: proxima aula e comentarios, nada alem.
        progresso = {
            "print": MODELO.ProgressoTopico(
                "print", estado=MODELO.EstadoTopico.DOMINADO,
                proxima_revisao=date(2027, 2, 1),
            )
        }
        fila = ESTRATEGIAS.montar_fila_mista(CATALOGO, progresso, date(2027, 1, 1))
        self.assertLessEqual(
            {item["topico_id"] for item in fila}, {"print", "comentarios"})

    def test_feedback_assistido_ensina_forma(self):
        mensagem = BASE.mensagem_feedback("assistida", "saida", "Explicacao.")
        self.assertIn("Forma certa", mensagem)
        self.assertIn("sem aspas", mensagem)

    def test_regressoes_da_revisao_chatgpt(self):
        # Aula 9 sem for, 10 sem cobrar if, 17 sem break, 20 sem list().
        acumular = {e["id"]: e for e in CATALOGO["acumular"]["exercicios"]}
        self.assertNotIn("for", acumular["acumular_02"]["enunciado"])
        for e in CATALOGO["indentacao"]["exercicios"]:
            self.assertNotIn("if", e["enunciado"].lower().split())
        self.assertFalse(any(
            "break" in e["enunciado"] or e["resposta_esperada"] == "break"
            for e in CATALOGO["while"]["exercicios"]))
        self.assertTrue(any(
            e["resposta_esperada"] == "break"
            for e in CATALOGO["while_true_break"]["exercicios"]))
        self.assertNotIn("list(", json.dumps(CATALOGO["range"], ensure_ascii=False))
        for topico in ("continue", "else_no_laco"):
            self.assertIn("while_true_break", CATALOGO[topico]["pre_requisitos"])
        self.assertNotIn("secrets", json.dumps(CATALOGO["random"], ensure_ascii=False))
        texto52 = json.dumps(CATALOGO["datetime_time"], ensure_ascii=False)
        for proibido in ("Tkinter", "after", "sleep"):
            self.assertNotIn(proibido, texto52)
        texto54 = json.dumps(CATALOGO["morsa"], ensure_ascii=False)
        self.assertNotIn(".strip", texto54)
        self.assertNotIn(".lower", texto54)

    def test_textos_sem_assunto_futuro(self):
        # Explicacao da aula, explicacao do exercicio (feedback), dicas
        # geradas e stub tambem sao ensinamento: nada de assunto futuro.
        marcadores = {
            "break": "while_true_break", "continue": "continue",
            "list(": "listas", "secrets": "random", "tkinter": "tkinter",
            ".strip": "metodos_str", ".lower": "metodos_str",
            ".append": "metodos_list", "sorted(": "funcoes_nativas",
            "len(": "funcoes_nativas", ".add(": "metodos_set",
            ".get(": "metodos_dict", "sep=": "print",
        }
        for topico, dados in CATALOGO.items():
            textos = [dados["explicacao"], dados.get("serve", ""),
                      dados.get("como", ""), dados.get("erro_comum", "")]
            for exercicio in dados["exercicios"]:
                textos += [exercicio["explicacao"],
                           exercicio.get("stub", "")]
                textos += BASE.gerar_dicas(dados, exercicio)
                textos.append(BASE.mensagem_feedback(
                    "errada", exercicio["tipo_resposta"],
                    exercicio["explicacao"]))
            for texto in textos:
                baixo = texto.lower()
                for marcador, assunto in marcadores.items():
                    if marcador in baixo:
                        self.assertLessEqual(
                            ORDEM.index(assunto), ORDEM.index(topico),
                            f"{topico}: texto usa {marcador} de {assunto}: {texto[:80]}",
                        )

    def test_stub_sem_assunto_futuro(self):
        for topico, dados in CATALOGO.items():
            permitidos = set(ORDEM[:ORDEM.index(topico) + 1])
            for exercicio in dados["exercicios"]:
                stub = exercicio.get("stub", "")
                usados = assuntos_usados(stub)
                futuros = {u for u in usados
                           if u in CATALOGO and u not in permitidos}
                self.assertEqual(
                    futuros, set(),
                    f"{exercicio['id']}: stub usa {futuros}")


if __name__ == "__main__":
    unittest.main()
