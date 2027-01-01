"""Zoro Path Assistant: diagnostico de caminhos somente leitura.

Nao apaga, move, renomeia nem modifica nada. Apenas observa o terminal,
a raiz do projeto, o Python em uso e localiza arquivos/pastas pelo nome,
para o aluno nao precisar descobrir caminhos manualmente no PowerShell.
"""
import os
import sys
from pathlib import Path

MARCADORES_RAIZ = ("robo.py", "organizador.py")
PASTAS_IGNORADAS = {".git", ".venv", "venv", "__pycache__", "backup", "backups", ".sprite_cache"}


def eh_raiz_zoro(pasta):
    """Uma pasta e a raiz do Zoro se tiver os marcadores do projeto."""
    pasta = Path(pasta)
    return all((pasta / marcador).is_file() for marcador in MARCADORES_RAIZ)


def encontrar_raiz(inicio=None):
    """Sobe a partir de `inicio` (padrao: pasta atual) procurando a raiz."""
    atual = Path(inicio or Path.cwd()).expanduser().absolute()
    for candidata in (atual, *atual.parents):
        if eh_raiz_zoro(candidata):
            return candidata
    return None


def localizar(nome, raiz, limite=20):
    """Localiza arquivos/pastas pelo nome dentro da raiz, sem alterar nada."""
    raiz = Path(raiz)
    alvo = str(nome).casefold()
    encontrados = []
    for pasta, subpastas, arquivos in os.walk(raiz):
        subpastas[:] = [s for s in subpastas if s not in PASTAS_IGNORADAS]
        for item in (*subpastas, *arquivos):
            if alvo in item.casefold():
                encontrados.append(Path(pasta) / item)
                if len(encontrados) >= limite:
                    return encontrados
    return encontrados


def diagnosticar(pasta_atual=None, executavel_python=None, ambiente_virtual=None):
    """Monta o diagnostico completo, somente leitura."""
    atual = Path(pasta_atual or Path.cwd()).expanduser().absolute()
    raiz = encontrar_raiz(atual)
    python = Path(executavel_python or sys.executable)
    venv = ambiente_virtual if ambiente_virtual is not None else os.environ.get("VIRTUAL_ENV")
    dentro = bool(raiz) and (atual == raiz or raiz in atual.parents)
    return {
        "pasta_atual": atual,
        "raiz_projeto": raiz,
        "terminal_na_pasta_certa": dentro,
        "python": python,
        "versao_python": ".".join(str(parte) for parte in sys.version_info[:3]),
        "ambiente_virtual": Path(venv) if venv else None,
        "comando_para_entrar": None if dentro or not raiz else f'cd "{raiz}"',
        "comando_para_rodar": "python robo.py" if dentro else None,
    }


def formatar(diagnostico, encontrados=()):
    """Texto curto e direto para o terminal, em portugues."""
    linhas = ["== ZORO PATH ASSISTANT (somente leitura) =="]
    linhas.append(f"Pasta atual do terminal: {diagnostico['pasta_atual']}")
    raiz = diagnostico["raiz_projeto"]
    linhas.append(f"Raiz do projeto Zoro: {raiz if raiz else 'nao encontrada a partir daqui'}")
    if raiz:
        linhas.append(
            "Terminal na pasta certa: sim" if diagnostico["terminal_na_pasta_certa"]
            else "Terminal na pasta certa: NAO"
        )
    linhas.append(f"Python em uso: {diagnostico['python']} (versao {diagnostico['versao_python']})")
    venv = diagnostico["ambiente_virtual"]
    linhas.append(f"Ambiente virtual ativo: {venv if venv else 'nenhum'}")
    if diagnostico["comando_para_entrar"]:
        linhas.append(f"Para entrar na pasta certa, rode: {diagnostico['comando_para_entrar']}")
    if diagnostico["comando_para_rodar"]:
        linhas.append(f"Para rodar o Zoro daqui: {diagnostico['comando_para_rodar']}")
    if encontrados:
        linhas.append("Encontrado(s):")
        linhas.extend(f"  {caminho}" for caminho in encontrados)
    linhas.append("Nada foi apagado, movido ou modificado.")
    return "\n".join(linhas)


# --- Comando "abrir": faz tudo sozinho, com seguranca ---

