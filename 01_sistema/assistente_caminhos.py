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
