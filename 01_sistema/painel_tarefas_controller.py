"""Coordena a central de tarefas sem importar a interface Tk no carregamento."""
import importlib


class ControladorPainelTarefas:
    """Monta as acoes do painel e controla a abertura de uma unica janela.

    Sem avatar/boneco (decisao do Raphael, 2027-01-01): so estudo,
    conversa, revisao e controles do programa.
    """

    def __init__(self, parent, abrir_conversa, abrir_aulas, fila,
                 alternar_pausa, ocultar, fechar_programa, falar,
                 erro_interface, criar_painel=None, registrar_log=print):
        self.parent = parent
        self.abrir_conversa = abrir_conversa
        self.abrir_aulas = abrir_aulas
        self.fila = fila
        self.alternar_pausa = alternar_pausa
        self.ocultar = ocultar
        self.fechar_programa = fechar_programa
        self.falar = falar
        self.erro_interface = erro_interface
        self.criar_painel = criar_painel
        self.registrar_log = registrar_log
        self.painel = None

    def criar_acoes(self):
        return {
            "conversar": self.abrir_conversa,
            "aulas": self.abrir_aulas,
            "notas": lambda: self.fila.put("minhas notas"),
            "flashcards": lambda: self.fila.put("revisar"),
            "pausar": self.alternar_pausa,
            "ocultar": self.ocultar,
            "sair": self.fechar_programa,
        }

    def _obter_fabrica_painel(self):
        if self.criar_painel is not None:
            return self.criar_painel
        modulo = importlib.import_module("01_sistema.painel_tarefas")
        return modulo.PainelTarefas

    def visivel(self):
        try:
            return self.painel is not None and bool(self.painel.janela.winfo_exists())
        except (self.erro_interface, AttributeError):
            return False

    def fechar(self):
        if self.painel is not None:
            try:
                self.painel.fechar()
            except (self.erro_interface, AttributeError):
                pass
            self.painel = None

    def abrir(self, _evento=None):
        if self.visivel():
            try:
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
            self.registrar_log("Erro ao abrir painel de tarefas:",
                               type(erro).__name__, erro)
            self.falar("Nao consegui abrir o painel de tarefas.", "bravo", 5)
            return None
