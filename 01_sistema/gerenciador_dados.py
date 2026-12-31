"""Gerenciamento e validacao dos dados operacionais do personagem."""
import threading


class DataManager:
    """Carrega e normaliza dados operacionais usando persistencia injetada."""

    def __init__(self, arquivo, carregar_json, salvar_json_atomico, logger=None):
        self.arquivo = arquivo
        self._salvar_json_atomico = salvar_json_atomico
        self.logger = logger or print
        self.lock = threading.RLock()
        padrao = {
            "notas": [],
            "lembretes": [],
            "flashcards": [],
            "foco_total": 0,
            "historico": [],
        }
        self.dados = carregar_json(arquivo, padrao)

        for chave in ("notas", "lembretes", "flashcards", "historico"):
            valor = self.dados.get(chave)
            if not isinstance(valor, list):
                self.dados[chave] = []
            else:
                self.dados[chave] = [
                    item for item in valor if isinstance(item, dict)
                ]

        foco_total = self.dados.get("foco_total", 0)
        if isinstance(foco_total, bool) or not isinstance(foco_total, (int, float)):
            self.dados["foco_total"] = 0
        else:
            self.dados["foco_total"] = max(0, int(foco_total))

    def salvar(self):
        try:
            self._salvar_json_atomico(self.arquivo, self.dados)
        except OSError as erro:
            self.logger("Erro ao salvar dados:", erro)
