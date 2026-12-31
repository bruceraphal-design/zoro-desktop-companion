"""Agente Limpador: auditoria e quarentena reversivel, sempre com aprovacao explicita.

Comandos:
  python limpador.py analisar
  python limpador.py quarentena --relatorio <arquivo.json> --ids <id1,id2>
  python limpador.py restaurar --manifesto <manifesto.json>

Nunca apaga arquivos definitivamente. A analise e somente leitura, exceto pelo relatorio.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PASTA_RELATORIOS = RAIZ / "relatorios_limpador"
PASTA_QUARENTENA = RAIZ / ".limpador_quarentena"

DIRETORIOS_PROTEGIDOS = {
    ".git", ".venv", "venv", "env", "backup", "backups",
    ".limpador_quarentena", "relatorios_limpador", "node_modules",
}
ARQUIVOS_PROTEGIDOS = {
    ".env", "chaves_locais.json", "config.json", "robo_dados.json",
    "robo.py", "organizador.py", "limpador.py", "requirements.txt",
    "pyproject.toml", "README.md",
}
EXTENSOES_TEXTO = {
    ".py", ".json", ".toml", ".ini", ".cfg", ".md", ".txt",
    ".bat", ".ps1", ".yml", ".yaml", ".xml",
}
EXTENSOES_IMAGEM = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
DIRETORIOS_CACHE = {".sprite_cache", "__pycache__", ".pytest_cache"}
CATEGORIAS_CANDIDATAS = {
    "cache_regeneravel_candidato",
    "duplicado_exato_candidato",
    "imagem_sem_referencia_candidata",
    "codigo_sem_referencia_candidato",
}


def sha256_arquivo(caminho: Path) -> str:
    digest = hashlib.sha256()
    with caminho.open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1024 * 1024), b""):
            digest.update(bloco)
    return digest.hexdigest()


def caminho_protegido(caminho: Path, raiz: Path = RAIZ) -> bool:
    """Protege segredos, backups, infraestrutura e componentes essenciais."""
    try:
        relativo = caminho.resolve().relative_to(raiz.resolve())
    except (OSError, ValueError):
        return True
    partes = relativo.parts
    if not partes:
        return True
    if any(parte in DIRETORIOS_PROTEGIDOS for parte in partes[:-1]):
        return True
    # Sprites sao carregados dinamicamente por pasta/estado; ausencia de referencia textual
    # nao prova que um quadro esteja sem uso. Nunca oferecer esses arquivos para quarentena.
    if "sprites" in partes[:-1]:
        return True
    if caminho.name in ARQUIVOS_PROTEGIDOS:
        return True
    if caminho.suffix.lower() in {".key", ".pem", ".p12", ".pfx", ".sqlite", ".db"}:
        return True
    return False


def listar_arquivos(raiz: Path = RAIZ) -> list[Path]:
    encontrados = []
    for atual, diretorios, nomes in os.walk(raiz):
        diretorios[:] = sorted(
            d for d in diretorios
            if d not in DIRETORIOS_PROTEGIDOS and not d.startswith(".limpador_")
        )
        pasta = Path(atual)
        for nome in nomes:
            caminho = pasta / nome
            if caminho.is_file() and not caminho.is_symlink():
                encontrados.append(caminho)
    return sorted(encontrados)


def carregar_fontes_textuais(arquivos: list[Path]) -> str:
    trechos = []
    for arquivo in arquivos:
        if arquivo.suffix.lower() not in EXTENSOES_TEXTO:
            continue
        if caminho_protegido(arquivo):
            # Arquivos essenciais tambem sao fontes de referencia; apenas nao sao candidatos.
            pass
        try:
            trechos.append(arquivo.read_text(encoding="utf-8", errors="ignore").lower())
        except OSError:
            continue
    return "\n".join(trechos)


def classificar(arquivo: Path, raiz: Path, texto_fontes: str,
                hashes_vistos: dict[str, str]) -> tuple[str, str]:
    relativo = arquivo.relative_to(raiz).as_posix()
    partes = set(arquivo.relative_to(raiz).parts[:-1])
    digest = sha256_arquivo(arquivo)

    if caminho_protegido(arquivo, raiz):
        return "protegido", "Arquivo ou pasta protegida pela politica de seguranca."
    if partes & DIRETORIOS_CACHE:
        return "cache_regeneravel_candidato", "Localizado em pasta de cache; confirmar que pode ser reconstruido."
    if digest in hashes_vistos:
        return "duplicado_exato_candidato", f"Conteudo identico a {hashes_vistos[digest]}."
    hashes_vistos[digest] = relativo

    nome = arquivo.name.lower()
    caminho_texto = relativo.lower()
    stem = arquivo.stem.lower()
    referenciado = (
        nome in texto_fontes
        or caminho_texto in texto_fontes
        or (len(stem) >= 5 and stem in texto_fontes)
    )
    if arquivo.suffix.lower() in EXTENSOES_IMAGEM and not referenciado:
        return "imagem_sem_referencia_candidata", "Nenhuma referencia textual encontrada; uso dinamico ainda e possivel."
    if arquivo.suffix.lower() == ".py" and not referenciado:
        return "codigo_sem_referencia_candidato", "Nenhuma referencia textual encontrada; imports dinamicos ainda sao possiveis."
    return "manter_ou_revisar", "Nao ha evidencia suficiente para propor remocao."


def gerar_relatorio(raiz: Path = RAIZ) -> Path:
    arquivos = listar_arquivos(raiz)
    fontes = carregar_fontes_textuais(arquivos)
    hashes: dict[str, str] = {}
    itens = []
    for arquivo in arquivos:
        categoria, motivo = classificar(arquivo, raiz, fontes, hashes)
        itens.append({
            "id": f"{len(itens) + 1:04d}",
            "arquivo": arquivo.relative_to(raiz).as_posix(),
            "categoria": categoria,
            "motivo": motivo,
            "sha256": sha256_arquivo(arquivo),
            "tamanho_bytes": arquivo.stat().st_size,
            "requer_aprovacao": categoria in CATEGORIAS_CANDIDATAS,
        })

    pasta_relatorios = raiz / "relatorios_limpador"
    pasta_relatorios.mkdir(parents=True, exist_ok=True)
    instante = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    destino = pasta_relatorios / f"auditoria_{instante}.json"
    dados = {
        "versao": 1,
        "criado_em_utc": datetime.now(timezone.utc).isoformat(),
        "raiz": str(raiz.resolve()),
        "total_arquivos": len(itens),
        "aviso": "Analise estatica nao prova ausencia de uso. Nenhuma remocao foi feita.",
        "itens": itens,
    }
    destino.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    return destino


def mover_para_quarentena(relatorio: Path, ids: set[str], raiz: Path = RAIZ) -> Path:
    dados = json.loads(relatorio.read_text(encoding="utf-8"))
    if Path(dados.get("raiz", "")).resolve() != raiz.resolve():
        raise ValueError("O relatorio pertence a outra pasta de projeto.")
    selecionados = [item for item in dados.get("itens", []) if item.get("id") in ids]
    if len(selecionados) != len(ids) or not selecionados:
        raise ValueError("Um ou mais IDs nao existem no relatorio.")
    if any(not item.get("requer_aprovacao") for item in selecionados):
        raise ValueError("A selecao inclui arquivo que nao e candidato a quarentena.")

    validar = []
    for item in selecionados:
        origem = (raiz / item["arquivo"]).resolve()
        if caminho_protegido(origem, raiz):
            raise ValueError(f"Arquivo protegido: {item['arquivo']}")
        if not origem.is_file() or sha256_arquivo(origem) != item["sha256"]:
            raise ValueError(f"Arquivo mudou desde a auditoria: {item['arquivo']}")
        validar.append((item, origem))

    lote = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    pasta_lote = raiz / ".limpador_quarentena" / lote
    manifesto = {"lote": lote, "itens": []}
    movidos = []
    try:
        for item, origem in validar:
            destino = pasta_lote / item["arquivo"]
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(origem), str(destino))
            movidos.append((origem, destino))
            manifesto["itens"].append({
                "arquivo_original": item["arquivo"],
                "arquivo_quarentena": destino.relative_to(raiz).as_posix(),
                "sha256": item["sha256"],
            })
        pasta_lote.mkdir(parents=True, exist_ok=True)
        caminho_manifesto = pasta_lote / "manifesto.json"
        caminho_manifesto.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
        return caminho_manifesto
    except Exception:
        for origem, destino in reversed(movidos):
            if destino.exists():
                origem.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(destino), str(origem))
        raise


def restaurar_quarentena(manifesto_path: Path, raiz: Path = RAIZ) -> int:
    raiz = Path(raiz).resolve()
    pasta_quarentena = (raiz / ".limpador_quarentena").resolve()
    manifesto_path = Path(manifesto_path).resolve()
    try:
        manifesto_path.relative_to(pasta_quarentena)
    except ValueError as erro:
        raise ValueError("O manifesto precisa estar dentro da pasta de quarentena.") from erro

    manifesto = json.loads(manifesto_path.read_text(encoding="utf-8"))
    pendentes = []
    for item in manifesto.get("itens", []):
        origem = (raiz / item["arquivo_quarentena"]).resolve()
        destino = (raiz / item["arquivo_original"]).resolve()
        try:
            origem.relative_to(pasta_quarentena)
            destino.relative_to(raiz)
        except ValueError as erro:
            raise ValueError("O manifesto aponta para um caminho fora das pastas permitidas.") from erro
        if caminho_protegido(destino, raiz):
            raise ValueError(f"Destino protegido: {item['arquivo_original']}")
        if not origem.is_file() or sha256_arquivo(origem) != item["sha256"]:
            raise ValueError(f"Arquivo da quarentena ausente ou alterado: {item['arquivo_quarentena']}")
        if destino.exists():
            raise FileExistsError(f"Nao vou sobrescrever arquivo existente: {item['arquivo_original']}")
        pendentes.append((origem, destino))

    restaurados = 0
    for origem, destino in pendentes:
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(origem), str(destino))
        restaurados += 1
    return restaurados


def main() -> int:
    parser = argparse.ArgumentParser(description="Auditoria segura do projeto Zoro.")
    sub = parser.add_subparsers(dest="comando", required=True)
    sub.add_parser("analisar", help="Gera relatorio; nao altera arquivos do projeto.")
    quarentena = sub.add_parser("quarentena", help="Move candidatos aprovados para quarentena reversivel.")
    quarentena.add_argument("--relatorio", required=True, type=Path)
    quarentena.add_argument("--ids", required=True, help="IDs separados por virgula.")
    restaurar = sub.add_parser("restaurar", help="Restaura arquivos de um manifesto.")
    restaurar.add_argument("--manifesto", required=True, type=Path)
    args = parser.parse_args()

    try:
        if args.comando == "analisar":
            caminho = gerar_relatorio()
            dados = json.loads(caminho.read_text(encoding="utf-8"))
            candidatos = [i for i in dados["itens"] if i["requer_aprovacao"]]
            print(f"Auditoria concluida: {dados['total_arquivos']} arquivos.")
            print(f"Candidatos para revisao: {len(candidatos)}.")
            print("Nenhum arquivo foi movido ou apagado.")
            print("Relatorio:", caminho.relative_to(RAIZ))
            return 0

        if args.comando == "quarentena":
            ids = {parte.strip() for parte in args.ids.split(",") if parte.strip()}
            if not ids:
                raise ValueError("Informe ao menos um ID.")
            print("Arquivos selecionados:")
            dados = json.loads(args.relatorio.read_text(encoding="utf-8"))
            for item in dados["itens"]:
                if item["id"] in ids:
                    print(f"  {item['id']}  {item['arquivo']}  [{item['categoria']}]")
            frase = f"MOVER {len(ids)} ARQUIVO(S) PARA QUARENTENA"
            print("Esta acao move arquivos, mas nao os apaga definitivamente.")
            if input(f"Para autorizar, digite exatamente '{frase}': ").strip() != frase:
                print("Cancelado. Nenhum arquivo foi movido.")
                return 2
            manifesto = mover_para_quarentena(args.relatorio, ids)
            print("Arquivos movidos para quarentena.")
            print("Manifesto de restauracao:", manifesto.relative_to(RAIZ))
            return 0

        total = restaurar_quarentena(args.manifesto)
        print(f"Restauracao concluida: {total} arquivo(s).")
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as erro:
        print("ERRO:", erro)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
