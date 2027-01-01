"""ORGANIZADOR - deixa o projeto pronto pro GitHub sem vazar chave.
Rode: python organizador.py
Faz: backup -> tira chaves do robo.py -> chaves_locais.json -> .gitignore
     -> instala animacoes -> README.md -> procura chave vazada -> compila o projeto.
Nao apaga nada e pode rodar de novo sem quebrar.
"""
import argparse, hashlib, json, py_compile, re, shutil, subprocess, sys, zipfile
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
    print("\n== RECUPERACAO SEGURA PELO GITHUB ==")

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




# Pastas que podem ser reorganizadas sem alterar os caminhos usados pelo robo.py.
# Os agentes antigos sao arquivados, nunca apagados. O manual da raiz e logs ficam
# no lugar porque existem caminhos de compatibilidade e dados locais.
MOVIMENTOS_PASTAS = (
    ("agente1", "arquivo/legado/agentes/agente1"),
    ("agente2", "arquivo/legado/agentes/agente2"),
    ("agente3", "arquivo/legado/agentes/agente3"),
    ("agente4", "arquivo/legado/agentes/agente4"),
    ("agente5", "arquivo/legado/agentes/agente5"),
    ("exercicios", "02_estudo/exercicios"),
    ("projetos", "02_estudo/projetos"),
)


def _sha256(caminho):
    digest = hashlib.sha256()
    with caminho.open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1024 * 1024), b""):
            digest.update(bloco)
    return digest.hexdigest()


def planejar_organizacao_pastas(raiz=PASTA):
    """Mostra movimentos propostos sem alterar qualquer arquivo."""
    plano = []
    raiz = Path(raiz).resolve()
    for origem_rel, destino_rel in MOVIMENTOS_PASTAS:
        origem = raiz / origem_rel
        destino = raiz / destino_rel
        if not origem.exists():
            status, quantidade = "ausente", 0
        elif destino.exists():
            status, quantidade = "conflito_destino_existente", 0
        elif not origem.is_dir() or origem.is_symlink():
            status, quantidade = "origem_invalida", 0
        else:
            quantidade = sum(1 for item in origem.rglob("*") if item.is_file() and not item.is_symlink())
            status = "mover" if quantidade else "pasta_vazia_revisar"
        plano.append({
            "origem": origem_rel,
            "destino": destino_rel,
            "status": status,
            "arquivos": quantidade,
        })
    return plano


def aplicar_organizacao_pastas(raiz=PASTA):
    """Move pastas aprovadas e grava manifesto para restauracao integral."""
    raiz = Path(raiz).resolve()
    plano = planejar_organizacao_pastas(raiz)
    conflitos = [item for item in plano if item["status"] in ("conflito_destino_existente", "origem_invalida")]
    if conflitos:
        raise RuntimeError("Organizacao cancelada: existe conflito ou origem invalida: " + repr(conflitos))
    selecionados = [item for item in plano if item["status"] == "mover"]
    if not selecionados:
        raise RuntimeError("Nenhuma pasta disponivel para mover.")

    entradas = []
    for item in selecionados:
        origem = raiz / item["origem"]
        arquivos = []
        for arquivo in sorted(origem.rglob("*")):
            if arquivo.is_symlink():
                raise RuntimeError(f"Link simbolico detectado; nada foi movido: {arquivo}")
            if arquivo.is_file():
                arquivos.append({
                    "relativo": arquivo.relative_to(origem).as_posix(),
                    "sha256": _sha256(arquivo),
                    "tamanho": arquivo.stat().st_size,
                })
        entradas.append({
            "origem": item["origem"],
            "destino": item["destino"],
            "arquivos": arquivos,
        })

    pasta_backup = raiz / "backup"
    pasta_backup.mkdir(parents=True, exist_ok=True)
    lote = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    manifesto = pasta_backup / f"manifesto_organizacao_{lote}.json"
    movidos = []
    try:
        for item in entradas:
            origem = raiz / item["origem"]
            destino = raiz / item["destino"]
            destino.parent.mkdir(parents=True, exist_ok=True)
            if destino.exists():
                raise FileExistsError(f"Destino apareceu durante a operacao: {destino}")
            shutil.move(str(origem), str(destino))
            movidos.append((origem, destino))
            for arquivo in item["arquivos"]:
                novo = destino / arquivo["relativo"]
                if not novo.is_file() or _sha256(novo) != arquivo["sha256"]:
                    raise RuntimeError(f"Validacao de integridade falhou: {novo}")

        dados = {
            "versao": 1,
            "raiz": str(raiz),
            "criado_em": datetime.now().isoformat(),
            "movimentos": entradas,
            "aviso": "Arquivos movidos sem exclusao. Use restaurar-pastas para reverter.",
        }
        manifesto.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        return manifesto
    except Exception:
        for origem, destino in reversed(movidos):
            if destino.exists() and not origem.exists():
                origem.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(destino), str(origem))
        raise


