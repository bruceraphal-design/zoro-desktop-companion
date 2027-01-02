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


_INDICE_CATALOGO = {"catalogo_id": None, "por_identidade": {}, "busca": []}


def _indice_catalogo():
    """Indice normalizado do catalogo, montado uma vez por catalogo.

    Sem ele, cada pergunta renormalizava os 59 topicos e comparar o
    comando com cada topico inteiro (dict == dict) custava caro.
    """
    if _SERVICO_APRENDIZADO is None:
        return {}, []
    catalogo = getattr(_SERVICO_APRENDIZADO, "catalogo", None)
    if not isinstance(catalogo, dict):
        catalogo = carregar_comandos()
        return (
            {id(item): topico_id for topico_id, item in catalogo.items()},
            [(nome, comando, _normalizar_termo(nome),
              _normalizar_termo(comando.get("serve", "")))
             for nome, comando in catalogo.items()
             if isinstance(comando, dict)],
        )
    if _INDICE_CATALOGO["catalogo_id"] != id(catalogo):
        _INDICE_CATALOGO["catalogo_id"] = id(catalogo)
        _INDICE_CATALOGO["por_identidade"] = {
            id(item): topico_id for topico_id, item in catalogo.items()
        }
        _INDICE_CATALOGO["busca"] = [
            (nome, comando, _normalizar_termo(nome),
             _normalizar_termo(comando.get("serve", "")))
            for nome, comando in catalogo.items()
            if isinstance(comando, dict)
        ]
    return _INDICE_CATALOGO["por_identidade"], _INDICE_CATALOGO["busca"]


def _identificar_topico(comando):
    por_identidade, _busca = _indice_catalogo()
    topico_id = por_identidade.get(id(comando))
    if topico_id is not None:
        return topico_id
    for topico_id, item in carregar_comandos().items():
        if item == comando:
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
    """Consulta erros pela fachada central; sem serviço, não lê taxonomia direta."""
    if _SERVICO_APRENDIZADO is None:
        return None
    return _SERVICO_APRENDIZADO.buscar_erro_python(termo)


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
    """Expõe somente o catálogo já carregado pelo serviço central."""
    if _SERVICO_APRENDIZADO is None:
        return {}
    dados = _SERVICO_APRENDIZADO.catalogo
    return dict(dados) if isinstance(dados, dict) else {}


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

    _por_identidade, busca = _indice_catalogo()
    for nome, comando, nome_normalizado, assunto in busca:
        padrao = r"(?<![a-z0-9_])" + re.escape(nome_normalizado) + r"(?![a-z0-9_])"
        if termo == nome_normalizado or re.search(padrao, termo) or termo in assunto:
            return nome, comando
    return None, None


def nivel_atual():
    """O nível demonstrado vem exclusivamente do serviço central."""
    if _SERVICO_APRENDIZADO is None:
        return 1
    return _SERVICO_APRENDIZADO.nivel_atual()


def pode_mostrar(comando, nivel=None):
    """Nunca libera conteúdo sem validação do serviço central; nivel é compatibilidade."""
    if not isinstance(comando, dict) or _SERVICO_APRENDIZADO is None:
        return False
    topico_id = _identificar_topico(comando)
    return bool(topico_id and _SERVICO_APRENDIZADO.topico_liberado(topico_id))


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
