"""Agente de memoria: consulta o nivel salvo sem quebrar se o arquivo faltar."""
from pathlib import Path
import json

BASE = Path(__file__).resolve().parents[3]
MANUAL = BASE / "02_estudo" / "manual_python"
ARQUIVO_MEMORIA = MANUAL / "memoria.json"


def carregar_comandos():
    try:
        dados = json.loads((MANUAL / "comandos.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return dados if isinstance(dados, dict) else {}


def buscar(termo):
    termo = termo.strip().lower()
    for nome, comando in carregar_comandos().items():
        if not isinstance(comando, dict):
            continue
        assunto = str(comando.get("serve", "")).lower()
        if termo in nome.lower() or termo in assunto:
            return nome, comando
    return None, None


def nivel_atual():
    try:
        dados = json.loads(ARQUIVO_MEMORIA.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 1

    if not isinstance(dados, dict):
        return 1

    try:
        nivel = int(dados.get("nivel", 1))
    except (TypeError, ValueError):
        return 1

    return max(1, nivel)


def responder():
    comandos = carregar_comandos()
    return (
        f"Agente 4 Memoria: seu nivel e {nivel_atual()}, "
        f"manual tem {len(comandos)} comandos."
    )