def restaurar_organizacao_pastas(manifesto_path, raiz=PASTA):
    """Restaura as pastas movidas, sem sobrescrever origens existentes."""
    raiz = Path(raiz).resolve()
    manifesto_path = Path(manifesto_path)
    if not manifesto_path.is_absolute():
        manifesto_path = raiz / manifesto_path
    manifesto_path = manifesto_path.resolve()
    try:
        manifesto_path.relative_to((raiz / "backup").resolve())
    except ValueError as erro:
        raise ValueError("O manifesto precisa estar dentro da pasta backup do projeto.") from erro
    dados = json.loads(manifesto_path.read_text(encoding="utf-8"))
    if Path(dados.get("raiz", "")).resolve() != raiz:
        raise ValueError("Manifesto pertence a outra pasta de projeto.")

    movimentos = dados.get("movimentos", [])
    for item in movimentos:
        origem = (raiz / item["origem"]).resolve()
        destino = (raiz / item["destino"]).resolve()
        try:
            origem.relative_to(raiz)
            destino.relative_to(raiz)
        except ValueError as erro:
            raise ValueError("O manifesto aponta para uma pasta fora do projeto.") from erro
        if origem == raiz or destino == raiz:
            raise ValueError("O manifesto aponta para uma pasta invalida ou link simbolico.")
        if origem.exists():
            raise FileExistsError(f"Nao vou sobrescrever a pasta original: {origem}")
        if not destino.is_dir():
            raise FileNotFoundError(f"Pasta reorganizada nao encontrada: {destino}")
        for arquivo in item["arquivos"]:
            caminho = destino / arquivo["relativo"]
            if not caminho.is_file() or _sha256(caminho) != arquivo["sha256"]:
                raise ValueError(f"Arquivo ausente ou alterado; restauracao cancelada: {caminho}")

    restaurados = []
    try:
        for item in reversed(movimentos):
            origem = raiz / item["origem"]
            destino = raiz / item["destino"]
            origem.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(destino), str(origem))
            restaurados.append((origem, destino))
    except Exception:
        for origem, destino in reversed(restaurados):
            if origem.exists() and not destino.exists():
                destino.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(origem), str(destino))
        raise
    return len(restaurados)



