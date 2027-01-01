"""Zoro Path Assistant: diagnostico de caminhos e imports somente leitura.

Nao apaga, move, renomeia nem modifica nada. A busca fica limitada ao projeto.
"""
import os
import re
import sys
from pathlib import Path

MARCADORES_RAIZ = ("robo.py", "organizador.py")
PASTAS_IGNORADAS = {
    ".git", ".venv", "venv", "env", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", "backup", "backups", ".sprite_cache",
    "entregas_revisao", ".limpador_quarentena",
}


def _pasta_inicial(caminho=None):
    atual = Path(caminho or Path.cwd()).expanduser()
    if atual.is_file():
        atual = atual.parent
    return atual.resolve()


def eh_raiz_zoro(pasta):
    """Uma pasta e a raiz do Zoro se tiver os marcadores do projeto."""
    pasta = Path(pasta).expanduser().resolve()
    return all((pasta / marcador).is_file() for marcador in MARCADORES_RAIZ)


def encontrar_raiz(inicio=None):
    """Sobe a partir do terminal ou de um arquivo procurando a raiz."""
    atual = _pasta_inicial(inicio)
    for candidata in (atual, *atual.parents):
        if eh_raiz_zoro(candidata):
            return candidata
    return None


def _aspas_powershell(valor):
    return "'" + str(valor).replace("'", "''") + "'"


def comando_powershell_entrar(raiz):
    """Gera comando seguro mesmo quando o caminho contem espacos/apostrofos."""
    return f"Set-Location -LiteralPath {_aspas_powershell(Path(raiz).resolve())}"


def localizar(nome, raiz, limite=20):
    """Localiza arquivos e pastas por nome/caminho, ignorando caches e links."""
    raiz = Path(raiz).expanduser().resolve()
    alvo = str(nome).strip().casefold().replace("\\", "/")
    if not alvo:
        return []
    encontrados = []
    for pasta, subpastas, arquivos in os.walk(raiz, followlinks=False):
        base = Path(pasta)
        subpastas[:] = [
            item for item in subpastas
            if item not in PASTAS_IGNORADAS and not (base / item).is_symlink()
        ]
        itens = [(item, True) for item in subpastas] + [(item, False) for item in arquivos]
        for item, eh_pasta in itens:
            caminho = base / item
            if caminho.is_symlink():
                continue
            relativo = caminho.relative_to(raiz).as_posix()
            if alvo in item.casefold() or alvo in relativo.casefold():
                encontrados.append(caminho)
                if len(encontrados) >= max(1, limite):
                    return encontrados
    return encontrados


def diagnosticar_importacao(raiz, modulo, origem=None):
    """Distingue modulo ausente de modulo existente em outro pacote."""
    raiz = Path(raiz).expanduser().resolve()
    nome = str(modulo).strip().removesuffix(".py").replace("/", ".").replace("\\", ".")
    partes = [parte for parte in nome.split(".") if parte]
    if not partes:
        return {"status": "entrada_invalida", "modulo": nome, "candidatos": [], "sugestao": None}

    direto = raiz.joinpath(*partes).with_suffix(".py")
    pacote = raiz.joinpath(*partes, "__init__.py")
    if direto.is_file():
        return {
            "status": "encontrado_na_raiz",
            "modulo": nome,
            "candidatos": [direto],
            "sugestao": f"import {'.'.join(partes)}",
        }
    if pacote.is_file():
        return {
            "status": "pacote_encontrado",
            "modulo": nome,
            "candidatos": [pacote],
            "sugestao": f"importlib.import_module({'.'.join(partes)!r})",
        }

    nome_arquivo = partes[-1] + ".py"
    candidatos = [
        caminho for caminho in localizar(nome_arquivo, raiz, limite=1000)
        if caminho.is_file() and caminho.name.casefold() == nome_arquivo.casefold()
    ]
    if not candidatos:
        return {
            "status": "nao_encontrado",
            "modulo": nome,
            "candidatos": [],
            "sugestao": None,
        }

    origem_path = None
    if origem:
        origem_path = Path(origem).expanduser()
        if not origem_path.is_absolute():
            origem_path = raiz / origem_path
        origem_path = origem_path.resolve()

    sugestao = None
    status = "encontrado_em_outro_local"
    if len(candidatos) == 1:
        candidato = candidatos[0]
        if origem_path and candidato.parent == origem_path.parent:
            status = "provavel_import_relativo"
            sugestao = f"from .{candidato.stem} import ..."
        else:
            relativo = candidato.relative_to(raiz).with_suffix("")
            nome_completo = ".".join(relativo.parts)
            status = "encontrado_em_pacote"
            sugestao = f"importlib.import_module({nome_completo!r})"

    return {
        "status": status,
        "modulo": nome,
        "candidatos": candidatos,
        "sugestao": sugestao,
    }


def classificar_erro_importacao(erro, raiz, origem=None):
    """Extrai o modulo de um ModuleNotFoundError e localiza possiveis causas."""
    texto = str(erro or "").strip()
    correspondencia = re.search(r"No module named ['\"]([^'\"]+)['\"]", texto)
    if not correspondencia:
        return {"tipo": "erro_nao_reconhecido", "mensagem": texto}
    diagnostico = diagnosticar_importacao(raiz, correspondencia.group(1), origem)
    diagnostico["tipo"] = "modulo_nao_encontrado_no_caminho_de_importacao"
    diagnostico["mensagem"] = texto
    return diagnostico


