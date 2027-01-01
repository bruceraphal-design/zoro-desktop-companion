"""Avatar vivo vetorial do Zoro, desenhado em tempo real no Canvas.

Personagem desenhado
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


# Paleta do avatar: espadachim original de cabelo verde e bandana branca,
# no estilo escolhido pelo Raphael (opcao 3). Personagem original, sem
# copiar nenhum anime.
PELE = "#f6cfae"
PELE_SOMBRA = "#e2a87e"
PELE_LUZ = "#ffe3c4"
CABELO = "#3e7d4e"
CABELO_SOMBRA = "#2b5c39"
CABELO_LUZ = "#79b47e"
BANDANA = "#f4f1e6"
BANDANA_SOMBRA = "#d8d2bd"
ROUPA = "#232b33"
ROUPA_SOMBRA = "#161d24"
ROUPA_LUZ = "#33414d"
INTERNO = "#e8e6da"
FAIXA = "#14665a"
DETALHE = "#2fae8f"
OLHO = "#1e6b4a"
OLHO_ESCURO = "#10231a"


class DesenhistaAvatarTk:
    """Espadachim de cabelo verde desenhado em vetor, itens reaproveitados.

    Cabelo espetado em camadas (tras, franja, mechas laterais e luz),
    bandana branca com cauda, brinco com tassel, quimono escuro cruzado
    com faixa verde e cabo de espada atras do ombro. A movimentacao vem
    toda do ModeloAvatar; aqui so coordenadas por frame.
    """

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
        pol = lambda cor, suave=False: t.create_polygon(
            0, 0, smooth=suave, fill=cor, outline="")
        # Fundo: cabo da espada e cauda da bandana.
        i["espada_cabo"] = pol("#20262c")
        i["espada_guarda"] = t.create_oval(0, 0, 0, 0, fill="#8a94a0", outline="")
        i["espada_tassel"] = pol(FAIXA)
        i["cauda_bandana"] = pol(BANDANA_SOMBRA, suave=True)
        i["cabelo_tras"] = pol(CABELO_SOMBRA)
        # Bracos com manga larga e maos.
        i["braco_esq"] = pol(ROUPA_SOMBRA, suave=True)
        i["braco_dir"] = pol(ROUPA_SOMBRA, suave=True)
        i["mao_esq"] = t.create_oval(0, 0, 0, 0, fill=PELE, outline="")
        i["mao_dir"] = t.create_oval(0, 0, 0, 0, fill=PELE, outline="")
        # Torso: quimono escuro, interno claro cruzado e faixa verde.
        i["torso"] = pol(ROUPA, suave=True)
        i["interno"] = pol(INTERNO)
        i["gola_esq"] = pol(ROUPA_LUZ)
        i["gola_dir"] = pol(ROUPA_SOMBRA)
        i["faixa"] = pol(FAIXA)
        i["faixa_no"] = t.create_oval(0, 0, 0, 0, fill=DETALHE, outline="")
        i["tassel_roupa"] = pol(FAIXA)
        # Cabeca.
        i["pescoco"] = t.create_polygon(0, 0, smooth=True, fill=PELE_SOMBRA, outline="")
        i["orelha_esq"] = t.create_oval(0, 0, 0, 0, fill=PELE, outline="")
        i["orelha_dir"] = t.create_oval(0, 0, 0, 0, fill=PELE, outline="")
        i["brinco"] = t.create_oval(0, 0, 0, 0, fill=DETALHE, outline="")
        i["brinco_tassel"] = pol(FAIXA)
        i["rosto"] = pol(PELE, suave=True)
        i["rosto_sombra"] = pol(PELE_SOMBRA, suave=True)
        i["cabelo_frente"] = pol(CABELO)
        i["mecha_esq"] = pol(CABELO)
        i["mecha_dir"] = pol(CABELO_SOMBRA)
        i["bandana"] = pol(BANDANA)
        i["bandana_no"] = t.create_oval(0, 0, 0, 0, fill=BANDANA_SOMBRA, outline="")
        i["cabelo_luz"] = pol(CABELO_LUZ)
        i["bochecha_esq"] = t.create_oval(0, 0, 0, 0, fill="#f0a58a", outline="")
        i["bochecha_dir"] = t.create_oval(0, 0, 0, 0, fill="#f0a58a", outline="")
        for lado in ("esq", "dir"):
            i[f"olho_branco_{lado}"] = t.create_oval(0, 0, 0, 0, fill="white", outline="")
            i[f"iris_{lado}"] = t.create_oval(0, 0, 0, 0, fill=OLHO, outline="")
            i[f"pupila_{lado}"] = t.create_oval(0, 0, 0, 0, fill=OLHO_ESCURO, outline="")
            i[f"brilho_{lado}"] = t.create_oval(0, 0, 0, 0, fill="white", outline="")
            i[f"palpebra_{lado}"] = t.create_arc(0, 0, 0, 0, style="arc",
                                                 outline=OLHO_ESCURO, width=3.5)
            i[f"sobrancelha_{lado}"] = t.create_line(0, 0, 0, 0, fill=CABELO_SOMBRA,
                                                     width=4.5, capstyle="round")
        i["nariz"] = t.create_line(0, 0, 0, 0, fill=PELE_SOMBRA, width=2.5,
                                   capstyle="round", smooth=True)
        i["boca_aberta"] = t.create_oval(0, 0, 0, 0, fill="#8c4a3a", outline="")
        i["boca"] = t.create_arc(0, 0, 0, 0, style="arc", outline="#9c5a44", width=3)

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
        hx = cx + pose.inclinacao_cabeca * 1.6
        hy = base - 236 + resp  # centro do rosto
        ombro_y = base - 142 + resp * 0.7
        balanco_braco = pose.balanco * 1.4
        onda = pose.balanco * 2.2  # cauda da bandana e tassels balancam

        # Cabo da espada atras do ombro esquerdo, com tassel.
        t.coords(i["espada_cabo"], cx - 122, ombro_y - 132, cx - 106, ombro_y - 138,
                 cx - 66, ombro_y - 36, cx - 82, ombro_y - 30)
        t.coords(i["espada_guarda"], cx - 128, ombro_y - 148, cx - 102, ombro_y - 130)
        t.coords(i["espada_tassel"], cx - 116, ombro_y - 132,
                 cx - 124 + onda, ombro_y - 86, cx - 112 + onda, ombro_y - 82,
                 cx - 108, ombro_y - 130)
        # Cauda longa da bandana caindo pelo lado esquerdo.
        t.coords(i["cauda_bandana"], hx - 52, hy - 44, hx - 96 + onda, hy + 44,
                 hx - 88 + onda, hy + 96, hx - 66 + onda, hy + 40,
                 hx - 44, hy - 30)
        # Cabelo de tras: volume espetado ao redor da cabeca.
        t.coords(i["cabelo_tras"],
                 hx - 58, hy + 34, hx - 78, hy - 6, hx - 62, hy - 20,
                 hx - 84, hy - 52, hx - 58, hy - 58, hx - 70, hy - 92,
                 hx - 38, hy - 84, hx - 30, hy - 112, hx - 6, hy - 92,
                 hx + 14, hy - 116, hx + 28, hy - 90, hx + 58, hy - 104,
                 hx + 56, hy - 74, hx + 82, hy - 76, hx + 66, hy - 44,
                 hx + 84, hy - 30, hx + 62, hy - 8, hx + 66, hy + 30,
                 hx + 44, hy + 12, hx - 40, hy + 14)

        # Bracos com manga larga.
        t.coords(i["braco_esq"], cx - 66, ombro_y + 14, cx - 100, ombro_y + 58,
                 cx - 92 + balanco_braco, base - 26, cx - 58, base - 34)
        t.coords(i["braco_dir"], cx + 66, ombro_y + 14, cx + 100, ombro_y + 58,
                 cx + 92 + balanco_braco, base - 26, cx + 58, base - 34)
        t.coords(i["mao_esq"], cx - 98 + balanco_braco, base - 38,
                 cx - 80 + balanco_braco, base - 20)
        t.coords(i["mao_dir"], cx + 80 + balanco_braco, base - 38,
                 cx + 98 + balanco_braco, base - 20)
        # Torso: quimono escuro.
        t.coords(i["torso"], cx - 84, base, cx - 88, ombro_y + 30,
                 cx - 52, ombro_y - 4, cx + 52, ombro_y - 4, cx + 88, ombro_y + 30,
                 cx + 84, base)
        # Interno claro em V cruzado.
        t.coords(i["interno"], cx - 26, ombro_y + 4, cx + 26, ombro_y + 4,
                 cx + 10, base - 30, cx - 34, base - 30)
        t.coords(i["gola_esq"], cx - 40, ombro_y, cx - 8, ombro_y + 6,
                 cx + 22, base - 44, cx + 6, base - 36, cx - 30, ombro_y + 26)
        t.coords(i["gola_dir"], cx + 40, ombro_y, cx + 8, ombro_y + 6,
                 cx - 26, base - 52, cx - 12, base - 44, cx + 30, ombro_y + 26)
        # Faixa verde diagonal com no e tassel.
        t.coords(i["faixa"], cx - 58, base - 66, cx + 58, base - 96,
                 cx + 58, base - 78, cx - 58, base - 48)
        t.coords(i["faixa_no"], cx + 34, base - 96, cx + 52, base - 78)
        t.coords(i["tassel_roupa"], cx + 40, base - 80,
                 cx + 36 + onda, base - 38, cx + 50 + onda, base - 38,
                 cx + 48, base - 80)

        # Pescoco, orelhas, brinco e rosto afilado com queixo.
        t.coords(i["pescoco"], hx - 16, hy + 44, hx + 16, hy + 44,
                 hx + 20, ombro_y + 20, hx - 20, ombro_y + 20)
        t.coords(i["orelha_esq"], hx - 56, hy - 6, hx - 42, hy + 18)
        t.coords(i["orelha_dir"], hx + 42, hy - 6, hx + 56, hy + 18)
        t.coords(i["brinco"], hx + 45, hy + 16, hx + 53, hy + 24)
        t.coords(i["brinco_tassel"], hx + 46, hy + 24,
                 hx + 44 + onda * 0.6, hy + 52, hx + 54 + onda * 0.6, hy + 52,
                 hx + 52, hy + 24)
        t.coords(i["rosto"], hx - 46, hy - 52, hx - 48, hy - 6,
                 hx - 38, hy + 34, hx - 16, hy + 60, hx, hy + 68,
                 hx + 16, hy + 60, hx + 38, hy + 34, hx + 48, hy - 6,
                 hx + 46, hy - 52, hx + 24, hy - 64, hx - 24, hy - 64)
        # Sombra suave de um lado do rosto.
        t.coords(i["rosto_sombra"], hx + 20, hy - 58, hx + 46, hy - 50,
                 hx + 48, hy - 6, hx + 38, hy + 34, hx + 16, hy + 60,
                 hx + 8, hy + 62, hx + 26, hy + 20, hx + 28, hy - 30)

        # Franja espetada caindo sobre a testa, pontas irregulares.
        t.coords(i["cabelo_frente"],
                 hx - 52, hy - 30, hx - 66, hy - 72, hx - 44, hy - 66,
                 hx - 48, hy - 98, hx - 22, hy - 80, hx - 12, hy - 108,
                 hx + 4, hy - 84, hx + 26, hy - 106, hx + 34, hy - 78,
                 hx + 58, hy - 92, hx + 54, hy - 58, hx + 70, hy - 62,
                 hx + 52, hy - 28, hx + 40, hy - 48, hx + 30, hy - 26,
                 hx + 16, hy - 50, hx + 2, hy - 30, hx - 12, hy - 54,
                 hx - 24, hy - 32, hx - 38, hy - 52)
        # Mechas laterais emoldurando o rosto.
        t.coords(i["mecha_esq"], hx - 52, hy - 44, hx - 62, hy + 6,
                 hx - 50, hy + 40, hx - 40, hy + 8, hx - 42, hy - 36)
        t.coords(i["mecha_dir"], hx + 52, hy - 44, hx + 62, hy + 6,
                 hx + 50, hy + 40, hx + 40, hy + 8, hx + 42, hy - 36)
        # Bandana branca sobre a testa, com no lateral.
        t.coords(i["bandana"], hx - 52, hy - 74, hx + 52, hy - 78,
                 hx + 54, hy - 58, hx - 50, hy - 54)
        t.coords(i["bandana_no"], hx - 62, hy - 72, hx - 46, hy - 56)
        # Luz no topo do cabelo.
        t.coords(i["cabelo_luz"], hx - 30, hy - 92, hx - 10, hy - 104,
                 hx + 14, hy - 100, hx - 2, hy - 88, hx - 22, hy - 86)

        # Bochechas (aparecem na expressao feliz).
        estado_bochecha = "normal" if pose.bochecha > 0.25 else "hidden"
        for lado, sinal in (("esq", -1), ("dir", 1)):
            item = i[f"bochecha_{lado}"]
            t.itemconfigure(item, state=estado_bochecha)
            bx = hx + sinal * 32
            t.coords(item, bx - 10, hy + 24, bx + 10, hy + 37)

        # Olhos expressivos: branco, iris verde seguindo o mouse, pupila,
        # brilho e cilio superior grosso que acompanha o piscar.
        abertura = max(0.04, pose.abertura_olhos)
        for lado, sinal in (("esq", -1), ("dir", 1)):
            ex = hx + sinal * 21 + pose.olhar_x * 0.35
            ey = hy + 4 + pose.olhar_y * 0.3
            altura = 11 * abertura
            t.coords(i[f"olho_branco_{lado}"], ex - 10, ey - altura,
                     ex + 10, ey + altura)
            ix, iy = ex + pose.olhar_x, ey + pose.olhar_y
            raio = 5.6 * min(1.0, abertura + 0.25)
            t.coords(i[f"iris_{lado}"], ix - raio, iy - raio, ix + raio, iy + raio)
            t.coords(i[f"pupila_{lado}"], ix - raio * 0.45, iy - raio * 0.45,
                     ix + raio * 0.45, iy + raio * 0.45)
            t.coords(i[f"brilho_{lado}"], ix - 2.6, iy - 3.8, ix + 0.4, iy - 0.8)
            t.coords(i[f"palpebra_{lado}"], ex - 11, ey - 13, ex + 11, ey + 11)
            t.itemconfigure(i[f"palpebra_{lado}"], start=15, extent=150)
            sy = hy - 16 + pose.sobrancelha
            incl = pose.inclinacao_sobrancelha * sinal
            t.coords(i[f"sobrancelha_{lado}"], ex - 11, sy + incl,
                     ex + 11, sy - incl)

        t.coords(i["nariz"], hx + pose.olhar_x * 0.4, hy + 14,
                 hx + 3 + pose.olhar_x * 0.4, hy + 26, hx - 2, hy + 30)

        # Boca confiante: arco do sorriso ou oval aberto ao falar.
        boca_y = hy + 46
        if pose.boca_abertura > 0.12:
            largura = 10 + pose.boca_curva * 3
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
                t.coords(i["boca"], hx - 15, boca_y - 12 - curva * 4,
                         hx + 15, boca_y + 8 + curva * 6)
                t.itemconfigure(i["boca"], start=200, extent=140)
            else:
                t.coords(i["boca"], hx - 13, boca_y + 2,
                         hx + 13, boca_y + 20)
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


def criar_avatar(tela, itens_acima=()):
    """Cria o avatar vivo; None = personagem oculto (sem fallback de imagem)."""
    try:
        avatar = AvatarVivo(tela)
        for item in itens_acima:
            tela.tag_raise(item)
        return avatar
    except Exception as erro:
        print("AVISO: avatar vivo indisponivel; personagem oculto:", erro)
        return None
