
from pathlib import Path
import json
base = Path(__file__).resolve().parents[3]
MANUAL = base / "02_estudo" / "manual_python"
def carregar_comandos():
    return json.loads((MANUAL / "comandos.json").read_text(encoding="utf-8"))
def buscar(termo):
    termo = termo.strip().lower()
    for nome, d in carregar_comandos().items():
        if termo in nome or termo in d["serve"].lower():
            return nome, d
    return None, None

def responder(pergunta, nivel):
    nome, d = buscar(pergunta)
    if not d:
        return "Agente 2 Professor: nao achei no manual."
    if d["nivel"] > nivel:
        return f"Agente 2 Professor: {nome} e nivel {d['nivel']}, voce esta no {nivel}. Ainda nao."
    return f"Agente 2 Professor - {nome}:\nServe: {d['serve']}\nComo: {d['como']}\nExemplo: {d['exemplo']}"
