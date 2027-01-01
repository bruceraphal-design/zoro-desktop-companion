"""Diagnostico local e somente leitura de caminhos e imports do Zoro.

Este modulo nao move, cria, apaga ou modifica arquivos do projeto.
"""
import argparse
import os
import re
import sys
from pathlib import Path

DIRETORIOS_IGNORADOS = {
    ".git", ".venv", "venv", "env", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", "backup", "backups",
    "entregas_revisao", ".limpador_quarentena",
}


def _caminho_inicial(caminho=None):
    inicio = Path(caminho or Path.cwd()).expanduser()
    if inicio.is_file():
        inicio = inicio.parent
    return inicio.resolve()


def resolver_raiz_projeto(caminho=None):
    """Localiza a raiz subindo diretorios; nao percorre o disco inteiro."""
    inicio = _caminho_inicial(caminho)
    for candidato in (inicio, *inicio.parents):
        if (candidato / "robo.py").is_file() and (candidato / "organizador.py").is_file():
            return candidato
    return None


def comando_powershell_entrar(raiz):
    """Gera Set-Location seguro para caminhos com espacos e apostrofos."""
    literal = str(Path(raiz).resolve()).replace("'", "''")
    return f"Set-Location -LiteralPath '{literal}'"


def _arquivos_do_projeto(raiz):
    raiz = Path(raiz).resolve()
    for pasta_atual, diretorios, arquivos in os.walk(raiz, followlinks=False):
        diretorios[:] = [
            nome for nome in diretorios
            if nome not in DIRETORIOS_IGNORADOS
            and not (Path(pasta_atual) / nome).is_symlink()
        ]
        base = Path(pasta_atual)
        for nome in arquivos:
            caminho = base / nome
            if not caminho.is_symlink() and caminho.is_file():
                yield caminho


def localizar_arquivo(raiz, termo, limite=20):
    """Busca nome ou caminho relativo, ignorando ambientes e caches."""
    raiz = Path(raiz).resolve()
    consulta = str(termo).strip().casefold().replace("\\", "/")
    if not consulta:
        return []
    encontrados = []
    for caminho in _arquivos_do_projeto(raiz):
        relativo = caminho.relative_to(raiz).as_posix()
        if consulta in caminho.name.casefold() or consulta in relativo.casefold():
            encontrados.append(caminho)
            if len(encontrados) >= max(1, limite):
                break
    return encontrados


def diagnosticar_importacao(raiz, modulo, origem=None):
    """Distingue modulo ausente de modulo existente dentro de outro pacote."""
    raiz = Path(raiz).resolve()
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
        caminho for caminho in _arquivos_do_projeto(raiz)
        if caminho.name.casefold() == nome_arquivo.casefold()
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
        origem_path = Path(origem)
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
    diagnostico = diagnosticar_importacao(
        raiz,
        correspondencia.group(1),
        origem=origem,
    )
    diagnostico["tipo"] = "modulo_nao_encontrado_no_caminho_de_importacao"
    diagnostico["mensagem"] = texto
    return diagnostico


def resumo_ambiente():
    """Retorna informacoes do Python que executa o assistente."""
    prefixo = Path(sys.prefix).resolve()
    base = Path(sys.base_prefix).resolve()
    return {
        "executavel": str(Path(sys.executable).resolve()),
        "versao": sys.version.split()[0],
        "ambiente_virtual": prefixo != base,
        "prefixo": str(prefixo),
    }


def _menu_interativo(raiz):
    """Menu simples para uso por duplo clique no Windows."""
    while True:
        print("\n== O QUE VOCE PRECISA VERIFICAR? ==")
        print("1. Encontrar um arquivo")
        print("2. Diagnosticar um modulo Python")
        print("3. Analisar um ModuleNotFoundError")
        print("4. Ver caminhos e ambiente Python")
        print("0. Sair")
        escolha = input("Escolha: ").strip()

        if escolha == "0":
            return 0
        if escolha == "1":
            termo = input("Nome ou parte do caminho do arquivo: ").strip()
            resultados = localizar_arquivo(raiz, termo)
            if resultados:
                for caminho in resultados:
                    print("Encontrado:", caminho)
            else:
                print("Nenhum arquivo correspondente encontrado.")
        elif escolha == "2":
            modulo = input("Nome do modulo (ex.: aplicacao_constantes): ").strip()
            origem = input("Arquivo que tentou importar (opcional): ").strip() or None
            resultado = diagnosticar_importacao(raiz, modulo, origem)
            print("Diagnostico:", resultado["status"])
            for caminho in resultado.get("candidatos", []):
                print("Arquivo:", caminho)
            if resultado.get("sugestao"):
                print("Sugestao:", resultado["sugestao"])
        elif escolha == "3":
            erro = input("Cole a mensagem ModuleNotFoundError: ").strip()
            origem = input("Arquivo que tentou importar (opcional): ").strip() or None
            resultado = classificar_erro_importacao(erro, raiz, origem)
            print("Tipo:", resultado["tipo"])
            if resultado.get("status"):
                print("Diagnostico:", resultado["status"])
            for caminho in resultado.get("candidatos", []):
                print("Arquivo:", caminho)
            if resultado.get("sugestao"):
                print("Sugestao:", resultado["sugestao"])
            elif resultado.get("mensagem"):
                print("Mensagem:", resultado["mensagem"])
        elif escolha == "4":
            ambiente = resumo_ambiente()
            print("Diretorio atual:", Path.cwd())
            print("Raiz do projeto:", raiz)
            print("Python:", ambiente["versao"])
            print("Executavel:", ambiente["executavel"])
            print("Ambiente virtual:", "sim" if ambiente["ambiente_virtual"] else "nao")
            print("Comando PowerShell:", comando_powershell_entrar(raiz))
        else:
            print("Opcao invalida. Escolha 0, 1, 2, 3 ou 4.")

        print("\nModo somente leitura: nenhum arquivo foi alterado.")


