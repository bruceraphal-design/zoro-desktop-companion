"""Comandos locais do Zoro (sem IA): navegador, notas, lembretes e afins.

Extraido de ``aplicacao.py`` na organizacao da Etapa 2; comportamento
identico, dependencias injetadas pela composicao.
"""
import os
import random
import shutil
import subprocess
import time
import webbrowser
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote_plus

from .aplicacao_constantes import sem_acento


class ComandosLocais:
    def __init__(self, *, abrir_programa, pasta, arquivo_entrada, dados,
                 dados_mgr, lock, estado_ui, memoria_conversa):
        self.abrir_programa = abrir_programa
        self.PASTA = pasta
        self.ARQUIVO_ENTRADA = arquivo_entrada
        self.dados = dados
        self.dados_mgr = dados_mgr
        self.lock = lock
        self.estado_ui = estado_ui
        self.MEMORIA_CONVERSA = memoria_conversa
        self.webbrowser = webbrowser
        self.quote_plus = quote_plus

    def executar(self, tarefa):
        texto, t = tarefa.strip(), sem_acento(tarefa)
        if t.startswith(("nao ","nunca ")): return None
        quer_abrir = t.startswith(("abrir ","abre ","acessar ","entrar no ","entrar na ","vai pro ","vai pra "))
        if t.startswith("pesquisar no youtube "):
            b = texto[21:].strip()
            if not b: return "[emocao: pensativo] Pesquisar o que no YouTube?"
            self.webbrowser.open("https://www.youtube.com/results?search_query=" + self.quote_plus(b))
            return f"[emocao: feliz] Pesquisei no YouTube: {b}"
        if t.startswith("abrir canal "):
            c = texto[12:].strip()
            if not c: return "[emocao: pensativo] Qual canal?"
            self.webbrowser.open("https://www.youtube.com/results?search_query=" + self.quote_plus(c))
            return f"[emocao: feliz] Procurei o canal: {c}"
        if t.startswith("tocar "):
            m = texto[6:].strip()
            if not m: return "[emocao: pensativo] Tocar o que?"
            self.webbrowser.open("https://www.youtube.com/results?search_query=" + self.quote_plus(m))
            return f"[emocao: feliz] Procurei pra tocar: {m}"
        if t == "youtube" or (quer_abrir and "youtube" in t): self.webbrowser.open("https://www.youtube.com"); return "[emocao: feliz] Abri o YouTube."
        if t == "spotify" or (quer_abrir and "spotify" in t): self.webbrowser.open("https://open.spotify.com"); return "[emocao: feliz] Abri o Spotify."
        if t == "whatsapp" or (quer_abrir and "whatsapp" in t): self.webbrowser.open("https://web.whatsapp.com"); return "[emocao: feliz] Abri o WhatsApp Web."
        if quer_abrir and ("bloco de notas" in t or "notepad" in t): return self.abrir_programa(["notepad.exe"], "o bloco de notas")
        if quer_abrir and "calculadora" in t: return self.abrir_programa(["calc.exe"], "a calculadora")
        if t in ("downloads","abrir downloads","abre downloads"):
            pasta = Path.home() / "Downloads"
            if not pasta.exists(): return "[emocao: bravo] Pasta Downloads nao encontrada."
            try: os.startfile(pasta); return "[emocao: feliz] Abri a pasta Downloads."
            except Exception as e: return f"[emocao: bravo] Nao consegui abrir Downloads: {e}"
        if t.startswith("pesquisar no google "):
            b = texto[20:].strip()
            if not b: return "[emocao: pensativo] Pesquisar o que?"
            self.webbrowser.open("https://www.google.com/search?q=" + self.quote_plus(b))
            return f"[emocao: feliz] Pesquisei no Google: {b}"
        if t.startswith("pesquisar "):
            b = texto[10:].strip()
            if not b: return "[emocao: pensativo] Pesquisar o que?"
            self.webbrowser.open("https://www.google.com/search?q=" + self.quote_plus(b))
            return f"[emocao: feliz] Pesquisei: {b}"
        if t.startswith("abrir site "):
            s = texto[11:].strip()
            if not s: return "[emocao: pensativo] Qual site?"
            if not s.startswith(("http://","https://")): s = "https://" + s
            self.webbrowser.open(s); return f"[emocao: feliz] Abri: {s}"
        if t == "google" or (quer_abrir and "google" in t): self.webbrowser.open("https://www.google.com"); return "[emocao: feliz] Abri o Google."
        if t == "fazer backup do codigo":
            pasta_backup = self.PASTA / "backup"; pasta_backup.mkdir(parents=True, exist_ok=True)
            destino = pasta_backup / f"robo_backup_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.py"
            shutil.copy2(self.ARQUIVO_ENTRADA, destino)
            return f"[emocao: feliz] Backup criado: {destino.name}"
        if t in ("ver codigo", "abrir codigo"):
            try: subprocess.Popen(["code", str(self.ARQUIVO_ENTRADA)])
            except Exception: return self.abrir_programa(["notepad.exe", str(self.ARQUIVO_ENTRADA)], "o codigo")
            return "[emocao: feliz] Abri o codigo pra voce ver."
        if t.startswith("nota:") or t.startswith("nota "):
            nota = texto[5:].strip()
            if not nota: return "[emocao: pensativo] Escreva depois de 'nota:'."
            with self.lock:
                self.dados["notas"].append({"texto":nota,"data":datetime.now().strftime("%d/%m %H:%M")}); self.dados_mgr.salvar()
            return f"[emocao: feliz] Anotei: {nota}"
        if t == "minhas notas":
            with self.lock: notas = list(self.dados["notas"][-5:])
            return "[emocao: pensativo] " + (" | ".join(n.get("texto","") for n in notas if isinstance(n,dict)) or "Sem notas.")
        if t in ("resumo da conversa", "quantas conversas", "historico da conversa"):
            with self.lock:
                historico = list(self.dados.get("historico", []))
            total = self.MEMORIA_CONVERSA.contar_interacoes(historico) if self.MEMORIA_CONVERSA else len(historico)
            return f"[emocao: pensativo] Tenho {total} interacoes recentes registradas."
        if t in ("limpar historico", "apagar historico", "esquecer conversa"):
            prazo = self.MEMORIA_CONVERSA.prazo_confirmacao(time.monotonic(), 30) if self.MEMORIA_CONVERSA else time.monotonic() + 30
            self.estado_ui["confirmar_limpar_historico_ate"] = prazo
            return "[emocao: pensativo] Isso apaga somente o historico de conversa, nao suas notas nem flashcards. Para confirmar em 30 segundos, digite: confirmar limpar historico"
        if t == "confirmar limpar historico":
            prazo = self.estado_ui.get("confirmar_limpar_historico_ate", 0.0)
            valido = self.MEMORIA_CONVERSA.confirmacao_valida(prazo, time.monotonic()) if self.MEMORIA_CONVERSA else prazo and time.monotonic() <= prazo
            self.estado_ui["confirmar_limpar_historico_ate"] = 0.0
            if not valido:
                return "[emocao: pensativo] A confirmacao expirou. Peça para limpar o historico novamente."
            with self.lock:
                self.dados["historico"] = []
                self.dados_mgr.salvar()
            return "[emocao: determinado] Historico de conversa apagado. Suas notas e flashcards continuam salvos."
        if t in ("cancelar limpeza", "cancelar apagar historico"):
            self.estado_ui["confirmar_limpar_historico_ate"] = 0.0
            return "[emocao: feliz] Limpeza cancelada."
        if t.startswith("lembrar "):
            try:
                partes = texto.rsplit(" em ",1); desc = partes[0][8:].strip(); minutos = int(partes[1].split()[0])
                if not desc or minutos <= 0: raise ValueError
                with self.lock:
                    self.dados["lembretes"].append({"texto":desc,"quando":(datetime.now()+timedelta(minutes=minutos)).isoformat()})
                    self.dados_mgr.salvar()
                return f"[emocao: determinado] Lembro em {minutos} min: {desc}"
            except (ValueError, IndexError): return "[emocao: pensativo] Exemplo: lembrar beber agua em 30"
        if t.startswith("foco "):
            try:
                minutos = int(t.split()[1])
                if minutos <= 0: raise ValueError
            except (ValueError, IndexError): return "[emocao: pensativo] Exemplo: foco 25"
            with self.lock:
                self.dados["lembretes"].append({"texto":f"Foco de {minutos} min acabou.",
                    "quando":(datetime.now()+timedelta(minutes=minutos)).isoformat(),"tipo":"foco","minutos":minutos})
                self.dados_mgr.salvar()
            return f"[emocao: determinado] Foco de {minutos} min iniciado."
        if t == "organizar downloads": return "[emocao: pensativo] Confirma? Digite: confirmar organizar"
        if t == "confirmar organizar":
            downloads = Path.home() / "Downloads"
            cats = {".pdf":"PDFs",".jpg":"Fotos",".jpeg":"Fotos",".png":"Fotos",".gif":"Fotos",".webp":"Fotos",
                    ".mp4":"Videos",".zip":"Compactados",".rar":"Compactados",".docx":"Documentos",".txt":"Documentos",
                    ".xlsx":"Planilhas",".csv":"Planilhas"}
            if not downloads.exists(): return "[emocao: bravo] Pasta Downloads nao encontrada."
            movidos = erros = 0
            for arq in list(downloads.iterdir()):
                if not arq.is_file(): continue
                nome = cats.get(arq.suffix.lower())
                if not nome: continue
                pasta_dest = downloads / nome; pasta_dest.mkdir(exist_ok=True)
                destino = pasta_dest / arq.name
                if destino.exists(): continue
                try: shutil.move(str(arq), str(destino)); movidos += 1
                except OSError: erros += 1
            return f"[emocao: feliz] Organizacao concluida: {movidos} movidos; {erros} erros."
        if t == "resumo do meu dia":
            with self.lock: return f"[emocao: pensativo] Notas: {len(self.dados['notas'])} | Foco: {self.dados['foco_total']} min | Lembretes: {len(self.dados['lembretes'])}"
        if t == "revisar":
            with self.lock: cartoes = [c for c in self.dados["flashcards"] if isinstance(c,dict) and c.get("pergunta")]
            return f"[emocao: determinado] Pergunta: {random.choice(cartoes)['pergunta']}" if cartoes else "[emocao: pensativo] Sem flashcards."
        return None
    
