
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

def responder(pergunta):
    nome, d = buscar(pergunta)
    return f"Agente 5 Supervisor: conferido, {nome} esta no manual, nivel {d['nivel']}." if d else "Agente 5 Supervisor: nao esta no manual. Nao invento."
