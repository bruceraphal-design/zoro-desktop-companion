"""Avatar vivo vetorial do Zoro, desenhado em tempo real no Canvas.

Substitui o sprite (imagem trocando de quadro) por um personagem desenhado
com formas suaves a cada frame: respira, pisca, olha para o mouse, acompanha
com a cabeca, mexe a boca ao falar e muda de expressao conforme o estado.
Sem imagem, sem dependencia nova, custo por frame medido em microssegundos.

Camadas:
- ``ModeloAvatar``: logica pura da animacao (sem Tkinter), testavel.
- ``DesenhistaAvatarTk``: cria os itens do Canvas uma vez e so atualiza
  coordenadas/configuracao por frame.
- ``AvatarVivo``: fachada simples (definir_estado, falar, mostrar, ocultar).

Encaixe futuro Live2D: ver docs/AVATAR_REALISTA.md. Nenhum SDK ou modelo de
terceiros e baixado ou embutido; quando houver modelo proprio, ele entra
atras desta mesma fachada.
"""
import math
import random
import time
from dataclasses import dataclass

# Expressao por estado do personagem: sobrancelha (altura/inclinacao),
# abertura dos olhos, curvatura da boca (-1 triste .. 1 sorriso), bochecha.
EXPRESSOES = {
    "neutro":   {"sobrancelha": 0.0, "inclinacao": 0.0, "olhos": 1.0, "boca": 0.25, "bochecha": 0.0},
    "feliz":    {"sobrancelha": -3.0, "inclinacao": 0.0, "olhos": 0.72, "boca": 1.0, "bochecha": 1.0},
    "pensando": {"sobrancelha": -2.0, "inclinacao": 4.0, "olhos": 0.85, "boca": -0.1, "bochecha": 0.0},
    "ensinando": {"sobrancelha": -2.0, "inclinacao": 0.0, "olhos": 1.0, "boca": 0.55, "bochecha": 0.4},
    "erro":     {"sobrancelha": 2.0, "inclinacao": -6.0, "olhos": 0.9, "boca": -0.7, "bochecha": 0.0},
    "surpreso": {"sobrancelha": -6.0, "inclinacao": 0.0, "olhos": 1.25, "boca": 0.0, "bochecha": 0.3},
    "dormindo": {"sobrancelha": 1.0, "inclinacao": 0.0, "olhos": 0.0, "boca": 0.1, "bochecha": 0.0},
    "falando":  {"sobrancelha": -1.0, "inclinacao": 0.0, "olhos": 1.0, "boca": 0.4, "bochecha": 0.2},
}
ESTADO_PARA_EXPRESSAO = {
    "IDLE": "neutro", "WALK": "neutro", "RUN": "feliz", "JUMP": "surpreso",
    "FALL": "surpreso", "LAND": "feliz", "SLEEP": "dormindo", "WAKE": "surpreso",
    "THINK": "pensando", "HAPPY": "feliz", "ANGRY": "erro",
    "SURPRISED": "surpreso", "TRAINING": "ensinando", "ATTACK": "erro",
    "BLINK": "neutro", "DRAGGING": "surpreso", "TALK": "falando",
}


@dataclass
class PoseAvatar:
    """Pose calculada de um frame; tudo em pixels relativos ao centro."""

    respiracao: float = 0.0        # sobe/desce do torso e da cabeca
    balanco: float = 0.0           # balanco idle lateral
    inclinacao_cabeca: float = 0.0  # graus, acompanha o mouse
    olhar_x: float = 0.0           # deslocamento da iris
    olhar_y: float = 0.0
    abertura_olhos: float = 1.0    # 0 fechado .. 1 aberto (piscar/expressao)
    boca_abertura: float = 0.0     # 0 fechada .. 1 aberta (fala)
    boca_curva: float = 0.25
    sobrancelha: float = 0.0
    inclinacao_sobrancelha: float = 0.0
    bochecha: float = 0.0
    expressao: str = "neutro"


def _suavizar(atual, alvo, dt, velocidade):
    """Interpolacao exponencial independente de fps."""
    if dt <= 0:
        return atual
    fator = 1.0 - math.exp(-velocidade * dt)
    return atual + (alvo - atual) * fator


