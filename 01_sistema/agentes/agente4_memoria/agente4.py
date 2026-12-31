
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

def nivel_atual():
    dados = json.loads((MANUAL / "memoria.json").read_text(encoding="utf-8"))
    return dados.get("nivel", 1)
def responder():
    return f"Agente 4 Memoria: seu nivel e {nivel_atual()}, manual tem {len(carregar_comandos())} comandos."
