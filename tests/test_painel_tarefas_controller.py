"""Testes do controlador do painel sem abrir uma janela Tk real."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ControladorPainelTarefas = importlib.import_module(
    "01_sistema.painel_tarefas_controller"
).ControladorPainelTarefas
ROOT = Path(__file__).resolve().parents[1]


class TclErrorFake(Exception):
    pass


class JanelaPainelFake:
    def __init__(self):
        self.existe = True
        self.erro = None
        self.restauracoes = 0
        self.elevacoes = 0
        self.focos = 0

    def winfo_exists(self):
        if self.erro:
            raise self.erro
        return self.existe

    def deiconify(self):
        self.restauracoes += 1

    def lift(self):
        self.elevacoes += 1

    def focus_force(self):
        self.focos += 1


class PainelFake:
    def __init__(self, parent, acoes):
        self.parent = parent
        self.acoes = acoes
        self.janela = JanelaPainelFake()


class PersonagemFake:
    def __init__(self):
        self.direcao = 1
        self.pulos = []

    def pular(self, *args):
        self.pulos.append(args)


class FilaFake:
    def __init__(self):
        self.mensagens = []

    def put(self, mensagem):
        self.mensagens.append(mensagem)


class TestControladorPainelTarefas(unittest.TestCase):
    def criar_controlador(self, fabrica=None):
        chamadas = {
            "conversa": [],
            "aulas": [],
            "acao": [],
            "pausar": [],
            "ocultar": [],
            "sair": [],
            "falas": [],
            "logs": [],
        }
        parent = object()
        personagem = PersonagemFake()
        fila = FilaFake()
        if fabrica is None:
            fabrica = PainelFake

        controlador = ControladorPainelTarefas(
            parent,
            personagem,
            lambda: chamadas["conversa"].append(True),
            lambda: chamadas["aulas"].append(True),
            fila,
            lambda *args: chamadas["acao"].append(args),
            lambda: chamadas["pausar"].append(True),
            lambda: chamadas["ocultar"].append(True),
            lambda: chamadas["sair"].append(True),
            lambda opcoes: opcoes[-1],
            lambda *args: chamadas["falas"].append(args),
            TclErrorFake,
            fabrica,
            lambda *args: chamadas["logs"].append(args),
        )
        return controlador, chamadas, personagem, fila, parent

    def test_abrir_cria_painel_com_todas_as_acoes(self):
        controlador, _, _, _, parent = self.criar_controlador()

        painel = controlador.abrir()

        self.assertIsInstance(painel, PainelFake)
        self.assertIs(painel.parent, parent)
        self.assertEqual(
            set(painel.acoes),
            {
                "conversar", "aulas", "notas", "flashcards", "caminhar",
                "correr", "pular", "treinar", "espada", "descansar",
                "pausar", "ocultar", "sair",
            },
        )

    def test_abrir_painel_existente_apenas_restaurar_e_focar(self):
        controlador, _, _, _, _ = self.criar_controlador()
        primeiro = controlador.abrir()

        segundo = controlador.abrir()

        self.assertIs(segundo, primeiro)
        self.assertEqual(primeiro.janela.restauracoes, 1)
        self.assertEqual(primeiro.janela.elevacoes, 1)
        self.assertEqual(primeiro.janela.focos, 1)

    def test_painel_fechado_e_substituido(self):
        controlador, _, _, _, _ = self.criar_controlador()
        primeiro = controlador.abrir()
        primeiro.janela.existe = False

        segundo = controlador.abrir()

        self.assertIsNot(segundo, primeiro)
        self.assertIs(controlador.painel, segundo)

    def test_erro_de_widget_existente_permite_criar_novo_painel(self):
        controlador, _, _, _, _ = self.criar_controlador()
        primeiro = controlador.abrir()
        primeiro.janela.erro = TclErrorFake("janela destruida")

        segundo = controlador.abrir()

        self.assertIsNot(segundo, primeiro)

    def test_acoes_de_conversa_notas_e_flashcards(self):
        controlador, chamadas, _, fila, _ = self.criar_controlador()
        acoes = controlador.criar_acoes()

        acoes["conversar"]()
        acoes["aulas"]()
        acoes["notas"]()
        acoes["flashcards"]()

        self.assertEqual(chamadas["conversa"], [True])
        self.assertEqual(chamadas["aulas"], [True])
        self.assertEqual(fila.mensagens, ["minhas notas", "revisar"])

    def test_acoes_de_movimento_preservam_comandos(self):
        controlador, chamadas, personagem, _, _ = self.criar_controlador()
        acoes = controlador.criar_acoes()

        acoes["caminhar"]()
        acoes["correr"]()
        acoes["pular"]()
        acoes["treinar"]()
        acoes["espada"]()
        acoes["descansar"]()

        self.assertEqual(personagem.direcao, 1)
        self.assertEqual(
            chamadas["acao"],
            [
                ("WALK", 4.0),
                ("RUN", 3.0),
                ("TRAINING", 3.0),
                ("ATTACK", 1.5),
                ("SLEEP", 8.0),
            ],
        )
        self.assertEqual(personagem.pulos, [(-700.0, 100.0)])

    def test_acoes_de_sistema_delegam_callbacks(self):
        controlador, chamadas, _, _, _ = self.criar_controlador()
        acoes = controlador.criar_acoes()

        acoes["pausar"]()
        acoes["ocultar"]()
        acoes["sair"]()

        self.assertEqual(chamadas["pausar"], [True])
        self.assertEqual(chamadas["ocultar"], [True])
        self.assertEqual(chamadas["sair"], [True])

    def test_falha_ao_criar_painel_registra_e_notifica(self):
        def falhar(_parent, _acoes):
            raise RuntimeError("falha simulada")

        controlador, chamadas, _, _, _ = self.criar_controlador(falhar)

        resultado = controlador.abrir()

        self.assertIsNone(resultado)
        self.assertEqual(len(chamadas["logs"]), 1)
        self.assertEqual(
            chamadas["falas"],
            [("Nao consegui abrir o painel de tarefas.", "bravo", 5)],
        )

    def test_importacao_nao_carrega_tkinter_ou_pillow(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.painel_tarefas_controller'); "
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