def _limitar(valor, minimo, maximo):
    return max(minimo, min(maximo, valor))


class ModeloAvatar:
    """Logica pura da animacao: tempo, piscar, olhar, fala e expressao."""

    def __init__(self, relogio=None, aleatorio=None):
        self._relogio = relogio or time.monotonic
        self._random = aleatorio or random
        self.expressao = "neutro"
        self._expressao_atual = dict(EXPRESSOES["neutro"])
        self._inicio = self._relogio()
        self._ultimo = self._inicio
        self._proxima_piscada = self._inicio + self._random.uniform(2.4, 5.0)
        self._piscada_inicio = None
        self._olhar_x = 0.0
        self._olhar_y = 0.0
        self._inclinacao = 0.0
        self._falando_ate = 0.0
        self._sacada_ate = 0.0
        self._sacada_x = 0.0
        self._sacada_y = 0.0
        self.pose = PoseAvatar()

    def definir_estado(self, estado):
        self.definir_expressao(ESTADO_PARA_EXPRESSAO.get(str(estado).upper(), "neutro"))

    def definir_expressao(self, expressao):
        if expressao in EXPRESSOES:
            self.expressao = expressao

    def falar(self, duracao=1.6):
        self._falando_ate = max(self._falando_ate, self._relogio() + max(0.0, duracao))

    @property
    def falando(self):
        return self._relogio() < self._falando_ate

    def atualizar(self, mouse_relativo=None, agora=None):
        """Avanca a animacao. mouse_relativo: (dx, dy) do centro do avatar
        ate o mouse, em pixels da tela; None mantem olhar natural."""
        agora = self._relogio() if agora is None else agora
        dt = _limitar(agora - self._ultimo, 0.0, 0.1)
        self._ultimo = agora
        t = agora - self._inicio
        pose = self.pose
        pose.expressao = self.expressao

        # Respiracao lenta + balanco idle quase imperceptivel.
        pose.respiracao = math.sin(t * 1.7) * 2.2
        pose.balanco = math.sin(t * 0.55) * 1.6

        # Olhar: segue o mouse com suavizacao; sem mouse, sacadas naturais.
        if mouse_relativo is not None:
            dx, dy = mouse_relativo
            alvo_x = _limitar(dx / 90.0, -4.5, 4.5)
            alvo_y = _limitar(dy / 110.0, -3.0, 3.0)
            alvo_inclinacao = _limitar(dx / 140.0, -4.0, 4.0)
        else:
            if agora >= self._sacada_ate:
                self._sacada_ate = agora + self._random.uniform(1.2, 3.2)
                self._sacada_x = self._random.uniform(-3.0, 3.0)
                self._sacada_y = self._random.uniform(-1.6, 1.6)
            alvo_x, alvo_y, alvo_inclinacao = self._sacada_x, self._sacada_y, self._sacada_x * 0.5
        self._olhar_x = _suavizar(self._olhar_x, alvo_x, dt, 9.0)
        self._olhar_y = _suavizar(self._olhar_y, alvo_y, dt, 9.0)
        self._inclinacao = _suavizar(self._inclinacao, alvo_inclinacao, dt, 3.5)
        pose.olhar_x, pose.olhar_y = self._olhar_x, self._olhar_y
        pose.inclinacao_cabeca = self._inclinacao + math.sin(t * 0.8) * 0.7

        # Expressao com transicao suave entre estados.
        alvo = EXPRESSOES[self.expressao]
        for chave in self._expressao_atual:
            self._expressao_atual[chave] = _suavizar(
                self._expressao_atual[chave], alvo[chave], dt, 7.0)
        atual = self._expressao_atual
        pose.boca_curva = atual["boca"]
        pose.sobrancelha = atual["sobrancelha"]
        pose.inclinacao_sobrancelha = atual["inclinacao"]
        pose.bochecha = atual["bochecha"]

        # Piscar natural: fecha rapido, abre um pouco mais devagar.
        abertura = atual["olhos"]
        if self.expressao != "dormindo":
            if self._piscada_inicio is None and agora >= self._proxima_piscada:
                self._piscada_inicio = agora
            if self._piscada_inicio is not None:
                fase = (agora - self._piscada_inicio) / 0.24
                if fase >= 1.0:
                    self._piscada_inicio = None
                    self._proxima_piscada = agora + self._random.uniform(2.4, 5.2)
                else:
                    fechamento = math.sin(fase * math.pi)
                    abertura *= 1.0 - fechamento
        pose.abertura_olhos = _limitar(abertura, 0.0, 1.3)

        # Boca ao falar: abertura irregular, como silabas.
        if agora < self._falando_ate:
            silaba = abs(math.sin(t * 11.0)) * 0.65 + abs(math.sin(t * 23.7)) * 0.35
            pose.boca_abertura = _suavizar(pose.boca_abertura, silaba, dt, 18.0)
        else:
            pose.boca_abertura = _suavizar(pose.boca_abertura, 0.0, dt, 10.0)
        return pose


