"""Controladores de interacao por mouse, sem dependencia direta de Tkinter."""


class ControladorGestos:
    """Encapsula arrasto, clique e clique duplo do personagem."""

    def __init__(
        self,
        personagem,
        largura_tela,
        largura_janela,
        falar,
        abrir_menu,
        relogio,
    ):
        self.personagem = personagem
        self.largura_tela = largura_tela
        self.largura_janela = largura_janela
        self.falar = falar
        self.abrir_menu = abrir_menu
        self.relogio = relogio
        self.estado = {
            "pressionado": False,
            "arrastando": False,
            "x": 0,
            "y": 0,
            "ultimo_clique": 0.0,
            "vel_mouse_x": 0.0,
            "ultimo_x_root": 0,
            "ultimo_t": 0.0,
        }

    def pressionar(self, evento):
        agora = self.relogio()
        self.estado.update(
            pressionado=True,
            arrastando=False,
            x=evento.x,
            y=evento.y,
            ultimo_x_root=evento.x_root,
            ultimo_t=agora,
            vel_mouse_x=0.0,
        )

    def mover(self, evento):
        estado = self.estado
        if not estado["pressionado"]:
            return

        agora = self.relogio()
        dt = max(0.001, agora - estado["ultimo_t"])
        estado["vel_mouse_x"] = (
            evento.x_root - estado["ultimo_x_root"]
        ) / dt
        estado["ultimo_x_root"] = evento.x_root
        estado["ultimo_t"] = agora

        distancia = abs(evento.x - estado["x"]) + abs(evento.y - estado["y"])
        if not estado["arrastando"] and distancia < 6:
            return

        z = self.personagem
        if not estado["arrastando"]:
            estado["arrastando"] = True
            z.arrastando = True
            z.ir("DRAGGING", reiniciar=True, forcar=True)
            self.falar("Ei! Me solta!", "surpreso")

        z.mov.x = max(
            0.0,
            min(float(evento.x_root - estado["x"]), self.largura_tela() - self.largura_janela),
        )
        z.mov.y = max(0.0, min(float(evento.y_root - estado["y"]), z.mov.chao_y))

    def soltar(self, _evento=None):
        agora = self.relogio()
        estado = self.estado
        era_arrasto = estado["arrastando"]
        estado["pressionado"] = False
        estado["arrastando"] = False

        if era_arrasto:
            z = self.personagem
            z.arrastando = False
            z.mov.velocidade_x = max(
                -260.0,
                min(260.0, estado["vel_mouse_x"] * 0.35),
            )
            if z.mov.y < z.mov.chao_y:
                z.ir("FALL", reiniciar=True, forcar=True)
            else:
                z.ir("LAND", 0, reiniciar=True, forcar=True)
            self.falar("Hmph.", "bravo")
            estado["ultimo_clique"] = 0.0
            return

        if agora - estado["ultimo_clique"] < 0.35:
            estado["ultimo_clique"] = 0.0
            self.abrir_menu()
        else:
            estado["ultimo_clique"] = agora
            self.falar(
                "Clique duas vezes (ou botão direito) para abrir o menu.",
                "pensativo")

    def registrar(self, interface):
        """Registra os callbacks no canvas já criado."""
        interface.registrar_eventos_canvas(
            self.pressionar,
            self.mover,
            self.soltar,
            self.abrir_menu,
        )
