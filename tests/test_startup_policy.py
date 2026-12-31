"""Garante que o Zoro não se registre no Startup sem ação explícita."""
import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ROBO = ROOT / "robo.py"


def _escopo_de_modulo(nos):
    """Percorre instruções executáveis no escopo do módulo, sem entrar em funções/classes."""
    for no in nos:
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        yield no
        for filho in ast.iter_child_nodes(no):
            yield from _escopo_de_modulo([filho])


class TestPoliticaInicializacaoWindows(unittest.TestCase):
    def test_nao_agenda_registro_automatico_no_startup(self):
        arvore = ast.parse(ROBO.read_text(encoding="utf-8"))
        chamadas = [
            no for no in _escopo_de_modulo(arvore.body)
            if isinstance(no, ast.Call)
        ]

        chamadas_diretas = [
            no for no in chamadas
            if isinstance(no.func, ast.Name) and no.func.id == "iniciar_windows"
        ]
        chamadas_agendadas = [
            no for no in chamadas
            if isinstance(no.func, ast.Attribute)
            and no.func.attr == "after"
            and any(
                isinstance(argumento, ast.Name)
                and argumento.id == "iniciar_windows"
                for argumento in no.args
            )
        ]

        self.assertEqual(chamadas_diretas, [])
        self.assertEqual(chamadas_agendadas, [])


if __name__ == "__main__":
    unittest.main()