def diagnosticar(
    pasta_atual=None,
    executavel_python=None,
    ambiente_virtual=None,
    raiz_projeto=None,
):
    """Monta o diagnostico do terminal e do Python, somente leitura."""
    atual = _pasta_inicial(pasta_atual)
    raiz = Path(raiz_projeto).expanduser().resolve() if raiz_projeto else encontrar_raiz(atual)
    python = Path(executavel_python or sys.executable).expanduser().resolve()
    if ambiente_virtual is None:
        prefixo = Path(sys.prefix).resolve()
        base = Path(sys.base_prefix).resolve()
        venv = prefixo if prefixo != base else os.environ.get("VIRTUAL_ENV")
    else:
        venv = ambiente_virtual
    dentro = bool(raiz) and (atual == raiz or raiz in atual.parents)
    comando_rodar = None
    if raiz and dentro:
        comando_rodar = f"& {_aspas_powershell(python)} {_aspas_powershell(raiz / 'robo.py')}"
    return {
        "pasta_atual": atual,
        "raiz_projeto": raiz,
        "terminal_na_pasta_certa": dentro,
        "python": python,
        "versao_python": ".".join(str(parte) for parte in sys.version_info[:3]),
        "ambiente_virtual": Path(venv).resolve() if venv else None,
        "comando_para_entrar": None if dentro or not raiz else comando_powershell_entrar(raiz),
        "comando_para_rodar": comando_rodar,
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
    linhas.append(f"Ambiente virtual: {venv if venv else 'nenhum'}")
    if diagnostico["comando_para_entrar"]:
        linhas.append(f"Para entrar na pasta certa, rode: {diagnostico['comando_para_entrar']}")
    if diagnostico["comando_para_rodar"]:
        linhas.append(f"Para rodar o Zoro daqui, rode: {diagnostico['comando_para_rodar']}")
    if encontrados:
        linhas.append("Encontrado(s):")
        linhas.extend(f"  {caminho}" for caminho in encontrados)
    linhas.append("Nada foi apagado, movido ou modificado.")
    return "\n".join(linhas)


def formatar_importacao(diagnostico):
    """Apresenta o resultado da analise de um modulo."""
    linhas = [f"Diagnostico do modulo: {diagnostico['status']}"]
    linhas.extend(f"Arquivo encontrado: {caminho}" for caminho in diagnostico.get("candidatos", []))
    if diagnostico.get("sugestao"):
        linhas.append(f"Sugestao de importacao: {diagnostico['sugestao']}")
    elif diagnostico["status"] == "nao_encontrado":
        linhas.append("O arquivo nao foi localizado dentro do projeto.")
    return "\n".join(linhas)


def _ler_entrada(prompt):
    """Le uma resposta sem deixar EOF derrubar o assistente."""
    try:
        return input(prompt).strip()
    except EOFError:
        return None


def menu_interativo(diagnostico_base):
    """Menu para uso por duplo clique no Windows ou pelo organizador."""
    raiz = diagnostico_base["raiz_projeto"]
    if not raiz:
        print(formatar(diagnostico_base))
        return 1
    while True:
        print("\n== O QUE VOCE PRECISA VERIFICAR? ==")
        print("1. Encontrar um arquivo ou pasta")
        print("2. Diagnosticar um modulo Python")
        print("3. Analisar um ModuleNotFoundError")
        print("4. Ver caminhos e ambiente Python")
        print("0. Sair")
        escolha = _ler_entrada("Escolha: ")
        if escolha is None:
            print("Entrada encerrada. Saindo do assistente.")
            return 0
        if escolha == "0":
            return 0
        if escolha == "1":
            termo = _ler_entrada("Nome ou parte do caminho: ")
            if termo is None:
                return 0
            encontrados = localizar(termo, raiz)
            print("\n".join(str(item) for item in encontrados) if encontrados else "Nada encontrado.")
        elif escolha == "2":
            modulo = _ler_entrada("Nome do modulo (ex.: aplicacao_constantes): ")
            if modulo is None:
                return 0
            origem = _ler_entrada("Arquivo que tentou importar (opcional): ")
            if origem is None:
                return 0
            origem = origem or None
            print(formatar_importacao(diagnosticar_importacao(raiz, modulo, origem)))
        elif escolha == "3":
            erro = _ler_entrada("Cole a mensagem ModuleNotFoundError: ")
            if erro is None:
                return 0
            origem = _ler_entrada("Arquivo que tentou importar (opcional): ")
            if origem is None:
                return 0
            origem = origem or None
            resultado = classificar_erro_importacao(erro, raiz, origem)
            if resultado.get("status"):
                print(formatar_importacao(resultado))
            else:
                print(resultado["mensagem"])
        elif escolha == "4":
            print(formatar(diagnostico_base))
        else:
            print("Opcao invalida.")
        print("\nModo somente leitura: nenhum arquivo foi alterado.")


def formatar_diagnostico_completo(diagnostico, encontrados=(), modulo=None, origem=None, erro=None):
    partes = [formatar(diagnostico, encontrados)]
    raiz = diagnostico["raiz_projeto"]
    if modulo and raiz:
        partes.append(formatar_importacao(diagnosticar_importacao(raiz, modulo, origem)))
    if erro and raiz:
        resultado = classificar_erro_importacao(erro, raiz, origem)
        partes.append(formatar_importacao(resultado) if resultado.get("status") else resultado["mensagem"])
    return "\n\n".join(partes)
