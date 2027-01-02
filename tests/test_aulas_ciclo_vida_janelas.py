"""Regressões do ciclo de vida das janelas secundárias da sala de aulas."""
import ast
import importlib
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
AULAS = importlib.import_module("01_sistema.aulas").JanelaAulas


class JanelaFake:
    def __init__(self, existe=True):
        self.existe = existe
        self.chamadas = []
        self.bindings = {}

    def winfo_exists(self):
        return self.existe

    def deiconify(self):
        self.chamadas.append("deiconify")

    def lift(self):
        self.chamadas.append("lift")

    def focus_force(self):
        self.chamadas.append("focus_force")

    def bind(self, evento, callback, add=None):
        self.bindings[evento] = callback

    def destroy(self):
        self.chamadas.append("destroy")
        self.existe = False


class TestCicloVidaJanelas(unittest.TestCase):
    def test_janela_existente_e_levantada_em_vez_de_duplicada(self):
        sala = object.__new__(AULAS)
        janela = JanelaFake()
        sala._janelas_filhas = {"mapa": janela}

        resultado = sala._janela_filha_existente("mapa")

        self.assertIs(resultado, janela)
        self.assertEqual(
            janela.chamadas, ["deiconify", "lift", "focus_force"]
        )
        self.assertEqual(len(sala._janelas_filhas), 1)

    def test_registro_e_fechamento_limpam_apenas_a_janela_correta(self):
        sala = object.__new__(AULAS)
        sala._janelas_filhas = {}
        janela = JanelaFake()
        sala._registrar_janela_filha("busca", janela)
        callback = janela.bindings["<Destroy>"]

        callback(SimpleNamespace(widget=object()))
        self.assertIs(sala._janelas_filhas["busca"], janela)

        callback(SimpleNamespace(widget=janela))
        self.assertNotIn("busca", sala._janelas_filhas)

        sala._janelas_filhas["mapa"] = janela
        sala._fechar_janela_filha("mapa")
        self.assertIn("destroy", janela.chamadas)
        self.assertNotIn("mapa", sala._janelas_filhas)

    def test_toda_janela_secundaria_tem_guarda_e_registro(self):
        arquivos = sorted((ROOT / "01_sistema").glob("aulas_*.py"))
        encontrados = []
        for caminho in arquivos:
            arvore = ast.parse(caminho.read_text(encoding="utf-8"))
            for classe in (no for no in arvore.body if isinstance(no, ast.ClassDef)):
                for metodo in (
                    no for no in classe.body if isinstance(no, ast.FunctionDef)
                ):
                    if metodo.name == "_montar":
                        # _montar cria a janela principal, não uma janela filha.
                        continue
                    chamadas = [
                        no for no in ast.walk(metodo)
                        if isinstance(no, ast.Call)
                    ]
                    criacoes = [
                        no for no in chamadas
                        if isinstance(no.func, ast.Attribute)
                        and isinstance(no.func.value, ast.Name)
                        and no.func.value.id == "tk"
                        and no.func.attr == "Toplevel"
                    ]
                    for criacao in criacoes:
                        linha = criacao.lineno
                        tem_guarda = any(
                            isinstance(no.func, ast.Attribute)
                            and no.func.attr in (
                                "_janela_filha_existente", "_fechar_janela_filha"
                            )
                            and no.lineno < linha
                            for no in chamadas
                        )
                        tem_registro = any(
                            isinstance(no.func, ast.Attribute)
                            and no.func.attr == "_registrar_janela_filha"
                            and no.lineno > linha
                            for no in chamadas
                        )
                        encontrados.append(f"{caminho.name}:{metodo.name}")
                        self.assertTrue(tem_guarda, encontrados[-1] + " sem guarda")
                        self.assertTrue(tem_registro, encontrados[-1] + " sem registro")
        self.assertGreaterEqual(len(encontrados), 7)


if __name__ == "__main__":
    unittest.main()
