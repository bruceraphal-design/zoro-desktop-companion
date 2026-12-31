"""Caixa de tarefas local para colaboracao via GitHub, sem APIs de modelos.

O Zoro cria e le arquivos de colaboracao. ChatGPT e Claude sao acionados
separadamente nos seus proprios ambientes e registram respostas em arquivos
distintos do repositorio. O modulo nunca executa codigo nem comandos Git.
"""
import re
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
COLLAB_DIR = ROOT / "colaboracao"
TASK_DIR = COLLAB_DIR / "tarefas"
RESPONSE_DIR = COLLAB_DIR / "respostas"
MAX_TASK_CHARS = 10000
MAX_RESPONSE_BYTES = 100000
MAX_CONTEXT_PATHS = 30
EXTENSOES_TEXTO = {
    ".py", ".md", ".txt", ".json", ".toml", ".yaml", ".yml",
    ".ps1", ".bat", ".ini", ".cfg", ".html", ".css", ".js",
}
PARTES_BLOQUEADAS = {
    ".git", ".venv", "venv", "env", "backup", "backups", "logs",
    "dados", "config", "node_modules", "__pycache__", ".limpador_quarentena",
}
NOMES_BLOQUEADOS = {
    ".env", "chaves_locais.json", "config.json", "colaborador.json",
    "credentials.json", "secrets.json",
}
PADROES_SEGREDO = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{20,})\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),
)
ID_VALIDO = re.compile(r"^[0-9]{8}-[0-9]{6}-[0-9]{6}$")


class ColaboradorError(RuntimeError):
    """Erro seguro e apresentavel ao usuario."""


def _contem_segredo(conteudo):
    return any(padrao.search(conteudo) for padrao in PADROES_SEGREDO)


def validar_arquivos_contexto(caminhos, raiz=None):
    """Valida caminhos selecionados sem ler nem enviar o conteudo dos arquivos."""
    base = Path(raiz or ROOT).resolve()
    informados = list(caminhos or [])
    if len(informados) > MAX_CONTEXT_PATHS:
        raise ColaboradorError("Selecione no maximo 30 arquivos de contexto.")
    validados = []
    for informado in informados:
        candidato = Path(informado).expanduser()
        if not candidato.is_absolute():
            candidato = base / candidato
        try:
            caminho = candidato.resolve(strict=True)
            relativo = caminho.relative_to(base)
        except (OSError, ValueError) as erro:
            raise ColaboradorError(
                f"Arquivo fora do projeto ou inexistente: {informado}"
            ) from erro
        if not caminho.is_file():
            raise ColaboradorError(f"O caminho nao e um arquivo: {informado}")
        if caminho.name.casefold() in NOMES_BLOQUEADOS:
            raise ColaboradorError(f"Arquivo protegido: {caminho.name}")
        if any(parte.casefold() in PARTES_BLOQUEADAS for parte in relativo.parts[:-1]):
            raise ColaboradorError(f"Local protegido: {caminho.as_posix()}")
        if caminho.suffix.casefold() not in EXTENSOES_TEXTO:
            raise ColaboradorError(f"Extensao nao permitida: {caminho.name}")
        validados.append(relativo.as_posix())
    return validados