def executar_diagnostico_caminhos(raiz=None, arquivo=None, modulo=None, origem=None, erro=None):
    """Imprime diagnostico somente leitura para uso pelo organizador."""
    raiz = Path(raiz).resolve() if raiz else resolver_raiz_projeto()
    if raiz is None:
        print("Projeto Zoro nao identificado a partir do diretorio atual.")
        print("Abra o terminal na pasta do projeto ou informe --raiz.")
        print("Diretorio atual:", Path.cwd())
        return 2

    ambiente = resumo_ambiente()
    print("== ZORO PATH ASSISTANT ==")
    print("Diretorio atual:", Path.cwd())
    print("Raiz do projeto:", raiz)
    print("Python:", ambiente["versao"])
    print("Executavel:", ambiente["executavel"])
    print("Ambiente virtual:", "sim" if ambiente["ambiente_virtual"] else "nao")
    print("Comando para entrar na pasta:")
    print("  " + comando_powershell_entrar(raiz))

    if arquivo:
        resultados = localizar_arquivo(raiz, arquivo)
        print(f"\n== BUSCA: {arquivo} ==")
        if resultados:
            for caminho in resultados:
                print(caminho)
        else:
            print("Nenhum arquivo correspondente encontrado.")

    if modulo:
        diagnostico = diagnosticar_importacao(raiz, modulo, origem=origem)
        print(f"\n== MODULO: {modulo} ==")
        print("Diagnostico:", diagnostico["status"])
        for caminho in diagnostico.get("candidatos", []):
            print("Arquivo:", caminho)
        if diagnostico.get("sugestao"):
            print("Sugestao:", diagnostico["sugestao"])

    if erro:
        diagnostico = classificar_erro_importacao(erro, raiz, origem=origem)
        print("\n== ANALISE DO ERRO ==")
        print("Tipo:", diagnostico["tipo"])
        if diagnostico.get("status"):
            print("Diagnostico:", diagnostico["status"])
        for caminho in diagnostico.get("candidatos", []):
            print("Arquivo:", caminho)
        if diagnostico.get("sugestao"):
            print("Sugestao:", diagnostico["sugestao"])
        if diagnostico["tipo"] == "erro_nao_reconhecido":
            print("Mensagem:", diagnostico["mensagem"])

    if not any((arquivo, modulo, erro)) and sys.stdin.isatty():
        return _menu_interativo(raiz)

    print("\nModo somente leitura: nenhum arquivo foi criado, movido, alterado ou apagado.")
    return 0


def adicionar_argumentos(parser):
    """Adiciona opcoes ao subcomando do organizador."""
    parser.add_argument("--raiz", help="Caminho da raiz do projeto (opcional).")
    parser.add_argument("--arquivo", help="Localiza arquivo pelo nome ou caminho.")
    parser.add_argument("--modulo", help="Diagnostica um modulo Python.")
    parser.add_argument("--origem", help="Arquivo Python que tentou importar o modulo.")
    parser.add_argument("--erro", help="Texto de ModuleNotFoundError para diagnostico.")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Diagnostico somente leitura de caminhos, arquivos e imports do Zoro."
    )
    adicionar_argumentos(parser)
    args = parser.parse_args(argv)
    return executar_diagnostico_caminhos(
        raiz=args.raiz,
        arquivo=args.arquivo,
        modulo=args.modulo,
        origem=args.origem,
        erro=args.erro,
    )


if __name__ == "__main__":
    raise SystemExit(main())
