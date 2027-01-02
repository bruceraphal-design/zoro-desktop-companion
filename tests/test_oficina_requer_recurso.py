"""Bloqueadores da auditoria: requer x progresso real e recurso real.

1. A selecao da Oficina valida ``requer`` contra o progresso real do
   aluno: requisito nao dominado nao e presumido pela arvore de
   pre-requisitos nem substituido por desafio generico.
2. Modelo de pratica real exercita o recurso da habilidade (AST);
   simulacao so git/venv/tkinter, marcada e sem avaliacao pratica.
"""
import importlib
import json
import unittest
from pathlib import Path

O = importlib.import_module("01_sistema.aprendizado.oficina")
CATALOGO = json.loads(
    (Path(__file__).resolve().parents[1]
     / "02_estudo" / "manual_python" / "comandos.json").read_text(encoding="utf-8")
)
TODOS = set(CATALOGO)


class TestSelecaoPorProgressoReal(unittest.TestCase):
    def test_contas_sem_input_conversao_nao_entrega_modelo_que_exige(self):
        # Contas nao tem input/conversao na arvore de pre-requisitos;
        # sem dominar os dois, o modelo que os usa nao pode aparecer.
        dominados = {"print", "variaveis", "tipos"}
        desafios = O.construir_desafios(
            CATALOGO, "contas", progressos=dominados)
        habilidades = {item["habilidade_id"] for item in desafios}
        self.assertNotIn("depuracao_contas_divisor_real", habilidades)
        self.assertIn("depuracao_contas_pacotes_resto", habilidades)
        for desafio in desafios:
            self.assertTrue(
                set(desafio["requer"]) - {"contas"} <= dominados)
        # Dominando input e conversao, os dois modelos aparecem.
        completos = O.construir_desafios(
            CATALOGO, "contas",
            progressos=dominados | {"input", "conversao"})
        self.assertEqual(len(completos), 2)

    def test_morsa_sem_while_true_break_entrega_os_dois_reais(self):
        dominados = {"print", "variaveis", "input", "comparacoes", "while"}
        self.assertNotIn("while_true_break", dominados)
        desafios = O.construir_desafios(
            CATALOGO, "morsa", progressos=dominados)
        self.assertEqual(len(desafios), 2)
        for desafio in desafios:
            self.assertIn(":=", desafio["codigo_referencia"])
            self.assertNotIn("break", desafio["codigo_referencia"])
            self.assertNotIn("while_true_break", desafio["requer"])
            self.assertTrue(O.validar_desafio(desafio))

    def test_sem_progresso_nada_e_presumido(self):
        # Sem informacao de progresso, so modelo que usa apenas a
        # propria aula pode ser entregue.
        for topico_id in CATALOGO:
            for desafio in O.construir_desafios(CATALOGO, topico_id):
                self.assertLessEqual(set(desafio["requer"]), {topico_id})

    def test_reforco_exige_topico_avaliado_dominado(self):
        sem_dominio = O.construir_desafios(
            CATALOGO, "if_elif_else", reforco=True, progressos=set())
        self.assertEqual(sem_dominio, ())
        com_dominio = O.construir_desafios(
            CATALOGO, "if_elif_else", reforco=True, progressos=TODOS)
        self.assertTrue(com_dominio)
        self.assertTrue(all(item["modo"] == "reforco"
                            for item in com_dominio))

    def test_progresso_aceita_mapa_de_estados(self):
        progressos = {
            topico: {"estado": "dominado"}
            for topico in ("print", "variaveis", "tipos", "input", "conversao")
        }
        progressos["input"] = {"estado": "praticando"}
        desafios = O.construir_desafios(
            CATALOGO, "contas", progressos=progressos)
        self.assertNotIn(
            "depuracao_contas_divisor_real",
            {item["habilidade_id"] for item in desafios})