# O pacote e criado localmente para revisao; nunca transmite arquivos pela rede.
DIRETORIOS_EXCLUIDOS_PACOTE = {
    ".git", ".venv", "venv", "env", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", ".sprite_cache", "node_modules",
    "backup", "backups", ".limpador_quarentena", "relatorios_limpador",
    "logs", "log", "entregas_revisao",
}
NOMES_EXCLUIDOS_PACOTE = {
    ".env", ".env.local", ".env.production", "chaves_locais.json",
    "config.json", "robo_dados.json", "observador.json", "memoria.json",
}
EXTENSOES_TEXTO_PACOTE = {
    ".py", ".pyw", ".txt", ".md", ".json", ".toml", ".ini", ".cfg",
    ".yaml", ".yml", ".html", ".css", ".js", ".ts", ".tsx", ".jsx",
    ".bat", ".ps1", ".sh", ".xml", ".csv", ".gitignore",
}
PADROES_SEGREDO_PACOTE = (
    re.compile(r"gsk_[A-Za-z0-9]{10,}"),
    re.compile(r"AIza[A-Za-z0-9_-]{10,}"),
    re.compile(r"nvapi-[A-Za-z0-9_-]{10,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
)


def arquivo_seguro_para_pacote(caminho, raiz):
    """Bloqueia segredos, dados locais, caches e artefatos gerados."""
    relativo = caminho.relative_to(raiz)
    partes = relativo.parts
    if any(parte in DIRETORIOS_EXCLUIDOS_PACOTE for parte in partes[:-1]):
        return False, "diretorio_local_ou_gerado"
    nome = caminho.name.lower()
    termos_sensiveis = ("secret", "credential", "token", "api_key", "apikey")
    if (nome in NOMES_EXCLUIDOS_PACOTE or nome.startswith(".env.")
            or any(termo in nome for termo in termos_sensiveis)
            or caminho.suffix.lower() in {".key", ".pem", ".p12", ".pfx", ".sqlite", ".db"}):
        return False, "arquivo_sensivel"
    if caminho.is_symlink() or not caminho.is_file():
        return False, "link_ou_nao_arquivo"
    if caminho.suffix.lower() in EXTENSOES_TEXTO_PACOTE:
        try:
            texto = caminho.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return False, "falha_leitura"
        if any(padrao.search(texto) for padrao in PADROES_SEGREDO_PACOTE):
            return False, "possivel_chave_api"
    return True, "incluido"


def preparar_pacote_revisao(raiz=PASTA, pasta_saida=None):
    """
    Cria ZIP com arquivos do projeto aptos para revisao e inventario SHA-256.
    Nao move, altera ou envia os arquivos originais.
    """
    raiz = Path(raiz).resolve()
    if pasta_saida is None:
        pasta_saida = raiz / "entregas_revisao"
    else:
        pasta_saida = Path(pasta_saida).resolve()
    if pasta_saida == raiz or raiz not in pasta_saida.parents:
        raise ValueError("A pasta de entrega precisa ficar dentro do projeto, em local separado.")

    pasta_saida.mkdir(parents=True, exist_ok=True)
    nome = f"pacote_revisao_zoro_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.zip"
    destino_zip = pasta_saida / nome
    inventario = []
    incluidos = []

    for caminho in sorted(raiz.rglob("*")):
        if not caminho.is_file() or caminho.is_symlink():
            continue
        try:
            relativo = caminho.relative_to(raiz)
        except ValueError:
            continue
        if pasta_saida == caminho or pasta_saida in caminho.parents:
            continue
        seguro, motivo = arquivo_seguro_para_pacote(caminho, raiz)
        item = {
            "arquivo": relativo.as_posix(),
            "tamanho_bytes": caminho.stat().st_size,
            "sha256": _sha256(caminho),
            "status": motivo,
        }
        inventario.append(item)
        if seguro:
            incluidos.append((caminho, relativo.as_posix()))

    relatorio = {
        "versao": 1,
        "criado_em": datetime.now().isoformat(),
        "projeto": raiz.name,
        "arquivos_incluidos": len(incluidos),
        "arquivos_excluidos": len(inventario) - len(incluidos),
        "inventario": inventario,
        "seguranca": (
            "Pacote local. Nenhum envio pela rede foi realizado. "
            "Chaves, configuracoes locais, caches, logs, backups e quarentena foram excluidos."
        ),
    }

    try:
        with zipfile.ZipFile(destino_zip, "w", compression=zipfile.ZIP_DEFLATED) as pacote:
            for caminho, relativo in incluidos:
                pacote.write(caminho, arcname=f"projeto/{relativo}")
            pacote.writestr(
                "RELATORIO_AUDITORIA.json",
                json.dumps(relatorio, ensure_ascii=False, indent=2),
            )
    except Exception:
        if destino_zip.exists():
            destino_zip.unlink()
        raise

    return {
        "pacote": destino_zip,
        "incluidos": len(incluidos),
        "excluidos": len(inventario) - len(incluidos),
        "relatorio": relatorio,
    }


def executar_comando_organizacao():
    parser = argparse.ArgumentParser(description="Organizador seguro do projeto Zoro.")
    sub = parser.add_subparsers(dest="comando", required=True)
    sub.add_parser("organizar-pastas", help="Mostra o plano; use --aplicar para mover pastas.")
    sub.add_parser("preparar-pacote-revisao", help="Cria um ZIP seguro com os arquivos do projeto para revisao.")
    caminhos = sub.add_parser("caminhos", help="Diagnostico interativo de caminhos e imports (somente leitura).")
    caminhos.add_argument("buscar", nargs="?", help="Nome de arquivo ou pasta para localizar na raiz do projeto.")
    caminhos.add_argument("--modulo", help="Diagnostica um modulo Python pelo nome.")
    caminhos.add_argument("--origem", help="Arquivo Python que tentou importar o modulo.")
    caminhos.add_argument("--erro", help="Mensagem completa de ModuleNotFoundError.")
    restaurar = sub.add_parser("restaurar-pastas", help="Restaura uma organizacao anterior.")
    restaurar.add_argument("--manifesto", required=True)
    args, extras = parser.parse_known_args()
    if args.comando == "caminhos":
        if extras:
            parser.error("Argumentos adicionais invalidos.")
        from importlib import import_module
        assistente = import_module("01_sistema.assistente_caminhos")
        diagnostico = assistente.diagnosticar(
            pasta_atual=Path.cwd(),
            raiz_projeto=PASTA,
        )
        encontrados = ()
        if args.buscar and diagnostico["raiz_projeto"]:
            encontrados = assistente.localizar(args.buscar, diagnostico["raiz_projeto"])
        if not any((args.buscar, args.modulo, args.erro)) and sys.stdin.isatty():
            return assistente.menu_interativo(diagnostico)
        print(assistente.formatar_diagnostico_completo(
            diagnostico,
            encontrados=encontrados,
            modulo=args.modulo,
            origem=args.origem,
            erro=args.erro,
        ))
        return 0 if diagnostico["raiz_projeto"] else 1
    if extras:
        if args.comando != "organizar-pastas" or extras != ["--aplicar"]:
            parser.error("Argumentos adicionais invalidos.")
        plano = planejar_organizacao_pastas()
        print("== PLANO DE ORGANIZACAO ==")
        for item in plano:
            print(f"{item['status']}: {item['origem']} -> {item['destino']} ({item['arquivos']} arquivo(s))")
        selecionados = [item for item in plano if item["status"] == "mover"]
        if not selecionados:
            print("Nada para mover.")
            return 1
        frase = "ORGANIZAR PASTAS DO ZORO"
        print("Nenhum arquivo sera apagado. Os movimentos terao manifesto de restauracao.")
        if input(f"Para autorizar, digite exatamente '{frase}': ").strip() != frase:
            print("Cancelado. Nenhuma pasta foi movida.")
            return 2
        manifesto = aplicar_organizacao_pastas()
        print("Organizacao concluida. Manifesto:", manifesto.relative_to(PASTA))
        return 0
    if args.comando == "preparar-pacote-revisao":
        resultado = preparar_pacote_revisao()
        print("Pacote de revisao criado:", resultado["pacote"].relative_to(PASTA))
        print(f"Arquivos incluidos: {resultado['incluidos']} | excluidos por seguranca: {resultado['excluidos']}")
        print("Nenhum original foi movido ou alterado. Anexe o ZIP desta pasta na conversa.")
        return 0
    if args.comando == "organizar-pastas":
        print("== PLANO DE ORGANIZACAO (SIMULACAO) ==")
        for item in planejar_organizacao_pastas():
            print(f"{item['status']}: {item['origem']} -> {item['destino']} ({item['arquivos']} arquivo(s))")
        print("Nenhuma pasta foi movida. Para aplicar, use: python organizador.py organizar-pastas --aplicar")
        return 0
    total = restaurar_organizacao_pastas(args.manifesto)
    print(f"Restauracao concluida: {total} pasta(s).")
    return 0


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
    if len(sys.argv) > 1 and sys.argv[1] in {"organizar-pastas", "restaurar-pastas", "preparar-pacote-revisao", "caminhos"}:
        raise SystemExit(executar_comando_organizacao())
    main()