# Paleta do avatar (mentor amigavel, nao e o Zoro de anime).
PELE = "#f2c49b"
PELE_SOMBRA = "#dfa878"
CABELO = "#2f3a4a"
CABELO_LUZ = "#46566e"
ROUPA = "#1f7a5c"
ROUPA_SOMBRA = "#17604a"
DETALHE = "#ffd166"
OLHO = "#26303d"


class DesenhistaAvatarTk:
    """Desenha o avatar no Canvas reaproveitando os itens entre frames."""

    def __init__(self, tela, centro_x=160, base_y=452):
        self.tela = tela
        self.cx = centro_x
        self.base_y = base_y
        self.itens = {}
        self._criar_itens()
        self.visivel = True

    def _criar_itens(self):
        t = self.tela
        i = self.itens
        # Torso e bracos.
        i["braco_esq"] = t.create_polygon(0, 0, smooth=True, fill=ROUPA_SOMBRA, outline="")
        i["braco_dir"] = t.create_polygon(0, 0, smooth=True, fill=ROUPA_SOMBRA, outline="")
        i["mao_esq"] = t.create_oval(0, 0, 0, 0, fill=PELE, outline="")
        i["mao_dir"] = t.create_oval(0, 0, 0, 0, fill=PELE, outline="")
        i["torso"] = t.create_polygon(0, 0, smooth=True, fill=ROUPA, outline="")
        i["gola"] = t.create_polygon(0, 0, smooth=True, fill=ROUPA_SOMBRA, outline="")
        i["bolso"] = t.create_rectangle(0, 0, 0, 0, fill=DETALHE, outline="")
        # Cabeca.
        i["pescoco"] = t.create_rectangle(0, 0, 0, 0, fill=PELE_SOMBRA, outline="")
        i["orelha_esq"] = t.create_oval(0, 0, 0, 0, fill=PELE, outline="")
        i["orelha_dir"] = t.create_oval(0, 0, 0, 0, fill=PELE, outline="")
        i["rosto"] = t.create_oval(0, 0, 0, 0, fill=PELE, outline="")
        i["cabelo"] = t.create_polygon(0, 0, smooth=True, fill=CABELO, outline="")
        i["cabelo_luz"] = t.create_polygon(0, 0, smooth=True, fill=CABELO_LUZ, outline="")
        i["bochecha_esq"] = t.create_oval(0, 0, 0, 0, fill="#f0a58a", outline="")
        i["bochecha_dir"] = t.create_oval(0, 0, 0, 0, fill="#f0a58a", outline="")
        for lado in ("esq", "dir"):
            i[f"olho_branco_{lado}"] = t.create_oval(0, 0, 0, 0, fill="white", outline="")
            i[f"iris_{lado}"] = t.create_oval(0, 0, 0, 0, fill=OLHO, outline="")
            i[f"brilho_{lado}"] = t.create_oval(0, 0, 0, 0, fill="white", outline="")
            i[f"palpebra_{lado}"] = t.create_arc(0, 0, 0, 0, style="arc",
                                                 outline=OLHO, width=2.5)
            i[f"sobrancelha_{lado}"] = t.create_line(0, 0, 0, 0, fill=CABELO,
                                                     width=4, capstyle="round")
        i["nariz"] = t.create_line(0, 0, 0, 0, fill=PELE_SOMBRA, width=2.5,
                                   capstyle="round", smooth=True)
        i["boca_aberta"] = t.create_oval(0, 0, 0, 0, fill="#8c4a3a", outline="")
        i["boca"] = t.create_arc(0, 0, 0, 0, style="arc", outline="#8c4a3a", width=3)

    def mostrar(self):
        self.visivel = True
        for item in self.itens.values():
            self.tela.itemconfigure(item, state="normal")

    def ocultar(self):
        self.visivel = False
        for item in self.itens.values():
            self.tela.itemconfigure(item, state="hidden")

    def desenhar(self, pose, desloca_x=0.0, desloca_y=0.0):
        if not self.visivel:
            return
        t, i = self.tela, self.itens
        cx = self.cx + desloca_x + pose.balanco
        base = self.base_y + desloca_y
        resp = pose.respiracao
        # Cabeca acompanha o olhar; inclinacao vira deslocamento suave.
        hx = cx + pose.inclinacao_cabeca * 1.6
        hy = base - 218 + resp  # centro do rosto

        # Torso (respira: ombros sobem e descem).
        ombro_y = base - 128 + resp * 0.7
        t.coords(i["torso"], cx - 74, base, cx - 78, ombro_y + 26,
                 cx - 46, ombro_y, cx + 46, ombro_y, cx + 78, ombro_y + 26,
                 cx + 74, base)
        t.coords(i["gola"], cx - 30, ombro_y + 2, cx + 30, ombro_y + 2,
                 cx, ombro_y + 30)
        t.coords(i["bolso"], cx - 44, base - 58, cx - 16, base - 34)
        balanco_braco = pose.balanco * 1.4
        t.coords(i["braco_esq"], cx - 70, ombro_y + 18, cx - 96, ombro_y + 66,
                 cx - 88 + balanco_braco, base - 34, cx - 62, base - 40)
        t.coords(i["braco_dir"], cx + 70, ombro_y + 18, cx + 96, ombro_y + 66,
                 cx + 88 + balanco_braco, base - 34, cx + 62, base - 40)
        t.coords(i["mao_esq"], cx - 98 + balanco_braco, base - 44,
                 cx - 78 + balanco_braco, base - 24)
        t.coords(i["mao_dir"], cx + 78 + balanco_braco, base - 44,
                 cx + 98 + balanco_braco, base - 24)

        # Pescoco, orelhas e rosto.
        t.coords(i["pescoco"], hx - 15, hy + 52, hx + 15, ombro_y + 16)
        t.coords(i["orelha_esq"], hx - 66, hy - 8, hx - 50, hy + 20)
        t.coords(i["orelha_dir"], hx + 50, hy - 8, hx + 66, hy + 20)
        t.coords(i["rosto"], hx - 58, hy - 68, hx + 58, hy + 72)
        # Cabelo com franja suave.
        t.coords(i["cabelo"], hx - 60, hy - 34, hx - 58, hy - 74,
                 hx - 26, hy - 90, hx + 22, hy - 90, hx + 56, hy - 76,
                 hx + 60, hy - 34, hx + 38, hy - 52, hx + 8, hy - 44,
                 hx - 22, hy - 54, hx - 44, hy - 46)
        t.coords(i["cabelo_luz"], hx - 40, hy - 76, hx - 6, hy - 88,
                 hx + 26, hy - 84, hx + 4, hy - 72, hx - 28, hy - 70)

        # Bochechas (aparecem na expressao feliz).
        estado_bochecha = "normal" if pose.bochecha > 0.25 else "hidden"
        for lado, sinal in (("esq", -1), ("dir", 1)):
            item = i[f"bochecha_{lado}"]
            t.itemconfigure(item, state=estado_bochecha)
            bx = hx + sinal * 38
            t.coords(item, bx - 11, hy + 22, bx + 11, hy + 36)

        # Olhos: branco, iris seguindo o mouse, brilho e palpebra do piscar.
        abertura = max(0.04, pose.abertura_olhos)
        for lado, sinal in (("esq", -1), ("dir", 1)):
            ex = hx + sinal * 24 + pose.olhar_x * 0.35
            ey = hy + 2 + pose.olhar_y * 0.3
            altura = 13 * abertura
            t.coords(i[f"olho_branco_{lado}"], ex - 11, ey - altura,
                     ex + 11, ey + altura)
            ix, iy = ex + pose.olhar_x, ey + pose.olhar_y
            raio = 5.2 * min(1.0, abertura + 0.25)
            t.coords(i[f"iris_{lado}"], ix - raio, iy - raio, ix + raio, iy + raio)
            t.coords(i[f"brilho_{lado}"], ix - 2.4, iy - 3.4, ix + 0.6, iy - 0.4)
            t.coords(i[f"palpebra_{lado}"], ex - 12, ey - 14, ex + 12, ey + 12)
            t.itemconfigure(i[f"palpebra_{lado}"],
                            start=15, extent=150)
            # Sobrancelha com altura/inclinacao da expressao.
            sy = hy - 24 + pose.sobrancelha
            incl = pose.inclinacao_sobrancelha * sinal
            t.coords(i[f"sobrancelha_{lado}"], ex - 12, sy + incl,
                     ex + 12, sy - incl)

        t.coords(i["nariz"], hx + pose.olhar_x * 0.4, hy + 12,
                 hx + 3 + pose.olhar_x * 0.4, hy + 24, hx - 2, hy + 28)

        # Boca: arco do sorriso ou oval aberto ao falar.
        boca_y = hy + 44
        if pose.boca_abertura > 0.12:
            largura = 11 + pose.boca_curva * 3
            altura = 4 + pose.boca_abertura * 11
            t.coords(i["boca_aberta"], hx - largura, boca_y - altura / 2,
                     hx + largura, boca_y + altura / 2)
            t.itemconfigure(i["boca_aberta"], state="normal")
            t.itemconfigure(i["boca"], state="hidden")
        else:
            t.itemconfigure(i["boca_aberta"], state="hidden")
            t.itemconfigure(i["boca"], state="normal")
            curva = pose.boca_curva
            if curva >= 0:
                t.coords(i["boca"], hx - 16, boca_y - 12 - curva * 4,
                         hx + 16, boca_y + 8 + curva * 6)
                t.itemconfigure(i["boca"], start=200, extent=140)
            else:
                t.coords(i["boca"], hx - 14, boca_y + 2,
                         hx + 14, boca_y + 20)
                t.itemconfigure(i["boca"], start=25, extent=130)


