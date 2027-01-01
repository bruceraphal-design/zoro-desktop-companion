"""Testes do renderizador com janela, Canvas e personagem simulados."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


RenderizadorZoroTk = importlib.import_module(
    "01_sistema.renderizador_tk"
).RenderizadorZoroTk
ROOT = Path(__file__).resolve().parents[1]


class EncerrarFake:
    def __init__(self, encerrado=False):
        self.encerrado = encerrado

    def is_set(self):
        return self.encerrado

    def set(self):
        self.encerrado = True


class JanelaFake:
    def __init__(self):
        self.geometrias = []
        self.agendamentos = []
        self.sons = 0

    def winfo_pointerx(self):
        return 20

    def winfo_pointery(self):
        return 30

    def bell(self):
        self.sons += 1

    def geometry(self, valor):
        self.geometrias.append(valor)

    def after(self, milissegundos, callback):
        self.agendamentos.append((milissegundos, callback))


class CanvasFake:
    def __init__(self):
        self.configuracoes = []
        self.coordenadas = []
        self.elevacoes = []

    def itemconfigure(self, item, **kwargs):
        self.configuracoes.append((item, kwargs))

    def coords(self, item, *coords):
        self.coordenadas.append((item, coords))

    def tag_raise(self, item):
        self.elevacoes.append(item)


class MovimentoFake:
    def __init__(self):
        self.atualizacoes = []

    def atualizar(self, dt, estado, arrastando):
        self.atualizacoes.append((dt, estado, arrastando))
        return None, None


class FrameFake:
    def __init__(self):
        self.estado = "idle"
        self.terminou = False
        self.trocas = []
        self.atualizacoes = []

    def trocar(self, animacao):
        self.trocas.append(animacao)

    def atualizar(self, dt):
        self.atualizacoes.append(dt)

    def movimento(self):
        return (0.0, 0.0, 0.0, 1.0, 1.0)



class PersonagemFake:
    def __init__(self):
        self.mov = MovimentoFake()
        self.frame = FrameFake()
        self.estado = "IDLE"
        self.arrastando = False
        self.direcao = 1
        self.pulo_y = 0.0
        self.transicoes = []

    def ir(self, estado, *args, **kwargs):
        self.transicoes.append((estado, args, kwargs))
        self.estado = estado


class ComportamentoFake:
    def __init__(self):
        self.atualizacoes = []

    def atualizar(self, *args):
        self.atualizacoes.append(args)


class AvatarFake:
    def __init__(self, falhar=False):
        self.falhar = falhar
        self.estados = []
        self.frames = 0
        self.ocultado = False

    def definir_estado(self, estado):
        self.estados.append(estado)

    def falar(self, duracao):
        pass

    def desenhar_frame(self, mouse, dx, dy):
        if self.falhar:
            raise RuntimeError("avatar quebrou")
        self.frames += 1

    def ocultar(self):
        self.ocultado = True


class TestRenderizadorZoroTk(unittest.TestCase):
    def criar_renderizador(self, pausado=False, encerrado=False):
        janela = JanelaFake()
        tela = CanvasFake()
        personagem = PersonagemFake()
        comportamento = ComportamentoFake()
        estado_ui = {"texto": "Olá Zoro", "ocupado": True}
        agora = {"valor": 10.0}
        estado_canvas = {}
        coordenadas_canvas = {}

        def estado_mudou(cache, item, estado):
            if cache.get(item) == estado:
                return False
            cache[item] = estado
            return True

        def coordenadas_mudaram(cache, item, coords, precisao=1):
            valor = tuple(round(x, precisao) for x in coords)
            if cache.get(item) == valor:
                return False
            cache[item] = valor
            return True

        contexto = {
            "janela": janela,
            "tela": tela,
            "personagem": personagem,
            "config": {
                "fps": 30,
                "pausado": pausado,
                "animacoes": True,
                "som": False,
            },
            "fps_maximo": 60,
            "intervalo_frame": lambda fps: 1 / fps,
            "limitar_delta_tempo": lambda dt, intervalo: min(
                max(0.0, dt), intervalo * 2
            ),
            "relogio": lambda: agora["valor"],
            "encerrar": EncerrarFake(encerrado),
            "controlador_comportamento": comportamento,
            "animacao_do_estado": {"IDLE": "idle"},
            "animation_registry": {},
            "avatar_vivo": AvatarFake(),
            "estado_mudou": estado_mudou,
            "coordenadas_mudaram": coordenadas_mudaram,
            "itens_canvas": {
                "corte": "corte",
                "corte_brilho": "corte_brilho",
                "sombra": "sombra",
                "balao": "balao",
                "bico": "bico",
                "texto": "texto",
                "zzz": ["zzz1", "zzz2"],
                "pensando": "pensando",
            },
            "estado_ui": estado_ui,
            "texto_protegido": lambda: False,
            "pos_x": lambda: 50,
            "pos_y": lambda: 70,
            "calcular_agendamento_frame": lambda agora, atual, intervalo, proximo: (
                33,
                atual + intervalo,
            ),
        }
        return (
            RenderizadorZoroTk(contexto),
            janela,
            tela,
            personagem,
            comportamento,
            estado_ui,
            agora,
        )

    def test_desenha_avatar_balao_sombra_e_agenda_proximo_frame(self):
        (
            renderizador, janela, tela, personagem,
            comportamento, _, agora,
        ) = self.criar_renderizador()
        agora["valor"] = 10.05

        renderizador.desenhar()

        self.assertEqual(len(comportamento.atualizacoes), 1)
        self.assertEqual(len(personagem.mov.atualizacoes), 1)
        self.assertEqual(personagem.frame.trocas, ["idle"])
        self.assertEqual(renderizador.contexto.avatar_vivo.frames, 1)
        self.assertEqual(renderizador.contexto.avatar_vivo.estados, ["IDLE"])
        self.assertTrue(any(item == "balao" for item, _ in tela.coordenadas))
        self.assertTrue(any(item == "sombra" for item, _ in tela.coordenadas))
        self.assertEqual(janela.geometrias, ["+50+70"])
        self.assertEqual(janela.agendamentos[0][0], 33)

    def test_avatar_que_falha_oculta_personagem_e_nao_cai(self):
        renderizador, janela, tela, personagem, comportamento, _, agora = (
            self.criar_renderizador()
        )
        avatar = AvatarFake(falhar=True)
        renderizador.contexto.avatar_vivo = avatar
        logs = []
        renderizador.contexto.registrar_log = lambda *args: logs.append(args)
        agora["valor"] = 10.05
        renderizador.desenhar()
        self.assertTrue(avatar.ocultado)
        self.assertIsNone(renderizador.contexto.avatar_vivo)
        self.assertIn("personagem oculto", logs[0][0])
        self.assertEqual(len(janela.agendamentos), 1)
        # Frame seguinte sem avatar: avisa uma vez so e segue agendando.
        agora["valor"] = 10.10
        renderizador.desenhar()
        self.assertEqual(len(logs), 1)
        self.assertEqual(len(janela.agendamentos), 2)

    def test_sem_avatar_avisa_uma_vez_e_programa_continua(self):
        renderizador, janela, tela, personagem, comportamento, _, agora = (
            self.criar_renderizador()
        )
        renderizador.contexto.avatar_vivo = None
        logs = []
        renderizador.contexto.registrar_log = lambda *args: logs.append(args)
        for passo in range(3):
            agora["valor"] = 10.05 + passo * 0.05
            renderizador.desenhar()
        self.assertEqual(len(logs), 1)
        self.assertIn("personagem oculto", logs[0][0])
        self.assertEqual(len(janela.agendamentos), 3)

    def test_pausado_nao_atualiza_personagem_nem_canvas_mas_agenda(self):
        renderizador, janela, tela, personagem, comportamento, _, _ = (
            self.criar_renderizador(pausado=True)
        )

        renderizador.desenhar()

        self.assertEqual(comportamento.atualizacoes, [])
        self.assertEqual(personagem.mov.atualizacoes, [])
        self.assertEqual(tela.configuracoes, [])
        self.assertEqual(tela.coordenadas, [])
        self.assertEqual(len(janela.agendamentos), 1)

    def test_encerrado_nao_desenha_nem_agenda(self):
        renderizador, janela, tela, _, comportamento, _, _ = (
            self.criar_renderizador(encerrado=True)
        )

        renderizador.desenhar()

        self.assertEqual(janela.agendamentos, [])
        self.assertEqual(tela.configuracoes, [])
        self.assertEqual(comportamento.atualizacoes, [])

    def test_erro_no_desenho_registra_e_mantem_proximo_frame(self):
        renderizador, janela, _, _, comportamento, _, _ = self.criar_renderizador()
        logs = []
        renderizador.contexto.registrar_log = lambda *args: logs.append(args)
        comportamento.atualizar = lambda *_args: (_ for _ in ()).throw(
            RuntimeError("falha de desenho")
        )

        renderizador.desenhar()

        self.assertEqual(len(janela.agendamentos), 1)
        self.assertIn("Erro ao desenhar frame:", logs[0][0])

    def test_falhas_consecutivas_encerram_sem_enxurrada_de_logs(self):
        renderizador, janela, _, _, comportamento, _, _ = self.criar_renderizador()
        logs = []
        renderizador.contexto.registrar_log = lambda *args: logs.append(args)
        comportamento.atualizar = lambda *_args: (_ for _ in ()).throw(
            RuntimeError("falha persistente")
        )

        for _ in range(renderizador.MAX_FALHAS_CONSECUTIVAS):
            renderizador.desenhar()

        self.assertEqual(renderizador.falhas_consecutivas, 5)
        self.assertTrue(renderizador.contexto.encerrar.is_set())
        self.assertEqual(len(janela.agendamentos), 4)
        self.assertEqual(len(logs), 2)
        self.assertIn("Renderização interrompida", logs[-1][0])

    def test_frame_bem_sucedido_reinicia_contador_de_falhas(self):
        renderizador, _, _, _, comportamento, _, _ = self.criar_renderizador()
        logs = []
        renderizador.contexto.registrar_log = lambda *args: logs.append(args)
        comportamento.atualizar = lambda *_args: (_ for _ in ()).throw(
            RuntimeError("falha temporaria")
        )
        renderizador.desenhar()
        self.assertEqual(renderizador.falhas_consecutivas, 1)

        comportamento.atualizar = lambda *_args: None
        renderizador.desenhar()

        self.assertEqual(renderizador.falhas_consecutivas, 0)
        self.assertEqual(len(logs), 1)

    def test_falha_ao_agendar_frame_solicita_encerramento_coordenado(self):
        renderizador, janela, _, _, _, _, _ = self.criar_renderizador()
        chamadas = []
        logs = []
        renderizador.contexto.registrar_log = lambda *args: logs.append(args)
        renderizador.contexto.solicitar_encerramento = lambda: chamadas.append(
            "encerrar"
        )
        janela.after = lambda *_args: (_ for _ in ()).throw(
            RuntimeError("janela destruida")
        )

        renderizador.desenhar()

        self.assertEqual(chamadas, ["encerrar"])
        self.assertFalse(renderizador.contexto.encerrar.is_set())
        self.assertIn("Falha ao reagendar renderização:", logs[0][0])

    def test_falha_ao_agendar_frame_sinaliza_encerramento(self):
        renderizador, janela, _, _, _, _, _ = self.criar_renderizador()
        logs = []
        renderizador.contexto.registrar_log = lambda *args: logs.append(args)
        janela.after = lambda *_args: (_ for _ in ()).throw(
            RuntimeError("janela destruida")
        )

        renderizador.desenhar()

        self.assertTrue(renderizador.contexto.encerrar.is_set())
        self.assertIn("Falha ao reagendar renderização:", logs[0][0])

    def test_fps_alterado_reinicia_referencia_de_agendamento(self):
        renderizador, _, _, _, _, _, _ = self.criar_renderizador(pausado=True)
        renderizador.proximo_frame = 99
        renderizador.fps_agendado = 20

        renderizador.desenhar()

        self.assertEqual(renderizador.fps_agendado, 30)
        self.assertIsNotNone(renderizador.proximo_frame)

    def test_importacao_nao_carrega_tkinter_ou_pillow(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.renderizador_tk'); "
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
