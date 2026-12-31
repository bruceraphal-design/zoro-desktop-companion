"""Testes do controlador de gestos sem janela Tk real."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ControladorGestos = importlib.import_module("01_sistema.interacoes_tk").ControladorGestos
ROOT = Path(__file__).resolve().parents[1]


class MovimentoFake:
    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.chao_y = 500.0
        self.velocidade_x = 0.0


class PersonagemFake:
    def __init__(self):
        self.mov = MovimentoFake()
        self.arrastando = False
        self.transicoes = []

    def ir(self, estado, *args, **kwargs):
        self.transicoes.append((estado, args, kwargs))


class EventoFake:
    def __init__(self, x, y, x_root, y_root):
        self.x = x
        self.y = y
        self.x_root = x_root
        self.y_root = y_root


class InterfaceFake:
    def registrar_eventos_canvas(self, pressionar, mover, soltar, menu):
        self.callbacks = (pressionar, mover, soltar, menu)


class TestControladorGestos(unittest.TestCase):
    def criar_controlador(self):
        agora = {"valor": 1.0}
        personagem = PersonagemFake()
        falas = []
        menus = []
        controlador = ControladorGestos(
            personagem,
            lambda: 800,
            280,
            lambda *args: falas.append(args),
            lambda: menus.append("abriu"),
            lambda: agora["valor"],
        )
        return controlador, personagem, agora, falas, menus

    def test_movimento_pequeno_nao_inicia_arrasto(self):
        controlador, personagem, agora, falas, _ = self.criar_controlador()
        controlador.pressionar(EventoFake(10, 10, 100, 100))
        agora["valor"] += 0.1

        controlador.mover(EventoFake(12, 12, 102, 102))

        self.assertFalse(personagem.arrastando)
        self.assertEqual(personagem.transicoes, [])
        self.assertEqual(falas, [])

    def test_arrasto_atualiza_posicao_e_termina_em_queda(self):
        controlador, personagem, agora, falas, menus = self.criar_controlador()
        controlador.pressionar(EventoFake(10, 10, 100, 100))
        agora["valor"] += 0.1

        controlador.mover(EventoFake(20, 20, 120, 140))

        self.assertTrue(personagem.arrastando)
        self.assertEqual(personagem.mov.x, 110.0)
        self.assertEqual(personagem.mov.y, 130.0)
        self.assertEqual(personagem.transicoes[0][0], "DRAGGING")
        self.assertEqual(falas[0], ("Ei! Me solta!", "surpreso"))

        controlador.soltar()

        self.assertFalse(personagem.arrastando)
        self.assertAlmostEqual(personagem.mov.velocidade_x, 70.0)
        self.assertEqual(personagem.transicoes[-1][0], "FALL")
        self.assertEqual(falas[-1], ("Hmph.", "bravo"))
        self.assertEqual(menus, [])

    def test_arrasto_limita_posicao_velocidade_e_pousa(self):
        controlador, personagem, agora, _, _ = self.criar_controlador()
        controlador.pressionar(EventoFake(0, 0, 0, 0))
        agora["valor"] += 0.01

        controlador.mover(EventoFake(100, 100, 2000, 2000))
        controlador.soltar()

        self.assertEqual(personagem.mov.x, 520.0)
        self.assertEqual(personagem.mov.y, 500.0)
        self.assertEqual(personagem.mov.velocidade_x, 260.0)
        self.assertEqual(personagem.transicoes[-1][0], "LAND")
        self.assertEqual(personagem.transicoes[-1][1], (0,))

    def test_dois_cliques_abrem_menu(self):
        controlador, _, agora, _, menus = self.criar_controlador()
        evento = EventoFake(10, 10, 100, 100)

        controlador.pressionar(evento)
        controlador.soltar()
        agora["valor"] += 0.2
        controlador.pressionar(evento)
        controlador.soltar()

        self.assertEqual(menus, ["abriu"])
        self.assertEqual(controlador.estado["ultimo_clique"], 0.0)

    def test_cliques_separados_nao_abrem_menu(self):
        controlador, _, agora, _, menus = self.criar_controlador()
        evento = EventoFake(10, 10, 100, 100)

        controlador.pressionar(evento)
        controlador.soltar()
        agora["valor"] += 0.5
        controlador.pressionar(evento)
        controlador.soltar()

        self.assertEqual(menus, [])
        self.assertEqual(controlador.estado["ultimo_clique"], agora["valor"])

    def test_mover_sem_pressionar_nao_altera_personagem(self):
        controlador, personagem, _, _, _ = self.criar_controlador()

        controlador.mover(EventoFake(20, 20, 120, 140))

        self.assertEqual(personagem.mov.x, 0.0)
        self.assertEqual(personagem.mov.y, 0.0)
        self.assertEqual(personagem.transicoes, [])

    def test_registrar_delega_callbacks_a_interface(self):
        controlador, _, _, _, _ = self.criar_controlador()
        interface = InterfaceFake()

        controlador.registrar(interface)

        self.assertEqual(interface.callbacks[0].__self__, controlador)
        self.assertEqual(interface.callbacks[1].__self__, controlador)
        self.assertEqual(interface.callbacks[2].__self__, controlador)

    def test_importacao_nao_carrega_tkinter_ou_pillow(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.interacoes_tk'); "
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
