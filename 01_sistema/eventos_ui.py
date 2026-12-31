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
    ):
        self.fila = fila
        self.estado_ui = estado_ui
        self.personagem = personagem
        self.encerrar = encerrar
        self.agendar = agendar
        self.relogio = relogio
        self.abrir_aulas = abrir_aulas
        self.mostrar_codigo = mostrar_codigo
        self.protegidos = protegidos
        self.registrar_log = registrar_log
        self.intervalo_ms = intervalo_ms

    def atualizar(self):
        while True:
            try:
                mensagem = self.fila.get_nowait()
            except queue.Empty:
                break

            acao = mensagem.pop("acao", None)
            codigo = mensagem.pop("codigo", None)
            aula = mensagem.pop("aulas", None)
            segundos = mensagem.pop("proteger_segundos", None)
            self.estado_ui.update(mensagem)

            agora = self.relogio()
            if segundos is not None:
                self.estado_ui["proteger_ate"] = (
                    agora + segundos if segundos > 0 else 0.0
                )
            self.personagem.ultima_interacao = agora

            if aula:
                self.abrir_aulas(aula)
            if codigo:
                try:
                    self.mostrar_codigo(codigo)
                except Exception as erro:
                    self.registrar_log(
                        "Erro ao mostrar imagem do codigo:",
                        erro,
                    )

            estado = MAPA_ACOES.get(acao)
            z = self.personagem
            if (
                estado
                and z.no_chao
                and not z.arrastando
                and z.estado not in self.protegidos
            ):
                z.ir(estado, 2.5, reiniciar=True, forcar=True)

        if not self.encerrar.is_set():
            self.agendar(self.intervalo_ms, self.atualizar)
