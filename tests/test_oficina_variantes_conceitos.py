"""Variante automatica nao libera conceito ainda nao dominado."""
import ast
import importlib
import json
import unittest
from pathlib import Path

O = importlib.import_module("01_sistema.aprendizado.oficina")
C = importlib.import_module("01_sistema.aprendizado.oficina_conceitos")
CATALOGO = json.loads(
    (Path(__file__).resolve().parents[1]
     / "02_estudo" / "manual_python" / "comandos.json").read_text(encoding="utf-8")
)

# Exemplo com input + mutacao reproduzivel, um conceito extra por caso.
CASOS = {
    "import": "import math\nvalor = int(input())\nif valor >= 1:\n    print(math.sqrt(valor))\nelse:\n    print(0)",
    "listas": "valores = [int(input())]\nif valores[0] >= 1:\n    print('sim')\nelse:\n    print('nao')",
    "dicionarios": "dados = {'valor': int(input())}\nif dados['valor'] >= 1:\n    print('sim')\nelse:\n    print('nao')",
    "metodos_str": "texto = input().strip()\nif len(texto) >= 1:\n    print(texto.upper())\nelse:\n    print('vazio')",
    "match_case": "valor = int(input())\nmatch valor:\n    case 0:\n        print('zero')\n    case _:\n        if valor >= 1:\n            print('outro')\n        else:\n            print('negativo')",
    "try_except": "try:\n    valor = int(input())\nexcept ValueError:\n    valor = 0\nif valor >= 1:\n    print('sim')\nelse:\n    print('nao')",
    "morsa": "if (valor := int(input())) >= 1:\n    print('sim')\nelse:\n    print('nao')",
    "compreensao": "valores = [int(input()) for _ in range(1)]\nif valores[0] >= 1:\n    print('sim')\nelse:\n    print('nao')",
    "lambda": "dobro = lambda numero: numero * 2\nvalor = int(input())\nif dobro(valor) >= 2:\n    print('sim')\nelse:\n    print('nao')",
    "classes_objetos": "class Caixa:\n    def __init__(self, valor):\n        self.valor = valor\ncaixa = Caixa(int(input()))\nif caixa.valor >= 1:\n    print('sim')\nelse:\n    print('nao')",
}


class TestVariantesConceitos(unittest.TestCase):
    def test_detector_cobre_conceitos(self):
        extras = {
            "open_with": "with open('a.txt') as arquivo:\n    print(arquivo.read())",
            "tuplas": "par = (1, 2)\nprint(par)",
            "conjuntos": "valores = {1, 2}\nprint(valores)",
            "ternario": "print('sim' if True else 'nao')",
            "continue": "for numero in range(3):\n    continue",
            "raise_assert": "assert True",
            "escopo": "total = 0\ndef somar():\n    global total",
            "enumerate_zip": "print(list(enumerate([1])))",
            "json_arquivos": "import json\nprint(json.dumps({}))",
            "expressoes_regulares": "import re\nprint(re.search('a', 'a'))",
            "datetime_time": "import datetime\nprint(datetime.date.today())",
            "random": "import random\nprint(random.randint(1, 2))",
            "metodos_dict": "dados = {}\nprint(dados.get('x'))",
            "metodos_list": "valores = []\nvalores.append(1)",
            "metodos_set": "valores = {1}\nprint(valores.union({2}))",
            "indice_fatia": "texto = 'abc'\nprint(texto[0:2])",
            "in_is": "print('a' in 'abc')",
            "and_or_not": "print(True and not False)",
            "while_true_break": "while True:\n    break",
            "else_no_laco": "for numero in range(1):\n    pass\nelse:\n    print('fim')",
            "def_return": "def dobro(valor):\n    return valor * 2",
            "parametros": "def soma(a, b=1, *resto, **extras):\n    return a + b",
            "funcoes_nativas": "print(len([1]))",
            "fstring": "nome = 'Ana'\nprint(f'Oi {nome}')",
            "acumular": "total = 0\ntotal += 1",
            "comentarios": "# oi\nprint('oi')",
        }
        for conceito, codigo in extras.items():
            with self.subTest(conceito=conceito):
                detectados = C.detectar_conceitos(ast.parse(codigo), codigo)
                self.assertIsNotNone(detectados)
                self.assertIn(conceito, detectados)

    def test_desconhecido_falha_fechado(self):
        for codigo in ("import os\nprint(os.getcwd())",
                       "print(eval('1'))",
                       "valor = objeto.metodo_inventado()"):
            with self.subTest(codigo=codigo):
                self.assertIsNone(
                    C.detectar_conceitos(ast.parse(codigo), codigo))

    def test_variante_bloqueada_sem_dominio_e_liberada_com(self):
        for conceito, codigo in CASOS.items():
            with self.subTest(conceito=conceito):
                catalogo = {"if_elif_else": {"exemplo_comentado": codigo}}
                sem = O.gerar_variantes_do_catalogo(
                    catalogo, "if_elif_else", progressos=set())
                self.assertEqual(sem, ())
                com = O.gerar_variantes_do_catalogo(
                    catalogo, "if_elif_else", progressos=set(CATALOGO))
                self.assertTrue(com, conceito)
                for variante in com:
                    self.assertIn(conceito, variante["requer"])
                    self.assertTrue(O.validar_desafio(variante))

    def test_catalogo_real_requer_dentro_do_dominio(self):
        for topico_id in CATALOGO:
            variantes = O.gerar_variantes_do_catalogo(
                CATALOGO, topico_id, progressos=set())
            for variante in variantes:
                self.assertLessEqual(
                    set(variante["requer"]), {topico_id},
                    f"{topico_id}: {variante['requer']}")


if __name__ == "__main__":
    unittest.main()
