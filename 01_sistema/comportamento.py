"""Decisoes de comportamento do personagem sem dependencia direta de Tkinter."""
import math
import random


class BehaviorController:
    """Atualiza energia, humor, interacoes e estados do personagem por injecao."""

    def __init__(
        self,
        zoro,
        estado_ui,
        estados_protegidos,
        estados_temporarios,
        acoes,
        largura_janela,
        altura_janela,
        obter_posicao,
        texto_protegido,
        falar,
        random_module=None,
    ):
        self.zoro = zoro
        self.estado_ui = estado_ui
        self.estados_protegidos = estados_protegidos
        self.estados_temporarios = estados_temporarios
        self.acoes = tuple(acoes)
        self.largura_janela = largura_janela
        self.altura_janela = altura_janela
        self.obter_posicao = obter_posicao
        self.texto_protegido = texto_protegido
        self.falar = falar
        self.random = random_module or random

    def escolher(self, opcoes, pesos):
        pares = [
            (opcao, peso)
            for opcao, peso in zip(opcoes, pesos)
            if opcao not in self.zoro.ultimas_acoes
        ] or list(zip(opcoes, pesos))
        escolha = self.random.choices(
            [opcao for opcao, _ in pares],
            weights=[peso for _, peso in pares],
            k=1,
        )[0]
        self.zoro.ultimas_acoes.append(escolha)
        return escolha

    def atualizar(self, agora, dt, mouse_x, mouse_y):
        z = self.zoro
        if z.estado == "SLEEP":
            z.energia = min(1.0, z.energia + dt * 0.02)
            z.tedio = 0.0
        else:
            z.energia = max(0.0, z.energia - dt * 0.002)

        z.tedio = (
            min(1.0, z.tedio + dt * 0.01)
            if z.estado == "IDLE"
            else max(0.0, z.tedio - dt * 0.05)
        )

        if (
            z.frame.terminou
            and z.estado in ("WAKE", "LAND", "ATTACK", "SURPRISED")
            and not z.arrastando
        ):
            if z.estado == "WAKE":
                proximo = z.pendente_apos_acordar or "IDLE"
                z.pendente_apos_acordar = None
                z.ultima_interacao = agora
                z.ir(
                    proximo if proximo in ("TALK", "IDLE") else "IDLE",
                    3.0 if proximo == "TALK" else 0,
                    forcar=True,
                )
            elif z.estado == "LAND" and abs(z.velocidade_x) > 60:
                z.direcao = 1 if z.velocidade_x > 0 else -1
                z.ir(
                    "RUN" if abs(z.velocidade_x) > 130 else "WALK",
                    self.random.uniform(1.5, 3.0),
                    forcar=True,
                )
            else:
                z.ir("IDLE", forcar=True)
            return

        if (
            z.arrastando
            or self.estado_ui["ocupado"]
            or z.estado in self.estados_protegidos
        ):
            return

        if self.texto_protegido():
            z.ultima_interacao = agora
            if z.estado in ("WALK", "RUN"):
                z.ir("IDLE")
            return

        sem_interacao = agora - z.ultima_interacao
        if z.no_chao and z.estado not in ("SLEEP", "WAKE") and (
            sem_interacao > 40
            or (z.energia < 0.15 and sem_interacao > 15)
        ):
            z.ir("SLEEP", reiniciar=True, forcar=True)
            return

        if z.estado == "SLEEP":
            if z.fim_estado:
                if agora >= z.fim_estado:
                    z.ir("WAKE", 0, reiniciar=True, forcar=True)
            elif z.energia >= 1.0:
                z.ir("WAKE", 0, reiniciar=True, forcar=True)
            return

        if (
            z.estado in self.estados_temporarios
            and z.fim_estado
            and agora >= z.fim_estado
        ):
            z.ir("IDLE")

        posicao_x, posicao_y = self.obter_posicao()
        centro_x = posicao_x + self.largura_janela / 2
        centro_y = posicao_y + self.altura_janela * 0.60 + z.pulo_y
        distancia = math.hypot(mouse_x - centro_x, mouse_y - centro_y)
        perto = (
            distancia < 170
            and z.no_chao
            and z.estado not in ("DRAGGING", "JUMP", "FALL", "LAND")
        )

        if perto:
            if not z.olhando_desde:
                z.olhando_desde = agora
            if agora - z.olhando_desde < 4:
                if (
                    z.estado in ("WALK", "RUN")
                    and agora >= z.seguir_cursor_ate
                ):
                    z.ir("IDLE")
                z.direcao = 1 if mouse_x > centro_x else -1
                if z.estado == "IDLE":
                    z.proxima_acao = max(z.proxima_acao, agora + 0.5)
                return
            if z.estado == "IDLE" and self.random.random() < 0.01:
                z.seguir_cursor_ate = agora + self.random.uniform(2.0, 4.0)
                z.direcao = 1 if mouse_x > centro_x else -1
                z.ir("WALK", 4.0, reiniciar=True)
                return
        else:
            z.olhando_desde = 0.0

        if z.estado in ("WALK", "RUN") and z.fim_estado and agora >= z.fim_estado:
            z.ir("IDLE")

        if z.estado == "IDLE" and agora >= z.proxima_piscada:
            z.proxima_piscada = agora + self.random.uniform(3.5, 7.0)
            if self.random.random() < 0.92:
                z.ir("BLINK", 0.16, reiniciar=True, forcar=True)
                return

        if z.estado == "IDLE" and agora >= z.proxima_acao:
            # Prioriza movimentos silenciosos; falas espontaneas ficam menos frequentes.
            pesos = (
                25 + z.tedio * 18,
                3 + z.energia * 7,
                15,
                8 + z.energia * 7,
                32 - z.tedio * 12,
            )
            escolha = self.escolher(
                ("andar", "correr", "acao", "pular", "parado"),
                pesos,
            )
            if escolha == "andar":
                z.direcao = self.random.choice((-1, 1))
                z.ir("WALK", self.random.uniform(2.5, 5.0), reiniciar=True)
            elif escolha == "correr":
                z.direcao = self.random.choice((-1, 1))
                z.ir("RUN", self.random.uniform(1.5, 3.0), reiniciar=True)
            elif escolha == "acao":
                disponiveis = [
                    acao for acao in self.acoes
                    if acao[1] not in z.ultimas_acoes
                ] or list(self.acoes)
                nome, frase, duracao = self.random.choice(disponiveis)
                z.ultimas_acoes.append(frase)
                self.falar(frase)
                z.ir(nome, duracao, reiniciar=True)
            elif escolha == "pular":
                z.pular(
                    self.random.choice((-560.0, -650.0)),
                    self.random.uniform(-45.0, 45.0),
                )
            z.proxima_acao = agora + self.random.uniform(10.0, 18.0)
