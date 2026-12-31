# observador.py - guarda toda pergunta/duvida, verifica antes dos agentes
from pathlib import Path
import json
from datetime import datetime

base = Path(__file__).resolve().parents[2]
ARQUIVO = base / "02_estudo" / "manual_python" / "observador.json"

def carregar():
    if not ARQUIVO.exists():
        return {}
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))

def salvar(dados):
    ARQUIVO.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")

def verificar(pergunta):
    dados = carregar()
    chave = pergunta.strip().lower()
    if chave in dados:
        h = dados[chave]
        return (f"OBSERVADOR: voce ja perguntou '{chave}' {h['vezes']}x. "
                f"Ultima vez: {h['ultima_vez']}. Onde travou: {h['onde_travou']}. "
                f"Vou avisar os agentes pra explicar de outro jeito.")
    return "OBSERVADOR: primeira vez que voce pergunta isso. Vou guardar."

def registrar(pergunta, onde_travou=""):
    dados = carregar()
    chave = pergunta.strip().lower()
    hoje = datetime.now().strftime("%d/%m %H:%M")
    if chave in dados:
        dados[chave]["vezes"] += 1
        dados[chave]["ultima_vez"] = hoje
        if onde_travou:
            dados[chave]["onde_travou"] = onde_travou
    else:
        dados[chave] = {"vezes": 1, "ultima_vez": hoje, "onde_travou": onde_travou or "ainda nao sei"}
    salvar(dados)
    return f"OBSERVADOR: guardado. '{chave}' ja foi {dados[chave]['vezes']}x."