class TestRecursoReal(unittest.TestCase):
    def test_118_modelos_exercitam_o_recurso_ou_sao_simulacao_marcada(self):
        total = 0
        simulacoes = set()
        for topico_id in CATALOGO:
            desafios = O.construir_desafios(
                CATALOGO, topico_id, progressos=TODOS)
            self.assertEqual(len(desafios), 2, topico_id)
            for desafio in desafios:
                total += 1
                if desafio["natureza"] == "analise_simulacao":
                    simulacoes.add(topico_id)
                    self.assertFalse(desafio["avaliacao_pratica"])
                    self.assertTrue(desafio["objetivo"].startswith(
                        "Análise de simulação:"))
                else:
                    self.assertTrue(desafio["avaliacao_pratica"])
                    self.assertTrue(
                        O.codigo_exercita_recurso(
                            desafio, desafio["codigo_referencia"]),
                        desafio["habilidade_id"])
                self.assertTrue(O.validar_desafio(desafio))
        self.assertEqual(total, 118)
        # Lista fechada: nenhum modelo novo vira simulacao em silencio.
        self.assertEqual(simulacoes, {"git_github", "venv_pip", "tkinter"})

    def test_imprimir_saida_esperada_sem_recurso_nao_aprova(self):
        for topico_id in ("morsa", "math", "random", "datetime_time",
                          "match_case", "try_except", "lambda", "import",
                          "open_with", "json_arquivos", "classes_objetos",
                          "tipos", "metodos_set"):
            for desafio in O.construir_desafios(
                    CATALOGO, topico_id, progressos=TODOS):
                falso = "print(%r)" % (
                    desafio["testes_visiveis"][0]["saida_esperada"],)
                resultado = O.testar_conserto(desafio, falso)
                self.assertFalse(resultado["correto"],
                                 desafio["habilidade_id"])
                self.assertEqual(
                    resultado["erro"]["nome"], "Recurso da aula não usado")

    def test_recurso_citado_em_comentario_nao_conta(self):
        desafio = O.construir_desafios(
            CATALOGO, "morsa", progressos=TODOS)[0]
        codigo = ("# while (servico := input()) != 'fim'\n"
                  "print('pronto')")
        self.assertFalse(O.codigo_exercita_recurso(desafio, codigo))

    def test_executor_real_com_seguranca(self):
        casos_ok = [
            "import math\nprint(math.ceil(1.2))",
            "import random\nrandom.seed(6)\nprint(random.randint(1, 6))",
            "from datetime import date\nprint(date(2027, 1, 1).strftime('%d/%m/%Y'))",
            "import re\nprint(bool(re.fullmatch(r'\\d+', '123')))",
            "while (nome := input()) != 'fim':\n    print(nome)",
            "class Pet:\n    def __init__(self, nome):\n        self.nome = nome\nprint(Pet('Rex').nome)",
            "with open('agenda.txt', 'w') as a:\n    a.write('banho')\n"
            "with open('agenda.txt') as a:\n    print(a.read())",
            "import json\nprint(json.loads('{\"a\": 1}')['a'])",
            "from precos import calcular_total\nprint(calcular_total(40, 5))",
            "print(type('18'))",
        ]
        for codigo in casos_ok:
            with self.subTest(codigo=codigo):
                resultado = O.executar_codigo_isolado(codigo, ["Rex", "fim"])
                self.assertTrue(resultado.ok, resultado.erro)
        for codigo in ("import os", "import time", "import subprocess",
                       "print(type('x', (), {}))", "x = ().__class__"):
            with self.subTest(codigo=codigo):
                with self.assertRaises(
                        (O.CodigoDesafioInvalido, SyntaxError)):
                    O.executar_codigo_isolado(codigo)
        fuga = O.executar_codigo_isolado(
            "with open('../fora.txt', 'w') as a:\n    a.write('x')")
        self.assertFalse(fuga.ok)
        self.assertIn("PermissionError", fuga.erro)


if __name__ == "__main__":
    unittest.main()


