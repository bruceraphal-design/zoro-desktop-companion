"""Reproducao e transformacao de quadros sem dependencia direta da janela Tk."""
import math
from collections import OrderedDict


class AnimationPlayer:
    """Reproduz sprites e completa movimentos com poses leves geradas localmente.

    Dependencias de imagem e conversao para PhotoImage sao injetadas pelo runtime,
    permitindo testar a logica sem criar uma janela Tk.
    """

    def __init__(
        self,
        clips,
        animation_registry,
        canvas_size,
        image_module,
        photo_factory,
    ):
        self.clips = clips
        self.animation_registry = animation_registry
        self.canvas_size = tuple(canvas_size)
        self.image_module = image_module
        self.photo_factory = photo_factory
        self.estado = "idle"
        self.indice = 0
        self.acumulado = 0.0
        self.tempo = 0.0
        self.terminou = False
        self._cache = OrderedDict()

    def trocar(self, estado, reiniciar=False):
        if estado == self.estado and not reiniciar:
            return
        self.estado = estado if estado in self.clips else "idle"
        self.indice = 0
        self.acumulado = 0.0
        self.tempo = 0.0
        self.terminou = False

    def atualizar(self, dt):
        self.tempo += dt
        quadros = self.clips.get(self.estado, self.clips["idle"])
        intervalo, loop, _ = self.animation_registry.get(
            self.estado, (0.16, True, None)
        )
        self.acumulado += dt

        # Uma pose unica ainda pode ter duracao (ex.: piscada).
        if len(quadros) <= 1:
            self.indice = 0
            if loop:
                self.acumulado %= intervalo
                self.terminou = False
            elif self.acumulado >= intervalo:
                self.acumulado = intervalo
                self.terminou = True
            return

        while self.acumulado >= intervalo:
            self.acumulado -= intervalo
            if self.indice + 1 >= len(quadros):
                if loop:
                    self.indice = 0
                else:
                    self.indice = len(quadros) - 1
                    self.terminou = True
                    self.acumulado = 0.0
                    break
            else:
                self.indice += 1

    def fase_ciclo(self, frequencia_fallback):
        """Sincroniza o movimento corporal com os quadros reais do sprite."""
        quadros = self.clips.get(self.estado, self.clips["idle"])
        intervalo, loop, _ = self.animation_registry.get(
            self.estado, (0.16, True, None)
        )
        if loop and len(quadros) > 1 and intervalo > 0:
            progresso = self.indice + min(1.0, self.acumulado / intervalo)
            return progresso * (2.0 * math.pi / len(quadros))
        return self.tempo * frequencia_fallback

    def movimento(self):
        """Movimentos de apoio mais perceptiveis, sincronizados com o sprite."""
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
            # A folha de ataque ja contem a pose e o arco do golpe.
            if len(self.clips.get("sword", ())) > 1:
                impacto = max(0.0, 1.0 - abs(t - 0.22) * 4.0)
                return 0.0, -impacto * 3.0, 0.0, 1.0, 1.0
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

    def foto(self, direcao, angulo=0.0, escala_x=1.0, escala_y=1.0):
        """Aplica poses quantizadas e reaproveita imagens transformadas."""
        quadros = self.clips.get(self.estado, self.clips["idle"])
        quadro = quadros[min(self.indice, len(quadros) - 1)]

        angulo = round(float(angulo) / 2.0) * 2.0
        escala_x = max(0.92, min(1.08, float(escala_x)))
        escala_y = max(0.92, min(1.08, float(escala_y)))
        escala_x = round(escala_x / 0.02) * 0.02
        escala_y = round(escala_y / 0.02) * 0.02
        chave = (
            id(quadro),
            direcao,
            int(angulo / 2.0),
            int(round(escala_x * 50)),
            int(round(escala_y * 50)),
        )

        imagem_cache = self._cache.get(chave)
        if imagem_cache is not None:
            self._cache.move_to_end(chave)
            return imagem_cache

        imagem_lib = self.image_module
        imagem = (
            quadro.transpose(imagem_lib.Transpose.FLIP_LEFT_RIGHT)
            if direcao == 1
            else quadro
        )
        largura, altura = imagem.size
        nova_largura = min(self.canvas_size[0], max(1, round(largura * escala_x)))
        nova_altura = min(self.canvas_size[1], max(1, round(altura * escala_y)))
        if nova_largura != largura or nova_altura != altura:
            imagem = imagem.resize(
                (nova_largura, nova_altura),
                imagem_lib.Resampling.BICUBIC,
            )
            quadro_pose = imagem_lib.new(
                "RGBA", self.canvas_size, (0, 0, 0, 0)
            )
            quadro_pose.alpha_composite(
                imagem,
                (
                    (self.canvas_size[0] - nova_largura) // 2,
                    self.canvas_size[1] - nova_altura,
                ),
            )
            imagem = quadro_pose
        if angulo:
            imagem = imagem.rotate(
                angulo,
                resample=imagem_lib.Resampling.BICUBIC,
                expand=False,
            )

        foto = self.photo_factory(imagem)
        self._cache[chave] = foto
        self._cache.move_to_end(chave)
        while len(self._cache) > 72:
            self._cache.popitem(last=False)
        return foto