def criar_tarefa(tarefa, arquivos=None, raiz=None, id_tarefa=None):
    """Cria um pedido Markdown local; nao faz push nem chama modelos."""
    texto = str(tarefa or "").strip()
    if not texto:
        raise ColaboradorError("Escreva uma tarefa antes de criar o pedido.")
    if len(texto) > MAX_TASK_CHARS:
        raise ColaboradorError("A tarefa excede o limite de 10.000 caracteres.")
    if _contem_segredo(texto):
        raise ColaboradorError("Possivel chave ou segredo detectado na tarefa.")
    base = Path(raiz or ROOT).resolve()
    caminhos = validar_arquivos_contexto(arquivos, raiz=base)
    identificador = id_tarefa or datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    if not ID_VALIDO.fullmatch(identificador):
        raise ColaboradorError("Identificador de tarefa invalido.")
    destino = base / "colaboracao" / "tarefas" / f"{identificador}.md"
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        raise ColaboradorError("Ja existe uma tarefa com esse identificador.")
    criada = datetime.now(timezone.utc).isoformat()
    lista_arquivos = (
        "\n".join(f"- `{caminho}`" for caminho in caminhos)
        if caminhos else "- Nenhum arquivo indicado."
    )
    conteudo = (
        f"# Tarefa {identificador}\n\n"
        f"- Criada em (UTC): {criada}\n"
        "- Estado: aguardando_respostas\n"
        "- Nao inclua chaves, senhas ou dados pessoais neste arquivo.\n\n"
        "## Pedido do usuario\n\n"
        f"{texto}\n\n"
        "## Arquivos do repositorio para consultar\n\n"
        f"{lista_arquivos}\n\n"
        "## Respostas esperadas\n\n"
        f"- ChatGPT: `colaboracao/respostas/{identificador}/chatgpt.md`\n"
        f"- Claude: `colaboracao/respostas/{identificador}/claude.md`\n"
        f"- Revisao ChatGPT: `colaboracao/respostas/{identificador}/revisao_chatgpt.md`\n"
        f"- Revisao Claude: `colaboracao/respostas/{identificador}/revisao_claude.md`\n"
    )
    try:
        destino.write_text(conteudo, encoding="utf-8")
    except OSError as erro:
        raise ColaboradorError(f"Nao foi possivel salvar a tarefa: {erro}") from erro
    return {"id": identificador, "path": destino.relative_to(base).as_posix(),
            "content": conteudo, "arquivos": caminhos}


def listar_tarefas(raiz=None):
    """Lista tarefas locais mais recentes primeiro."""
    pasta = Path(raiz or ROOT) / "colaboracao" / "tarefas"
    if not pasta.is_dir():
        return []
    return sorted(
        (arquivo.stem for arquivo in pasta.glob("*.md")
         if ID_VALIDO.fullmatch(arquivo.stem)),
        reverse=True,
    )


def _ler_resposta(caminho):
    if not caminho.is_file():
        return None
    try:
        if caminho.stat().st_size > MAX_RESPONSE_BYTES:
            return "[Resposta excede o limite de leitura de 100 KB.]"
        return caminho.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return "[Nao foi possivel ler este arquivo de resposta.]"


def carregar_relatorio(id_tarefa, raiz=None):
    """Carrega pedido e respostas ja sincronizados na copia local do repositorio."""
    if not ID_VALIDO.fullmatch(str(id_tarefa or "")):
        raise ColaboradorError("Identificador de tarefa invalido.")
    base = Path(raiz or ROOT).resolve()
    tarefa_path = base / "colaboracao" / "tarefas" / f"{id_tarefa}.md"
    if not tarefa_path.is_file():
        raise ColaboradorError("Tarefa nao encontrada na copia local do repositorio.")
    pedido = _ler_resposta(tarefa_path)
    pasta = base / "colaboracao" / "respostas" / id_tarefa
    return {
        "id": id_tarefa,
        "pedido": pedido or "",
        "chatgpt": _ler_resposta(pasta / "chatgpt.md"),
        "claude": _ler_resposta(pasta / "claude.md"),
        "revisao_chatgpt": _ler_resposta(pasta / "revisao_chatgpt.md"),
        "revisao_claude": _ler_resposta(pasta / "revisao_claude.md"),
    }


def formatar_relatorio(resultado):
    """Mostra claramente respostas ausentes; nao inventa consenso."""
    secoes = [f"RELATORIO DE COLABORACAO | {resultado['id']}",
              "", "PEDIDO ORIGINAL", resultado.get("pedido") or "Pedido indisponivel."]
    rotulos = (
        ("chatgpt", "RESPOSTA DO CHATGPT"),
        ("claude", "RESPOSTA DO CLAUDE"),
        ("revisao_chatgpt", "REVISAO DO CHATGPT SOBRE CLAUDE"),
        ("revisao_claude", "REVISAO DO CLAUDE SOBRE CHATGPT"),
    )
    for chave, rotulo in rotulos:
        secoes.extend(["", rotulo, resultado.get(chave) or "Aguardando esta resposta."])
    secoes.extend([
        "",
        "FLUXO: o Zoro apenas cria e le arquivos locais. Envie a tarefa ao GitHub,",
        "acione cada modelo no seu proprio ambiente, sincronize o repositorio e",
        "atualize esta tela. Nenhum modelo e chamado automaticamente.",
    ])
    return "\n".join(secoes)
