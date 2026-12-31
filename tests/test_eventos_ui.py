"""Testes do processamento da fila de eventos sem interface Tk."""
import importlib
import queue
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ControladorEventosUI = importlib.import_module(
    "01_sistema.eventos_ui"
).ControladorEventosUI
ROOT = Path(__file__).resolve().parents[1]


class EncerrarFake:
    def __init__(self):
        self.encerrado = False

    def is_set(self):
        return self.encerrado

    def set(self):
        self.encerrado = True


class PersonagemFake:
    def __init__(self):
        self.ultima_interacao = 0.0
        self.no_chao = True
        self.arrastando = False
        self.estado = "IDLE"
        self.transicoes = []

    def ir(self, estado, *args, **kwargs):
        self.transicoes.append((estado, args, kwargs))


class TestControladorEventosUI(unittest.TestCase):
    def criar_controlador(self, protegidos=None, mostrar_codigo=None):
        fila = queue.Queue()
        estado_ui = {"texto": "", "emocao": "pronto", "ocupado": False}
        personagem = PersonagemFake()
        encerrar = EncerrarFake()
        agendamentos = []
        relogio = {"agora": 10.0}
        aulas = []
        codigos = []
        logs = []

        def agendar(ms, callback):
            agendamentos.append((ms, callback))

        def exibir_codigo(info):
            if mostrar_codigo:
                mostrar_codigo(info)
            codigos.append(info)

        controlador = ControladorEventosUI(
            fila,
            estado_ui,
            personagem,
            encerrar,
            agendar,
            lambda: relogio["agora"],
            aulas.append,
            exibir_codigo,
            protegidos or {"SLEEP", "TALK"},
            lambda *args: logs.append(args),
        )
        return (
            controlador, fila, estado_ui, personagem, encerrar,
            agendamentos, relogio, aulas, codigos, logs,
        )

    def test_processa_mensagem_estado_aula_codigo_e_acao(self):
        (
            controlador, fila, estado, z, _, agendamentos,
            relogio, aulas, codigos, _,
        ) = self.criar_controlador()
        fila.put({
            "texto": "Olá",
            "emocao": "feliz",
            "ocupado": True,
            "proteger_segundos": 5,
            "aulas": "while",
            "codigo": {"nome": "while"},
            "acao": "training",
        })

        controlador.atualizar()

        self.assertEqual(estado["texto"], "Olá")
        self.assertEqual(estado["emocao"], "feliz")
        self.assertTrue(estado["ocupado"])
        self.assertEqual(estado["proteger_ate"], 15.0)
        self.assertEqual(z.ultima_interacao, 10.0)
        self.assertEqual(aulas, ["while"])
        self.assertEqual(codigos, [{"nome": "while"}])
        self.assertEqual(z.transicoes[0][0], "TRAINING")
        self.assertEqual(agendamentos[0][0], 80)

    def test_protecao_sem_tempo_positivo_limpa_proteger_ate(self):
        (
            controlador, fila, estado, _, _, _, _, _, _, _,
        ) = self.criar_controlador()
        estado["proteger_ate"] = 99
        fila.put({"proteger_segundos": 0})

        controlador.atualizar()

        self.assertEqual(estado["proteger_ate"], 0.0)

    def test_nao_muda_estado_quando_personagem_esta_protegido(self):
        controlador, fila, _, z, _, _, _, _, _, _ = self.criar_controlador()
        z.estado = "TALK"
        fila.put({"acao": "feliz"})

        controlador.atualizar()

        self.assertEqual(z.transicoes, [])

    def test_nao_muda_estado_quando_personagem_esta_no_ar_ou_arrastando(self):
        controlador, fila, _, z, _, _, _, _, _, _ = self.criar_controlador()
        z.no_chao = False
        fila.put({"acao": "feliz"})
        controlador.atualizar()
        self.assertEqual(z.transicoes, [])

        z.no_chao = True
        z.arrastando = True
        fila.put({"acao": "feliz"})
        controlador.atualizar()
        self.assertEqual(z.transicoes, [])

    def test_erro_ao_mostrar_codigo_e_registrado_sem_interromper_fila(self):
        def falhar(_info):
            raise RuntimeError("erro simulado")

        (
            controlador, fila, estado, _, _, _, _, _, _, logs,
        ) = self.criar_controlador(mostrar_codigo=falhar)
        fila.put({"codigo": {"nome": "exemplo"}, "texto": "continua"})

        controlador.atualizar()

        self.assertEqual(estado["texto"], "continua")
        self.assertEqual(len(logs), 1)
        self.assertIn("Erro ao mostrar imagem do codigo:", logs[0][0])

    def test_falha_no_logger_nao_interrompe_fila_ou_reagendamento(self):
        controlador, fila, estado, _, _, agendamentos, *_ = self.criar_controlador()
        controlador.registrar_log = lambda *_args: (_ for _ in ()).throw(
            RuntimeError("logger indisponivel")
        )
        controlador.abrir_aulas = lambda _topico: (_ for _ in ()).throw(
            RuntimeError("janela indisponivel")
        )
        fila.put({"aulas": "while"})
        fila.put({"texto": "fila continua"})

        controlador.atualizar()

        self.assertEqual(estado["texto"], "fila continua")
        self.assertEqual(len(agendamentos), 1)

    def test_nao_agenda_nova_leitura_ao_encerrar(self):
        controlador, _, _, _, encerrar, agendamentos, *_ = self.criar_controlador()
        encerrar.encerrado = True

        controlador.atualizar()

        self.assertEqual(agendamentos, [])

    def test_falha_em_callback_nao_interrompe_fila_nem_reagendamento(self):
        controlador, fila, estado, _, _, agendamentos, *_ = self.criar_controlador()
        controlador.abrir_aulas = lambda _topico: (_ for _ in ()).throw(
            RuntimeError("janela de aula indisponivel")
        )
        fila.put({"aulas": "while"})
        fila.put({"texto": "mensagem seguinte"})

        controlador.atualizar()

        self.assertEqual(estado["texto"], "mensagem seguinte")
        self.assertEqual(len(agendamentos), 1)

    def test_falha_no_agendamento_solicita_encerramento_coordenado(self):
        controlador, _, _, _, encerrar, _, *_ = self.criar_controlador()
        chamadas = []
        logs = []
        controlador.registrar_log = lambda *args: logs.append(args)
        controlador.agendar = lambda *_args: (_ for _ in ()).throw(
            RuntimeError("janela destruida")
        )
        controlador.solicitar_encerramento = lambda: chamadas.append("encerrar")

        controlador.atualizar()

        self.assertEqual(chamadas, ["encerrar"])
        self.assertFalse(encerrar.is_set())
        self.assertIn("Falha ao reagendar eventos da interface:", logs[0][0])

    def test_falha_no_agendamento_sinaliza_encerramento(self):
        controlador, _, _, _, encerrar, agendamentos, *_ = self.criar_controlador()
        logs = []
        controlador.registrar_log = lambda *args: logs.append(args)
        controlador.agendar = lambda *_args: (_ for _ in ()).throw(
            RuntimeError("janela destruida")
        )

        controlador.atualizar()

        self.assertTrue(encerrar.is_set())
        self.assertEqual(agendamentos, [])
        self.assertIn("Falha ao reagendar eventos da interface:", logs[0][0])

    def test_mapeia_acoes_de_humor_e_estado(self):
        controlador, fila, _, z, _, _, _, _, _, _ = self.criar_controlador(protegidos={"JUMP"})
        for acao, esperado in (
            ("think", "THINK"),
            ("feliz", "HAPPY"),
            ("bravo", "ANGRY"),
            ("surpreso", "SURPRISED"),
            ("cansado", "SLEEP"),
            ("pensativo", "THINK"),
            ("determinado", "TALK"),
            ("happy", "HAPPY"),
            ("idle", "IDLE"),
        ):
            fila.put({"acao": acao})
            controlador.atualizar()
            self.assertEqual(z.transicoes[-1][0], esperado)

    def test_importacao_nao_carrega_tkinter_ou_pillow(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.eventos_ui'); "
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
