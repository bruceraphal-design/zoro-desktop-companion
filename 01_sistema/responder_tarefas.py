"""Respostas locais de tarefa: manual Python e agentes.

Extraido de ``aplicacao.py`` na organizacao da Etapa 2; comportamento
identico, dependencias injetadas pela composicao.
"""
import importlib
import re
from datetime import datetime

from .aplicacao_constantes import sem_acento


class ResponderTarefas:
    def __init__(self, *, carregar_json, salvar_json_atomico, manual_arq,
                 observador_arq, memoria_arq, servicos_agentes, enviar_ui):
        self.carregar_json = carregar_json
        self.salvar_json_atomico = salvar_json_atomico
        self.MANUAL_ARQ = manual_arq
        self.OBSERVADOR_ARQ = observador_arq
        self.MEMORIA_ARQ = memoria_arq
        self.SERVICOS_AGENTES = servicos_agentes
        self.enviar_ui = enviar_ui
        self._avisou_manual = False

    def responder_python(self, tarefa):
        termo_inicial = sem_acento(tarefa)
        if termo_inicial in (
                "abrir sala de estudos", "sala de estudos", "abrir aulas",
                "aulas", "aula de hoje", "estudar", "comecar jornada",
                "jornada de aprendizagem"):
            self.enviar_ui(aulas=True, texto="Bora pra aula de hoje?")
            return "[emocao: determinado] Abrindo a sala de estudos."
        if termo_inicial in (
                "abrir menu", "menu", "abrir painel", "painel de tarefas",
                "central de tarefas"):
            self.enviar_ui(painel=True, texto="Aqui está o menu.")
            return "[emocao: determinado] Abrindo a central de tarefas."

        comandos = self.carregar_json(self.MANUAL_ARQ, {})
        if not comandos:
            if not self._avisou_manual:
                print("AVISO: manual nao encontrado em", self.MANUAL_ARQ); self._avisou_manual = True
            return None
        termo = sem_acento(tarefa)
        for prefixo in ("o que e ","como usar ","como usa ","me ensina ","me explica ","explica ","ensina "):
            if termo.startswith(prefixo): termo = termo[len(prefixo):].strip(" ?!."); break
        if self.SERVICOS_AGENTES is not None:
            nome, cmd = self.SERVICOS_AGENTES.buscar_comando(termo)
        else:
            nome = cmd = None
            for n, d in sorted(comandos.items(), key=lambda item: -len(item[0])):
                if termo == sem_acento(n) or re.search(r"(?<![a-z0-9_])" + re.escape(sem_acento(n)) + r"(?![a-z0-9_])", termo):
                    nome, cmd = n, d
                    break
        if not cmd or not isinstance(cmd, dict): return None
        obs = self.carregar_json(self.OBSERVADOR_ARQ, {})
        aviso = ""
        item_obs = (
            self.SERVICOS_AGENTES.consultar_observacao(nome)
            if self.SERVICOS_AGENTES is not None else obs.get(nome)
        )
        if isinstance(item_obs, dict):
            aviso = f"Você já perguntou {nome} {item_obs.get('vezes',1)}x, travou em: {item_obs.get('onde_travou','ainda não sei')}. "
        nivel = (
            self.SERVICOS_AGENTES.nivel_atual()
            if self.SERVICOS_AGENTES is not None
            else self.carregar_json(self.MEMORIA_ARQ, {}).get("nivel", 1)
        )
        try: nivel = int(nivel)
        except (TypeError, ValueError): nivel = 1
        liberado = (
            self.SERVICOS_AGENTES.pode_mostrar(cmd)
            if self.SERVICOS_AGENTES is not None
            else int(cmd.get("nivel", 1) or 1) <= nivel
        )
        if not liberado:
            resposta = f"[emocao: pensativo] {aviso}{str(cmd.get('titulo') or nome)} ainda depende de tópicos que você precisa dominar primeiro. Nível demonstrado: {nivel}. Veja o mapa da trilha na sala de estudos."
        else:
            resposta = f"[emocao: determinado] {aviso}A aula está aberta."
            self.enviar_ui(aulas=nome, texto="Bora pra aula?")
        try:
            if self.SERVICOS_AGENTES is not None:
                self.SERVICOS_AGENTES.registrar_observacao(nome)
            else:
                agora = datetime.now().strftime("%d/%m %H:%M")
                item = obs.get(nome, {})
                if not isinstance(item, dict):
                    item = {}
                item["vezes"] = int(item.get("vezes", 0)) + 1
                item["ultima_vez"] = agora
                item.setdefault("onde_travou", "ainda nao sei")
                obs[nome] = item
                self.salvar_json_atomico(self.OBSERVADOR_ARQ, obs)
        except (OSError, TypeError, ValueError) as e:
            print("Observador nao salvou:", e)
        return resposta
    
    def responder_agentes(self, tarefa):
        """Encaminha pedidos especificos ao agente responsavel."""
        if self.SERVICOS_AGENTES is None:
            return None
    
        try:
            supervisor = importlib.import_module(
                "01_sistema.agentes.agente5_supervisor.agente5"
            )
            texto = sem_acento(tarefa)
            if texto.startswith("corrigir codigo:"):
                codigo = tarefa.split(":", 1)[1].strip()
                return supervisor.processar(tarefa, codigo=codigo)["resposta"]
    
            agente = supervisor.selecionar_agente(tarefa)
            if agente in ("corretor", "memoria", "boneco"):
                return supervisor.processar(tarefa)["resposta"]
        except (ImportError, KeyError, TypeError, ValueError) as erro:
            print("Aviso: nao consegui encaminhar ao agente:", erro)
        return None
    
    
