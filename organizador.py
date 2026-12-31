"""ORGANIZADOR - deixa o projeto pronto pro GitHub sem vazar chave.
Rode: python organizador.py
Faz: backup -> tira chaves do robo.py -> chaves_locais.json -> .gitignore
     -> README.md -> procura chave vazada -> compila o robo.py pra testar.
Nao apaga nada e pode rodar de novo sem quebrar.
"""
import json, py_compile, re, shutil
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent
ROBO = PASTA / "robo.py"
CHAVES_ARQ = PASTA / "chaves_locais.json"
NOMES = ["GROQ", "GEMINI", "NVIDIA", "COHERE"]

CARREGADOR = '''def _carregar_chaves():
    import json as _json
    from pathlib import Path as _Path
    _arq = _Path(__file__).resolve().parent / "chaves_locais.json"
    try:
        _dados = _json.loads(_arq.read_text(encoding="utf-8"))
        return _dados if isinstance(_dados, dict) else {}
    except Exception:
        return {}
_chaves = _carregar_chaves()
CHAVE_GROQ = _chaves.get("GROQ", "")
CHAVE_GEMINI = _chaves.get("GEMINI", "")
CHAVE_NVIDIA = _chaves.get("NVIDIA", "")
CHAVE_COHERE = _chaves.get("COHERE", "")'''

def eh_chave_real(valor):
    return (
        isinstance(valor, str)
        and bool(valor)
        and not valor.startswith("COLA_")
        and len(valor) > 12
    )

