"""Cerebro do Zoro: fila de tarefas, respostas e lembretes.

Extraido de ``aplicacao.py`` na organizacao da Etapa 2; comportamento
identico, dependencias injetadas pela composicao.
"""
import queue
import re
from datetime import datetime

from .aplicacao_constantes import sem_acento


class Cerebro:
    def __init__(self, *, fila, encerrar, enviar_ui, comando_local,
                 responder_agentes, responder_python, perguntar_ia, dados,
                 dados_mgr, lock, conversa):
        self.fila = fila
        self.encerrar = encerrar
        self.enviar_ui = enviar_ui
        self.comando_local = comando_local
        self.responder_agentes = responder_agentes
        self.responder_python = responder_python
        self.perguntar_ia = perguntar_ia
        self.dados = dados
        self.dados_mgr = dados_mgr
        self.lock = lock
        self.CONVERSA = conversa

    def executar_tarefa(self, tarefa):
        self.enviar_ui(ocupado=True, texto="Pensando...", emocao="pensativo", acao="think", proteger_segundos=0)
        try:
            resposta = self.comando_local(tarefa); eh_python = False
            if resposta is None:
                resposta = self.responder_agentes(tarefa)
            if resposta is None:
                resposta = self.responder_python(tarefa); eh_python = resposta is not None
            if resposta is None and sem_acento(tarefa).startswith("criar flashcards"):
                tema = sem_acento(tarefa)[len("criar flashcards"):].strip(" :")
                if tema.startswith("sobre "):
                    tema = tema[len("sobre "):].strip()
                if not tema:
                    resposta = ("[emocao: pensativo] Flashcards sobre o que? "
                                "Exemplo: criar flashcards sobre while")
                    texto_ia = None
                else:
                    texto_ia = self.perguntar_ia("Crie exatamente 5 flashcards, PERGUNTA | RESPOSTA, 1 por linha. Tema: " + tema)
                novos = []
                if texto_ia:
                    for linha in texto_ia.splitlines():
                        if "|" in linha:
                            p, s = linha.split("|",1)
                            p = re.sub(r"^\s*[-*]?\s*\d+[.)]\s*", "", p).strip(); s = s.strip()
                            if p and s: novos.append({"pergunta":p,"resposta":s})
                if novos:
                    with self.lock: self.dados.setdefault("flashcards", []).extend(novos); self.dados_mgr.salvar()
                    resposta = (f"[emocao: feliz] Criei {len(novos)} flashcards. "
                                "Digite revisar para praticar.")
                elif resposta is None:
                    resposta = ("[emocao: bravo] Não consegui criar os flashcards "
                                "agora (IA indisponível ou resposta fora do formato). "
                                "Tente de novo: criar flashcards sobre while")
            if resposta is None: resposta = self.perguntar_ia(tarefa)
            if not resposta: resposta = "[emocao: bravo] Não consegui falar com a IA. Verifique a chave e a internet. Enquanto isso, digite ajuda para ver os comandos locais."
            if self.CONVERSA is not None:
                emocao, resposta = self.CONVERSA.separar_emocao(resposta)
            else:
                emocao = "determinado"
                achou = re.search(r"\[emocao:\s*([^\]]+)\]", resposta)
                if achou:
                    emocao = achou.group(1).strip().lower()
                    resposta = (resposta[:achou.start()] + resposta[achou.end():]).strip()
            with self.lock:
                self.dados["historico"] = (self.dados["historico"] + [{"u":tarefa,"z":resposta}])[-20:]; self.dados_mgr.salvar()
            segundos = 45 if eh_python else max(10, min(35, len(resposta) / 9))
            self.enviar_ui(ocupado=False, texto=resposta, emocao=emocao, acao=emocao, proteger_segundos=segundos)
        except Exception as e:
            print("Erro ao executar tarefa:", e)
            self.enviar_ui(ocupado=False, texto=f"Ocorreu um erro: {e}", emocao="bravo", acao="bravo", proteger_segundos=15)
    
    def cerebro(self):
        while not self.encerrar.is_set():
            try: tarefa = self.fila.get(timeout=0.35)
            except queue.Empty: tarefa = None
            if tarefa:
                try: executar_tarefa(tarefa)
                finally: self.fila.task_done()
            try:
                agora, vencidos = datetime.now(), []
                with self.lock:
                    restantes = []
                    for lemb in self.dados["lembretes"]:
                        if not isinstance(lemb, dict): continue
                        try: quando = datetime.fromisoformat(lemb["quando"])
                        except (KeyError, TypeError, ValueError): continue
                        (vencidos if quando <= agora else restantes).append(lemb)
                    if vencidos:
                        self.dados["lembretes"] = restantes
                        for lemb in vencidos:
                            if lemb.get("tipo") == "foco": self.dados["foco_total"] += lemb.get("minutos",0)
                        self.dados_mgr.salvar()
                for lemb in vencidos:
                    self.enviar_ui(texto="LEMBRETE: " + str(lemb.get("texto","")), emocao="surpreso",
                              acao="surprised", proteger_segundos=30)
            except Exception as e: print("Erro nos lembretes:", e)