class TestVariantesRespeitamProgresso(unittest.TestCase):
    """Variante automatica nao contorna o progresso (auditoria fd1bf4f).

    Cada exemplo usa input + comparacao >= (mutavel) e um recurso
    extra; sem o topico desse recurso dominado, nenhuma variante pode
    ser gerada. Com tudo dominado, a variante aparece.
    """

    CASOS = {
        "math": (
            "import math\nvalor = int(input())\n"
            "if valor >= 1:\n    print(math.sqrt(valor))\n"
            "else:\n    print(0)"),
        "metodos_str": (
            "texto = input().strip()\nvalor = len(texto)\n"
            "if valor >= 1:\n    print(texto)\nelse:\n    print('vazio')"),
        "listas": (
            "valores = [10, 20]\ndados = {'a': 1}\n"
            "valor = int(input())\n"
            "if valor >= 1:\n    print(valores[0] + dados['a'])\n"
            "else:\n    print(0)"),
        "dicionarios": (
            "dados = {'a': 1}\nvalor = int(input())\n"
            "if valor >= 1:\n    print(dados['a'])\nelse:\n    print(0)"),
        "def_return": (
            "def dobro(numero):\n    return numero * 2\n"
            "valor = int(input())\n"
            "if valor >= 1:\n    print(dobro(valor))\n"
            "else:\n    print(0)"),
        "classes_objetos": (
            "class Saudacao:\n    def mensagem(self):\n"
            "        return 'oi'\n"
            "valor = int(input())\n"
            "if valor >= 1:\n    print(Saudacao().mensagem())\n"
            "else:\n    print(0)"),
        "match_case": (
            "valor = int(input())\n"
            "match valor:\n    case 1:\n        print('um')\n"
            "    case _:\n        print('outro')\n"
            "if valor >= 1:\n    print('positivo')\n"
            "else:\n    print('zero')"),
        "try_except": (
            "try:\n    valor = int(input())\n"
            "except ValueError:\n    valor = 0\n"
            "if valor >= 1:\n    print(valor)\nelse:\n    print(0)"),
        "open_with": (
            "with open('dados.txt', 'w') as arquivo:\n"
            "    arquivo.write('oi')\n"
            "valor = int(input())\n"
            "if valor >= 1:\n    print(valor)\nelse:\n    print(0)"),
        "morsa": (
            "if (valor := int(input())) >= 1:\n    print(valor)\n"
            "else:\n    print(0)"),
        "lambda": (
            "dobro = lambda numero: numero * 2\n"
            "valor = int(input())\n"
            "if valor >= 1:\n    print(dobro(valor))\n"
            "else:\n    print(0)"),
        "compreensao": (
            "dobros = [numero * 2 for numero in range(3)]\n"
            "valor = int(input())\n"
            "if valor >= 1:\n    print(dobros)\nelse:\n    print(0)"),
        "in_is": (
            "valor = int(input())\n"
            "if valor >= 1 and valor in [1, 2]:\n    print('dentro')\n"
            "else:\n    print('fora')"),
    }

    def _variantes(self, codigo, dominados):
        catalogo = {"if_elif_else": {"exemplo_comentado": codigo}}
        return O.gerar_variantes_do_catalogo(
            catalogo, "if_elif_else", progressos=dominados)

    def test_recurso_nao_dominado_bloqueia_variante(self):
        for topico, codigo in self.CASOS.items():
            with self.subTest(topico=topico):
                self.assertEqual(
                    self._variantes(codigo, TODOS - {topico}), ())
                self.assertTrue(self._variantes(codigo, TODOS))

    def test_sem_progresso_nenhuma_variante_e_presumida(self):
        codigo = self.CASOS["math"]
        catalogo = {"if_elif_else": {"exemplo_comentado": codigo}}
        self.assertEqual(
            O.gerar_variantes_do_catalogo(catalogo, "if_elif_else"), ())

    def test_recurso_sem_topico_falha_fechado(self):
        # del nao tem topico na trilha: mesmo com tudo dominado, a
        # variante nao e gerada em vez de presumir o recurso.
        codigo = (
            "valores = [1, 2]\ndel valores[0]\n"
            "valor = int(input())\n"
            "if valor >= 1:\n    print(valores)\nelse:\n    print(0)")
        self.assertEqual(self._variantes(codigo, TODOS), ())
