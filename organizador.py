"""ORGANIZADOR - deixa o projeto pronto pro GitHub sem vazar chave.
Rode: python organizador.py
Faz: backup -> tira chaves do robo.py -> chaves_locais.json -> .gitignore
     -> instala animacoes -> README.md -> procura chave vazada -> compila o projeto.
Nao apaga nada e pode rodar de novo sem quebrar.
"""
import json, py_compile, re, shutil, subprocess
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


def instalar_pacote_animacoes():
    """Localiza o pacote baixado e instala no caminho esperado pelo Zoro."""
    destino = PASTA / "sprites" / "zoro" / "animacoes.webp"
    destino.parent.mkdir(parents=True, exist_ok=True)

    if destino.is_file():
        try:
            from PIL import Image
            with Image.open(destino) as imagem:
                if imagem.size == (880, 840) and imagem.mode in ("RGBA", "LA"):
                    print("   Pacote de animacoes ja esta instalado e valido.")
                    return True
        except Exception:
            pass

    nomes_validos = {"animacoes.webp", "zoro_animacoes.webp"}
    pastas_ignoradas = {".git", ".venv", "venv", "__pycache__", "backup", "backups"}
    candidatos = []
    for arquivo in PASTA.rglob("*"):
        if not arquivo.is_file() or arquivo == destino:
            continue
        if any(parte in pastas_ignoradas for parte in arquivo.relative_to(PASTA).parts):
            continue
        if arquivo.name.lower() in nomes_validos:
            candidatos.append(arquivo)

    if not candidatos:
        print("   Pacote de animacoes nao encontrado.")
        print("   Coloque zoro_animacoes.webp ou animacoes.webp dentro da pasta do projeto e rode novamente.")
        return False

    origem = candidatos[0]
    try:
        from PIL import Image
        with Image.open(origem) as imagem:
            if imagem.size != (880, 840):
                print("   Arquivo encontrado, mas o tamanho nao confere:", imagem.size)
                print("   Esperado: 880 x 840 pixels. Nada foi instalado.")
                return False
            if imagem.mode not in ("RGBA", "LA") or imagem.getchannel("A").getextrema()[0] != 0:
                print("   Arquivo encontrado, mas nao possui transparencia valida. Nada foi instalado.")
                return False

        if destino.exists():
            backup = destino.with_name("animacoes_anterior.webp")
            shutil.copy2(destino, backup)
            print("   Versao anterior preservada em:", backup.relative_to(PASTA))

        shutil.copy2(origem, destino)
        print("   Animacoes instaladas:", destino.relative_to(PASTA))
        if origem != destino:
            print("   Arquivo de origem preservado:", origem.relative_to(PASTA))
        return True
    except Exception as erro:
        print("   Nao foi possivel instalar as animacoes:", erro)
        return False


def executar_git(argumentos):
    """Executa Git sem shell e devolve o resultado sem esconder erros."""
    return subprocess.run(
        ["git", *argumentos],
        cwd=PASTA,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def recuperar_robo_se_necessario():
    """
    Recupera somente robo.py quando:
    - o arquivo local nao compila;
    - a branch atual nao e main;
    - a versao remota da mesma branch existe e compila;
    - nao ha alteracao staged para robo.py.
    O arquivo local e copiado para backup antes da recuperacao.
    """
    print("\\n== RECUPERACAO SEGURA PELO GITHUB ==")

    raiz = executar_git(["rev-parse", "--show-toplevel"])
    if raiz.returncode != 0:
        print("   Git nao encontrado ou pasta fora de um repositorio. Nada alterado.")
        return False

    branch = executar_git(["branch", "--show-current"])
    nome_branch = branch.stdout.strip()
    if branch.returncode != 0 or not nome_branch:
        print("   Nao foi possivel identificar a branch. Nada alterado.")
        return False
    if nome_branch.lower() == "main":
        print("   Branch main detectada. Recuperacao automatica bloqueada.")
        return False

    try:
        codigo_local = ROBO.read_text(encoding="utf-8")
        compile(codigo_local, str(ROBO), "exec")
        print("   robo.py local compila. Nenhuma recuperacao necessaria.")
        return False
    except (OSError, SyntaxError, UnicodeError) as erro_local:
        print("   robo.py local apresenta erro:", erro_local)

    staged = executar_git(["diff", "--cached", "--quiet", "--", "robo.py"])
    if staged.returncode == 1:
        print("   Existem alteracoes staged em robo.py. Parei para evitar conflito.")
        return False
    if staged.returncode not in (0,):
        print("   Nao consegui verificar o indice Git. Nada alterado.")
        return False

    remoto = executar_git(["remote", "get-url", "origin"])
    if remoto.returncode != 0 or not remoto.stdout.strip():
        print("   Remoto origin nao configurado. Nada alterado.")
        return False

    busca = executar_git(["fetch", "origin", nome_branch])
    if busca.returncode != 0:
        print("   Falha ao consultar GitHub:", busca.stderr.strip())
        return False

    remoto_codigo = executar_git(["show", f"origin/{nome_branch}:robo.py"])
    if remoto_codigo.returncode != 0 or not remoto_codigo.stdout:
        print("   robo.py nao foi encontrado na branch remota. Nada alterado.")
        return False

    try:
        compile(remoto_codigo.stdout, "robo.py (GitHub)", "exec")
    except SyntaxError as erro_remoto:
        print("   A versao remota tambem tem erro de sintaxe:", erro_remoto)
        print("   Nada foi substituido.")
        return False

    pasta_backup = PASTA / "backup"
    pasta_backup.mkdir(exist_ok=True)
    nome_backup = f"robo_antes_recuperacao_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.py"
    arquivo_backup = pasta_backup / nome_backup
    shutil.copy2(ROBO, arquivo_backup)

    ROBO.write_text(remoto_codigo.stdout, encoding="utf-8", newline="")
    try:
        compile(ROBO.read_text(encoding="utf-8"), str(ROBO), "exec")
    except (SyntaxError, OSError) as erro_final:
        shutil.copy2(arquivo_backup, ROBO)
        print("   Validacao apos recuperacao falhou; backup restaurado:", erro_final)
        return False

    print("   robo.py recuperado da branch:", nome_branch)
    print("   Backup do arquivo anterior:", arquivo_backup.relative_to(PASTA))
    print("   Nenhum outro arquivo foi substituido.")
    return True


def main():
    print("== ORGANIZADOR ==")
    print("0. Preparando pastas e pacote de animacoes do Zoro...")
    instalar_pacote_animacoes()
    if not ROBO.is_file():
        print("ERRO: nao achei robo.py em", PASTA); return
    codigo = ROBO.read_text(encoding="utf-8")

    # 1. Backup antes de mexer
    pasta_backup = PASTA / "backup"; pasta_backup.mkdir(exist_ok=True)
    backup = pasta_backup / f"antes_chaves_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.py"
    shutil.copy2(ROBO, backup)
    print("1. Backup criado:", backup.name)

    # Recupera robo.py apenas se estiver quebrado e a versao remota passar na sintaxe.
    recuperar_robo_se_necessario()
    codigo = ROBO.read_text(encoding="utf-8")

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