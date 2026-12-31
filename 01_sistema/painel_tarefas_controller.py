"""Coordena a central de tarefas sem importar a interface Tk no carregamento."""
import importlib


class ControladorPainelTarefas:
    """Monta as ações do painel e controla a abertura de uma única janela."""

    def __init__(
        self,
        parent,
        personagem,
        abrir_conversa,
        abrir_aulas,
        fila,
        acao_personagem,
        alternar_pausa,
        ocultar_personagem,
        fechar_programa,
        escolher,
        falar,
        erro_interface,
        criar_painel=None,
        registrar_log=print,
    ):
        self.parent = parent
        self.personagem = personagem
        self.abrir_conversa = abrir_conversa
        self.abrir_aulas = abrir_aulas
        self.fila = fila
        self.acao_personagem = acao_personagem
        self.alternar_pausa = alternar_pausa
        self.ocultar_personagem = ocultar_personagem
        self.fechar_programa = fechar_programa
        self.escolher = escolher
        self.falar = falar
        self.erro_interface = erro_interface
        self.criar_painel = criar_painel
        self.registrar_log = registrar_log
        self.painel = None

    def _caminhar(self):
        self.personagem.direcao = self.escolher((-1, 1))
        self.acao_personagem("WALK", 4.0)

    def criar_acoes(self):
        return {
            "conversar": self.abrir_conversa,
            "aulas": self.abrir_aulas,
            "notas": lambda: self.fila.put("minhas notas"),
            "flashcards": lambda: self.fila.put("revisar"),
            "caminhar": self._caminhar,
            "correr": lambda: self.acao_personagem("RUN", 3.0),
            "pular": lambda: self.personagem.pular(
                -700.0, self.personagem.direcao * 100.0
            ),
            "treinar": lambda: self.acao_personagem("TRAINING", 3.0),
            "espada": lambda: self.acao_personagem("ATTACK", 1.5),
            "descansar": lambda: self.acao_personagem("SLEEP", 8.0),
            "pausar": self.alternar_pausa,
            "ocultar": self.ocultar_personagem,
            "sair": self.fechar_programa,
        }

    def _obter_fabrica_painel(self):
        if self.criar_painel is not None:
            return self.criar_painel
        modulo = importlib.import_module("01_sistema.painel_tarefas")
        return modulo.PainelTarefas

    def abrir(self, _evento=None):
        if self.painel is not None:
            try:
                if self.painel.janela.winfo_exists():
                    self.painel.janela.deiconify()
                    self.painel.janela.lift()
                    self.painel.janela.focus_force()
                    return self.painel
            except (self.erro_interface, AttributeError):
                self.painel = None

        try:
            fabrica = self._obter_fabrica_painel()
            self.painel = fabrica(self.parent, self.criar_acoes())
            return self.painel
        except Exception as erro:
            self.registrar_log(
                "Erro ao abrir painel de tarefas:",
                type(erro).__name__,
                erro,
            )
            self.falar("Nao consegui abrir o painel de tarefas.", "bravo", 5)
            return None
