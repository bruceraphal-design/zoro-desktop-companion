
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

from datetime import datetime
ARQ = MANUAL / "observador.json"
def _dados():
    return json.loads(ARQ.read_text(encoding="utf-8")) if ARQ.exists() else {}
def verificar(pergunta):
    h = _dados().get(pergunta.strip().lower())
    if h:
        return f"OBSERVADOR: ja perguntou {h['vezes']}x, ultima {h['ultima_vez']}, travou em: {h['onde_travou']}"
    return "OBSERVADOR: primeira vez, vou guardar."
def registrar(pergunta, travou=""):
    dados = _dados(); chave = pergunta.strip().lower()
    hoje = datetime.now().strftime("%d/%m %H:%M")
    if chave in dados:
        dados[chave]["vezes"] += 1; dados[chave]["ultima_vez"] = hoje
        if travou: dados[chave]["onde_travou"] = travou
    else:
        dados[chave] = {"vezes":1,"ultima_vez":hoje,"onde_travou":travou or "ainda nao sei"}
    ARQ.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    return f"OBSERVADOR: guardado, ja foi {dados[chave]['vezes']}x."
