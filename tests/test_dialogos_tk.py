"""Testes do dialogo de entrada com widgets falsos, sem janela real."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


CaixaEntradaTk = importlib.import_module("01_sistema.dialogos_tk").CaixaEntradaTk
ROOT = Path(__file__).resolve().parents[1]


class TclErrorFake(Exception):
    pass


class JanelaFake:
    def __init__(self):
        self.destruida = False
        self.geometria = None
        self.protocolos = []
        self.configuracao = {}
        self.levantadas = 0
        self.atributos = []

    def winfo_exists(self):
        return not self.destruida

    def lift(self):
        self.levantadas += 1

    def overrideredirect(self, valor):
        self.overrideredirect_valor = valor

    def attributes(self, nome, valor):
        self.atributos.append((nome, valor))

    def geometry(self, valor):
        self.geometria = valor

    def configure(self, **kwargs):
        self.configuracao.update(kwargs)

    def protocol(self, nome, callback):
        self.protocolos.append((nome, callback))

    def destroy(self):
        self.destruida = True


class EntradaFake:
    def __init__(self):
        self.texto = ""
        self.bindings = {}
        self.empacotada = False
        self.focada = False

    def pack(self, **kwargs):
        self.empacotada = True

    def insert(self, _posicao, texto):
        self.texto = texto

    def delete(self, *_args):
        self.texto = ""

    def configure(self, **kwargs):
        self.configuracao = kwargs

    def focus_set(self):
        self.focada = True

    def bind(self, evento, callback):
        self.bindings[evento] = callback

    def get(self):
        return self.texto


class BotaoFake:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.empacotado = False

    def pack(self, **kwargs):
        self.empacotado = True


class ToolkitFake:
    TclError = TclErrorFake

    def __init__(self):
        self.entradas = []
        self.botoes = []

    def Entry(self, janela, **kwargs):
        entrada = EntradaFake()
        self.entradas.append(entrada)
        return entrada

    def Label(self, janela, **kwargs):
        return BotaoFake(**kwargs)

    def Button(self, janela, **kwargs):
        botao = BotaoFake(**kwargs)
        self.botoes.append(botao)
        return botao


class TestCaixaEntradaTk(unittest.TestCase):
    def criar_dialogo(self, posicao=(100, 100)):
        toolkit = ToolkitFake()
        janelas = []
        eventos = {"abriu": 0, "fechou": 0, "enviou": []}

        def criar_janela():
            janela = JanelaFake()
            janelas.append(janela)
            return janela

        dialogo = CaixaEntradaTk(
            toolkit,
            criar_janela,
            lambda: (800, 600),
            lambda: posicao,
            lambda: eventos.__setitem__("abriu", eventos["abriu"] + 1),
            lambda: eventos.__setitem__("fechou", eventos["fechou"] + 1),
            eventos["enviou"].append,
        )
        return dialogo, toolkit, janelas, eventos

    def test_abre_janela_com_geometria_e_foco(self):
        dialogo, toolkit, janelas, eventos = self.criar_dialogo()

        dialogo.abrir()

        self.assertEqual(eventos["abriu"], 1)
        self.assertEqual(len(janelas), 1)
        self.assertEqual(janelas[0].geometria, "420x150+100+8")
        self.assertTrue(janelas[0].overrideredirect_valor)
        self.assertIn(("-topmost", True), janelas[0].atributos)
        self.assertTrue(toolkit.entradas[0].focada)
        self.assertTrue(toolkit.botoes[0].empacotado)

    def test_abrir_duas_vezes_apenas_levanta_janela_existente(self):
        dialogo, _, janelas, eventos = self.criar_dialogo()

        dialogo.abrir()
        dialogo.abrir()

        self.assertEqual(len(janelas), 1)
        self.assertEqual(janelas[0].levantadas, 1)
        self.assertEqual(eventos["abriu"], 1)

    def test_enviar_fecha_dialogo_e_entrega_texto_limpo(self):
        dialogo, toolkit, janelas, eventos = self.criar_dialogo()
        dialogo.abrir()
        toolkit.entradas[0].texto = "  estudar Python  "

        toolkit.entradas[0].bindings["<Return>"]()

        self.assertEqual(eventos["enviou"], ["estudar Python"])
        self.assertEqual(eventos["fechou"], 1)
        self.assertTrue(janelas[0].destruida)
        self.assertIsNone(dialogo.janela)

    def test_fechamento_explicito_e_idempotente(self):
        dialogo, _, janelas, eventos = self.criar_dialogo()
        dialogo.abrir()

        self.assertTrue(dialogo.fechar())
        self.assertFalse(dialogo.fechar())

        self.assertTrue(janelas[0].destruida)
        self.assertEqual(eventos["fechou"], 1)
        self.assertIsNone(dialogo.janela)
        self.assertIsNone(dialogo.entrada)

    def test_callback_de_fechamento_e_notificado_se_destroy_falhar(self):
        dialogo, _, janelas, eventos = self.criar_dialogo()
        dialogo.abrir()

        def falhar():
            raise RuntimeError("falha simulada ao destruir")

        janelas[0].destroy = falhar
        with self.assertRaisesRegex(RuntimeError, "falha simulada"):
            dialogo.fechar()

        self.assertEqual(eventos["fechou"], 1)
        self.assertIsNone(dialogo.janela)

    def test_escape_fecha_sem_enviar(self):
        dialogo, toolkit, janelas, eventos = self.criar_dialogo()
        dialogo.abrir()

        toolkit.entradas[0].bindings["<Escape>"](None)

        self.assertEqual(eventos["enviou"], [])
        self.assertEqual(eventos["fechou"], 1)
        self.assertTrue(janelas[0].destruida)

    def test_fechamento_da_janela_usa_o_mesmo_callback(self):
        dialogo, _, janelas, eventos = self.criar_dialogo()
        dialogo.abrir()

        janelas[0].protocolos[0][1]()

        self.assertEqual(eventos["fechou"], 1)
        self.assertTrue(janelas[0].destruida)

    def test_posicao_e_limitada_a_area_da_tela(self):
        dialogo, _, janelas, _ = self.criar_dialogo(posicao=(750, 580))

        dialogo.abrir()

        self.assertEqual(janelas[0].geometria, "420x150+372+418")

    def test_importacao_nao_carrega_tkinter(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.dialogos_tk'); "
                "assert 'tkinter' not in sys.modules; "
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
