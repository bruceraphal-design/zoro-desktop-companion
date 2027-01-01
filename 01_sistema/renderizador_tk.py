"""Renderiza o personagem no Canvas sem importar Tkinter ou Pillow."""
import math
import textwrap
from types import SimpleNamespace


class RenderizadorZoroTk:
    """Mantém o estado do frame e desenha usando dependências injetadas."""

    MAX_FALHAS_CONSECUTIVAS = 5

    def __init__(self, contexto):
        self.contexto = SimpleNamespace(**contexto)
        self.ultimo_tempo = self.contexto.relogio()
        self.ultimo_texto_balao = None
        self.ultima_geometria = None
        self.estados_canvas = {}
        self.coordenadas_canvas = {}
        self.proximo_frame = None
        self.fps_agendado = None
        self.intervalo_frame_atual = None
        self.ultimo_tempo_frame = None
        self.falhas_consecutivas = 0
        self.ultimo_erro = None

    def desenhar(self):
        c = self.contexto
        if c.encerrar.is_set():
            return

        self.intervalo_frame_atual = None
        self.ultimo_tempo_frame = None
        try:
            self._desenhar_frame()
        except Exception as erro:
            self.ultimo_erro = erro
            self.falhas_consecutivas += 1
            if self.falhas_consecutivas == 1:
                self._registrar_erro("Erro ao desenhar frame:", erro)
            if self.intervalo_frame_atual is None:
                self._solicitar_encerramento()
            elif self.falhas_consecutivas >= self.MAX_FALHAS_CONSECUTIVAS:
                self._registrar_erro(
                    "Renderização interrompida após falhas consecutivas. Último erro:",
                    self.ultimo_erro,
                )
                self._solicitar_encerramento()
        else:
            self.falhas_consecutivas = 0
        finally:
            self._agendar_proximo_frame()

    def _desenhar_frame(self):
        c = self.contexto
        fps_atual = max(10, min(c.fps_maximo, int(c.config["fps"])))
        intervalo = c.intervalo_frame(fps_atual)
        if fps_atual != self.fps_agendado:
            self.fps_agendado = fps_atual
            self.proximo_frame = None

        agora = c.relogio()
        self.ultimo_tempo_frame = agora
        self.intervalo_frame_atual = intervalo
        dt = c.limitar_delta_tempo(agora - self.ultimo_tempo, intervalo)
        self.ultimo_tempo = agora

        if not c.config["pausado"]:
            if c.config["animacoes"]:
                c.controlador_comportamento.atualizar(
                    agora,
                    dt,
                    c.janela.winfo_pointerx(),
                    c.janela.winfo_pointery(),
                )
                bateu, evento_fisica = c.personagem.mov.atualizar(
                    dt,
                    c.personagem.estado,
                    c.personagem.arrastando,
                )
                if bateu and c.personagem.estado in ("WALK", "RUN"):
                    c.personagem.direcao = bateu
                    c.personagem.ir("IDLE")
                if (
                    evento_fisica == "caindo"
                    and c.personagem.estado == "JUMP"
                ):
                    c.personagem.ir("FALL", reiniciar=True, forcar=True)
                if evento_fisica in ("aterrissou", "aterrissou_janela"):
                    c.personagem.ir("LAND", 0, reiniciar=True, forcar=True)
                    if c.config["som"]:
                        c.janela.bell()
                c.personagem.frame.trocar(
                    c.animacao_do_estado.get(c.personagem.estado, "idle")
                )
                c.personagem.frame.atualizar(dt)
                if c.personagem.frame.terminou:
                    _, _, proximo = c.animation_registry.get(
                        c.personagem.frame.estado,
                        (0.16, False, "idle"),
                    )
                    if proximo and c.personagem.estado not in ("JUMP", "FALL"):
                        c.personagem.ir(
                            proximo.upper(),
                            reiniciar=True,
                            forcar=True,
                        )

            desloca_x, desloca_y, angulo, escala_x, escala_y = (
                c.personagem.frame.movimento()
            )
            avatar = getattr(c, "avatar_vivo", None)
            live2d = getattr(c, "avatar_live2d", None)
            usando_live2d = False
            if live2d is not None and getattr(live2d, "ativo", False):
                try:
                    usando_live2d = live2d.sincronizar(
                        c.personagem.estado,
                        texto=str(c.estado_ui.get("texto") or ""),
                        emocao=str(c.estado_ui.get("emocao") or ""),
                        ocupado=bool(c.estado_ui.get("ocupado")),
                    )
                except Exception as erro:
                    self._registrar_erro(
                        "AVISO: avatar Live2D falhou; personagem "
                        "procedural de volta:", erro)
                    try:
                        live2d.fechar()
                    except Exception:
                        pass
                    usando_live2d = False
            if usando_live2d:
                # Personagem e o modelo Live2D: procedural escondido.
                if avatar is not None and not getattr(
                        self, "_procedural_oculto", False):
                    self._procedural_oculto = True
                    try:
                        avatar.ocultar()
                    except Exception:
                        pass
            elif avatar is None:
                if not getattr(self, "_avisou_sem_avatar", False):
                    self._avisou_sem_avatar = True
                    self._registrar_erro(
                        "AVISO: avatar vivo indisponivel; personagem oculto.",
                        "",
                    )
            else:
                if getattr(self, "_procedural_oculto", False):
                    self._procedural_oculto = False
                    try:
                        avatar.mostrar()
                    except Exception:
                        pass
                try:
                    avatar.definir_estado(c.personagem.estado)
                    if c.estado_ui.get("texto") and c.personagem.estado == "TALK":
                        avatar.falar(0.4)
                    mouse_relativo = (
                        c.janela.winfo_pointerx() - (c.pos_x() + 160),
                        c.janela.winfo_pointery() - (c.pos_y() + 234),
                    )
                    avatar.desenhar_frame(
                        mouse_relativo,
                        desloca_x,
                        c.personagem.pulo_y + desloca_y,
                    )
                except Exception as erro:
                    # Sem fallback de imagem: oculta o personagem, nao cai.
                    self._registrar_erro(
                        "AVISO: avatar vivo falhou; personagem oculto:", erro
                    )
                    c.avatar_vivo = None
                    self._avisou_sem_avatar = True
                    try:
                        avatar.ocultar()
                    except Exception:
                        pass

            item_corte = c.itens_canvas["corte"]
            item_corte_brilho = c.itens_canvas["corte_brilho"]
            if c.personagem.estado == "ATTACK":
                inicio_corte = int((agora * 720.0) % 360)
                if c.estado_mudou(self.estados_canvas, item_corte, "normal"):
                    c.tela.itemconfigure(item_corte, state="normal")
                    c.tela.tag_raise(item_corte)
                if c.estado_mudou(
                    self.estados_canvas,
                    item_corte_brilho,
                    "normal",
                ):
                    c.tela.itemconfigure(item_corte_brilho, state="normal")
                    c.tela.tag_raise(item_corte_brilho)
                c.tela.itemconfigure(
                    item_corte,
                    start=inicio_corte,
                    extent=125,
                )
                c.tela.itemconfigure(
                    item_corte_brilho,
                    start=inicio_corte + 8,
                    extent=105,
                )
            else:
                if c.estado_mudou(self.estados_canvas, item_corte, "hidden"):
                    c.tela.itemconfigure(item_corte, state="hidden")
                if c.estado_mudou(
                    self.estados_canvas,
                    item_corte_brilho,
                    "hidden",
                ):
                    c.tela.itemconfigure(item_corte_brilho, state="hidden")

            estado_sombra = "hidden" if usando_live2d else "normal"
            if c.estado_mudou(
                    self.estados_canvas, c.itens_canvas["sombra"],
                    estado_sombra):
                c.tela.itemconfigure(
                    c.itens_canvas["sombra"], state=estado_sombra)
            largura_sombra = max(
                40,
                90 - abs(c.personagem.pulo_y) * 0.05 - abs(desloca_y) * 0.7,
            )
            coords_sombra = (
                160 - largura_sombra,
                452,
                160 + largura_sombra,
                466,
            )
            item_sombra = c.itens_canvas["sombra"]
            if c.coordenadas_mudaram(
                self.coordenadas_canvas,
                item_sombra,
                coords_sombra,
                precisao=1,
            ):
                c.tela.coords(item_sombra, *coords_sombra)

            texto = str(c.estado_ui["texto"] or "")
            mostrar_balao = bool(texto) and (
                c.personagem.estado != "SLEEP" or c.texto_protegido()
            )
            estado_balao = "normal" if mostrar_balao else "hidden"
            itens_balao = (
                c.itens_canvas["balao"],
                c.itens_canvas["bico"],
                c.itens_canvas["texto"],
            )
            for item in itens_balao:
                if c.estado_mudou(
                    self.estados_canvas,
                    item,
                    estado_balao,
                ):
                    c.tela.itemconfigure(item, state=estado_balao)

            if mostrar_balao and texto != self.ultimo_texto_balao:
                self.ultimo_texto_balao = texto
                exibido = texto[:317] + "..." if len(texto) > 320 else texto
                linhas_texto = textwrap.wrap(
                    exibido,
                    width=30,
                    break_long_words=True,
                    break_on_hyphens=False,
                ) or [""]
                if len(linhas_texto) > 10:
                    linhas_texto = linhas_texto[:10]
                    linhas_texto[-1] = linhas_texto[-1][:27] + "..."
                altura = 24 + len(linhas_texto) * 14
                c.tela.coords(
                    c.itens_canvas["balao"],
                    15,
                    5,
                    305,
                    5 + altura,
                )
                c.tela.coords(
                    c.itens_canvas["bico"],
                    150,
                    5 + altura,
                    170,
                    5 + altura,
                    160,
                    22 + altura,
                )
                c.tela.coords(
                    c.itens_canvas["texto"],
                    160,
                    5 + altura / 2,
                )
                c.tela.itemconfigure(
                    c.itens_canvas["texto"],
                    text="\n".join(linhas_texto),
                    font=("Arial", 9, "bold"),
                )

            for indice, item in enumerate(c.itens_canvas["zzz"]):
                if c.personagem.estado == "SLEEP":
                    if c.estado_mudou(self.estados_canvas, item, "normal"):
                        c.tela.itemconfigure(item, state="normal")
                    c.tela.coords(
                        item,
                        255 + indice * 14 + math.sin(agora * 2 + indice) * 4,
                        150 - ((agora * 18 + indice * 22) % 55),
                    )
                elif c.estado_mudou(self.estados_canvas, item, "hidden"):
                    c.tela.itemconfigure(item, state="hidden")

            estado_pensando = "normal" if c.estado_ui["ocupado"] else "hidden"
            item_pensando = c.itens_canvas["pensando"]
            if c.estado_mudou(
                self.estados_canvas,
                item_pensando,
                estado_pensando,
            ):
                c.tela.itemconfigure(item_pensando, state=estado_pensando)

            geometria = f"+{int(c.pos_x())}+{int(c.pos_y())}"
            if geometria != self.ultima_geometria:
                c.janela.geometry(geometria)
                self.ultima_geometria = geometria

    def _solicitar_encerramento(self):
        solicitar = getattr(
            self.contexto,
            "solicitar_encerramento",
            self.contexto.encerrar.set,
        )
        solicitar()

    def _registrar_erro(self, mensagem, erro):
        registrar_log = getattr(self.contexto, "registrar_log", print)
        try:
            registrar_log(mensagem, erro)
        except Exception:
            pass

    def _agendar_proximo_frame(self):
        c = self.contexto
        if c.encerrar.is_set():
            return
        if self.intervalo_frame_atual is None or self.ultimo_tempo_frame is None:
            return

        try:
            atraso, self.proximo_frame = c.calcular_agendamento_frame(
                self.ultimo_tempo_frame,
                c.relogio(),
                self.intervalo_frame_atual,
                self.proximo_frame,
            )
            c.janela.after(atraso, self.desenhar)
        except Exception as erro:
            self._registrar_erro("Falha ao reagendar renderização:", erro)
            self._solicitar_encerramento()
