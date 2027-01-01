"""Consome eventos da fila da interface sem depender de widgets Tk.""" 
import queue


MAPA_ACOES = {
    "think": "THINK",
    "feliz": "HAPPY",
    "bravo": "ANGRY",
    "surpreso": "SURPRISED",
    "surprised": "SURPRISED",
    "cansado": "SLEEP",
    "pensativo": "THINK",
    "determinado": "TALK",
    "training": "TRAINING",
    "happy": "HAPPY",
    "idle": "IDLE",
}


class ControladorEventosUI:
    """Processa mensagens da fila e agenda a próxima leitura."""

    def __init__(
        self,
        fila,
        estado_ui,
        personagem,
        encerrar,
        agendar,
        relogio,
        abrir_aulas,
        mostrar_codigo,
        protegidos,
        registrar_log=print,
        intervalo_ms=80,
        solicitar_encerramento=None,
        abrir_painel=None,
    ):
        self.fila = fila
        self.estado_ui = estado_ui
        self.personagem = personagem
        self.encerrar = encerrar
        self.agendar = agendar
        self.relogio = relogio
        self.abrir_aulas = abrir_aulas
        self.mostrar_codigo = mostrar_codigo
        self.abrir_painel = abrir_painel
        self.protegidos = protegidos
        self.registrar_log = registrar_log
        self.intervalo_ms = intervalo_ms
        self.solicitar_encerramento = (
            solicitar_encerramento or self.encerrar.set
        )

    def _registrar_erro(self, mensagem, erro):
        try:
            self.registrar_log(mensagem, erro)
        except Exception:
            pass

    def atualizar(self):
        """Processa a fila e mantém o ciclo vivo diante de falhas isoladas."""
        if self.encerrar.is_set():
            return

        try:
            while not self.encerrar.is_set():
                try:
                    mensagem = self.fila.get_nowait()
                except queue.Empty:
                    break

                try:
                    self._processar_mensagem(mensagem)
                except Exception as erro:
                    self._registrar_erro(
                        "Erro ao processar evento da interface:", erro
                    )
        finally:
            self._agendar_proxima_leitura()

    def _processar_mensagem(self, mensagem):
        acao = mensagem.pop("acao", None)
        codigo = mensagem.pop("codigo", None)
        aula = mensagem.pop("aulas", None)
        painel = mensagem.pop("painel", None)
        segundos = mensagem.pop("proteger_segundos", None)
        self.estado_ui.update(mensagem)

        agora = self.relogio()
        if segundos is not None:
            self.estado_ui["proteger_ate"] = (
                agora + segundos if segundos > 0 else 0.0
            )
        self.personagem.ultima_interacao = agora

        if aula:
            # True = só abrir a sala; texto = abrir naquela aula.
            self.abrir_aulas(aula if isinstance(aula, str) else None)
        if painel and self.abrir_painel is not None:
            self.abrir_painel()
        if codigo:
            try:
                self.mostrar_codigo(codigo)
            except Exception as erro:
                self._registrar_erro("Erro ao mostrar imagem do codigo:", erro)

        estado = MAPA_ACOES.get(acao)
        z = self.personagem
        if (
            estado
            and z.no_chao
            and not z.arrastando
            and z.estado not in self.protegidos
        ):
            z.ir(estado, 2.5, reiniciar=True, forcar=True)

    def _agendar_proxima_leitura(self):
        if self.encerrar.is_set():
            return
        try:
            self.agendar(self.intervalo_ms, self.atualizar)
        except Exception as erro:
            self._registrar_erro("Falha ao reagendar eventos da interface:", erro)
            self.solicitar_encerramento()
