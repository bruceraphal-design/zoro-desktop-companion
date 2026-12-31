"""Protege a inicialização contra registros e escritas automáticas não autorizadas."""
import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ROBO = ROOT / "robo.py"


def _escopo_de_modulo(nos):
    """Percorre código de inicialização, sem entrar em funções ou classes."""
    for no in nos:
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        yield no
        for filho in ast.iter_child_nodes(no):
            yield from _escopo_de_modulo([filho])


def _chamadas_iniciar_windows_no_modulo(codigo):
    arvore = ast.parse(codigo)
    chamadas = [
        no for no in _escopo_de_modulo(arvore.body)
        if isinstance(no, ast.Call)
    ]
    return [
        no for no in chamadas
        if isinstance(no.func, ast.Name) and no.func.id == "iniciar_windows"
    ]


def _agendamentos_startup_no_modulo(codigo):
    arvore = ast.parse(codigo)
    chamadas = [
        no for no in _escopo_de_modulo(arvore.body)
        if isinstance(no, ast.Call)
    ]
    agendamentos = []
    for chamada in chamadas:
        if not (
            isinstance(chamada.func, ast.Attribute)
            and chamada.func.attr == "after"
        ):
            continue
        for argumento in chamada.args:
            if isinstance(argumento, ast.Name) and argumento.id == "iniciar_windows":
                agendamentos.append(chamada)
                break
            if any(
                isinstance(no, ast.Call)
                and isinstance(no.func, ast.Name)
                and no.func.id == "iniciar_windows"
                for no in ast.walk(argumento)
            ):
                agendamentos.append(chamada)
                break
    return agendamentos


class TestPoliticaInicializacaoWindows(unittest.TestCase):
    def test_nao_registra_startup_durante_importacao(self):
        codigo = ROBO.read_text(encoding="utf-8")
        self.assertEqual(_chamadas_iniciar_windows_no_modulo(codigo), [])
        self.assertEqual(_agendamentos_startup_no_modulo(codigo), [])

    def test_nao_cria_arquivo_de_dependencias_durante_inicializacao(self):
        arvore = ast.parse(ROBO.read_text(encoding="utf-8"))
        referencias = [
            no for no in _escopo_de_modulo(arvore.body)
            if isinstance(no, ast.Constant)
            and no.value == "requirements.txt"
        ]
        self.assertEqual(referencias, [])

    def test_arquivo_de_dependencias_tem_uma_dependencia_por_linha(self):
        linhas = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(
            linhas,
            ["Pillow>=10.0,<13.0", "requests>=2.31,<3.0"],
        )

    def test_detecta_agendamento_direto(self):
        codigo = (
            "def iniciar_windows(): pass\n"
            "janela.after(900, iniciar_windows)"
        )
        self.assertTrue(_agendamentos_startup_no_modulo(codigo))

    def test_detecta_agendamento_por_lambda(self):
        codigo = (
            "def iniciar_windows(): pass\n"
            "janela.after(900, lambda: iniciar_windows())"
        )
        self.assertTrue(_agendamentos_startup_no_modulo(codigo))


if __name__ == "__main__":
    unittest.main()
