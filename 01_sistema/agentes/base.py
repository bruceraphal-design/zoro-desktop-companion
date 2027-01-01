"""Servicos compartilhados pelos agentes do Zoro."""
import re
import threading
import textwrap
import unicodedata
from datetime import datetime
from json import JSONDecodeError

from ..caminhos import CaminhosProjeto
from ..persistencia import (
    ler_json as _ler_json_compartilhado,
    salvar_json_atomico as _salvar_json_atomico_compartilhado,
)

CAMINHOS = CaminhosProjeto.do_projeto()
ROOT = CAMINHOS.raiz
def _resolver_arquivos_manual(caminhos):
    """Resolve os arquivos do manual pela ordem de busca compartilhada."""
    pasta = caminhos.localizar_manual()
    return (
        pasta,
        pasta / "comandos.json",
        pasta / "memoria.json",
        pasta / "observador.json",
    )


MANUAL_DIR, MANUAL_FILE, MEMORY_FILE, OBSERVER_FILE = _resolver_arquivos_manual(
    CAMINHOS
)
_LOCK = threading.RLock()
_SERVICO_APRENDIZADO = None


def configurar_servico_aprendizado(servico):
    """Conecta os agentes ao servico central da execucao atual."""
    global _SERVICO_APRENDIZADO
    _SERVICO_APRENDIZADO = servico


def _identificar_topico(comando):
    for topico_id, item in carregar_comandos().items():
        if item is comando or item == comando:
            return topico_id
    return None


def contexto_aprendizado():
    """Resumo pedagogico para orientar a resposta do professor e da memoria."""
    if _SERVICO_APRENDIZADO is None:
        return ""
    resumo = _SERVICO_APRENDIZADO.resumo()
    partes = [
        f"Nivel demonstrado: {resumo['nivel']}.",
        f"Topicos dominados: {resumo['dominados']} de {resumo['total_topicos']}.",
    ]
    if resumo["revisoes"]:
        partes.append("Revisoes vencidas: " + ", ".join(resumo["revisoes"]) + ".")
    if resumo["proximos"]:
        partes.append("Proximos topicos liberados: " + ", ".join(resumo["proximos"][:3]) + ".")
    if resumo["dificuldades"]:
        nomes = [f"{topico} ({', '.join(habilidades)})" for topico, habilidades in resumo["dificuldades"]]
        partes.append("Habilidades que pedem reforco: " + "; ".join(nomes[:3]) + ".")
    return " ".join(partes)


def consultar_erro_python(termo):
    """Permite ao professor consultar a taxonomia local da Oficina."""
    texto = str(termo).casefold()
    from ..aprendizado.oficina import TAXONOMIA_ERROS
    for nome, item in TAXONOMIA_ERROS.items():
        if nome.casefold() in texto or item["nome"].casefold() in texto:
            if _SERVICO_APRENDIZADO is not None:
                return _SERVICO_APRENDIZADO.explicar_erro_python(nome)
            return item
    return None


def _ler_json(caminho, padrao):
    try:
        return _ler_json_compartilhado(caminho)
    except (OSError, UnicodeDecodeError, JSONDecodeError):
        return padrao.copy() if isinstance(padrao, dict) else padrao


def _salvar_json(caminho, dados):
    _salvar_json_atomico_compartilhado(caminho, dados)


def formatar_linhas_codigo(codigo, largura=48):
    """Mantem quebras e indentacao ao preparar exemplos para exibicao."""
    codigo = str(codigo).expandtabs(4)
    resultado = []
    for linha in codigo.splitlines() or [""]:
        indentacao = len(linha) - len(linha.lstrip(" "))
        conteudo = linha[indentacao:]
        partes = textwrap.wrap(
            conteudo,
            width=max(12, largura - indentacao),
            initial_indent=" " * indentacao,
            subsequent_indent=" " * (indentacao + 4),
            break_long_words=True,
            break_on_hyphens=False,
        )
        resultado.extend(partes or [""])
    return resultado


def carregar_comandos():
    dados = _ler_json(MANUAL_FILE, {})
    return dados if isinstance(dados, dict) else {}


def _normalizar_termo(texto):
    texto = "".join(
        caractere
        for caractere in unicodedata.normalize("NFKD", str(texto).casefold())
        if not unicodedata.combining(caractere)
    )
    return re.sub(r"\s+", "_", texto).strip(" _?!.")


def buscar_comando(termo):
    termo = _normalizar_termo(termo)
    for prefixo in ("o_que_e_", "como_usar_", "como_usa_", "me_ensina_",
                    "me_explica_", "explica_", "ensina_"):
        if termo.startswith(prefixo):
            termo = termo[len(prefixo):]
            break
    if not termo:
        return None, None

    for nome, comando in carregar_comandos().items():
        if not isinstance(comando, dict):
            continue
        nome_normalizado = _normalizar_termo(nome)
        assunto = _normalizar_termo(comando.get("serve", ""))
        padrao = r"(?<![a-z0-9_])" + re.escape(nome_normalizado) + r"(?![a-z0-9_])"
        if termo == nome_normalizado or re.search(padrao, termo) or termo in assunto:
            return nome, comando
    return None, None


def nivel_atual():
    if _SERVICO_APRENDIZADO is not None:
        return _SERVICO_APRENDIZADO.nivel_atual()
    dados = _ler_json(MEMORY_FILE, {})
    if not isinstance(dados, dict):
        return 1
    try:
        return max(1, int(dados.get("nivel", 1)))
    except (TypeError, ValueError):
        return 1


def pode_mostrar(comando, nivel=None):
    if not isinstance(comando, dict):
        return False
    if _SERVICO_APRENDIZADO is not None:
        topico_id = _identificar_topico(comando)
        return bool(topico_id and _SERVICO_APRENDIZADO.topico_liberado(topico_id))
    try:
        nivel_comando = int(comando.get("nivel", 1))
    except (TypeError, ValueError):
        return False
    try:
        nivel_usuario = nivel_atual() if nivel is None else int(nivel)
    except (TypeError, ValueError):
        return False
    return nivel_comando <= nivel_usuario


def consultar_observacao(chave):
    with _LOCK:
        dados = _ler_json(OBSERVER_FILE, {})
        if not isinstance(dados, dict):
            return None
        item = dados.get(str(chave).strip().casefold())
        return item if isinstance(item, dict) else None


def registrar_observacao(chave, onde_travou=""):
    chave = str(chave).strip().casefold()
    if not chave:
        return None

    with _LOCK:
        dados = _ler_json(OBSERVER_FILE, {})
        if not isinstance(dados, dict):
            dados = {}
        item = dados.get(chave)
        if not isinstance(item, dict):
            item = {"vezes": 0, "onde_travou": "ainda nao sei"}

        try:
            vezes = max(0, int(item.get("vezes", 0)))
        except (TypeError, ValueError):
            vezes = 0

        item["vezes"] = vezes + 1
        item["ultima_vez"] = datetime.now().strftime("%d/%m %H:%M")
        if onde_travou:
            item["onde_travou"] = str(onde_travou)
        elif not item.get("onde_travou"):
            item["onde_travou"] = "ainda nao sei"

        dados[chave] = item
        _salvar_json(OBSERVER_FILE, dados)
        return item
