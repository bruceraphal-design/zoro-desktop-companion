"""Comandos locais do Zoro (sem IA): navegador, notas, lembretes e afins.

Extraido de ``aplicacao.py`` na organizacao da Etapa 2; dependencias
injetadas pela composicao. Auditoria de telas/comandos da Etapa 2:
ajuda local, argumentos por palavra, unidades de tempo, confirmacao
previa obrigatoria e flashcards com resposta.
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

    @staticmethod
    def _argumento(texto, palavras_prefixo):
        """Texto depois do comando, sem depender de posicao fixa de letra."""
        partes = texto.split(None, palavras_prefixo)
        resto = partes[palavras_prefixo] if len(partes) > palavras_prefixo else ""
        return resto.strip(" :")

    def executar(self, tarefa):
        texto, t = tarefa.strip(), sem_acento(tarefa)
        if ":" in t and not t.startswith(("nota:", "anotar:", "corrigir")):
            # "pesquisar no youtube: while" == "pesquisar no youtube while"
            t = t.replace(":", " ", 1)
        if t.startswith(("nao ", "nunca ")):
            return None
        if t in ("ajuda", "comandos", "o que voce sabe fazer",
                 "o que voce pode fazer", "menu de comandos"):
            return ("[emocao: pensativo] Comandos que eu entendo sem IA: "
                    "abrir sala de estudos · abrir menu · nota: texto · "
                    "minhas notas · revisar (flashcards) · mostrar resposta · "
                    "lembrar beber água em 30 · foco 25 · resumo do meu dia · "
                    "pesquisar termo · pesquisar no youtube termo · "
                    "tocar música · abrir youtube/google/spotify/whatsapp/"
                    "calculadora · downloads · organizar downloads · "
                    "limpar histórico. Também respondo: o que é while?")
        quer_abrir = t.startswith(("abrir ", "abre ", "acessar ", "entrar no ",
                                   "entrar na ", "vai pro ", "vai pra "))
        if t == "pesquisar no youtube" or t.startswith("pesquisar no youtube "):
            b = self._argumento(texto, 3)
            if not b:
                return "[emocao: pensativo] Pesquisar o que no YouTube? Exemplo: pesquisar no youtube python"
            self.webbrowser.open("https://www.youtube.com/results?search_query=" + self.quote_plus(b))
            return f"[emocao: feliz] Pesquisei no YouTube: {b}"
        if t == "abrir canal" or t.startswith("abrir canal "):
            c = self._argumento(texto, 2)
            if not c:
                return "[emocao: pensativo] Qual canal? Exemplo: abrir canal python"
            self.webbrowser.open("https://www.youtube.com/results?search_query=" + self.quote_plus(c))
            return f"[emocao: feliz] Procurei o canal: {c}"
        if t == "tocar" or t.startswith("tocar "):
            m = self._argumento(texto, 1)
            if not m:
                return "[emocao: pensativo] Tocar o que? Exemplo: tocar lofi"
            self.webbrowser.open("https://www.youtube.com/results?search_query=" + self.quote_plus(m))
            return f"[emocao: feliz] Procurei pra tocar: {m}"
        if t == "youtube" or (quer_abrir and "youtube" in t):
            self.webbrowser.open("https://www.youtube.com")
            return "[emocao: feliz] Abri o YouTube."
        if t == "spotify" or (quer_abrir and "spotify" in t):
            self.webbrowser.open("https://open.spotify.com")
            return "[emocao: feliz] Abri o Spotify."
        if t == "whatsapp" or (quer_abrir and "whatsapp" in t):
            self.webbrowser.open("https://web.whatsapp.com")
            return "[emocao: feliz] Abri o WhatsApp Web."
        if t in ("bloco de notas", "notepad") or (
                quer_abrir and ("bloco de notas" in t or "notepad" in t)):
            return self.abrir_programa(["notepad.exe"], "o bloco de notas")
        if t == "calculadora" or (quer_abrir and "calculadora" in t):
            return self.abrir_programa(["calc.exe"], "a calculadora")
        if t in ("downloads", "abrir downloads", "abre downloads"):
            pasta = Path.home() / "Downloads"
            if not pasta.exists():
                return "[emocao: bravo] Pasta Downloads não encontrada."
            try:
                os.startfile(pasta)
                return "[emocao: feliz] Abri a pasta Downloads."
            except Exception as e:
                return f"[emocao: bravo] Não consegui abrir Downloads: {e}"
        if t == "pesquisar no google" or t.startswith("pesquisar no google "):
            b = self._argumento(texto, 3)
            if not b:
                return "[emocao: pensativo] Pesquisar o que no Google?"
            self.webbrowser.open("https://www.google.com/search?q=" + self.quote_plus(b))
            return f"[emocao: feliz] Pesquisei no Google: {b}"
        if t == "pesquisar" or t.startswith("pesquisar "):
            b = self._argumento(texto, 1)
            if not b:
                return "[emocao: pensativo] Pesquisar o que? Exemplo: pesquisar python"
            self.webbrowser.open("https://www.google.com/search?q=" + self.quote_plus(b))
            return f"[emocao: feliz] Pesquisei: {b}"
        if t == "abrir site" or t.startswith("abrir site "):
            resto = self._argumento(texto, 2)
            s = resto.split()[0] if resto else ""
            if not s:
                return "[emocao: pensativo] Qual site? Exemplo: abrir site example.com"
            if "." not in s and not s.startswith(("http://", "https://")):
                return "[emocao: pensativo] Isso não parece um site. Exemplo: abrir site example.com"
            if not s.startswith(("http://", "https://")):
                s = "https://" + s
            self.webbrowser.open(s)
            return f"[emocao: feliz] Abri: {s}"
        if t == "google" or (quer_abrir and "google" in t):
            self.webbrowser.open("https://www.google.com")
            return "[emocao: feliz] Abri o Google."
        if t in ("fazer backup do codigo", "fazer backup"):
            pasta_backup = self.PASTA / "backup"
            pasta_backup.mkdir(parents=True, exist_ok=True)
            destino = pasta_backup / f"robo_backup_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.py"
            shutil.copy2(self.ARQUIVO_ENTRADA, destino)
            return f"[emocao: feliz] Backup criado: {destino.name}"
        if t in ("ver codigo", "abrir codigo"):
            try:
                subprocess.Popen(["code", str(self.ARQUIVO_ENTRADA)])
            except Exception:
                return self.abrir_programa(
                    ["notepad.exe", str(self.ARQUIVO_ENTRADA)], "o código")
            return "[emocao: feliz] Abri o código pra você ver."
        if t.startswith(("nota:", "nota ", "anotar:", "anotar ")):
            if ":" in texto[:8]:
                nota = texto.split(":", 1)[1].strip()
            else:
                nota = self._argumento(texto, 1)
            if not nota:
                return "[emocao: pensativo] Escreva depois de 'nota:'. Exemplo: nota: revisar while"
            with self.lock:
                self.dados.setdefault("notas", []).append(
                    {"texto": nota, "data": datetime.now().strftime("%d/%m %H:%M")})
                self.dados_mgr.salvar()
            return f"[emocao: feliz] Anotei: {nota}. Veja com: minhas notas"
        if t in ("minhas notas", "notas", "ver notas"):
            with self.lock:
                notas = [n for n in self.dados.get("notas", [])
                         if isinstance(n, dict)][-5:]
            if not notas:
                return ("[emocao: pensativo] Você ainda não tem notas. "
                        "Crie uma assim: nota: revisar while amanhã")
            linhas = [
                f"{i}. {n.get('texto', '')}"
                + (f" ({n['data']})" if n.get("data") else "")
                for i, n in enumerate(notas, 1)
            ]
            return "[emocao: pensativo] Suas notas recentes:\n" + "\n".join(linhas)
        if t in ("resumo da conversa", "quantas conversas", "historico da conversa"):
            with self.lock:
                historico = list(self.dados.get("historico", []))
            total = (self.MEMORIA_CONVERSA.contar_interacoes(historico)
                     if self.MEMORIA_CONVERSA else len(historico))
            return f"[emocao: pensativo] Tenho {total} interações recentes registradas."
        if t in ("limpar historico", "apagar historico", "esquecer conversa"):
            prazo = (self.MEMORIA_CONVERSA.prazo_confirmacao(time.monotonic(), 30)
                     if self.MEMORIA_CONVERSA else time.monotonic() + 30)
            self.estado_ui["confirmar_limpar_historico_ate"] = prazo
            return ("[emocao: pensativo] Isso apaga somente o histórico de "
                    "conversa, não suas notas nem flashcards. Para confirmar "
                    "em 30 segundos, digite: confirmar limpar histórico")
        if t == "confirmar limpar historico":
            prazo = self.estado_ui.get("confirmar_limpar_historico_ate", 0.0)
            valido = (self.MEMORIA_CONVERSA.confirmacao_valida(prazo, time.monotonic())
                      if self.MEMORIA_CONVERSA
                      else prazo and time.monotonic() <= prazo)
            self.estado_ui["confirmar_limpar_historico_ate"] = 0.0
            if not valido:
                return "[emocao: pensativo] A confirmação expirou. Peça para limpar o histórico novamente."
            with self.lock:
                self.dados["historico"] = []
                self.dados_mgr.salvar()
            return "[emocao: determinado] Histórico de conversa apagado. Suas notas e flashcards continuam salvos."
        if t in ("cancelar limpeza", "cancelar apagar historico"):
            self.estado_ui["confirmar_limpar_historico_ate"] = 0.0
            return "[emocao: feliz] Limpeza cancelada."
        if t == "lembrar" or t.startswith("lembrar "):
            try:
                partes = texto.rsplit(" em ", 1)
                if len(partes) != 2:
                    raise ValueError
                desc = self._argumento(partes[0], 1)
                campos = sem_acento(partes[1]).split()
                valor = int(campos[0])
                unidade = campos[1] if len(campos) > 1 else "min"
                if unidade.startswith("hora"):
                    minutos = valor * 60
                elif unidade.startswith("min") or unidade == "m":
                    minutos = valor
                else:
                    raise ValueError
                if not desc or minutos <= 0:
                    raise ValueError
                with self.lock:
                    self.dados.setdefault("lembretes", []).append(
                        {"texto": desc,
                         "quando": (datetime.now() + timedelta(minutes=minutos)).isoformat()})
                    self.dados_mgr.salvar()
                quando = f"{valor} hora(s)" if unidade.startswith("hora") else f"{minutos} min"
                return f"[emocao: determinado] Lembro em {quando}: {desc}"
            except (ValueError, IndexError):
                return ("[emocao: pensativo] Exemplo: lembrar beber água em 30 "
                        "(ou: lembrar reunião em 2 horas)")
        if t == "foco" or t.startswith("foco "):
            try:
                campos = t.split()[1:]
                if campos and campos[0] == "de":
                    campos = campos[1:]
                valor = int(campos[0])
                minutos = (valor * 60 if len(campos) > 1
                           and campos[1].startswith("hora") else valor)
                if minutos <= 0:
                    raise ValueError
            except (ValueError, IndexError):
                return "[emocao: pensativo] Exemplo: foco 25 (minutos) ou foco 1 hora"
            with self.lock:
                self.dados.setdefault("lembretes", []).append(
                    {"texto": f"Foco de {minutos} min acabou.",
                     "quando": (datetime.now() + timedelta(minutes=minutos)).isoformat(),
                     "tipo": "foco", "minutos": minutos})
                self.dados_mgr.salvar()
            return f"[emocao: determinado] Foco de {minutos} min iniciado. Bons estudos!"
        if t == "organizar downloads":
            self.estado_ui["confirmar_organizar_ate"] = time.monotonic() + 30
            return ("[emocao: pensativo] Vou mover arquivos da pasta Downloads "
                    "para subpastas (PDFs, Fotos, Vídeos...), sem apagar nada. "
                    "Para confirmar em 30 segundos, digite: confirmar organizar")
        if t == "confirmar organizar":
            prazo = self.estado_ui.get("confirmar_organizar_ate", 0.0)
            self.estado_ui["confirmar_organizar_ate"] = 0.0
            if not prazo or time.monotonic() > prazo:
                return ("[emocao: pensativo] Primeiro peça: organizar downloads. "
                        "Depois confirme, para eu não mover nada sem você pedir.")
            downloads = Path.home() / "Downloads"
            cats = {".pdf": "PDFs", ".jpg": "Fotos", ".jpeg": "Fotos",
                    ".png": "Fotos", ".gif": "Fotos", ".webp": "Fotos",
                    ".mp4": "Vídeos", ".zip": "Compactados", ".rar": "Compactados",
                    ".docx": "Documentos", ".txt": "Documentos",
                    ".xlsx": "Planilhas", ".csv": "Planilhas"}
            if not downloads.exists():
                return "[emocao: bravo] Pasta Downloads não encontrada."
            movidos = erros = 0
            for arq in list(downloads.iterdir()):
                if not arq.is_file():
                    continue
                nome = cats.get(arq.suffix.lower())
                if not nome:
                    continue
                pasta_dest = downloads / nome
                pasta_dest.mkdir(exist_ok=True)
                destino = pasta_dest / arq.name
                if destino.exists():
                    continue
                try:
                    shutil.move(str(arq), str(destino))
                    movidos += 1
                except OSError:
                    erros += 1
            return (f"[emocao: feliz] Organização concluída: {movidos} "
                    f"arquivo(s) movido(s); {erros} erro(s). Nada foi apagado.")
        if t in ("resumo do meu dia", "resumo do dia"):
            with self.lock:
                return (f"[emocao: pensativo] Seu dia até aqui: "
                        f"{len(self.dados.get('notas', []))} nota(s), "
                        f"{self.dados.get('foco_total', 0)} min de foco e "
                        f"{len(self.dados.get('lembretes', []))} lembrete(s) pendente(s).")
        if t in ("revisar", "flashcards", "revisar flashcards", "outro flashcard"):
            with self.lock:
                cartoes = [c for c in self.dados.get("flashcards", [])
                           if isinstance(c, dict) and c.get("pergunta")]
            if not cartoes:
                return ("[emocao: pensativo] Você ainda não tem flashcards. "
                        "Peça assim: criar flashcards sobre while")
            cartao = random.choice(cartoes)
            self.estado_ui["flashcard_atual"] = cartao
            return (f"[emocao: determinado] Pergunta: {cartao['pergunta']}\n"
                    "Pense na resposta e digite: mostrar resposta")
        if t in ("mostrar resposta", "resposta do flashcard", "ver resposta"):
            cartao = self.estado_ui.get("flashcard_atual")
            if not isinstance(cartao, dict) or not cartao.get("resposta"):
                return ("[emocao: pensativo] Nenhum flashcard aberto. "
                        "Digite: revisar")
            self.estado_ui["flashcard_atual"] = None
            return (f"[emocao: feliz] Resposta: {cartao['resposta']}\n"
                    "Digite revisar para outro cartão.")
        return None
