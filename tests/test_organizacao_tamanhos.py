"""Trava de organizacao: modulo/classe grande nao volta sem justificativa.

Limites da subetapa 2.11: modulo ate 600 linhas, classe ate 400.
Excecao so com entrada justificada em PERMITIDOS abaixo.
"""
import ast
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
LIMITE_MODULO = 600
LIMITE_CLASSE = 400

# caminho relativo -> justificativa registrada
PERMITIDOS = {}


class TestTamanhos(unittest.TestCase):
    def test_modulos_e_classes_dentro_do_limite(self):
        problemas = []
        for caminho in sorted((RAIZ / "01_sistema").rglob("*.py")):
            if "__pycache__" in caminho.parts:
                continue
            relativo = caminho.relative_to(RAIZ).as_posix()
            if relativo in PERMITIDOS:
                continue
            texto = caminho.read_text(encoding="utf-8")
            linhas = len(texto.splitlines())
            if linhas > LIMITE_MODULO:
                problemas.append(f"{relativo}: {linhas} linhas > {LIMITE_MODULO}")
            for no in ast.walk(ast.parse(texto)):
                if isinstance(no, ast.ClassDef):
                    tamanho = no.end_lineno - no.lineno + 1
                    if tamanho > LIMITE_CLASSE:
                        problemas.append(
                            f"{relativo}:{no.name} {tamanho} linhas > {LIMITE_CLASSE}"
                        )
        self.assertEqual(problemas, [])


if __name__ == "__main__":
    unittest.main()
