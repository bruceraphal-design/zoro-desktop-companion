"""Composicao do runtime e ciclo de vida do aplicativo Zoro."""

def main():
    """Executa o runtime e garante a limpeza mesmo se a inicialização falhar."""
    import importlib
    import threading

    CicloVidaAplicacao = importlib.import_module(
        "01_sistema.ciclo_vida"
    ).CicloVidaAplicacao
    encerrar = threading.Event()
    ciclo = CicloVidaAplicacao(encerrar)

    try:
        _executar(ciclo, encerrar)
    finally:
        ciclo.encerrar()


def _executar(ciclo, encerrar):
    """Inicializa os recursos do Zoro e registra sua limpeza."""
    import importlib, json, os, queue, random, re, shutil, subprocess, sys, threading, time, tkinter as tk, unicodedata, webbrowser
    from datetime import datetime, timedelta
    from pathlib import Path
    from urllib.parse import quote_plus
    from PIL import Image, ImageDraw, ImageFont, ImageTk
    from runtime_guard import adquirir_mutex_windows
    from .aplicacao_constantes import (
        ALTURA_JANELA, CONFIG_PADRAO, FPS_MAXIMO,
        LARGURA_JANELA, carregar_chaves, sem_acento,
        validar_config,
    )
    CAMINHOS = importlib.import_module("01_sistema.caminhos").CaminhosProjeto.do_projeto()
    ARQUIVO_ENTRADA = CAMINHOS.raiz / "robo.py"
    PERSISTENCIA = importlib.import_module("01_sistema.persistencia")
    chave_valida = importlib.import_module("01_sistema.validacao").chave_valida
    
    # Mantem o identificador vivo durante toda a execucao do Zoro.
    _MUTEX_ZORO = None
    _KERNEL32_ZORO = None
    worker_cerebro = None
    
    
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
    
    def _liberar_instancia_unica():
        nonlocal _MUTEX_ZORO, _KERNEL32_ZORO
        if _MUTEX_ZORO is None:
            return
        if worker_cerebro is not None and worker_cerebro.is_alive():
            print(
                "Aviso: mutex mantido até o encerramento do processo; "
                "o worker ainda está ativo."
            )
            return
        from runtime_guard import liberar_mutex_windows
        handle, kernel32 = _MUTEX_ZORO, _KERNEL32_ZORO
        _MUTEX_ZORO = None; _KERNEL32_ZORO = None
        try:
            liberar_mutex_windows(handle, kernel32)
        except (AttributeError, OSError) as erro:
            print("Aviso: nao foi possivel liberar o bloqueio do Zoro:", erro)
    
    ciclo.registrar_limpeza(_liberar_instancia_unica, prioridade=-100)

    if not _garantir_instancia_unica():
        sys.exit(0)
    
    _chaves = carregar_chaves(CAMINHOS.chaves)
    CHAVE_GROQ = _chaves.get("GROQ", "")
    CHAVE_GEMINI = _chaves.get("GEMINI", "")
    CHAVE_NVIDIA = _chaves.get("NVIDIA", "")
    CHAVE_COHERE = _chaves.get("COHERE", "")
    
    PASTA = CAMINHOS.raiz
    DADOS_ARQ, CONFIG_ARQ = CAMINHOS.dados, CAMINHOS.config
    MANUAL_PASTA = CAMINHOS.localizar_manual()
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
    SERVICO_APRENDIZADO = None
    try:
        modulo_aprendizado = importlib.import_module("01_sistema.aprendizado.servico")
        SERVICO_APRENDIZADO = modulo_aprendizado.ServicoAprendizado(
            MANUAL_ARQ,
            CAMINHOS.arquivo_progresso_aprendizado,
            legado_aulas_path=PROGRESSO_AULAS_ARQ,
            legado_memoria_path=MEMORIA_ARQ,
            legado_observador_path=OBSERVADOR_ARQ,
        )
        if SERVICOS_AGENTES is not None:
            SERVICOS_AGENTES.configurar_servico_aprendizado(SERVICO_APRENDIZADO)
    except (OSError, ValueError, TypeError) as erro:
        print("Aviso: sistema central de aprendizagem indisponivel:", erro)
    def carregar_json(caminho, padrao):
        def avisar_backup(backup):
            print(f"Aviso: {caminho.name} corrompido, backup em {backup.name}")

        return PERSISTENCIA.ler_json_com_backup(
            caminho, padrao, ao_criar_backup=avisar_backup
        )
    def salvar_json_atomico(caminho, conteudo):
        PERSISTENCIA.salvar_json_atomico(caminho, conteudo)
    
    DataManager = importlib.import_module(
        "01_sistema.gerenciador_dados"
    ).DataManager
    dados_mgr = DataManager(DADOS_ARQ, carregar_json, salvar_json_atomico)
    dados, lock = dados_mgr.dados, dados_mgr.lock

    config = validar_config(carregar_json(CONFIG_ARQ, CONFIG_PADRAO), CONFIG_PADRAO, FPS_MAXIMO)
    def salvar_config():
        try: salvar_json_atomico(CONFIG_ARQ, config)
        except OSError as e: print("Erro ao salvar config.json:", e)

    ciclo.registrar_limpeza(salvar_config, prioridade=80)
    
    fila, fila_ui = queue.Queue(), queue.Queue()
    estado_ui = {"texto":"Oi! Escolha uma atividade na Central de tarefas.","emocao":"pronto","ocupado":False,"proteger_ate":0.0,"confirmar_limpar_historico_ate":0.0}
    def enviar_ui(**msg): fila_ui.put(msg)
    def texto_protegido():
        return time.monotonic() < estado_ui.get("proteger_ate", 0.0)
    
    SERVICO_IA = importlib.import_module("01_sistema.servico_ia")

    def obter_historico_ia():
        try:
            with lock:
                return list(dados.get("historico", []))
        except (AttributeError, TypeError):
            return []

    controlador_ia = SERVICO_IA.AIController(
        _chaves,
        conversa=CONVERSA,
        obter_historico=obter_historico_ia,
    )
    perguntar_ia = controlador_ia.perguntar

    from .responder_tarefas import ResponderTarefas
    _responder = ResponderTarefas(
        carregar_json=carregar_json, salvar_json_atomico=salvar_json_atomico,
        manual_arq=MANUAL_ARQ, observador_arq=OBSERVADOR_ARQ,
        memoria_arq=MEMORIA_ARQ, servicos_agentes=SERVICOS_AGENTES,
        enviar_ui=enviar_ui,
    )
    responder_python = _responder.responder_python
    responder_agentes = _responder.responder_agentes
    def abrir_programa(comando, nome):
        try: subprocess.Popen(comando); return f"[emocao: feliz] Abri {nome}."
        except Exception as e: return f"[emocao: bravo] Nao consegui abrir {nome}: {e}"
    
    from .comandos_locais import ComandosLocais
    comando_local = ComandosLocais(
        abrir_programa=abrir_programa, pasta=PASTA,
        arquivo_entrada=ARQUIVO_ENTRADA, dados=dados, dados_mgr=dados_mgr,
        lock=lock, estado_ui=estado_ui, memoria_conversa=MEMORIA_CONVERSA,
    ).executar
    from .cerebro import Cerebro
    _cerebro = Cerebro(
        fila=fila, encerrar=encerrar, enviar_ui=enviar_ui,
        comando_local=comando_local, responder_agentes=responder_agentes,
        responder_python=responder_python, perguntar_ia=perguntar_ia,
        dados=dados, dados_mgr=dados_mgr, lock=lock, conversa=CONVERSA,
    )
    cerebro = _cerebro.cerebro
    worker_cerebro = threading.Thread(
        target=cerebro,
        name="ZoroBrain",
        daemon=True,
    )
    worker_cerebro.start()

    def aguardar_cerebro():
        worker_cerebro.join(timeout=0.5)
        if worker_cerebro.is_alive():
            print("Aviso: worker ZoroBrain ainda está finalizando em segundo plano.")

    ciclo.registrar_limpeza(aguardar_cerebro, prioridade=10)
    
    InterfaceTk = importlib.import_module("01_sistema.interface_tk").InterfaceTk
    interface = InterfaceTk(tk)
    ciclo.registrar_limpeza(interface.fechar, prioridade=20)
    # Sem avatar/boneco (decisao do Raphael, 2027-01-01): a janela raiz
    # fica oculta e o programa abre direto na Central de tarefas.
    janela = interface.criar_janela_oculta()
    SW, SH = janela.winfo_screenwidth(), janela.winfo_screenheight()
    def pos_x(): return max(0, SW - LARGURA_JANELA - 24)
    def pos_y(): return 24
    
    def falar(texto, emocao="pronto", proteger_segundos=0):
        if proteger_segundos <= 0 and texto_protegido(): return
        estado_ui["texto"] = texto; estado_ui["emocao"] = emocao
        if proteger_segundos > 0:
            estado_ui["proteger_ate"] = time.monotonic() + proteger_segundos
    controlador_atalhos = None

    def fechar_programa():
        ciclo.encerrar()

    interface.registrar_fechamento(fechar_programa)

    _janela_aulas = None
    def _fonte(tamanho, negrito=False):
        nomes = ["consolab.ttf" if negrito else "consola.ttf", "arialbd.ttf" if negrito else "arial.ttf"]
        for nome in nomes:
            try: return ImageFont.truetype(nome, tamanho)
            except OSError: pass
        return ImageFont.load_default()
    VisualizadorCodigoTk = importlib.import_module(
        "01_sistema.dialogos_tk"
    ).VisualizadorCodigoTk

    def formatar_linhas_codigo(codigo):
        if SERVICOS_AGENTES is not None:
            return SERVICOS_AGENTES.formatar_linhas_codigo(codigo)
        return codigo.expandtabs(4).splitlines() or [""]

    visualizador_codigo = VisualizadorCodigoTk(
        tk,
        interface.criar_janela_auxiliar,
        Image,
        ImageDraw,
        ImageTk.PhotoImage,
        _fonte,
        formatar_linhas_codigo,
        lambda: (SW, SH),
        lambda: (pos_x(), pos_y()),
        LARGURA_JANELA,
    )
    ciclo.registrar_limpeza(visualizador_codigo.fechar, prioridade=100)

    def fechar_codigo():
        visualizador_codigo.fechar()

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
            if SERVICO_APRENDIZADO is None:
                raise RuntimeError("sistema central de aprendizagem nao inicializado")
            modulo = importlib.import_module("01_sistema.aulas")
            nivel = SERVICO_APRENDIZADO.nivel_atual()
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
                nivel=nivel, on_state=reagir, topico=topico,
                servico=SERVICO_APRENDIZADO,
            )
            falar("Bora pra aula de hoje?", "pensativo", 4)
        except Exception as erro:
            print("Erro ao abrir sala de aulas:", type(erro).__name__, erro)
            falar("Não consegui abrir a sala de estudos. Tente de novo pelo menu.", "bravo", 5)
    def mostrar_codigo(info):
        visualizador_codigo.mostrar(info)

    def preparar_caixa():
        estado_ui["proteger_ate"] = 0.0
        falar("Pode falar. Estou ouvindo.", "determinado")

    def finalizar_caixa():
        pass

    def enviar_texto_caixa(texto):
        fila.put(texto)

    CaixaEntradaTk = importlib.import_module("01_sistema.dialogos_tk").CaixaEntradaTk
    caixa_entrada = CaixaEntradaTk(
        tk,
        interface.criar_janela_auxiliar,
        lambda: (SW, SH),
        lambda: (pos_x(), pos_y()),
        preparar_caixa,
        finalizar_caixa,
        enviar_texto_caixa,
    )
    ciclo.registrar_limpeza(caixa_entrada.fechar, prioridade=100)

    def abrir_caixa(evento=None):
        caixa_entrada.abrir()

    def iniciar_windows():
        try:
            startup = Path(os.getenv("APPDATA", str(Path.home()))) / "Microsoft/Windows/Start Menu/Programs/Startup"
            startup.mkdir(parents=True, exist_ok=True)
            executavel = Path(sys.executable); pythonw = executavel.with_name("pythonw.exe")
            interpretador = pythonw if pythonw.exists() else executavel
            (startup / "Zoro.bat").write_text(f'@echo off\ncd /d "{PASTA}"\nstart "" "{interpretador}" "{ARQUIVO_ENTRADA}" --background\n', encoding="utf-8")
            falar("Vou iniciar com o Windows.", "feliz", 10)
        except OSError as e:
            print("Falha ao configurar inicializacao:", e); falar("Nao consegui configurar.", "bravo", 10)
    def alternar_pausa(): config["pausado"] = not config["pausado"]; salvar_config()
    
    
    ControladorPainelTarefas = importlib.import_module(
        "01_sistema.painel_tarefas_controller"
    ).ControladorPainelTarefas
    controlador_painel = ControladorPainelTarefas(
        janela, abrir_caixa, abrir_aulas, fila, alternar_pausa,
        lambda: controlador_painel.fechar(), fechar_programa, falar,
        tk.TclError,
    )

    def abrir_painel_tarefas(evento=None):
        """Abre ou restaura a central de tarefas."""
        controlador_painel.abrir(evento)

    ControladorAtalhosTk = importlib.import_module(
        "01_sistema.atalhos_tk"
    ).ControladorAtalhosTk
    def alternar_visibilidade_zoro():
        if controlador_painel.visivel():
            controlador_painel.fechar()
        else:
            abrir_painel_tarefas()

    controlador_atalhos = ControladorAtalhosTk(
        janela,
        fechar_programa,
        alternar_pausa,
        alternar_visibilidade_zoro,
        encerrar,
        falar,
        os.name,
    )
    ciclo.registrar_limpeza_antes_de_ativar(
        controlador_atalhos.desativar,
        controlador_atalhos.registrar,
        prioridade=110,
    )
    # A inicialização automática do Windows deve depender de uma ação explícita
    # do usuário. Não agendar iniciar_windows() durante a inicialização do programa.
    if "--background" in sys.argv:
        pass  # segundo plano: central fechada ate Ctrl+Alt+Z
    
    ControladorEventosUI = importlib.import_module(
        "01_sistema.eventos_ui"
    ).ControladorEventosUI
    controlador_eventos_ui = ControladorEventosUI(
        fila_ui, estado_ui, encerrar, janela.after, time.monotonic,
        abrir_aulas, mostrar_codigo,
        solicitar_encerramento=ciclo.encerrar,
        abrir_painel=abrir_painel_tarefas,
    )

    print("Zoro iniciado.")
    print("Manual:", MANUAL_ARQ if MANUAL_ARQ.is_file() else f"NAO ENCONTRADO ({MANUAL_ARQ})")
    print("Chaves carregadas:", [n for n, c in (("GROQ",CHAVE_GROQ),("GEMINI",CHAVE_GEMINI),
          ("NVIDIA",CHAVE_NVIDIA),("COHERE",CHAVE_COHERE)) if chave_valida(c)] or "nenhuma")
    controlador_eventos_ui.atualizar()
    if "--background" not in sys.argv:
        abrir_painel_tarefas()
    interface.executar()


