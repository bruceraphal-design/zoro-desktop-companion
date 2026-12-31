"""Zoro Desktop Companion - Evolucao Avancada."""

def main():
    """Inicializa e executa o Zoro; importar este módulo não inicia a aplicação."""
    import ctypes, importlib, json, math, os, queue, random, re, shutil, subprocess, sys, textwrap, threading, time, tkinter as tk, unicodedata, webbrowser
    from collections import Counter, deque, OrderedDict
    from datetime import datetime, timedelta
    from pathlib import Path
    from urllib.parse import quote_plus
    import requests
    from PIL import Image, ImageDraw, ImageFont, ImageTk
    from sprite_utils import preparar_sequencia
    from runtime_guard import adquirir_mutex_windows
    from animation_timing import calcular_agendamento_frame, intervalo_frame, limitar_delta_tempo
    from canvas_cache import estado_mudou, coordenadas_mudaram
    from physics_math import integrar_gravidade, integrar_velocidade_alvo
    
    # Mantem o identificador vivo durante toda a execucao do Zoro.
    _MUTEX_ZORO = None
    _KERNEL32_ZORO = None
    
    
    def _garantir_instancia_unica():
        """Impede que duas instancias do Zoro disputem CPU, memoria e janelas."""
        nonlocal _MUTEX_ZORO, _KERNEL32_ZORO
        if os.name != "nt":
            return True
    
        try:
            handle, duplicada, kernel32 = adquirir_mutex_windows(
                "Local\\ZoroDesktopCompanion"
            )
            if duplicada:
                print("Zoro ja esta em execucao; esta segunda instancia sera encerrada.")
                return False
            if handle is None:
                print("Aviso: nao foi possivel criar o bloqueio de instancia unica.")
                return True
    
            _MUTEX_ZORO = handle
            _KERNEL32_ZORO = kernel32
            return True
        except (AttributeError, OSError) as erro:
            print("Aviso: protecao contra instancia duplicada indisponivel:", erro)
            return True
    
    if not _garantir_instancia_unica():
        sys.exit(0)
    
    def _carregar_chaves():
        _arq = Path(__file__).resolve().parent / "chaves_locais.json"
        try:
            _dados = json.loads(_arq.read_text(encoding="utf-8"))
            return _dados if isinstance(_dados, dict) else {}
        except Exception:
            return {}
    _chaves = _carregar_chaves()
    CHAVE_GROQ = _chaves.get("GROQ", "")
    CHAVE_GEMINI = _chaves.get("GEMINI", "")
    CHAVE_NVIDIA = _chaves.get("NVIDIA", "")
    CHAVE_COHERE = _chaves.get("COHERE", "")
    def chave_valida(c): return bool(c) and not str(c).startswith("COLA_")
    
    PASTA = Path(__file__).resolve().parent
    SPRITES = PASTA / "sprites" / "zoro"
    DADOS_ARQ, CONFIG_ARQ = PASTA / "robo_dados.json", PASTA / "config.json"
    def achar_manual():
        for pasta in (PASTA/"02_estudo"/"manual_python", PASTA/"manual", PASTA/"manual_python", PASTA/"02_estudo"):
            if (pasta/"comandos.json").is_file(): return pasta
        return PASTA / "02_estudo" / "manual_python"
    MANUAL_PASTA = achar_manual()
    MANUAL_ARQ = MANUAL_PASTA / "comandos.json"
    try:
        SERVICOS_AGENTES = importlib.import_module("01_sistema.agentes.base")
    except ImportError as erro:
        SERVICOS_AGENTES = None
        print("Aviso: servicos dos agentes indisponiveis:", erro)
    try:
        CONVERSA = importlib.import_module("01_sistema.conversacao")
    except ImportError as erro:
        CONVERSA = None
        print("Aviso: contexto estruturado indisponivel:", erro)
    try:
        MEMORIA_CONVERSA = importlib.import_module("01_sistema.memoria_conversa")
    except ImportError as erro:
        MEMORIA_CONVERSA = None
        print("Aviso: controles de memoria indisponiveis:", erro)
    OBSERVADOR_ARQ = MANUAL_PASTA / "observador.json"
    MEMORIA_ARQ = MANUAL_PASTA / "memoria.json"
    PROGRESSO_AULAS_ARQ = MANUAL_PASTA / "progresso_aulas.json"
    ARQ_ZORO = next((PASTA/n for n in ("zoro.png","zoro.jpg","zoro.jpeg","zoro.webp") if (PASTA/n).is_file()), None)
    LARGURA_JANELA, ALTURA_JANELA = 320, 480
    LARGURA_PERSONAGEM, ALTURA_PERSONAGEM = 260, 340
    CANVAS_SPRITE = (280, 360)
    FPS_MAXIMO = 30
    FUNDO_TRANSPARENTE = "#FF00FF"
    CONFIG_PADRAO = {"velocidade":1.0,"fps":30,"animacoes":True,"som":False,"pausado":False}
    # Registro central: (duracao_por_frame, repetir, estado_apos_concluir).
    ANIMATION_REGISTRY = {
     "idle": (0.34, True, None), "walk": (0.16, True, None),
     "run": (0.105, True, None), "jump": (0.13, False, "fall"),
     "fall": (0.16, True, None), "land": (0.12, False, "idle"),
     "sleep": (0.55, True, None), "wake": (0.16, False, "idle"),
     "think": (0.30, True, None), "happy": (0.18, True, None),
     "angry": (0.20, True, None), "surprised": (0.16, False, "idle"),
     "blink": (0.12, False, "idle"), "training": (0.19, False, "idle"),
     "sword": (0.11, False, "idle"),
    }
    ANIMACOES = ANIMATION_REGISTRY
    ESTADOS_SPRITE = tuple(ANIMACOES)
    SPRITE_DO_ESTADO = {"IDLE":"idle","WALK":"walk","RUN":"run","JUMP":"jump","FALL":"fall","LAND":"land",
     "SLEEP":"sleep","WAKE":"wake","THINK":"think","HAPPY":"happy","ANGRY":"angry","SURPRISED":"surprised",
     "TRAINING":"training","ATTACK":"sword","BLINK":"blink","DRAGGING":"surprised","TALK":"idle"}
    TRANSICOES = {
     "IDLE":{"WALK","RUN","JUMP","SLEEP","THINK","HAPPY","ANGRY","SURPRISED","TRAINING","ATTACK","DRAGGING","TALK","BLINK","IDLE"},
     "WALK":{"IDLE","RUN","JUMP","DRAGGING","WALK","THINK","HAPPY","TALK"},
     "RUN":{"IDLE","WALK","JUMP","DRAGGING","RUN","TALK"},
     "JUMP":{"FALL","DRAGGING"}, "FALL":{"LAND","DRAGGING"},
     "LAND":{"IDLE","WALK","RUN","DRAGGING","JUMP","TALK"},
     "SLEEP":{"WAKE","DRAGGING"}, "WAKE":{"IDLE","DRAGGING","TALK"},
     "THINK":{"IDLE","DRAGGING","HAPPY","ANGRY","TALK"}, "HAPPY":{"IDLE","WALK","TALK","DRAGGING"},
     "ANGRY":{"IDLE","DRAGGING","TALK"}, "SURPRISED":{"IDLE","DRAGGING","TALK"},
     "TRAINING":{"IDLE","ATTACK","DRAGGING","TALK"}, "ATTACK":{"IDLE","DRAGGING","TALK"},
     "DRAGGING":{"IDLE","FALL","JUMP","LAND"}, "TALK":{"IDLE","DRAGGING","HAPPY","ANGRY","THINK"},
    }
    PROTEGIDOS = {"WAKE", "LAND", "JUMP", "FALL"}
    
    def sem_acento(texto):
        return "".join(c for c in unicodedata.normalize("NFKD", str(texto).lower()) if not unicodedata.combining(c)).strip(" ?!.")
    def carregar_json(caminho, padrao):
        if not caminho.exists(): return json.loads(json.dumps(padrao))
        try:
            c = json.loads(caminho.read_text(encoding="utf-8"))
            return c if isinstance(c, dict) else json.loads(json.dumps(padrao))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            try:
                backup = caminho.with_suffix(f".corrompido_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
                shutil.copy2(caminho, backup)
                print(f"Aviso: {caminho.name} corrompido, backup em {backup.name}")
            except OSError: pass
            return json.loads(json.dumps(padrao))
    def salvar_json_atomico(caminho, conteudo):
        caminho.parent.mkdir(parents=True, exist_ok=True)
        tmp = caminho.with_suffix(caminho.suffix + ".tmp")
        tmp.write_text(json.dumps(conteudo, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(caminho)
    
    class DataManager:
        def __init__(self):
            self.lock = threading.RLock()
            padrao = {"notas":[],"lembretes":[],"flashcards":[],"foco_total":0,"historico":[]}
            self.dados = carregar_json(DADOS_ARQ, padrao)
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
            try: salvar_json_atomico(DADOS_ARQ, self.dados)
            except OSError as e: print("Erro ao salvar dados:", e)
    dados_mgr = DataManager(); dados, lock = dados_mgr.dados, dados_mgr.lock
    
    config = carregar_json(CONFIG_ARQ, CONFIG_PADRAO)
    for k, v in CONFIG_PADRAO.items(): config.setdefault(k, v)
    try:
        config["fps"] = max(10, min(FPS_MAXIMO, int(config["fps"])))
        config["velocidade"] = max(0.25, min(2.0, float(config["velocidade"])))
        for k in ("animacoes","som","pausado"):
            if type(config[k]) is not bool:
                config[k] = CONFIG_PADRAO[k]
    except (TypeError, ValueError): config.update(CONFIG_PADRAO)
    def salvar_config():
        try: salvar_json_atomico(CONFIG_ARQ, config)
        except OSError as e: print("Erro ao salvar config.json:", e)
    
    fila, fila_ui = queue.Queue(), queue.Queue()
    encerrar = threading.Event()
    estado_ui = {"texto":"Oi! Clique 2x em mim","emocao":"pronto","ocupado":False,"proteger_ate":0.0,"confirmar_limpar_historico_ate":0.0}
    def enviar_ui(**msg): fila_ui.put(msg)
    def texto_protegido():
        return time.monotonic() < estado_ui.get("proteger_ate", 0.0)
    
    class AIController:
        @staticmethod
        def perguntar(texto):
            try:
                with lock:
                    historico = list(dados.get("historico", []))
            except (AttributeError, TypeError):
                historico = []
    
            if CONVERSA is not None:
                mensagens = CONVERSA.montar_mensagens(historico, texto)
            else:
                mensagens = [
                    {"role": "system", "content": "Voce e Zoro, companheiro de desktop. Fale em portugues brasileiro, com naturalidade e sem repetir perguntas."},
                    {"role": "user", "content": str(texto)},
                ]
    
            if chave_valida(CHAVE_GROQ):
                try:
                    r = requests.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {CHAVE_GROQ}"},
                        json={"model": "openai/gpt-oss-20b", "messages": mensagens,
                              "temperature": 0.6, "max_tokens": 500},
                        timeout=25,
                    )
                    r.raise_for_status()
                    resposta = r.json().get("choices", [{}])[0].get("message", {}).get("content")
                    if isinstance(resposta, str) and resposta.strip():
                        return resposta.strip()
                except (requests.RequestException, ValueError, KeyError, IndexError, AttributeError) as e:
                    print("Erro Groq:", type(e).__name__)
    
            if chave_valida(CHAVE_GEMINI):
                try:
                    payload = (
                        CONVERSA.para_gemini(mensagens)
                        if CONVERSA is not None
                        else {"contents": [{"parts": [{"text": str(texto)}]}]}
                    )
                    r = requests.post(
                        "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
                        headers={"x-goog-api-key": CHAVE_GEMINI},
                        json=payload,
                        timeout=30,
                    )
                    r.raise_for_status()
                    candidatos = r.json().get("candidates", [])
                    partes = candidatos[0].get("content", {}).get("parts", []) if candidatos else []
                    resposta = "".join(
                        parte.get("text", "") for parte in partes if isinstance(parte, dict)
                    ).strip()
                    if resposta:
                        return resposta
                except (requests.RequestException, ValueError, KeyError, IndexError, AttributeError) as e:
                    print("Erro Gemini:", type(e).__name__)
    
            if chave_valida(CHAVE_NVIDIA):
                try:
                    r = requests.post(
                        "https://integrate.api.nvidia.com/v1/chat/completions",
                        headers={"Authorization": f"Bearer {CHAVE_NVIDIA}"},
                        json={"model": "meta/llama-3.1-8b-instruct", "messages": mensagens,
                              "temperature": 0.6, "max_tokens": 500},
                        timeout=30,
                    )
                    r.raise_for_status()
                    resposta = r.json().get("choices", [{}])[0].get("message", {}).get("content")
                    if isinstance(resposta, str) and resposta.strip():
                        return resposta.strip()
                except (requests.RequestException, ValueError, KeyError, IndexError, AttributeError) as e:
                    print("Erro NVIDIA:", type(e).__name__)
    
            if chave_valida(CHAVE_COHERE):
                try:
                    r = requests.post(
                        "https://api.cohere.com/v2/chat",
                        headers={"Authorization": f"Bearer {CHAVE_COHERE}"},
                        json={"model": "command-r-08-2024", "messages": mensagens},
                        timeout=30,
                    )
                    r.raise_for_status()
                    partes = r.json().get("message", {}).get("content", [])
                    resposta = "".join(
                        parte.get("text", "") for parte in partes if isinstance(parte, dict)
                    ).strip()
                    if resposta:
                        return resposta
                except (requests.RequestException, ValueError, KeyError, IndexError, AttributeError) as e:
                    print("Erro Cohere:", type(e).__name__)
    
            return None
    perguntar_ia = AIController.perguntar
    
    _avisou_manual = False
    def responder_python(tarefa):
        nonlocal _avisou_manual
        comandos = carregar_json(MANUAL_ARQ, {})
        if not comandos:
            if not _avisou_manual:
                print("AVISO: manual nao encontrado em", MANUAL_ARQ); _avisou_manual = True
            return None
        termo = sem_acento(tarefa)
        for prefixo in ("o que e ","como usar ","como usa ","me ensina ","me explica ","explica ","ensina "):
            if termo.startswith(prefixo): termo = termo[len(prefixo):].strip(" ?!."); break
        if SERVICOS_AGENTES is not None:
            nome, cmd = SERVICOS_AGENTES.buscar_comando(termo)
        else:
            nome = cmd = None
            for n, d in sorted(comandos.items(), key=lambda item: -len(item[0])):
                if termo == sem_acento(n) or re.search(r"(?<![a-z0-9_])" + re.escape(sem_acento(n)) + r"(?![a-z0-9_])", termo):
                    nome, cmd = n, d
                    break
        if not cmd or not isinstance(cmd, dict): return None
        obs = carregar_json(OBSERVADOR_ARQ, {})
        aviso = ""
        item_obs = (
            SERVICOS_AGENTES.consultar_observacao(nome)
            if SERVICOS_AGENTES is not None else obs.get(nome)
        )
        if isinstance(item_obs, dict):
            aviso = f"Voce ja perguntou {nome} {item_obs.get('vezes',1)}x, travou em: {item_obs.get('onde_travou','ainda nao sei')}. "
        nivel = (
            SERVICOS_AGENTES.nivel_atual()
            if SERVICOS_AGENTES is not None
            else carregar_json(MEMORIA_ARQ, {}).get("nivel", 1)
        )
        try: nivel = int(nivel)
        except (TypeError, ValueError): nivel = 1
        try: nivel_cmd = int(cmd.get("nivel", 1))
        except (TypeError, ValueError): nivel_cmd = 1
        if nivel_cmd > nivel:
            resposta = f"[emocao: pensativo] {aviso}{nome} e nivel {nivel_cmd}, voce esta no nivel {nivel}. Ainda nao."
        else:
            resposta = f"[emocao: determinado] {aviso}A aula está aberta."
            enviar_ui(aulas=nome, texto="Bora pra aula?")
        try:
            if SERVICOS_AGENTES is not None:
                SERVICOS_AGENTES.registrar_observacao(nome)
            else:
                agora = datetime.now().strftime("%d/%m %H:%M")
                item = obs.get(nome, {})
                if not isinstance(item, dict):
                    item = {}
                item["vezes"] = int(item.get("vezes", 0)) + 1
                item["ultima_vez"] = agora
                item.setdefault("onde_travou", "ainda nao sei")
                obs[nome] = item
                salvar_json_atomico(OBSERVADOR_ARQ, obs)
        except (OSError, TypeError, ValueError) as e:
            print("Observador nao salvou:", e)
        return resposta
    
    def responder_agentes(tarefa):
        """Encaminha pedidos especificos ao agente responsavel."""
        if SERVICOS_AGENTES is None:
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
    
    
    def abrir_programa(comando, nome):
        try: subprocess.Popen(comando); return f"[emocao: feliz] Abri {nome}."
        except Exception as e: return f"[emocao: bravo] Nao consegui abrir {nome}: {e}"
    
    def comando_local(tarefa):
        texto, t = tarefa.strip(), sem_acento(tarefa)
        if t.startswith(("nao ","nunca ")): return None
        quer_abrir = t.startswith(("abrir ","abre ","acessar ","entrar no ","entrar na ","vai pro ","vai pra "))
        if t.startswith("pesquisar no youtube "):
            b = texto[21:].strip()
            if not b: return "[emocao: pensativo] Pesquisar o que no YouTube?"
            webbrowser.open("https://www.youtube.com/results?search_query=" + quote_plus(b))
            return f"[emocao: feliz] Pesquisei no YouTube: {b}"
        if t.startswith("abrir canal "):
            c = texto[12:].strip()
            if not c: return "[emocao: pensativo] Qual canal?"
            webbrowser.open("https://www.youtube.com/results?search_query=" + quote_plus(c))
            return f"[emocao: feliz] Procurei o canal: {c}"
        if t.startswith("tocar "):
            m = texto[6:].strip()
            if not m: return "[emocao: pensativo] Tocar o que?"
            webbrowser.open("https://www.youtube.com/results?search_query=" + quote_plus(m))
            return f"[emocao: feliz] Procurei pra tocar: {m}"
        if t == "youtube" or (quer_abrir and "youtube" in t): webbrowser.open("https://www.youtube.com"); return "[emocao: feliz] Abri o YouTube."
        if t == "spotify" or (quer_abrir and "spotify" in t): webbrowser.open("https://open.spotify.com"); return "[emocao: feliz] Abri o Spotify."
        if t == "whatsapp" or (quer_abrir and "whatsapp" in t): webbrowser.open("https://web.whatsapp.com"); return "[emocao: feliz] Abri o WhatsApp Web."
        if quer_abrir and ("bloco de notas" in t or "notepad" in t): return abrir_programa(["notepad.exe"], "o bloco de notas")
        if quer_abrir and "calculadora" in t: return abrir_programa(["calc.exe"], "a calculadora")
        if t in ("downloads","abrir downloads","abre downloads"):
            pasta = Path.home() / "Downloads"
            if not pasta.exists(): return "[emocao: bravo] Pasta Downloads nao encontrada."
            try: os.startfile(pasta); return "[emocao: feliz] Abri a pasta Downloads."
            except Exception as e: return f"[emocao: bravo] Nao consegui abrir Downloads: {e}"
        if t.startswith("pesquisar no google "):
            b = texto[20:].strip()
            if not b: return "[emocao: pensativo] Pesquisar o que?"
            webbrowser.open("https://www.google.com/search?q=" + quote_plus(b))
            return f"[emocao: feliz] Pesquisei no Google: {b}"
        if t.startswith("pesquisar "):
            b = texto[10:].strip()
            if not b: return "[emocao: pensativo] Pesquisar o que?"
            webbrowser.open("https://www.google.com/search?q=" + quote_plus(b))
            return f"[emocao: feliz] Pesquisei: {b}"
        if t.startswith("abrir site "):
            s = texto[11:].strip()
            if not s: return "[emocao: pensativo] Qual site?"
            if not s.startswith(("http://","https://")): s = "https://" + s
            webbrowser.open(s); return f"[emocao: feliz] Abri: {s}"
        if t == "google" or (quer_abrir and "google" in t): webbrowser.open("https://www.google.com"); return "[emocao: feliz] Abri o Google."
        if t == "fazer backup do codigo":
            pasta_backup = PASTA / "backup"; pasta_backup.mkdir(parents=True, exist_ok=True)
            destino = pasta_backup / f"robo_backup_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.py"
            shutil.copy2(Path(__file__).resolve(), destino)
            return f"[emocao: feliz] Backup criado: {destino.name}"
        if t in ("ver codigo", "abrir codigo"):
            try: subprocess.Popen(["code", str(Path(__file__).resolve())])
            except Exception: return abrir_programa(["notepad.exe", str(Path(__file__).resolve())], "o codigo")
            return "[emocao: feliz] Abri o codigo pra voce ver."
        if t.startswith("nota:") or t.startswith("nota "):
            nota = texto[5:].strip()
            if not nota: return "[emocao: pensativo] Escreva depois de 'nota:'."
            with lock:
                dados["notas"].append({"texto":nota,"data":datetime.now().strftime("%d/%m %H:%M")}); dados_mgr.salvar()
            return f"[emocao: feliz] Anotei: {nota}"
        if t == "minhas notas":
            with lock: notas = list(dados["notas"][-5:])
            return "[emocao: pensativo] " + (" | ".join(n.get("texto","") for n in notas if isinstance(n,dict)) or "Sem notas.")
        if t in ("resumo da conversa", "quantas conversas", "historico da conversa"):
            with lock:
                historico = list(dados.get("historico", []))
            total = MEMORIA_CONVERSA.contar_interacoes(historico) if MEMORIA_CONVERSA else len(historico)
            return f"[emocao: pensativo] Tenho {total} interacoes recentes registradas."
        if t in ("limpar historico", "apagar historico", "esquecer conversa"):
            prazo = MEMORIA_CONVERSA.prazo_confirmacao(time.monotonic(), 30) if MEMORIA_CONVERSA else time.monotonic() + 30
            estado_ui["confirmar_limpar_historico_ate"] = prazo
            return "[emocao: pensativo] Isso apaga somente o historico de conversa, nao suas notas nem flashcards. Para confirmar em 30 segundos, digite: confirmar limpar historico"
        if t == "confirmar limpar historico":
            prazo = estado_ui.get("confirmar_limpar_historico_ate", 0.0)
            valido = MEMORIA_CONVERSA.confirmacao_valida(prazo, time.monotonic()) if MEMORIA_CONVERSA else prazo and time.monotonic() <= prazo
            estado_ui["confirmar_limpar_historico_ate"] = 0.0
            if not valido:
                return "[emocao: pensativo] A confirmacao expirou. Peça para limpar o historico novamente."
            with lock:
                dados["historico"] = []
                dados_mgr.salvar()
            return "[emocao: determinado] Historico de conversa apagado. Suas notas e flashcards continuam salvos."
        if t in ("cancelar limpeza", "cancelar apagar historico"):
            estado_ui["confirmar_limpar_historico_ate"] = 0.0
            return "[emocao: feliz] Limpeza cancelada."
        if t.startswith("lembrar "):
            try:
                partes = texto.rsplit(" em ",1); desc = partes[0][8:].strip(); minutos = int(partes[1].split()[0])
                if not desc or minutos <= 0: raise ValueError
                with lock:
                    dados["lembretes"].append({"texto":desc,"quando":(datetime.now()+timedelta(minutes=minutos)).isoformat()})
                    dados_mgr.salvar()
                return f"[emocao: determinado] Lembro em {minutos} min: {desc}"
            except (ValueError, IndexError): return "[emocao: pensativo] Exemplo: lembrar beber agua em 30"
        if t.startswith("foco "):
            try:
                minutos = int(t.split()[1])
                if minutos <= 0: raise ValueError
            except (ValueError, IndexError): return "[emocao: pensativo] Exemplo: foco 25"
            with lock:
                dados["lembretes"].append({"texto":f"Foco de {minutos} min acabou.",
                    "quando":(datetime.now()+timedelta(minutes=minutos)).isoformat(),"tipo":"foco","minutos":minutos})
                dados_mgr.salvar()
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
            with lock: return f"[emocao: pensativo] Notas: {len(dados['notas'])} | Foco: {dados['foco_total']} min | Lembretes: {len(dados['lembretes'])}"
        if t == "revisar":
            with lock: cartoes = [c for c in dados["flashcards"] if isinstance(c,dict) and c.get("pergunta")]
            return f"[emocao: determinado] Pergunta: {random.choice(cartoes)['pergunta']}" if cartoes else "[emocao: pensativo] Sem flashcards."
        return None
    
    def executar_tarefa(tarefa):
        enviar_ui(ocupado=True, texto="Pensando...", emocao="pensativo", acao="think", proteger_segundos=0)
        try:
            resposta = comando_local(tarefa); eh_python = False
            if resposta is None:
                resposta = responder_agentes(tarefa)
            if resposta is None:
                resposta = responder_python(tarefa); eh_python = resposta is not None
            if resposta is None and sem_acento(tarefa).startswith("criar flashcards"):
                texto_ia = perguntar_ia("Crie exatamente 5 flashcards, PERGUNTA | RESPOSTA, 1 por linha. Tema: " + tarefa)
                novos = []
                if texto_ia:
                    for linha in texto_ia.splitlines():
                        if "|" in linha:
                            p, s = linha.split("|",1)
                            p = re.sub(r"^\s*[-*]?\s*\d+[.)]\s*", "", p).strip(); s = s.strip()
                            if p and s: novos.append({"pergunta":p,"resposta":s})
                with lock: dados["flashcards"].extend(novos); dados_mgr.salvar()
                resposta = f"[emocao: feliz] Criei {len(novos)} flashcards."
            if resposta is None: resposta = perguntar_ia(tarefa)
            if not resposta: resposta = "[emocao: bravo] Nao consegui falar com a IA. Verifique a chave e a internet."
            if CONVERSA is not None:
                emocao, resposta = CONVERSA.separar_emocao(resposta)
            else:
                emocao = "determinado"
                achou = re.search(r"\[emocao:\s*([^\]]+)\]", resposta)
                if achou:
                    emocao = achou.group(1).strip().lower()
                    resposta = (resposta[:achou.start()] + resposta[achou.end():]).strip()
            with lock:
                dados["historico"] = (dados["historico"] + [{"u":tarefa,"z":resposta}])[-20:]; dados_mgr.salvar()
            segundos = 45 if eh_python else max(10, min(35, len(resposta) / 9))
            enviar_ui(ocupado=False, texto=resposta, emocao=emocao, acao=emocao, proteger_segundos=segundos)
        except Exception as e:
            print("Erro ao executar tarefa:", e)
            enviar_ui(ocupado=False, texto=f"Ocorreu um erro: {e}", emocao="bravo", acao="bravo", proteger_segundos=15)
    
    def cerebro():
        while not encerrar.is_set():
            try: tarefa = fila.get(timeout=0.35)
            except queue.Empty: tarefa = None
            if tarefa:
                try: executar_tarefa(tarefa)
                finally: fila.task_done()
            try:
                agora, vencidos = datetime.now(), []
                with lock:
                    restantes = []
                    for lemb in dados["lembretes"]:
                        if not isinstance(lemb, dict): continue
                        try: quando = datetime.fromisoformat(lemb["quando"])
                        except (KeyError, TypeError, ValueError): continue
                        (vencidos if quando <= agora else restantes).append(lemb)
                    if vencidos:
                        dados["lembretes"] = restantes
                        for lemb in vencidos:
                            if lemb.get("tipo") == "foco": dados["foco_total"] += lemb.get("minutos",0)
                        dados_mgr.salvar()
                for lemb in vencidos:
                    enviar_ui(texto="LEMBRETE: " + str(lemb.get("texto","")), emocao="surpreso",
                              acao="surprised", proteger_segundos=30)
            except Exception as e: print("Erro nos lembretes:", e)
    threading.Thread(target=cerebro, name="ZoroBrain", daemon=True).start()
    
    class SpriteManager:
        sem_sprite = set()
        ARQUIVO_ANIMACOES = SPRITES / "animacoes.webp"
        TAMANHO_FOLHA = (880, 840)
        COLUNAS_FOLHA = 4
        LINHAS_FOLHA = 3
        ESTADOS_FOLHA = ("walk", "run", "sword")
    
        @staticmethod
        def _remover_fundo_bordas(imagem):
            w, h = imagem.size; px = imagem.load()
            borda = [(x,0) for x in range(w)] + [(x,h-1) for x in range(w)] + [(0,y) for y in range(h)] + [(w-1,y) for y in range(h)]
            fundo = Counter(tuple(v//16 for v in px[x,y][:3]) for x,y in borda).most_common(1)[0][0]
            fundo = tuple(v*16+8 for v in fundo)
            visitado = bytearray(w*h); pilha = deque()
            for x, y in borda:
                if not visitado[y*w+x]: visitado[y*w+x] = 1; pilha.append((x,y))
            while pilha:
                x1, y1 = pilha.popleft(); r, g, b, a = px[x1,y1]
                if a and abs(r-fundo[0]) < 36 and abs(g-fundo[1]) < 36 and abs(b-fundo[2]) < 36:
                    px[x1,y1] = (0,0,0,0)
                    for dx, dy in [(1,0),(-1,0),(0,1),(0,-1)]:
                        nx, ny = x1+dx, y1+dy
                        if 0 <= nx < w and 0 <= ny < h and not visitado[ny*w+nx]:
                            visitado[ny*w+nx] = 1; pilha.append((nx,ny))
            return imagem
    
        @staticmethod
        def preparar_imagem(imagem):
            imagem = imagem.convert("RGBA")
            # Preserva antialiasing e transparência sem limiarizar o canal alpha.
            caixa = imagem.getchannel("A").getbbox()
            if caixa:
                imagem = imagem.crop(caixa)
            imagem.thumbnail((LARGURA_PERSONAGEM, ALTURA_PERSONAGEM), Image.Resampling.LANCZOS)
            quadro = Image.new("RGBA", CANVAS_SPRITE, (0,0,0,0))
            quadro.alpha_composite(imagem, ((CANVAS_SPRITE[0]-imagem.width)//2, CANVAS_SPRITE[1]-imagem.height))
            return quadro
    
        @classmethod
        def preparar(cls, caminho):
            with Image.open(caminho) as original:
                tem_alpha = original.mode in ("RGBA","LA") or (original.mode == "P" and "transparency" in original.info)
                imagem = original.convert("RGBA")
            if not tem_alpha:
                imagem = cls._remover_fundo_bordas(imagem)
            return cls.preparar_imagem(imagem)
    
        @classmethod
        def carregar(cls, base):
            cls.sem_sprite = set(); resultado = {}
            for nome in ESTADOS_SPRITE:
                pasta, quadros = SPRITES / nome, []
                if pasta.is_dir():
                    arquivos = [p for p in pasta.iterdir() if p.is_file() and p.suffix.lower() in (".png",".webp",".jpg",".jpeg")]
                    arquivos.sort(key=lambda c: (0,int(c.stem)) if c.stem.isdigit() else (1,c.name.lower()))
                    imagens = []
                    for arq in arquivos:
                        try:
                            with Image.open(arq) as original:
                                tem_alpha = original.mode in ("RGBA","LA") or (original.mode == "P" and "transparency" in original.info)
                                imagem = original.convert("RGBA")
                            if not tem_alpha:
                                imagem = cls._remover_fundo_bordas(imagem)
                            imagens.append(imagem)
                        except Exception as e:
                            print(f"Sprite ignorado ({arq.name}): {e}")
                    if imagens:
                        quadros = preparar_sequencia(
                            imagens, LARGURA_PERSONAGEM, ALTURA_PERSONAGEM, CANVAS_SPRITE
                        )
                if quadros: resultado[nome] = quadros
    
            # Folha opcional: 4 quadros por estado, em 3 linhas (andar, correr, espada).
            if cls.ARQUIVO_ANIMACOES.is_file():
                try:
                    with Image.open(cls.ARQUIVO_ANIMACOES) as original:
                        folha = original.convert("RGBA")
                    if folha.size != cls.TAMANHO_FOLHA:
                        print(f"AVISO sprite: folha de animacoes deve medir {cls.TAMANHO_FOLHA}, recebeu {folha.size}.")
                    else:
                        largura = folha.width // cls.COLUNAS_FOLHA
                        altura = folha.height // cls.LINHAS_FOLHA
                        for linha, nome in enumerate(cls.ESTADOS_FOLHA):
                            imagens = []
                            for coluna in range(cls.COLUNAS_FOLHA):
                                caixa = (coluna*largura, linha*altura, (coluna+1)*largura, (linha+1)*altura)
                                imagens.append(folha.crop(caixa))
                            quadros = preparar_sequencia(
                                imagens, LARGURA_PERSONAGEM, ALTURA_PERSONAGEM, CANVAS_SPRITE,
                                recortar_alpha=False,
                            )
                            if len(quadros) > 1:
                                resultado[nome] = quadros
                                print(f"Animacao avancada carregada: {nome} ({len(quadros)} quadros).")
                except Exception as e:
                    print("Aviso: folha de animacoes ignorada:", e)
    
            resultado.setdefault("idle", [base])
            for nome in ESTADOS_SPRITE:
                resultado.setdefault(nome, resultado["idle"])
            for nome in ESTADOS_SPRITE:
                if len(resultado[nome]) <= 1:
                    cls.sem_sprite.add(nome)
                    print(f"AVISO sprite: '{nome}' tem {len(resultado[nome])} quadro(s), nao e animacao real.")
            return resultado
    
    if ARQ_ZORO:
        try: base = SpriteManager.preparar(ARQ_ZORO)
        except Exception as e:
            print("Erro ao abrir zoro:", e); base = Image.new("RGBA", CANVAS_SPRITE, (0,180,0,255))
    else:
        print("ERRO: nao achei zoro.png/jpg/jpeg/webp na pasta", PASTA)
        base = Image.new("RGBA", CANVAS_SPRITE, (0,180,0,255))
    sprites = SpriteManager.carregar(base)
    
    class AnimationPlayer:
        """Reproduz sprites e completa movimentos com poses leves geradas localmente."""
        def __init__(self, clips):
            self.clips = clips; self.estado = "idle"; self.indice = 0
            self.acumulado = 0.0; self.tempo = 0.0
            self.terminou = False
            # 72 poses mantem as variacoes recentes de caminhada/corrida sem cache ilimitado.
            self._cache = OrderedDict()
        def trocar(self, estado, reiniciar=False):
            if estado == self.estado and not reiniciar: return
            self.estado = estado if estado in self.clips else "idle"
            self.indice = 0; self.acumulado = 0.0; self.tempo = 0.0
            self.terminou = False
        def atualizar(self, dt):
            self.tempo += dt
            quadros = self.clips.get(self.estado, self.clips["idle"])
            intervalo, loop, _ = ANIMATION_REGISTRY.get(self.estado, (0.16, True, None))
            self.acumulado += dt
    
            # Um quadro único ainda pode representar uma pose temporizada
            # (como a piscada). Não a conclui no primeiro ciclo do desenho.
            if len(quadros) <= 1:
                self.indice = 0
                if loop:
                    self.acumulado %= intervalo
                    self.terminou = False
                elif self.acumulado >= intervalo:
                    self.acumulado = intervalo
                    self.terminou = True
                return
    
            while self.acumulado >= intervalo:
                self.acumulado -= intervalo
                if self.indice + 1 >= len(quadros):
                    if loop:
                        self.indice = 0
                    else:
                        self.indice = len(quadros) - 1
                        self.terminou = True
                        self.acumulado = 0.0
                        break
                else:
                    self.indice += 1
        def fase_ciclo(self, frequencia_fallback):
            """Sincroniza o movimento corporal com os quadros reais do sprite."""
            quadros = self.clips.get(self.estado, self.clips["idle"])
            intervalo, loop, _ = ANIMATION_REGISTRY.get(self.estado, (0.16, True, None))
            if loop and len(quadros) > 1 and intervalo > 0:
                progresso = self.indice + min(1.0, self.acumulado / intervalo)
                return progresso * (2.0 * math.pi / len(quadros))
            return self.tempo * frequencia_fallback
    
        def movimento(self):
            """Movimentos de apoio mais perceptiveis, sincronizados com o sprite."""
            t = self.tempo
            seno = math.sin
            if self.estado == "walk":
                fase = self.fase_ciclo(11.5)
                passo = seno(fase)
                inclinacao = seno(fase * 0.5) * 11.0
                return passo * 4.0, abs(passo) * 15.0, inclinacao, 1.0 + abs(passo) * 0.045, 0.90 + abs(passo) * 0.025
            if self.estado == "run":
                fase = self.fase_ciclo(17.0)
                passo = seno(fase)
                return passo * 7.0, abs(passo) * 19.0, passo * 16.0, 1.07, 0.88 + abs(passo) * 0.045
            if self.estado == "jump":
                subida = max(0.0, seno(min(t, 0.45) * math.pi / 0.9))
                return 0.0, -subida * 15.0, seno(t * 5.0) * 8.0, 1.08, 0.90
            if self.estado == "fall":
                return seno(t * 5.0) * 7.0, 0.0, 17.0 + seno(t * 4.0) * 4.0, 1.0, 1.0
            if self.estado == "land":
                impacto = max(0.0, 1.0 - t * 3.0)
                retorno = max(0.0, 1.0 - t * 5.0)
                return 0.0, 0.0, seno(t * 18.0) * retorno * 2.0, 1.0 + impacto * 0.10, 1.0 - impacto * 0.18
            if self.estado == "sleep":
                respirar = seno(t * 2.4)
                return 0.0, respirar * 2.5, -9.0 + respirar, 1.0, 1.0 + respirar * 0.025
            if self.estado == "wake":
                tremor = seno(t * 17.0) * 9.0 * max(0.0, 1.0 - t * 1.8)
                return 0.0, -max(0.0, 1.0 - t * 2.0) * 3.0, tremor, 1.0, 1.0
            if self.estado == "think":
                pulso = seno(t * 2.5)
                return pulso * 4.0, pulso * 2.5, pulso * 5.0, 1.0 + abs(pulso) * 0.008, 1.0
            if self.estado == "happy":
                pulo = abs(seno(t * 8.5))
                return 0.0, -pulo * 13.0, seno(t * 8.5) * 6.0, 1.035, 0.965
            if self.estado == "angry":
                tremor = seno(t * 27.0)
                return tremor * 5.0, abs(tremor) * 2.0, tremor * 3.0, 1.0 + abs(tremor) * 0.012, 1.0
            if self.estado == "surprised":
                pulso = abs(seno(t * 10.0))
                return 0.0, -pulso * 3.0, seno(t * 12.0) * 2.0, 1.0 + pulso * 0.07, 1.0 + pulso * 0.04
            if self.estado == "training":
                golpe = seno(t * 9.0)
                return golpe * 9.0, abs(golpe) * 13.0, golpe * 19.0, 1.08, 0.89
            if self.estado == "sword":
                # A folha de ataque ja contem a pose e o arco do golpe.
                # Evita girar/achatar novamente o personagem quando ha quadros reais.
                if len(self.clips.get("sword", ())) > 1:
                    impacto = max(0.0, 1.0 - abs(t - 0.22) * 4.0)
                    return 0.0, -impacto * 3.0, 0.0, 1.0, 1.0
                # Movimento procedural permanece como alternativa sem sprite de ataque.
                corte = seno(t * 21.0)
                impacto = max(0.0, 1.0 - abs(t - 0.12) * 5.0)
                return corte * 14.0, -impacto * 10.0, corte * 25.0, 1.10, 0.86
            respiracao = seno(t * 3.0)
            return 0.0, respiracao * 3.5, seno(t * 1.8) * 2.2, 1.0 + abs(respiracao) * 0.006, 1.0 + respiracao * 0.03
        def foto(self, direcao, angulo=0.0, escala_x=1.0, escala_y=1.0):
            """Aplica poses quantizadas e reaproveita imagens transformadas."""
            quadros = self.clips.get(self.estado, self.clips["idle"])
            quadro = quadros[min(self.indice, len(quadros)-1)]
    
            # Pequenas variações visuais são agrupadas para evitar uma imagem nova
            # em praticamente todo quadro do loop de animação.
            angulo = round(float(angulo) / 2.0) * 2.0
            # Mantem squash/stretch em cada eixo; a media anterior anulava
            # parte da pose calculada por movimento().
            escala_x = max(0.92, min(1.08, float(escala_x)))
            escala_y = max(0.92, min(1.08, float(escala_y)))
            escala_x = round(escala_x / 0.02) * 0.02
            escala_y = round(escala_y / 0.02) * 0.02
            chave = (
                id(quadro), direcao, int(angulo / 2.0),
                int(round(escala_x * 50)), int(round(escala_y * 50))
            )
    
            imagem_cache = self._cache.get(chave)
            if imagem_cache is not None:
                self._cache.move_to_end(chave)
                return imagem_cache
    
            imagem = quadro.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if direcao == 1 else quadro
            largura, altura = imagem.size
            nova_largura = min(CANVAS_SPRITE[0], max(1, round(largura * escala_x)))
            nova_altura = min(CANVAS_SPRITE[1], max(1, round(altura * escala_y)))
            if nova_largura != largura or nova_altura != altura:
                imagem = imagem.resize((nova_largura, nova_altura), Image.Resampling.BICUBIC)
                quadro_pose = Image.new("RGBA", CANVAS_SPRITE, (0, 0, 0, 0))
                quadro_pose.alpha_composite(
                    imagem,
                    ((CANVAS_SPRITE[0] - nova_largura) // 2,
                     CANVAS_SPRITE[1] - nova_altura)
                )
                imagem = quadro_pose
            if angulo:
                imagem = imagem.rotate(angulo, resample=Image.Resampling.BICUBIC, expand=False)
    
            foto = ImageTk.PhotoImage(imagem)
            self._cache[chave] = foto
            self._cache.move_to_end(chave)
            while len(self._cache) > 72:
                self._cache.popitem(last=False)
            return foto
    
    janela = tk.Tk(); janela.overrideredirect(True); janela.attributes("-topmost", True)
    janela.attributes("-transparentcolor", FUNDO_TRANSPARENTE); janela.configure(bg=FUNDO_TRANSPARENTE)
    SW, SH = janela.winfo_screenwidth(), janela.winfo_screenheight()
    
    class MovementController:
        def __init__(self):
            self.x = float(max(0,SW-360)); self.chao_y = float(max(0,SH-ALTURA_JANELA-40)); self.y = self.chao_y
            self.direcao = -1; self.velocidade_x = 0.0; self.alvo_x = 0.0
            self.pulo_y = 0.0; self.velocidade_y = 0.0; self.no_chao = True; self.velocidade_queda = 0.0
        def atualizar(self, dt, estado, arrastando=False):
            if arrastando:
                self.pulo_y = 0.0; self.velocidade_y = 0.0; self.no_chao = True; self.velocidade_queda = 0.0
                return None, None
            base = {"WALK":95.0,"RUN":190.0}.get(estado, 0.0) * config["velocidade"]
            self.alvo_x = self.direcao * base if estado in ("WALK","RUN") else 0.0
            if not self.no_chao: self.alvo_x = self.velocidade_x
            deslocamento_x, self.velocidade_x = integrar_velocidade_alvo(
                self.velocidade_x, self.alvo_x, 8.0, dt
            )
            self.x += deslocamento_x
            limite = max(0.0, SW - LARGURA_JANELA); bateu = None
            if self.x <= 0: self.x = 0.0; self.velocidade_x = max(0.0, self.velocidade_x); bateu = 1
            elif self.x >= limite: self.x = limite; self.velocidade_x = min(0.0, self.velocidade_x); bateu = -1
            if self.y < self.chao_y:
                self.y, self.velocidade_queda = integrar_gravidade(
                    self.y, self.velocidade_queda, 1450.0, dt
                )
                if self.y >= self.chao_y:
                    self.y = self.chao_y; self.velocidade_queda = 0.0
                    return bateu, "aterrissou_janela"
                return bateu, "caindo_janela"
            self.velocidade_queda = 0.0
            if not self.no_chao:
                self.pulo_y, self.velocidade_y = integrar_gravidade(
                    self.pulo_y, self.velocidade_y, 1450.0, dt
                )
                if self.pulo_y >= 0:
                    self.pulo_y = 0.0; self.velocidade_y = 0.0; self.no_chao = True
                    return bateu, "aterrissou"
                if self.velocidade_y > 0: return bateu, "caindo"
            return bateu, None
    
    class Zoro:
        def __init__(self):
            agora = time.monotonic()
            self.estado = "IDLE"
            self.mov = MovementController(); self.frame = AnimationPlayer(sprites)
            self.fim_estado = 0.0; self.proxima_acao = agora + 2.0; self.ultima_interacao = agora
            self.arrastando = False; self.foto = None; self.olhando_desde = 0.0
            self.ultimas_acoes = deque(maxlen=3)
            self.energia = 0.8; self.tedio = 0.0; self.seguir_cursor_ate = 0.0
            self.proxima_piscada = agora + random.uniform(3.5, 6.5)
            self.pendente_apos_acordar = None
        @property
        def direcao(self): return self.mov.direcao
        @direcao.setter
        def direcao(self, v): self.mov.direcao = v
        @property
        def no_chao(self): return self.mov.no_chao and self.mov.y >= self.mov.chao_y
        @property
        def pulo_y(self): return self.mov.pulo_y
        @property
        def velocidade_x(self): return self.mov.velocidade_x
        def ir(self, novo, duracao=0.0, reiniciar=False, forcar=False):
            if self.estado in PROTEGIDOS and novo != "DRAGGING" and not forcar:
                if self.estado == "WAKE": self.pendente_apos_acordar = novo
                return False
            if not forcar and novo not in TRANSICOES.get(self.estado, {novo}): return False
            if novo != self.estado or reiniciar:
                self.estado = novo
                self.frame.trocar(SPRITE_DO_ESTADO.get(novo,"idle"), reiniciar=True)
            self.fim_estado = time.monotonic() + duracao if duracao > 0 else 0.0
            return True
        def pular(self, forca=-620.0, impulso=0.0):
            if self.no_chao and self.ir("JUMP", reiniciar=True):
                self.mov.velocidade_y = forca; self.mov.no_chao = False; self.mov.velocidade_x += impulso
    z = Zoro()
    def pos_x(): return z.mov.x
    def pos_y(): return z.mov.y
    
    tela = tk.Canvas(janela, width=LARGURA_JANELA, height=ALTURA_JANELA, bg=FUNDO_TRANSPARENTE, highlightthickness=0)
    tela.pack()
    item_sombra = tela.create_oval(70,452,250,466, fill="#333333", outline="", stipple="gray50")
    item_sprite = tela.create_image(160,330)
    item_corte = tela.create_arc(45, 95, 275, 335, start=20, extent=115,
                                 style="arc", outline="#d8f5ff", width=7, state="hidden")
    item_corte_brilho = tela.create_arc(60, 115, 260, 315, start=20, extent=115,
                                        style="arc", outline="#f8e7a1", width=3, state="hidden")
    item_balao = tela.create_rectangle(25,5,295,60, fill="white", outline="#22c55e", width=2)
    item_bico = tela.create_polygon(150,60,170,60,160,77, fill="white", outline="#22c55e")
    item_texto = tela.create_text(160,32, text="", width=240, font=("Arial",10,"bold"), fill="#111111")
    item_zzz = [tela.create_text(255+i*14,120, text="Z", fill="#111111",
                font=("Arial",14+i*4,"bold"), state="hidden") for i in range(3)]
    item_pensando = tela.create_text(270,120, text="...", font=("Arial",18,"bold"), fill="#111111", state="hidden")
    _ultimo_texto_balao = None
    
    ACOES = [
        ("IDLE", "*confere as espadas*", 2.0),
        ("IDLE", "*estala o pescoco*", 1.8),
        ("IDLE", "*cruza os bracos*", 2.4),
        ("IDLE", "*observa o ambiente*", 2.2),
        ("IDLE", "*faz um breve alongamento*", 2.5),
        ("IDLE", "*boceja e esfrega os olhos*", 2.0),
        ("HAPPY", "Nada mal.", 1.7),
        ("THINK", "Tem algo estranho por aqui...", 2.3),
        ("TRAINING", "Preciso treinar mais.", 2.8),
        ("ATTACK", "Santoryu!", 2.0),
        ("ANGRY", "Tsc. Que perda de tempo.", 1.8),
    ]
    
    def falar(texto, emocao="pronto", proteger_segundos=0):
        if proteger_segundos <= 0 and texto_protegido(): return
        estado_ui["texto"] = texto; estado_ui["emocao"] = emocao; z.ultima_interacao = time.monotonic()
        if proteger_segundos > 0:
            estado_ui["proteger_ate"] = time.monotonic() + proteger_segundos
    def _liberar_instancia_unica():
        nonlocal _MUTEX_ZORO, _KERNEL32_ZORO
        if _MUTEX_ZORO is None:
            return
        from runtime_guard import liberar_mutex_windows
        handle, kernel32 = _MUTEX_ZORO, _KERNEL32_ZORO
        _MUTEX_ZORO = None; _KERNEL32_ZORO = None
        try:
            liberar_mutex_windows(handle, kernel32)
        except (AttributeError, OSError) as erro:
            print("Aviso: nao foi possivel liberar o bloqueio do Zoro:", erro)
    
    def fechar_programa():
        nonlocal _ATALHO_REGISTRADO
        if encerrar.is_set(): return
        encerrar.set(); salvar_config()
        _ATALHO_REGISTRADO = False
        _liberar_instancia_unica()
        try: janela.destroy()
        except tk.TclError: pass
    
    janela_codigo = None; foto_codigo = None; _geracao_codigo = 0
    _janela_aulas = None
    def _fonte(tamanho, negrito=False):
        nomes = ["consolab.ttf" if negrito else "consola.ttf", "arialbd.ttf" if negrito else "arial.ttf"]
        for nome in nomes:
            try: return ImageFont.truetype(nome, tamanho)
            except OSError: pass
        return ImageFont.load_default()
    def fechar_codigo():
        nonlocal janela_codigo, _geracao_codigo
        _geracao_codigo += 1
        if janela_codigo is not None:
            try:
                if janela_codigo.winfo_exists(): janela_codigo.destroy()
            except tk.TclError: pass
            janela_codigo = None
    
    def abrir_aulas(topico=None):
        nonlocal _janela_aulas
        if _janela_aulas is not None:
            try:
                if _janela_aulas.janela.winfo_exists():
                    _janela_aulas.janela.deiconify()
                    _janela_aulas.janela.lift()
                    _janela_aulas.janela.focus_force()
                    if topico:
                        _janela_aulas.selecionar(topico)
                    return
            except (tk.TclError, AttributeError):
                _janela_aulas = None
        try:
            modulo = importlib.import_module("01_sistema.aulas")
            nivel = SERVICOS_AGENTES.nivel_atual() if SERVICOS_AGENTES else 5
            def reagir(estado):
                frases = {
                    "think": "Vamos estudar.",
                    "happy": "Boa! Aula concluída.",
                    "training": "Hora de praticar.",
                    "idle": "Estou por aqui."
                }
                enviar_ui(acao=estado, texto=frases.get(estado, "Vamos estudar."))
            _janela_aulas = modulo.JanelaAulas(
                janela, MANUAL_ARQ, PROGRESSO_AULAS_ARQ,
                nivel=nivel, on_state=reagir, topico=topico
            )
            falar("Bora pra aula de hoje?", "pensativo", 4)
        except Exception as erro:
            print("Erro ao abrir sala de aulas:", type(erro).__name__, erro)
            falar("Nao consegui abrir a sala de aulas.", "bravo", 5)
    def mostrar_codigo(info):
        nonlocal janela_codigo, foto_codigo, _geracao_codigo
        fechar_codigo(); _geracao_codigo += 1; minha_geracao = _geracao_codigo
        largura = 520
        codigo = str(info.get("exemplo", ""))
        if SERVICOS_AGENTES is not None:
            linhas_codigo = SERVICOS_AGENTES.formatar_linhas_codigo(codigo)
        else:
            linhas_codigo = codigo.expandtabs(4).splitlines() or [""]
        linhas_erro = textwrap.wrap("Erro comum: " + str(info.get("erro_comum","")), width=52) or []
        linhas_como = textwrap.wrap("Como: " + str(info.get("como","")), width=52) or []
        altura = 150 + (len(linhas_codigo) + len(linhas_erro) + len(linhas_como)) * 26
        imagem = Image.new("RGB", (largura, altura), (17,24,20))
        desenho = ImageDraw.Draw(imagem)
        desenho.rectangle([0,0,largura,64], fill=(34,197,94))
        desenho.text((22,16), str(info.get("nome","codigo")).upper(), font=_fonte(30, True), fill=(0,0,0))
        desenho.text((22,76), "CODIGO CERTO:", font=_fonte(19, True), fill=(134,239,172))
        y = 108
        for linha in linhas_codigo:
            desenho.text((30,y), linha, font=_fonte(22), fill=(255,255,255)); y += 28
        y += 10
        for linha in linhas_como:
            desenho.text((22,y), linha, font=_fonte(19), fill=(209,250,229)); y += 25
        for linha in linhas_erro:
            desenho.text((22,y), linha, font=_fonte(19), fill=(254,202,202)); y += 25
        foto_codigo = ImageTk.PhotoImage(imagem)
        janela_codigo = tk.Toplevel(janela); janela_codigo.overrideredirect(True)
        janela_codigo.attributes("-topmost", True)
        altura_janela = min(altura + 44, SH - 10)
        altura_canvas = max(100, altura_janela - 42)
        largura_janela = largura + 20
        x = int(pos_x()) - largura_janela - 12
        if x < 0: x = int(pos_x()) + LARGURA_JANELA + 12
        x = max(0, min(x, SW - largura_janela))
        y_janela = max(0, min(int(pos_y()), SH - altura_janela))
        janela_codigo.geometry(f"{largura_janela}x{altura_janela}+{x}+{y_janela}")
        janela_codigo.configure(bg="#111814", highlightbackground="#22c55e", highlightthickness=2)
    
        area_codigo = tk.Canvas(
            janela_codigo, width=largura, height=altura_canvas,
            bg="#111814", highlightthickness=0
        )
        barra = tk.Scrollbar(janela_codigo, orient="vertical", command=area_codigo.yview)
        area_codigo.configure(yscrollcommand=barra.set, scrollregion=(0, 0, largura, altura))
        area_codigo.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        area_codigo.create_image(0, 0, anchor="nw", image=foto_codigo)
    
        tk.Button(janela_codigo, text="Fechar imagem", command=fechar_codigo,
                  bg="#22c55e", fg="white", font=("Arial",12,"bold"), relief="flat").pack(
                      side="bottom", fill="x", pady=4
                  )
        janela_codigo.after(45000, lambda: fechar_codigo() if _geracao_codigo == minha_geracao else None)
    
    caixa = None
    def abrir_caixa(evento=None):
        nonlocal caixa
        if caixa is not None and caixa.winfo_exists(): caixa.lift(); return
        z.ultima_interacao = time.monotonic(); estado_ui["proteger_ate"] = 0.0
        if z.estado == "SLEEP":
            z.pendente_apos_acordar = "TALK"; z.ir("WAKE", 0, reiniciar=True, forcar=True)
        elif z.no_chao and not z.arrastando:
            z.ir("TALK", 3.0, reiniciar=True, forcar=True)
        falar("Pode falar. Estou ouvindo.", "determinado")
        caixa = tk.Toplevel(janela); caixa.overrideredirect(True); caixa.attributes("-topmost", True)
        cx = max(0, min(int(pos_x()), SW-320)); cy = int(pos_y()) + 390
        if cy + 90 > SH: cy = max(0, int(pos_y()) - 95)
        cy = max(0, min(cy, SH-90))
        caixa.geometry(f"320x90+{cx}+{cy}")
        caixa.configure(bg="white", highlightbackground="#22c55e", highlightthickness=2)
        entrada = tk.Entry(caixa, font=("Arial",12), width=30, relief="flat")
        entrada.pack(padx=10, pady=8); entrada.focus_set()
        def fechar_caixa():
            nonlocal caixa
            if caixa is not None:
                try: caixa.destroy()
                except tk.TclError: pass
                caixa = None
            if z.estado == "TALK": z.ir("IDLE", forcar=True)
        def enviar(_e=None):
            texto = entrada.get().strip(); fechar_caixa()
            if texto: fila.put(texto)
        tk.Button(caixa, text="Enviar", command=enviar, bg="#22c55e", fg="white", relief="flat").pack()
        entrada.bind("<Return>", enviar); entrada.bind("<Escape>", lambda _e: fechar_caixa())
        caixa.protocol("WM_DELETE_WINDOW", fechar_caixa)
    
    def iniciar_windows():
        try:
            startup = Path(os.getenv("APPDATA", str(Path.home()))) / "Microsoft/Windows/Start Menu/Programs/Startup"
            startup.mkdir(parents=True, exist_ok=True)
            executavel = Path(sys.executable); pythonw = executavel.with_name("pythonw.exe")
            interpretador = pythonw if pythonw.exists() else executavel
            (startup / "Zoro.bat").write_text(f'@echo off\ncd /d "{PASTA}"\nstart "" "{interpretador}" "{Path(__file__).resolve()}" --background\n', encoding="utf-8")
            falar("Vou iniciar com o Windows.", "feliz", 10)
        except OSError as e:
            print("Falha ao configurar inicializacao:", e); falar("Nao consegui configurar.", "bravo", 10)
    def alternar_pausa(): config["pausado"] = not config["pausado"]; salvar_config()
    
    def ocultar_zoro():
        """Esconde a janela sem encerrar o processo nem o atalho global."""
        try:
            janela.withdraw()
        except tk.TclError:
            pass
    
    def mostrar_zoro():
        """Restaura o Zoro a partir do estado oculto."""
        try:
            janela.deiconify()
            janela.attributes("-topmost", True)
            janela.lift()
            janela.focus_force()
        except tk.TclError as erro:
            print("Não consegui mostrar o Zoro:", erro)
    
    def alternar_visibilidade_zoro():
        try:
            if janela.state() == "withdrawn":
                mostrar_zoro()
            else:
                ocultar_zoro()
        except tk.TclError as erro:
            print("Falha ao alternar visibilidade do Zoro:", erro)
    
    def acao_menu(estado, duracao):
        if z.no_chao and not z.arrastando: z.ir(estado, duracao, reiniciar=True, forcar=True)
    
    _painel_tarefas = None
    
    def abrir_painel_tarefas(evento=None):
        """Abre uma central visual de tarefas; não inicia conversa por acidente."""
        nonlocal _painel_tarefas
        if _painel_tarefas is not None:
            try:
                if _painel_tarefas.janela.winfo_exists():
                    _painel_tarefas.janela.deiconify()
                    _painel_tarefas.janela.lift()
                    _painel_tarefas.janela.focus_force()
                    return
            except (tk.TclError, AttributeError):
                _painel_tarefas = None
    
        def caminhar():
            z.direcao = random.choice((-1, 1))
            acao_menu("WALK", 4.0)
    
        acoes = {
            "conversar": abrir_caixa,
            "aulas": abrir_aulas,
            "notas": lambda: fila.put("minhas notas"),
            "flashcards": lambda: fila.put("revisar"),
            "caminhar": caminhar,
            "correr": lambda: acao_menu("RUN", 3.0),
            "pular": lambda: z.pular(-700.0, z.direcao * 100.0),
            "treinar": lambda: acao_menu("TRAINING", 3.0),
            "espada": lambda: acao_menu("ATTACK", 1.5),
            "descansar": lambda: acao_menu("SLEEP", 8.0),
            "pausar": alternar_pausa,
            "ocultar": ocultar_zoro,
            "sair": fechar_programa,
        }
        try:
            modulo = importlib.import_module("01_sistema.painel_tarefas")
            _painel_tarefas = modulo.PainelTarefas(janela, acoes)
        except Exception as erro:
            print("Erro ao abrir painel de tarefas:", type(erro).__name__, erro)
            falar("Nao consegui abrir o painel de tarefas.", "bravo", 5)
    
    
    def menu(evento=None):
        """O clique direito abre a central de tarefas, nunca a caixa de conversa."""
        abrir_painel_tarefas(evento)
    
    gesto = {"pressionado":False,"arrastando":False,"x":0,"y":0,"ultimo_clique":0.0,"vel_mouse_x":0.0,"ultimo_x_root":0,"ultimo_t":0.0}
    def pressionar(evento):
        gesto.update(pressionado=True, arrastando=False, x=evento.x, y=evento.y,
                     ultimo_x_root=evento.x_root, ultimo_t=time.monotonic(), vel_mouse_x=0.0)
    def mover(evento):
        if not gesto["pressionado"]: return
        agora = time.monotonic(); dt = max(0.001, agora - gesto["ultimo_t"])
        gesto["vel_mouse_x"] = (evento.x_root - gesto["ultimo_x_root"]) / dt
        gesto["ultimo_x_root"], gesto["ultimo_t"] = evento.x_root, agora
        if not gesto["arrastando"] and abs(evento.x-gesto["x"]) + abs(evento.y-gesto["y"]) < 6: return
        if not gesto["arrastando"]:
            gesto["arrastando"] = True; z.arrastando = True
            z.ir("DRAGGING", reiniciar=True, forcar=True); falar("Ei! Me solta!", "surpreso")
        z.mov.x = max(0.0, min(float(evento.x_root-gesto["x"]), SW-LARGURA_JANELA))
        z.mov.y = max(0.0, min(float(evento.y_root-gesto["y"]), z.mov.chao_y))
    def soltar(_e):
        agora = time.monotonic(); era_arrasto = gesto["arrastando"]
        gesto["pressionado"] = False; gesto["arrastando"] = False
        if era_arrasto:
            z.arrastando = False
            z.mov.velocidade_x = max(-260.0, min(260.0, gesto["vel_mouse_x"] * 0.35))
            if z.mov.y < z.mov.chao_y: z.ir("FALL", reiniciar=True, forcar=True)
            else: z.ir("LAND", 0, reiniciar=True, forcar=True)
            falar("Hmph.", "bravo"); gesto["ultimo_clique"] = 0.0; return
        if agora - gesto["ultimo_clique"] < 0.35:
            gesto["ultimo_clique"] = 0.0; abrir_painel_tarefas()
        else:
            gesto["ultimo_clique"] = agora
    
    tela.bind("<Button-1>", pressionar); tela.bind("<B1-Motion>", mover)
    tela.bind("<ButtonRelease-1>", soltar); tela.bind("<Button-3>", menu)
    janela.bind_all("<Control-Shift-q>", lambda _e: fechar_programa())
    janela.bind_all("<Control-Shift-p>", lambda _e: alternar_pausa())
    _ATALHO_REGISTRADO = False
    _ATALHO_ESTAVA_PRESSIONADO = False
    
    def _verificar_atalho_global():
        nonlocal _ATALHO_ESTAVA_PRESSIONADO
        if not _ATALHO_REGISTRADO or encerrar.is_set():
            return
        try:
            user32 = ctypes.windll.user32
            ctrl = bool(user32.GetAsyncKeyState(0x11) & 0x8000)
            alt = bool(user32.GetAsyncKeyState(0x12) & 0x8000)
            tecla_z = bool(user32.GetAsyncKeyState(0x5A) & 0x8000)
            pressionado = ctrl and alt and tecla_z
            if pressionado and not _ATALHO_ESTAVA_PRESSIONADO:
                alternar_visibilidade_zoro()
            _ATALHO_ESTAVA_PRESSIONADO = pressionado
        except (AttributeError, OSError) as erro:
            print("Falha ao consultar atalho global:", erro)
        if not encerrar.is_set():
            janela.after(80, _verificar_atalho_global)
    
    def _registrar_atalho_global():
        nonlocal _ATALHO_REGISTRADO
        if os.name != "nt":
            print("Atalho global disponível apenas no Windows.")
            return
        try:
            # Consulta Ctrl+Alt+Z diretamente, sem registrar uma combinação que
            # possa conflitar com outro programa ou depender da fila de mensagens.
            _ATALHO_REGISTRADO = True
            janela.after(80, _verificar_atalho_global)
            falar("Aulas: Ctrl + Alt + Z", "feliz", 5)
            print("Atalho global de aulas ativo: Ctrl + Alt + Z")
        except (AttributeError, OSError) as erro:
            falar("Nao consegui ativar o atalho de aulas.", "bravo", 7)
            print("Nao foi possivel ativar atalho global:", erro)
    
    janela.protocol("WM_DELETE_WINDOW", fechar_programa)
    janela.after(300, _registrar_atalho_global)
    # A inicialização automática do Windows deve depender de uma ação explícita
    # do usuário. Não agendar iniciar_windows() durante a inicialização do programa.
    if "--background" in sys.argv:
        janela.after(1200, ocultar_zoro)
    ESTADOS_TEMPORARIOS = {"HAPPY","ANGRY","SURPRISED","TRAINING","ATTACK","THINK","TALK","BLINK"}
    
    class BehaviorController:
        @staticmethod
        def escolher(opcoes, pesos):
            pares = [(o,p) for o,p in zip(opcoes,pesos) if o not in z.ultimas_acoes] or list(zip(opcoes,pesos))
            escolha = random.choices([o for o,_ in pares], weights=[p for _,p in pares], k=1)[0]
            z.ultimas_acoes.append(escolha); return escolha
        @staticmethod
        def atualizar(agora, dt, mouse_x, mouse_y):
            if z.estado == "SLEEP": z.energia = min(1.0, z.energia + dt*0.02); z.tedio = 0.0
            else: z.energia = max(0.0, z.energia - dt*0.002)
            z.tedio = min(1.0, z.tedio + dt*0.01) if z.estado == "IDLE" else max(0.0, z.tedio - dt*0.05)
            if z.frame.terminou and z.estado in ("WAKE","LAND","ATTACK","SURPRISED") and not z.arrastando:
                if z.estado == "WAKE":
                    proximo = z.pendente_apos_acordar or "IDLE"; z.pendente_apos_acordar = None
                    z.ultima_interacao = agora
                    z.ir(proximo if proximo in ("TALK","IDLE") else "IDLE", 3.0 if proximo=="TALK" else 0, forcar=True)
                elif z.estado == "LAND" and abs(z.velocidade_x) > 60:
                    z.direcao = 1 if z.velocidade_x > 0 else -1
                    z.ir("RUN" if abs(z.velocidade_x) > 130 else "WALK", random.uniform(1.5,3.0), forcar=True)
                else:
                    z.ir("IDLE", forcar=True)
                return
            if z.arrastando or estado_ui["ocupado"] or z.estado in PROTEGIDOS: return
            if texto_protegido():
                z.ultima_interacao = agora
                if z.estado in ("WALK","RUN"): z.ir("IDLE")
                return
            sem_interacao = agora - z.ultima_interacao
            if z.no_chao and z.estado not in ("SLEEP","WAKE") and (sem_interacao > 40 or (z.energia < 0.15 and sem_interacao > 15)):
                z.ir("SLEEP", reiniciar=True, forcar=True); return
            if z.estado == "SLEEP":
                if z.fim_estado:
                    if agora >= z.fim_estado: z.ir("WAKE", 0, reiniciar=True, forcar=True)
                elif z.energia >= 1.0:
                    z.ir("WAKE", 0, reiniciar=True, forcar=True)
                return
            if z.estado in ESTADOS_TEMPORARIOS and z.fim_estado and agora >= z.fim_estado:
                z.ir("IDLE")
            centro_x = pos_x() + LARGURA_JANELA/2; centro_y = pos_y() + ALTURA_JANELA*0.60 + z.pulo_y
            distancia = math.hypot(mouse_x-centro_x, mouse_y-centro_y)
            perto = distancia < 170 and z.no_chao and z.estado not in ("DRAGGING","JUMP","FALL","LAND")
            if perto:
                if not z.olhando_desde: z.olhando_desde = agora
                if agora - z.olhando_desde < 4:
                    if z.estado in ("WALK","RUN") and agora >= z.seguir_cursor_ate: z.ir("IDLE")
                    z.direcao = 1 if mouse_x > centro_x else -1
                    if z.estado == "IDLE": z.proxima_acao = max(z.proxima_acao, agora+0.5)
                    return
                if z.estado == "IDLE" and random.random() < 0.01:
                    z.seguir_cursor_ate = agora + random.uniform(2.0,4.0)
                    z.direcao = 1 if mouse_x > centro_x else -1
                    z.ir("WALK", 4.0, reiniciar=True); return
            else: z.olhando_desde = 0.0
            if z.estado in ("WALK","RUN") and z.fim_estado and agora >= z.fim_estado: z.ir("IDLE")
            if z.estado == "IDLE" and agora >= z.proxima_piscada:
                z.proxima_piscada = agora + random.uniform(3.5, 7.0)
                if random.random() < 0.92:
                    z.ir("BLINK", 0.16, reiniciar=True, forcar=True)
                    return
            if z.estado == "IDLE" and agora >= z.proxima_acao:
                # Prioriza movimentos silenciosos; falas espontaneas ficam menos frequentes.
                pesos = (25 + z.tedio*18, 3 + z.energia*7, 15, 8 + z.energia*7, 32 - z.tedio*12)
                escolha = BehaviorController.escolher(("andar","correr","acao","pular","parado"), pesos)
                if escolha == "andar": z.direcao = random.choice((-1,1)); z.ir("WALK", random.uniform(2.5,5.0), reiniciar=True)
                elif escolha == "correr": z.direcao = random.choice((-1,1)); z.ir("RUN", random.uniform(1.5,3.0), reiniciar=True)
                elif escolha == "acao":
                    disponiveis = [a for a in ACOES if a[1] not in z.ultimas_acoes] or ACOES
                    nome, frase, duracao = random.choice(disponiveis)
                    z.ultimas_acoes.append(frase); falar(frase); z.ir(nome, duracao, reiniciar=True)
                elif escolha == "pular": z.pular(random.choice((-560.0,-650.0)), random.uniform(-45.0,45.0))
                z.proxima_acao = agora + random.uniform(10.0,18.0)
    
    def atualizar_ui():
        while True:
            try: mensagem = fila_ui.get_nowait()
            except queue.Empty: break
            acao = mensagem.pop("acao", None)
            codigo = mensagem.pop("codigo", None)
            aula = mensagem.pop("aulas", None)
            segundos = mensagem.pop("proteger_segundos", None)
            estado_ui.update(mensagem)
            if segundos is not None:
                estado_ui["proteger_ate"] = time.monotonic() + segundos if segundos > 0 else 0.0
            z.ultima_interacao = time.monotonic()
            if aula:
                abrir_aulas(aula)
            if codigo:
                try: mostrar_codigo(codigo)
                except Exception as e: print("Erro ao mostrar imagem do codigo:", e)
            mapa = {"think":"THINK","feliz":"HAPPY","bravo":"ANGRY","surpreso":"SURPRISED",
                    "surprised":"SURPRISED","cansado":"SLEEP","pensativo":"THINK",
                    "determinado":"TALK","training":"TRAINING","happy":"HAPPY","idle":"IDLE"}
            if acao in mapa and z.no_chao and not z.arrastando and z.estado not in PROTEGIDOS:
                z.ir(mapa[acao], 2.5, reiniciar=True, forcar=True)
        if not encerrar.is_set(): janela.after(80, atualizar_ui)
    
    ultimo_tempo = time.monotonic()
    _ultima_geometria = None
    _estados_canvas = {}
    _coordenadas_canvas = {}
    _proximo_frame = None
    _fps_agendado = None
    def desenhar():
        nonlocal ultimo_tempo, _ultimo_texto_balao, _ultima_geometria
        nonlocal _proximo_frame, _fps_agendado
        if encerrar.is_set(): return
        fps_atual = max(10, min(FPS_MAXIMO, int(config["fps"])))
        intervalo = intervalo_frame(fps_atual)
        if fps_atual != _fps_agendado:
            _fps_agendado = fps_atual
            _proximo_frame = None
        agora = time.monotonic()
        dt = limitar_delta_tempo(agora - ultimo_tempo, intervalo)
        ultimo_tempo = agora
        if not config["pausado"]:
            if config["animacoes"]:
                BehaviorController.atualizar(agora, dt, janela.winfo_pointerx(), janela.winfo_pointery())
                bateu, evento_fisica = z.mov.atualizar(dt, z.estado, z.arrastando)
                if bateu and z.estado in ("WALK","RUN"): z.direcao = bateu; z.ir("IDLE")
                if evento_fisica == "caindo" and z.estado == "JUMP": z.ir("FALL", reiniciar=True, forcar=True)
                if evento_fisica in ("aterrissou","aterrissou_janela"):
                    z.ir("LAND", 0, reiniciar=True, forcar=True)
                    if config["som"]: janela.bell()
                z.frame.trocar(SPRITE_DO_ESTADO.get(z.estado,"idle")); z.frame.atualizar(dt)
                if z.frame.terminou:
                    _, _, proximo = ANIMATION_REGISTRY.get(z.frame.estado, (0.16, False, "idle"))
                    if proximo and z.estado not in ("JUMP", "FALL"):
                        z.ir(proximo.upper(), reiniciar=True, forcar=True)
            desloca_x, desloca_y, angulo, escala_x, escala_y = z.frame.movimento()
            nova_foto = z.frame.foto(z.direcao, angulo, escala_x, escala_y)
            # O Canvas só recebe outra imagem quando a pose realmente muda.
            if nova_foto is not z.foto:
                z.foto = nova_foto
                tela.itemconfigure(item_sprite, image=z.foto)
            tela.coords(item_sprite, 160 + desloca_x, 330 + z.pulo_y + desloca_y)
            # O sprite avancado ja desenha o corte; o arco do Canvas e fallback.
            if z.estado == "ATTACK" and "sword" in SpriteManager.sem_sprite:
                inicio_corte = int((agora * 720.0) % 360)
                if estado_mudou(_estados_canvas, item_corte, "normal"):
                    tela.itemconfigure(item_corte, state="normal")
                    tela.tag_raise(item_corte)
                if estado_mudou(_estados_canvas, item_corte_brilho, "normal"):
                    tela.itemconfigure(item_corte_brilho, state="normal")
                    tela.tag_raise(item_corte_brilho)
                tela.itemconfigure(item_corte, start=inicio_corte, extent=125)
                tela.itemconfigure(item_corte_brilho, start=inicio_corte+8, extent=105)
            else:
                if estado_mudou(_estados_canvas, item_corte, "hidden"):
                    tela.itemconfigure(item_corte, state="hidden")
                if estado_mudou(_estados_canvas, item_corte_brilho, "hidden"):
                    tela.itemconfigure(item_corte_brilho, state="hidden")
            largura_sombra = max(40, 90 - abs(z.pulo_y)*0.05 - abs(desloca_y)*0.7)
            coords_sombra = (160-largura_sombra, 452, 160+largura_sombra, 466)
            if coordenadas_mudaram(_coordenadas_canvas, item_sombra, coords_sombra, precisao=1):
                tela.coords(item_sombra, *coords_sombra)
            texto = str(estado_ui["texto"] or "")
            mostrar_balao = bool(texto) and (z.estado != "SLEEP" or texto_protegido())
            estado_balao = "normal" if mostrar_balao else "hidden"
            for item in (item_balao, item_bico, item_texto):
                if estado_mudou(_estados_canvas, item, estado_balao):
                    tela.itemconfigure(item, state=estado_balao)
            if mostrar_balao and texto != _ultimo_texto_balao:
                _ultimo_texto_balao = texto
                exibido = texto[:317] + "..." if len(texto) > 320 else texto
                linhas_texto = textwrap.wrap(exibido, width=30, break_long_words=True, break_on_hyphens=False) or [""]
                if len(linhas_texto) > 10:
                    linhas_texto = linhas_texto[:10]; linhas_texto[-1] = linhas_texto[-1][:27] + "..."
                altura = 24 + len(linhas_texto)*14
                tela.coords(item_balao, 15, 5, 305, 5+altura)
                tela.coords(item_bico, 150, 5+altura, 170, 5+altura, 160, 22+altura)
                tela.coords(item_texto, 160, 5+altura/2)
                tela.itemconfigure(item_texto, text="\n".join(linhas_texto), font=("Arial",9,"bold"))
            for i, item in enumerate(item_zzz):
                if z.estado == "SLEEP":
                    if estado_mudou(_estados_canvas, item, "normal"):
                        tela.itemconfigure(item, state="normal")
                    tela.coords(item, 255+i*14+math.sin(agora*2+i)*4, 150-((agora*18+i*22)%55))
                elif estado_mudou(_estados_canvas, item, "hidden"):
                    tela.itemconfigure(item, state="hidden")
            estado_pensando = "normal" if estado_ui["ocupado"] else "hidden"
            if estado_mudou(_estados_canvas, item_pensando, estado_pensando):
                tela.itemconfigure(item_pensando, state=estado_pensando)
            geometria = f"+{int(pos_x())}+{int(pos_y())}"
            if geometria != _ultima_geometria:
                janela.geometry(geometria)
                _ultima_geometria = geometria
        atraso, _proximo_frame = calcular_agendamento_frame(
            agora, time.monotonic(), intervalo, _proximo_frame
        )
        janela.after(atraso, desenhar)
    
    print("Zoro iniciado."); print("Imagem-base:", ARQ_ZORO if ARQ_ZORO else "nao encontrada")
    print("Manual:", MANUAL_ARQ if MANUAL_ARQ.is_file() else f"NAO ENCONTRADO ({MANUAL_ARQ})")
    print("Chaves carregadas:", [n for n, c in (("GROQ",CHAVE_GROQ),("GEMINI",CHAVE_GEMINI),
          ("NVIDIA",CHAVE_NVIDIA),("COHERE",CHAVE_COHERE)) if chave_valida(c)] or "nenhuma")
    print("Quadros carregados:", {nome:len(q) for nome,q in sprites.items()})
    print("Sem animacao real (0-1 quadro):", sorted(SpriteManager.sem_sprite) or "nenhum")
    try:
        atualizar_ui()
        desenhar()
        janela.mainloop()
    finally:
        encerrar.set()
        _liberar_instancia_unica()


if __name__ == "__main__":
    main()