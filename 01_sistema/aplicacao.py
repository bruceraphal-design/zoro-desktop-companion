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
    from sprite_utils import preparar_sequencia
    from runtime_guard import adquirir_mutex_windows
    from animation_timing import calcular_agendamento_frame, intervalo_frame, limitar_delta_tempo
    from canvas_cache import estado_mudou, coordenadas_mudaram
    from physics_math import integrar_gravidade, integrar_velocidade_alvo
    from .aplicacao_constantes import (
        ALTURA_JANELA, ALTURA_PERSONAGEM, ANIMACOES, ANIMATION_REGISTRY,
        CANVAS_SPRITE, CONFIG_PADRAO, ESTADOS_SPRITE, FPS_MAXIMO,
        FUNDO_TRANSPARENTE, LARGURA_JANELA, LARGURA_PERSONAGEM, PROTEGIDOS,
        SPRITE_DO_ESTADO, TRANSICOES, carregar_chaves, sem_acento,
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
    SPRITES = CAMINHOS.sprites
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
    ARQ_ZORO = CAMINHOS.localizar_imagem_personagem()
    LARGURA_JANELA, ALTURA_JANELA = 320, 480
    LARGURA_PERSONAGEM, ALTURA_PERSONAGEM = 260, 340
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
    estado_ui = {"texto":"Oi! Clique duas vezes em mim para abrir o menu.","emocao":"pronto","ocupado":False,"proteger_ate":0.0,"confirmar_limpar_historico_ate":0.0}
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
    
    GERENCIADOR_SPRITES = importlib.import_module(
        "01_sistema.sprites"
    ).SpriteManager(
        SPRITES,
        ESTADOS_SPRITE,
        LARGURA_PERSONAGEM,
        ALTURA_PERSONAGEM,
        CANVAS_SPRITE,
        Image,
        preparar_sequencia,
    )

    if ARQ_ZORO:
        try: base = GERENCIADOR_SPRITES.preparar(ARQ_ZORO)
        except Exception as e:
            print("Erro ao abrir zoro:", e); base = Image.new("RGBA", CANVAS_SPRITE, (0,180,0,255))
    else:
        print("ERRO: nao achei zoro.png/jpg/jpeg/webp na pasta", PASTA)
        base = Image.new("RGBA", CANVAS_SPRITE, (0,180,0,255))
    sprites = GERENCIADOR_SPRITES.carregar(base)
    
    AnimationPlayer = importlib.import_module("01_sistema.animacao").AnimationPlayer
    
    InterfaceTk = importlib.import_module("01_sistema.interface_tk").InterfaceTk
    interface = InterfaceTk(tk)
    ciclo.registrar_limpeza(interface.fechar, prioridade=20)
    janela = interface.criar_janela(FUNDO_TRANSPARENTE)
    SW, SH = janela.winfo_screenwidth(), janela.winfo_screenheight()
    
    MovementController = importlib.import_module("01_sistema.movimento").MovementController

    Zoro = importlib.import_module("01_sistema.personagem").Zoro
    movimento_personagem = MovementController(
        SW,
        SH,
        LARGURA_JANELA,
        ALTURA_JANELA,
        config,
        integrar_velocidade_alvo,
        integrar_gravidade,
    )
    animacao_personagem = AnimationPlayer(
        sprites, ANIMATION_REGISTRY, CANVAS_SPRITE, Image, ImageTk.PhotoImage
    )
    z = Zoro(
        movimento_personagem,
        animacao_personagem,
        PROTEGIDOS,
        TRANSICOES,
        SPRITE_DO_ESTADO,
    )
    def pos_x(): return z.mov.x
    def pos_y(): return z.mov.y
    
    tela = interface.criar_canvas(LARGURA_JANELA, ALTURA_JANELA, FUNDO_TRANSPARENTE)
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
    # Avatar vivo vetorial (padrao); sprite atual continua como reserva.
    avatar_vivo = importlib.import_module("01_sistema.avatar_vivo").criar_avatar(
        tela, config, [item_balao, item_bico, item_texto, item_pensando, *item_zzz])
    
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
        z.ultima_interacao = time.monotonic()
        estado_ui["proteger_ate"] = 0.0
        if z.estado == "SLEEP":
            z.pendente_apos_acordar = "TALK"
            z.ir("WAKE", 0, reiniciar=True, forcar=True)
        elif z.no_chao and not z.arrastando:
            z.ir("TALK", 3.0, reiniciar=True, forcar=True)
        falar("Pode falar. Estou ouvindo.", "determinado")

    def finalizar_caixa():
        if z.estado == "TALK":
            z.ir("IDLE", forcar=True)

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
    
    ControladorVisibilidadeTk = importlib.import_module(
        "01_sistema.visibilidade_tk"
    ).ControladorVisibilidadeTk
    controlador_visibilidade = ControladorVisibilidadeTk(
        janela,
        tk.TclError,
    )

    def ocultar_zoro():
        controlador_visibilidade.ocultar()

    def mostrar_zoro():
        controlador_visibilidade.mostrar()

    def alternar_visibilidade_zoro():
        controlador_visibilidade.alternar()

    def acao_menu(estado, duracao):
        if z.no_chao and not z.arrastando: z.ir(estado, duracao, reiniciar=True, forcar=True)
    
    ControladorPainelTarefas = importlib.import_module(
        "01_sistema.painel_tarefas_controller"
    ).ControladorPainelTarefas
    controlador_painel = ControladorPainelTarefas(
        janela,
        z,
        abrir_caixa,
        abrir_aulas,
        fila,
        acao_menu,
        alternar_pausa,
        ocultar_zoro,
        fechar_programa,
        random.choice,
        falar,
        tk.TclError,
    )

    def abrir_painel_tarefas(evento=None):
        """Abre ou restaura a central de tarefas."""
        controlador_painel.abrir(evento)

    ControladorGestos = importlib.import_module(
        "01_sistema.interacoes_tk"
    ).ControladorGestos
    controlador_gestos = ControladorGestos(
        z,
        lambda: SW,
        LARGURA_JANELA,
        falar,
        abrir_painel_tarefas,
        time.monotonic,
    )
    controlador_gestos.registrar(interface)
    ControladorAtalhosTk = importlib.import_module(
        "01_sistema.atalhos_tk"
    ).ControladorAtalhosTk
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
        janela.after(1200, ocultar_zoro)
    ESTADOS_TEMPORARIOS = {"HAPPY","ANGRY","SURPRISED","TRAINING","ATTACK","THINK","TALK","BLINK"}
    
    ControladorComportamento = importlib.import_module(
        "01_sistema.comportamento"
    ).BehaviorController
    controlador_comportamento = ControladorComportamento(
        z,
        estado_ui,
        PROTEGIDOS,
        ESTADOS_TEMPORARIOS,
        ACOES,
        LARGURA_JANELA,
        ALTURA_JANELA,
        lambda: (pos_x(), pos_y()),
        texto_protegido,
        falar,
    )

    ControladorEventosUI = importlib.import_module(
        "01_sistema.eventos_ui"
    ).ControladorEventosUI
    controlador_eventos_ui = ControladorEventosUI(
        fila_ui,
        estado_ui,
        z,
        encerrar,
        janela.after,
        time.monotonic,
        abrir_aulas,
        mostrar_codigo,
        PROTEGIDOS,
        solicitar_encerramento=ciclo.encerrar,
        abrir_painel=abrir_painel_tarefas,
    )

    RenderizadorZoroTk = importlib.import_module(
        "01_sistema.renderizador_tk"
    ).RenderizadorZoroTk
    renderizador = RenderizadorZoroTk({
        "janela": janela,
        "tela": tela,
        "personagem": z,
        "config": config,
        "fps_maximo": FPS_MAXIMO,
        "intervalo_frame": intervalo_frame,
        "limitar_delta_tempo": limitar_delta_tempo,
        "relogio": time.monotonic,
        "encerrar": encerrar,
        "controlador_comportamento": controlador_comportamento,
        "sprite_do_estado": SPRITE_DO_ESTADO,
        "animation_registry": ANIMATION_REGISTRY,
        "gerenciador_sprites": GERENCIADOR_SPRITES,
        "estado_mudou": estado_mudou,
        "coordenadas_mudaram": coordenadas_mudaram,
        "itens_canvas": {
            "sprite": item_sprite,
            "corte": item_corte,
            "corte_brilho": item_corte_brilho,
            "sombra": item_sombra,
            "balao": item_balao,
            "bico": item_bico,
            "texto": item_texto,
            "zzz": item_zzz,
            "pensando": item_pensando,
        },
        "estado_ui": estado_ui, "avatar_vivo": avatar_vivo,
        "texto_protegido": texto_protegido,
        "pos_x": pos_x,
        "pos_y": pos_y,
        "calcular_agendamento_frame": calcular_agendamento_frame,
        "registrar_log": print,
        "solicitar_encerramento": ciclo.encerrar,
    })

    print("Zoro iniciado."); print("Imagem-base:", ARQ_ZORO if ARQ_ZORO else "nao encontrada")
    print("Manual:", MANUAL_ARQ if MANUAL_ARQ.is_file() else f"NAO ENCONTRADO ({MANUAL_ARQ})")
    print("Chaves carregadas:", [n for n, c in (("GROQ",CHAVE_GROQ),("GEMINI",CHAVE_GEMINI),
          ("NVIDIA",CHAVE_NVIDIA),("COHERE",CHAVE_COHERE)) if chave_valida(c)] or "nenhuma")
    print("Quadros carregados:", {nome:len(q) for nome,q in sprites.items()})
    print("Sem animacao real (0-1 quadro):", sorted(GERENCIADOR_SPRITES.sem_sprite) or "nenhum")
    controlador_eventos_ui.atualizar()
    renderizador.desenhar()
    interface.executar()


