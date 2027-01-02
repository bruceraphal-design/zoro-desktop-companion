"""Modo acompanhar ao vivo: vigia o projeto e reinicia o Zoro a cada mudanca.

Pensado para o VS Code: codigo de um lado, Zoro rodando do outro. Ao salvar
um arquivo ou dar `git pull`, o Zoro reinicia sozinho com a versao nova.
Sem dependencia nova: polling leve de mtime+tamanho, ~1 vez por segundo.
Nao altera aulas, progresso nem a logica da Etapa 2; so observa e reinicia.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

EXTENSOES_VIGIADAS = {".py", ".json"}
PASTAS_IGNORADAS = {
    ".git", ".venv", "venv", "env", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", "node_modules", "logs", "log",
    "backup", "backups", "avatar_modelo", "entregas_revisao",
    ".limpador_quarentena", "relatorios_limpador", "htmlcov",
}
# Dados locais/progresso: mudam com o Zoro rodando e nunca devem reiniciar.
ARQUIVOS_IGNORADOS = {
    "chaves_locais.json", "config.json", "robo_dados.json",
    "observador.json", "memoria.json", "progresso_aulas.json",
    "progresso_aprendizado.json", "referencias_estudo.json",
}
INTERVALO_POLLING = 1.0
ESPERA_ESTABILIZAR = 0.5


def arquivo_vigiado(relativo):
    """True se o caminho relativo (Path) deve disparar reinicio ao mudar."""
    relativo = Path(relativo)
    if any(parte in PASTAS_IGNORADAS for parte in relativo.parts[:-1]):
        return False
    if relativo.name in ARQUIVOS_IGNORADOS:
        return False
    return relativo.suffix.lower() in EXTENSOES_VIGIADAS


def tirar_foto(raiz):
    """Foto do projeto: {caminho_relativo: (mtime_ns, tamanho)} dos vigiados."""
    raiz = Path(raiz)
    foto = {}
    for pasta, subpastas, arquivos in os.walk(raiz):
        subpastas[:] = [s for s in subpastas if s not in PASTAS_IGNORADAS]
        for nome in arquivos:
            caminho = Path(pasta) / nome
            relativo = caminho.relative_to(raiz)
            if not arquivo_vigiado(relativo):
                continue
            try:
                estado = caminho.stat()
            except OSError:
                continue
            foto[relativo.as_posix()] = (estado.st_mtime_ns, estado.st_size)
    return foto


def comparar(foto_antiga, foto_nova):
    """Lista ordenada do que mudou: 'novo:', 'alterado:' ou 'removido:'."""
    mudancas = []
    for caminho in sorted(set(foto_antiga) | set(foto_nova)):
        if caminho not in foto_antiga:
            mudancas.append(f"novo: {caminho}")
        elif caminho not in foto_nova:
            mudancas.append(f"removido: {caminho}")
        elif foto_antiga[caminho] != foto_nova[caminho]:
            mudancas.append(f"alterado: {caminho}")
    return mudancas


def validar_sintaxe(raiz, mudancas):
    """Compila os .py mudados e le os .json mudados; devolve lista de erros."""
    raiz = Path(raiz)
    erros = []
    for mudanca in mudancas:
        _, _, relativo = mudanca.partition(": ")
        caminho = raiz / relativo
        if not caminho.is_file():
            continue
        try:
            texto = caminho.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as erro:
            erros.append(f"{relativo}: nao consegui ler ({erro})")
            continue
        if caminho.suffix.lower() == ".py":
            try:
                compile(texto, str(caminho), "exec")
            except SyntaxError as erro:
                erros.append(f"{relativo}: erro de sintaxe na linha {erro.lineno}: {erro.msg}")
        elif caminho.suffix.lower() == ".json":
            try:
                json.loads(texto)
            except json.JSONDecodeError as erro:
                erros.append(f"{relativo}: JSON invalido na linha {erro.lineno}: {erro.msg}")
    return erros


def _fechar_instancias_antigas(raiz, executar, imprimir):
    """Fecha so python rodando robo.py (mesma regra do comando abrir)."""
    from importlib import import_module
    assistente = import_module("01_sistema.assistente_caminhos")
    processos = assistente._listar_processos(executar)
    for processo in assistente.instancias_antigas(processos, pid_proprio=os.getpid()):
        imprimir(f"Encerrando Zoro antigo (PID {processo['pid']})...")
        if os.name == "nt":
            executar(["taskkill", "/PID", str(processo["pid"]), "/T", "/F"],
                     capture_output=True, text=True)
        else:
            import signal
            try:
                os.kill(processo["pid"], signal.SIGTERM)
            except OSError:
                pass


def _lancar_zoro(raiz):
    kwargs = {"cwd": str(raiz)}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    return subprocess.Popen([sys.executable, str(Path(raiz) / "robo.py")], **kwargs)


def _encerrar_processo(processo):
    """Fecha o Zoro aberto por este acompanhamento, sem tocar em outros."""
    if processo is None or processo.poll() is not None:
        return
    processo.terminate()
    try:
        processo.wait(timeout=5)
    except subprocess.TimeoutExpired:
        processo.kill()
        processo.wait(timeout=5)


def acompanhar(raiz=None, lancar=None, encerrar=None, executar=None,
               dormir=time.sleep, imprimir=print, max_ciclos=None):
    """Abre o Zoro e reinicia a cada mudanca ate Ctrl+C. Devolve 0 ou 1."""
    from importlib import import_module
    assistente = import_module("01_sistema.assistente_caminhos")
    raiz = Path(raiz) if raiz else assistente.encontrar_raiz()
    imprimir("== ACOMPANHAR AO VIVO ==")
    if not raiz or not assistente.eh_raiz_zoro(raiz):
        imprimir("Nao encontrei a raiz do projeto Zoro a partir daqui.")
        imprimir("Abra o terminal do VS Code dentro da pasta do projeto e rode de novo.")
        return 1
    executar = executar or subprocess.run
    lancar = lancar or _lancar_zoro
    encerrar = encerrar or _encerrar_processo
    imprimir(f"Projeto: {raiz}")
    _fechar_instancias_antigas(raiz, executar, imprimir)

    foto = tirar_foto(raiz)
    processo = None
    erros = validar_sintaxe(raiz, [f"alterado: {c}" for c in foto if c.endswith(".py")])
    if erros:
        imprimir("O codigo atual tem erro e o Zoro nao abriu:")
        for erro in erros:
            imprimir(f"  {erro}")
        imprimir("Corrija e salve: eu abro sozinho quando estiver certo.")
    else:
        processo = lancar(raiz)
        imprimir("Zoro aberto. Salve um arquivo ou de git pull que ele reinicia sozinho.")
    imprimir("Para parar o acompanhamento: Ctrl+C.")

    ciclos = 0
    try:
        while max_ciclos is None or ciclos < max_ciclos:
            ciclos += 1
            dormir(INTERVALO_POLLING)
            nova_foto = tirar_foto(raiz)
            mudancas = comparar(foto, nova_foto)
            if not mudancas:
                continue
            # Debounce: espera o salvamento/pull terminar antes de reiniciar.
            while True:
                dormir(ESPERA_ESTABILIZAR)
                foto_estavel = tirar_foto(raiz)
                if foto_estavel == nova_foto:
                    break
                nova_foto = foto_estavel
            mudancas = comparar(foto, nova_foto)
            foto = nova_foto
            if not mudancas:
                continue
            imprimir("Mudanca detectada:")
            for mudanca in mudancas:
                imprimir(f"  {mudanca}")
            erros = validar_sintaxe(raiz, mudancas)
            if erros:
                imprimir("Nao reiniciei: o codigo novo tem erro.")
                for erro in erros:
                    imprimir(f"  {erro}")
                imprimir("Corrija e salve de novo que eu reinicio.")
                continue
            encerrar(processo)
            processo = lancar(raiz)
            imprimir("Zoro reiniciado com a versao nova.")
    except KeyboardInterrupt:
        imprimir("\nAcompanhamento encerrado. Fechando o Zoro...")
    finally:
        encerrar(processo)
    return 0