class AvatarVivo:
    """Fachada simples: estado, fala, mostrar/ocultar e desenho por frame."""

    def __init__(self, tela, centro_x=160, base_y=452, relogio=None):
        self.modelo = ModeloAvatar(relogio=relogio)
        self.desenhista = DesenhistaAvatarTk(tela, centro_x, base_y)
        self.ativo = True

    def definir_estado(self, estado):
        self.modelo.definir_estado(estado)

    def definir_expressao(self, expressao):
        self.modelo.definir_expressao(expressao)

    def falar(self, duracao=1.6):
        self.modelo.falar(duracao)

    def mostrar(self):
        self.ativo = True
        self.desenhista.mostrar()

    def ocultar(self):
        self.ativo = False
        self.desenhista.ocultar()

    def desenhar_frame(self, mouse_relativo=None, desloca_x=0.0, desloca_y=0.0):
        if not self.ativo:
            return None
        pose = self.modelo.atualizar(mouse_relativo)
        self.desenhista.desenhar(pose, desloca_x, desloca_y)
        return pose


def criar_avatar(tela, config, itens_acima=()):
    """Cria o avatar se a configuracao permitir; None = usar o sprite."""
    if not (config or {}).get("avatar_vivo", True):
        return None
    try:
        avatar = AvatarVivo(tela)
        for item in itens_acima:
            tela.tag_raise(item)
        return avatar
    except Exception as erro:
        print("Avatar vivo indisponivel, usando sprite:", erro)
        return None
