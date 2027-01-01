"""Tempo e movimento corporal do personagem, sem imagens nem Tkinter."""
import math


class AnimationPlayer:
    """Controla duracao/termino dos estados e o movimento de apoio do avatar.

    Nao carrega quadros: o personagem e o avatar vivo vetorial, e este
    relogio apenas diz em que fase do estado ele esta.
    """

    def __init__(self, animation_registry):
        self.animation_registry = animation_registry
        self.estado = "idle"
        self.tempo = 0.0
        self.terminou = False

    def trocar(self, estado, reiniciar=False):
        if estado == self.estado and not reiniciar:
            return
        self.estado = estado if estado in self.animation_registry else "idle"
        self.tempo = 0.0
        self.terminou = False

    def atualizar(self, dt):
        duracao, loop, _ = self.animation_registry.get(
            self.estado, (0.16, True, None)
        )
        self.tempo += dt
        if loop:
            if duracao > 0:
                self.tempo %= duracao
            self.terminou = False
        elif self.tempo >= duracao:
            self.tempo = duracao
            self.terminou = True

    def fase_ciclo(self, frequencia_fallback):
        """Fase do ciclo corporal (caminhada/corrida) pelo tempo do estado."""
        duracao, loop, _ = self.animation_registry.get(
            self.estado, (0.16, True, None)
        )
        if loop and duracao > 0:
            return (self.tempo / duracao) * 2.0 * math.pi
        return self.tempo * frequencia_fallback

    def movimento(self):
        """Movimentos de apoio do avatar por estado."""
        t = self.tempo
        seno = math.sin
        if self.estado == "walk":
            fase = self.fase_ciclo(11.5)
            passo = seno(fase)
            inclinacao = seno(fase * 0.5) * 11.0
            return (
                passo * 4.0,
                abs(passo) * 15.0,
                inclinacao,
                1.0 + abs(passo) * 0.045,
                0.90 + abs(passo) * 0.025,
            )
        if self.estado == "run":
            fase = self.fase_ciclo(17.0)
            passo = seno(fase)
            return (
                passo * 7.0,
                abs(passo) * 19.0,
                passo * 16.0,
                1.07,
                0.88 + abs(passo) * 0.045,
            )
        if self.estado == "jump":
            subida = max(0.0, seno(min(t, 0.45) * math.pi / 0.9))
            return 0.0, -subida * 15.0, seno(t * 5.0) * 8.0, 1.08, 0.90
        if self.estado == "fall":
            return seno(t * 5.0) * 7.0, 0.0, 17.0 + seno(t * 4.0) * 4.0, 1.0, 1.0
        if self.estado == "land":
            impacto = max(0.0, 1.0 - t * 3.0)
            retorno = max(0.0, 1.0 - t * 5.0)
            return 0.0, 0.0, seno(t * 18.0) * retorno * 2.0, 1.0 + impacto * 0.10, 1.0 - impacto * 0.18
        if self.estado == "sleep":
            respirar = seno(t * 2.4)
            return 0.0, respirar * 2.5, -9.0 + respirar, 1.0, 1.0 + respirar * 0.025
        if self.estado == "wake":
            tremor = seno(t * 17.0) * 9.0 * max(0.0, 1.0 - t * 1.8)
            return 0.0, -max(0.0, 1.0 - t * 2.0) * 3.0, tremor, 1.0, 1.0
        if self.estado == "think":
            pulso = seno(t * 2.5)
            return pulso * 4.0, pulso * 2.5, pulso * 5.0, 1.0 + abs(pulso) * 0.008, 1.0
        if self.estado == "happy":
            pulo = abs(seno(t * 8.5))
            return 0.0, -pulo * 13.0, seno(t * 8.5) * 6.0, 1.035, 0.965
        if self.estado == "angry":
            tremor = seno(t * 27.0)
            return tremor * 5.0, abs(tremor) * 2.0, tremor * 3.0, 1.0 + abs(tremor) * 0.012, 1.0
        if self.estado == "surprised":
            pulso = abs(seno(t * 10.0))
            return 0.0, -pulso * 3.0, seno(t * 12.0) * 2.0, 1.0 + pulso * 0.07, 1.0 + pulso * 0.04
        if self.estado == "training":
            golpe = seno(t * 9.0)
            return golpe * 9.0, abs(golpe) * 13.0, golpe * 19.0, 1.08, 0.89
        if self.estado == "sword":
            corte = seno(t * 21.0)
            impacto = max(0.0, 1.0 - abs(t - 0.12) * 5.0)
            return corte * 14.0, -impacto * 10.0, corte * 25.0, 1.10, 0.86
        respiracao = seno(t * 3.0)
        return (
            0.0,
            respiracao * 3.5,
            seno(t * 1.8) * 2.2,
            1.0 + abs(respiracao) * 0.006,
            1.0 + respiracao * 0.03,
        )