def main():
    print("== ORGANIZADOR ==")
    if not ROBO.is_file():
        print("ERRO: nao achei robo.py em", PASTA); return
    codigo = ROBO.read_text(encoding="utf-8")

    # 1. Backup antes de mexer
    pasta_backup = PASTA / "backup"; pasta_backup.mkdir(exist_ok=True)
    backup = pasta_backup / f"antes_chaves_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.py"
    shutil.copy2(ROBO, backup)
    print("1. Backup criado:", backup.name)

    # 2. Le chaves que ja existem no arquivo local, pra nao perder
    chaves = {}
    if CHAVES_ARQ.is_file():
        try:
            dados = json.loads(CHAVES_ARQ.read_text(encoding="utf-8"))
            if isinstance(dados, dict): chaves = dados
        except (OSError, json.JSONDecodeError):
            print("   Aviso: chaves_locais.json estava corrompido, vou recriar.")

    # 3. Extrai as chaves de dentro do robo.py
    achou = []
    for nome in NOMES:
        m = re.search(rf'CHAVE_{nome}\s*=\s*["\']([^"\']*)["\']', codigo)
        if m and eh_chave_real(m.group(1)):
            chaves[nome] = m.group(1); achou.append(nome)
    for nome in NOMES:
        chaves.setdefault(nome, "")
    CHAVES_ARQ.write_text(json.dumps(chaves, ensure_ascii=False, indent=2), encoding="utf-8")
    print("2. chaves_locais.json salvo. Chaves tiradas do robo.py:", achou or "nenhuma nova")
    faltando = [n for n in NOMES if not eh_chave_real(chaves.get(n, ""))]
    if faltando:
        print("   ATENCAO, chave vazia ou placeholder:", faltando)
        print("   Cola suas chaves em chaves_locais.json depois.")

    # 4. Troca as 4 linhas de chave pelo carregador
    if "_carregar_chaves" in codigo:
        print("3. robo.py ja lia de chaves_locais.json, nao mexi.")
    else:
        novo = codigo
        for nome in NOMES:
            novo = re.sub(rf'^CHAVE_{nome}\s*=.*$', "", novo, flags=re.MULTILINE)
        novo = re.sub(r"\n{3,}", "\n\n", novo)
        marcador = "def chave_valida"
        if marcador in novo:
            novo = novo.replace(marcador, CARREGADOR + "\n" + marcador, 1)
        else:
            linhas = novo.splitlines(True)
            novo = "".join(linhas[:1]) + CARREGADOR + "\n" + "".join(linhas[1:])
        ROBO.write_text(novo, encoding="utf-8")
        print("3. robo.py agora le as chaves de chaves_locais.json.")

    # 5. .gitignore - o que nunca sobe pro GitHub
    ignorar = ["chaves_locais.json", ".env", "robo_dados.json", "config.json",
               "**/observador.json", "**/memoria.json", "backup/", "backups/",
               "__pycache__/", ".sprite_cache/", "*.tmp", "*.corrompido_*.json",
               "organizador_antigo.py"]
    gitignore = PASTA / ".gitignore"
    atual = gitignore.read_text(encoding="utf-8").splitlines() if gitignore.is_file() else []
    for item in ignorar:
        if item not in atual: atual.append(item)
    gitignore.write_text("\n".join(atual) + "\n", encoding="utf-8")
    print("4. .gitignore pronto, chaves_locais.json nunca sobe.")

    # 6. README e requirements, so cria se nao existir
    readme = PASTA / "README.md"
    if not readme.is_file():
        readme.write_text(
            "# Zoro Desktop Companion\n\n"
            "Companheiro de desktop em Python (Tkinter + Pillow): animacao por sprites, "
            "conversa por IA, professor de Python com manual de comandos, observador que "
            "guarda onde o usuario travou, notas, lembretes, foco e flashcards.\n\n"
            "## Como rodar\n\n"
            "```powershell\npip install -r requirements.txt\npython robo.py\n```\n\n"
            "## Chaves de IA\n\n"
            "Crie `chaves_locais.json` na pasta do projeto (ele nao vai pro GitHub):\n\n"
            "```json\n{\"GROQ\": \"\", \"GEMINI\": \"\", \"NVIDIA\": \"\", \"COHERE\": \"\"}\n```\n",
            encoding="utf-8")
        print("5. README.md criado.")
    else:
        print("5. README.md ja existia, nao mexi.")
    req = PASTA / "requirements.txt"
    if not req.is_file():
        req.write_text("Pillow>=10.0\nrequests>=2.31\n", encoding="utf-8")
        print("   requirements.txt criado.")

    # 7. Procura chave vazada fora do arquivo local e dos backups
    padroes = [r"gsk_[A-Za-z0-9]{10,}", r"AIza[A-Za-z0-9_-]{10,}",
               r"nvapi-[A-Za-z0-9_-]{10,}", r"sk-[A-Za-z0-9]{20,}"]
    vazados = []
    for arq in PASTA.rglob("*"):
        if not arq.is_file() or arq.suffix.lower() not in (".py", ".json", ".md", ".txt"):
            continue
        if arq.name == "chaves_locais.json": continue
        if "backup" in arq.parts or "backups" in arq.parts: continue
        try: texto = arq.read_text(encoding="utf-8", errors="ignore")
        except OSError: continue
        if any(re.search(p, texto) for p in padroes):
            vazados.append(str(arq.relative_to(PASTA)))
    if vazados:
        print("6. PERIGO, chave vazada nestes arquivos:", vazados)
        print("   NAO sobe pro GitHub ate tirar.")
    else:
        print("6. Nenhuma chave vazada fora de chaves_locais.json.")

    # 8. Valida a sintaxe de todos os arquivos Python do projeto
    erros_python = []
    ignorar_pastas = {".git", ".venv", "venv", "__pycache__", "backup", "backups"}
    for arq in PASTA.rglob("*.py"):
        if any(parte in ignorar_pastas for parte in arq.parts):
            continue
        try:
            py_compile.compile(str(arq), doraise=True)
        except py_compile.PyCompileError as erro:
            erros_python.append((str(arq.relative_to(PASTA)), str(erro)))

    if erros_python:
        print("7. ERROS de sintaxe encontrados:")
        for nome, erro in erros_python:
            print(f"   - {nome}: {erro}")
        print("   Backup do robo.py:", backup)
        return
    print("7. Todos os arquivos Python compilaram sem erro de sintaxe.")

    print("\nPRONTO. Roda o robo pra confirmar que a IA responde:")
    print("python robo.py")

if __name__ == "__main__":
    main()