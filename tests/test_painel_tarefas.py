"""Testes da interface do painel com toolkit Tk falso."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PainelTarefas = importlib.import_module("01_sistema.painel_tarefas").PainelTarefas
ROOT = Path(__file__).resolve().parents[1]


class TclErrorFake(Exception):
    pass


class WidgetFake:
    def __init__(self, tipo, master=None, **kwargs):
        self.tipo = tipo
        self.master = master
        self.kwargs = kwargs
        self.bindings = {}
        self.protocolos = {}
        self.agendamentos = []
        self.configuracoes = {}
        self.pacotes = []
        self.destruido = False
        self.rolagens = []
        self.itens = []
        self.geometria = None
        self.titulo = None
        self.minimo = None

    def pack(self, **kwargs):
        self.pacotes.append(kwargs)

    def place(self, **kwargs):
        self.posicao = kwargs

    def bind(self, sequencia, callback):
        self.bindings[sequencia] = callback

    def configure(self, **kwargs):
        self.configuracoes.update(kwargs)

    def title(self, valor):
        self.titulo = valor

    def geometry(self, valor):
        self.geometria = valor

    def minsize(self, largura, altura):
        self.minimo = (largura, altura)

    def attributes(self, *args):
        self.atributos = args

    def protocol(self, nome, callback):
        self.protocolos[nome] = callback

    def after(self, milissegundos, callback):
        self.agendamentos.append((milissegundos, callback))

    def destroy(self):
        self.destruido = True

    def winfo_exists(self):
        return not self.destruido

    def bbox(self, _alvo):
        return (0, 0, 400, 800)

    def create_window(self, *args, **kwargs):
        self.itens.append((args, kwargs))
        return "janela-conteudo"

    def itemconfigure(self, *args, **kwargs):
        self.configuracoes["item"] = (args, kwargs)

    def set(self, *args):
        self.intervalo = args

    def yview(self, *args):
        return args

    def yview_scroll(self, quantidade, unidade):
        self.rolagens.append((quantidade, unidade))


class ToolkitFake:
    TclError = TclErrorFake

    def __init__(self):
        self.widgets = []

    def _criar(self, tipo, master=None, **kwargs):
        widget = WidgetFake(tipo, master, **kwargs)
        self.widgets.append(widget)
        return widget

    def Toplevel(self, master):
        return self._criar("Toplevel", master)

    def Frame(self, master, **kwargs):
        return self._criar("Frame", master, **kwargs)

    def Label(self, master, **kwargs):
        return self._criar("Label", master, **kwargs)

    def Button(self, master, **kwargs):
        return self._criar("Button", master, **kwargs)

    def Canvas(self, master, **kwargs):
        return self._criar("Canvas", master, **kwargs)

    def Scrollbar(self, master, **kwargs):
        return self._criar("Scrollbar", master, **kwargs)


class ParentFake:
    def __init__(self):
        self.agendamentos = []

    def after(self, milissegundos, callback):
        self.agendamentos.append((milissegundos, callback))


class MessageboxFake:
    def __init__(self):
        self.erros = []

    def showerror(self, titulo, mensagem):
        self.erros.append((titulo, mensagem))


class TestPainelTarefas(unittest.TestCase):
    def criar_painel(self, abrir_colaborador=None):
        toolkit = ToolkitFake()
        parent = ParentFake()
        acoes = {"aulas": lambda: None, "conversar": lambda: None}
        painel = PainelTarefas(
            parent,
            acoes,
            tk_module=toolkit,
            abrir_colaborador=abrir_colaborador,
        )
        return painel, toolkit, parent

    def localizar_botao(self, toolkit, texto):
        return next(
            widget for widget in toolkit.widgets
            if widget.tipo == "Button" and texto in str(widget.kwargs.get("text", ""))
        )

    def test_monta_janela_e_componentes_principais(self):
        painel, toolkit, _ = self.criar_painel()

        self.assertEqual(painel.janela.titulo, "Zoro | Central de tarefas")
        self.assertEqual(painel.janela.geometria, "420x600")
        self.assertEqual(painel.janela.minimo, (360, 440))
        self.assertEqual(painel.janela.atributos, ("-topmost", True))
        self.assertIn("WM_DELETE_WINDOW", painel.janela.protocolos)
        self.assertIn("<Escape>", painel.janela.bindings)
        self.assertTrue(any(w.tipo == "Canvas" for w in toolkit.widgets))
        self.assertTrue(any(w.tipo == "Scrollbar" for w in toolkit.widgets))
        textos = {
            w.kwargs.get("text") for w in toolkit.widgets if w.tipo == "Button"
        }
        self.assertTrue(any("Começar jornada de aprendizagem" in str(x) for x in textos))
        self.assertTrue(any("Abrir Agente Colaborador" in str(x) for x in textos))
        self.assertNotIn("Descansar", textos)

    def test_botao_fecha_painel_e_agenda_acao(self):
        chamadas = []
        toolkit = ToolkitFake()
        parent = ParentFake()
        painel = PainelTarefas(
            parent,
            {"aulas": lambda: chamadas.append("aulas")},
            tk_module=toolkit,
        )
        botao = self.localizar_botao(toolkit, "Começar jornada de aprendizagem")

        botao.kwargs["command"]()

        self.assertTrue(painel.janela.destruido)
        self.assertEqual(parent.agendamentos[0][0], 100)
        parent.agendamentos[0][1]()
        self.assertEqual(chamadas, ["aulas"])

    def test_botao_colaborador_agenda_callback_injetado(self):
        chamadas = []
        painel, toolkit, parent = self.criar_painel(
            abrir_colaborador=lambda janela: chamadas.append(janela)
        )
        botao = self.localizar_botao(toolkit, "Abrir Agente Colaborador")

        botao.kwargs["command"]()
        parent.agendamentos[0][1]()

        self.assertTrue(painel.janela.destruido)
        self.assertEqual(chamadas, [parent])

    def test_rolagem_mouse_suporta_roda_e_botoes_linux(self):
        painel, _, _ = self.criar_painel()

        painel._rolar_mouse(type("Evento", (), {"delta": 120, "num": None})())
        painel._rolar_mouse(type("Evento", (), {"delta": 0, "num": 4})())
        painel._rolar_mouse(type("Evento", (), {"delta": 0, "num": 5})())

        self.assertEqual(
            painel.area.rolagens,
            [(-1, "units"), (-1, "units"), (1, "units")],
        )

    def test_timer_ajusta_area_de_rolagem(self):
        painel, _, _ = self.criar_painel()

        painel.janela.agendamentos[0][1]()

        self.assertEqual(
            painel.area.configuracoes["scrollregion"],
            (0, 0, 400, 800),
        )

    def test_fechar_por_escape_e_protocolo_destroi_janela(self):
        painel, _, _ = self.criar_painel()

        painel.janela.bindings["<Escape>"](None)

        self.assertTrue(painel.janela.destruido)

    def test_importacao_nao_carrega_tkinter_ou_pillow(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.painel_tarefas'); "
                "assert 'tkinter' not in sys.modules; "
                "assert 'PIL' not in sys.modules; "
                "assert list(Path.cwd().iterdir()) == []"
            )
            resultado = subprocess.run(
                [sys.executable, "-c", codigo],
                cwd=diretorio,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(
                resultado.returncode,
                0,
                msg=f"stdout: {resultado.stdout}\\nstderr: {resultado.stderr}",
            )
            self.assertEqual(resultado.stdout, "")
            self.assertEqual(resultado.stderr, "")


if __name__ == "__main__":
    unittest.main()