def analisar_processos(linhas):
    """Converte linhas 'pid|linha de comando' em lista de dicts."""
    processos = []
    for linha in linhas:
        pid, separador, comando = str(linha).partition("|")
        pid = pid.strip()
        if separador and pid.isdigit():
            processos.append({"pid": int(pid), "comando": comando.strip()})
    return processos


def eh_instancia_zoro(processo, pid_proprio=None):
    """True somente para python rodando robo.py; nunca outros pythons."""
    if pid_proprio is not None and processo["pid"] == pid_proprio:
        return False
    comando = processo["comando"].casefold()
    executavel = comando.split(".py")[0]
    return "python" in executavel and "robo.py" in comando


def instancias_antigas(processos, pid_proprio=None):
    return [p for p in processos if eh_instancia_zoro(p, pid_proprio)]


def plano_abertura(diagnostico, processos, arvore_limpa, pid_proprio=None):
    """Decide os passos da abertura sem executar nada."""
    raiz = diagnostico["raiz_projeto"]
    return {
        "raiz": raiz,
        "encerrar": instancias_antigas(processos, pid_proprio) if raiz else [],
        "atualizar": bool(raiz) and bool(arvore_limpa),
        "aviso_sem_atualizar": bool(raiz) and not arvore_limpa,
        "abrir": bool(raiz),
    }


def _listar_processos(executar):
    if os.name == "nt":
        comando = [
            "powershell", "-NoProfile", "-Command",
            "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | "
            "ForEach-Object { \"$($_.ProcessId)|$($_.CommandLine)\" }",
        ]
    else:
        comando = ["ps", "-eo", "pid=,args="]
    resultado = executar(comando, capture_output=True, text=True)
    linhas = []
    for linha in (resultado.stdout or "").splitlines():
        if "|" in linha:
            linhas.append(linha)
        else:
            partes = linha.strip().split(None, 1)
            if len(partes) == 2:
                linhas.append(f"{partes[0]}|{partes[1]}")
    return analisar_processos(linhas)


def abrir_zoro(diagnostico=None, executar=None, encerrar=None, lancar=None, imprimir=print):
    """Diagnostica, encerra instancia antiga, atualiza se limpo e abre o Zoro."""
    import subprocess

    executar = executar or subprocess.run
    diagnostico = diagnostico or diagnosticar()
    raiz = diagnostico["raiz_projeto"]
    imprimir("== ZORO PATH ASSISTANT: ABRIR ==")
    if not raiz:
        imprimir("Nao encontrei a raiz do projeto Zoro a partir daqui.")
        imprimir("Abra o PowerShell dentro da pasta do projeto e rode de novo.")
        return 1
    imprimir(f"1. Raiz do projeto: {raiz}")

    processos = _listar_processos(executar)
    estado = executar(
        ["git", "-C", str(raiz), "status", "--porcelain"],
        capture_output=True, text=True,
    )
    arvore_limpa = estado.returncode == 0 and not (estado.stdout or "").strip()
    plano = plano_abertura(diagnostico, processos, arvore_limpa, pid_proprio=os.getpid())

    if plano["encerrar"]:
        for processo in plano["encerrar"]:
            imprimir(f"2. Encerrando Zoro antigo (PID {processo['pid']})...")
            if encerrar:
                encerrar(processo["pid"])
            elif os.name == "nt":
                executar(["taskkill", "/PID", str(processo["pid"]), "/T", "/F"],
                         capture_output=True, text=True)
            else:
                import signal
                os.kill(processo["pid"], signal.SIGTERM)
    else:
        imprimir("2. Nenhum Zoro antigo rodando.")

    if plano["atualizar"]:
        imprimir("3. Atualizando o projeto (git pull)...")
        pull = executar(["git", "-C", str(raiz), "pull", "--ff-only"],
                        capture_output=True, text=True)
        if pull.returncode != 0:
            imprimir("   Nao foi possivel atualizar sem conflito; abrindo a versao atual.")
    elif plano["aviso_sem_atualizar"]:
        imprimir("3. Ha alteracoes locais; nao vou atualizar nem forcar nada.")

    imprimir("4. Abrindo o Zoro...")
    if lancar:
        lancar(raiz)
    else:
        kwargs = {"cwd": str(raiz), "stdout": subprocess.DEVNULL,
                  "stderr": subprocess.DEVNULL}
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            kwargs["start_new_session"] = True
        subprocess.Popen([sys.executable, str(raiz / "robo.py")], **kwargs)
    imprimir("Pronto! O Zoro esta abrindo. Pode fechar este terminal.")
    return 0
