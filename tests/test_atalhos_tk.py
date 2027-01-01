"""Testes do controlador de atalhos sem janela ou API nativa real."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ControladorAtalhosTk = importlib.import_module("01_sistema.atalhos_tk").ControladorAtalhosTk
ROOT = Path(__file__).resolve().parents[1]


class EncerrarFake:
    def __init__(self):
        self.encerrado = False

    def is_set(self):
        return self.encerrado


class TclError(Exception):
    pass


class JanelaFake:
    def __init__(self):
        self.bindings = {}
        self.agendamentos = []
        self.falhar_after = False

    def bind_all(self, sequencia, callback):
        self.bindings[sequencia] = callback

    def after(self, milissegundos, callback):
        if self.falhar_after:
            raise TclError("janela destruida")
        self.agendamentos.append((milissegundos, callback))


class TestControladorAtalhosTk(unittest.TestCase):
    def criar_controlador(self, nome_sistema="nt", consultar_tecla=None):
        janela = JanelaFake()
        encerrar = EncerrarFake()
        chamadas = {"fechar": 0, "pausar": 0, "visibilidade": 0}
        falas = []
        logs = []

        controlador = ControladorAtalhosTk(
            janela,
            lambda: chamadas.__setitem__("fechar", chamadas["fechar"] + 1),
            lambda: chamadas.__setitem__("pausar", chamadas["pausar"] + 1),
            lambda: chamadas.__setitem__(
                "visibilidade", chamadas["visibilidade"] + 1
            ),
            encerrar,
            lambda *args: falas.append(args),
            nome_sistema,
            consultar_tecla,
            lambda *args: logs.append(args),
        )
        return controlador, janela, encerrar, chamadas, falas, logs

    def test_registra_atalhos_locais_e_agenda_inicio_global(self):
        controlador, janela, _, chamadas, _, _ = self.criar_controlador()

        controlador.registrar()

        self.assertEqual(
            set(janela.bindings),
            {"<Control-Shift-q>", "<Control-Shift-Q>", "<Control-Shift-p>", "<Control-Shift-P>"},
        )
        self.assertEqual(janela.agendamentos[0][0], 300)
        janela.bindings["<Control-Shift-q>"](None)
        janela.bindings["<Control-Shift-p>"](None)
        self.assertEqual(chamadas["fechar"], 1)
        self.assertEqual(chamadas["pausar"], 1)

    def test_sistema_nao_windows_nao_ativa_monitoramento_global(self):
        controlador, janela, _, _, falas, logs = self.criar_controlador("posix")
        controlador.registrar()

        janela.agendamentos[0][1]()

        self.assertFalse(controlador.registrado)
        self.assertEqual(len(janela.agendamentos), 1)
        self.assertEqual(falas, [])
        self.assertIn("Windows", logs[0][0])

    def test_windows_ativa_monitoramento_e_anuncia_atalho(self):
        controlador, janela, _, _, falas, logs = self.criar_controlador()
        controlador.registrar()

        janela.agendamentos[0][1]()

        self.assertTrue(controlador.registrado)
        self.assertEqual(janela.agendamentos[1][0], 80)
        self.assertEqual(falas, [("Mostrar/ocultar: Ctrl + Alt + Z", "feliz", 5)])
        self.assertIn("Ctrl + Alt + Z", logs[-1][0])

    def test_combinacao_global_dispara_apenas_na_transicao_de_pressionamento(self):
        teclas = {0x11: False, 0x12: False, 0x5A: False}
        consultar = lambda codigo: 0x8000 if teclas[codigo] else 0
        controlador, janela, _, chamadas, _, _ = self.criar_controlador(
            consultar_tecla=consultar
        )
        controlador.registrar()
        janela.agendamentos[0][1]()

        teclas.update({0x11: True, 0x12: True, 0x5A: True})
        janela.agendamentos[1][1]()
        janela.agendamentos[2][1]()

        self.assertEqual(chamadas["visibilidade"], 1)
        self.assertEqual(janela.agendamentos[-1][0], 80)

        teclas[0x5A] = False
        janela.agendamentos[3][1]()
        teclas[0x5A] = True
        janela.agendamentos[4][1]()

        self.assertEqual(chamadas["visibilidade"], 2)

    def test_monitoramento_para_quando_aplicacao_encerra(self):
        controlador, janela, encerrar, chamadas, _, _ = self.criar_controlador()
        controlador.registrar()
        janela.agendamentos[0][1]()
        encerrar.encerrado = True

        quantidade = len(janela.agendamentos)
        janela.agendamentos[-1][1]()

        self.assertEqual(len(janela.agendamentos), quantidade)
        self.assertEqual(chamadas["visibilidade"], 0)

    def test_callback_local_pendente_nao_executa_apos_encerramento(self):
        controlador, janela, encerrar, chamadas, _, _ = self.criar_controlador()
        controlador.registrar()
        encerrar.encerrado = True

        janela.bindings["<Control-Shift-q>"](None)
        janela.bindings["<Control-Shift-p>"](None)
        janela.agendamentos[0][1]()

        self.assertEqual(chamadas["fechar"], 0)
        self.assertEqual(chamadas["pausar"], 0)
        self.assertEqual(len(janela.agendamentos), 1)

    def test_desativar_interrompe_monitoramento(self):
        controlador, janela, _, chamadas, _, _ = self.criar_controlador()
        controlador.registrar()
        janela.agendamentos[0][1]()
        controlador.desativar()

        quantidade = len(janela.agendamentos)
        janela.agendamentos[-1][1]()

        self.assertFalse(controlador.registrado)
        self.assertEqual(len(janela.agendamentos), quantidade)
        self.assertEqual(chamadas["visibilidade"], 0)

    def test_falha_na_consulta_registra_erro_e_mantem_retentativa(self):
        def falhar(_codigo):
            raise OSError("consulta indisponivel")

        controlador, janela, _, _, _, logs = self.criar_controlador(
            consultar_tecla=falhar
        )
        controlador.registrar()
        janela.agendamentos[0][1]()
        janela.agendamentos[-1][1]()

        self.assertTrue(any("Falha ao consultar" in item[0] for item in logs))
        self.assertEqual(janela.agendamentos[-1][0], 80)

    def test_tclerror_no_after_desativa_atalho_sem_propagar(self):
        controlador, janela, _, _, falas, logs = self.criar_controlador()
        janela.falhar_after = True

        controlador.registrar()

        self.assertFalse(controlador.registrado)
        self.assertEqual(janela.agendamentos, [])
        self.assertEqual(falas, [])
        self.assertTrue(any("agendamento de atalho cancelado" in item[0] for item in logs))

    def test_importacao_nao_carrega_tkinter_ou_pillow(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.atalhos_tk'); "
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
