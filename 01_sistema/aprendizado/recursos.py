"""Busca local tolerante a erros e preferências privadas de estudo."""
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

from ..persistencia import ler_json, salvar_json_atomico
from .oficina import TAXONOMIA_ERROS, construir_desafios


SCOPOS = {"todos", "topicos", "erros", "exercicios", "oficina"}
PREFERENCIAS_PADRAO = {"schema_version": 1, "favoritos": [], "historico": [], "buscas": []}


def _normalizar_busca(valor):
    texto = "".join(
        caractere for caractere in unicodedata.normalize("NFKD", str(valor).casefold())
        if not unicodedata.combining(caractere)
    )
    return " ".join("".join(c if c.isalnum() else " " for c in texto).split())


def _pontuar(consulta, conteudo):
    alvo = _normalizar_busca(conteudo)
    if not alvo:
        return 0.0
    if consulta == alvo:
        return 1.0
    if consulta in alvo:
        return 0.92
    palavras = consulta.split()
    alvo_palavras = alvo.split()
    correspondencias = sum(
        any(palavra == item or SequenceMatcher(None, palavra, item).ratio() >= 0.82
            for item in alvo_palavras)
        for palavra in palavras
    )
    cobertura = correspondencias / max(1, len(palavras))
    similaridade = SequenceMatcher(None, consulta, alvo[:max(len(consulta) * 3, 80)]).ratio()
    return max(cobertura * 0.78, similaridade * 0.72)


def _topicos_liberados(catalogo, progressos):
    """Topicos que a busca pode expor, sem antecipar aula futura.

    Mesmo criterio da abertura (ServicoAprendizado.topico_liberado):
    liberado e o topico ja dominado e a proxima aula da trilha, a
    primeira, na ordem nivel/catalogo, cujos pre-requisitos estao
    todos dominados. Aula apenas iniciada nao entra so por ter sido
    aberta um dia: se o pre-requisito perde o dominio numa revisao
    errada, ela volta a ficar bloqueada na abertura e some da busca
    junto, sem resultado que nao abre. Sem progresso, so a primeira
    aula aparece; todo o resto fica oculto ate ser liberado pelo
    progresso real.
    """
    dominados = set()
    if isinstance(progressos, (set, frozenset, list, tuple)):
        dominados = {item for item in progressos if isinstance(item, str)}
    elif isinstance(progressos, dict):
        for topico_id, progresso in progressos.items():
            estado = progresso.get("estado") if isinstance(progresso, dict) \
                else getattr(progresso, "estado", None)
            valor = getattr(estado, "value", estado)
            if valor == "dominado":
                dominados.add(topico_id)
    elif progressos is not None:
        raise TypeError("progressos deve ser mapeamento de progresso por topico.")
    liberados = dominados & set(catalogo)
    elegiveis = [
        topico_id for topico_id, topico in catalogo.items()
        if topico_id not in dominados
        and all(requisito in dominados
                for requisito in topico.get("pre_requisitos", []))
    ]
    # sorted e estavel: dentro do nivel vale a ordem pedagogica.
    elegiveis.sort(key=lambda item: catalogo[item].get("nivel", 1)
                   if isinstance(catalogo[item].get("nivel", 1), int) else 1)
    if elegiveis:
        liberados.add(elegiveis[0])
    return liberados


def buscar_recursos(catalogo, termo, escopo="todos", limite=30, topico_id=None, progressos=None):
    """Busca offline em tópicos, erros, exercícios e oficina; não executa código.

    Só expõe conteúdo de tópicos liberados pelo progresso real
    (``progressos``): enunciado de aula futura não aparece na busca.
    """
    consulta = _normalizar_busca(termo)
    if not consulta:
        return ()
    if escopo not in SCOPOS:
        raise ValueError("escopo deve ser todos, topicos, erros, exercicios ou oficina.")
    if type(limite) is not int or not 1 <= limite <= 100:
        raise ValueError("limite deve ser inteiro entre 1 e 100.")
    if topico_id is not None and topico_id not in catalogo:
        raise ValueError("topico_id não existe no catálogo.")

    liberados = _topicos_liberados(catalogo, progressos)
    resultados = []
    if escopo in {"todos", "topicos"}:
        for chave_topico, topico in catalogo.items():
            if topico_id is not None and chave_topico != topico_id:
                continue
            if chave_topico not in liberados:
                continue
            texto = " ".join(str(topico.get(campo, "")) for campo in (
                "assunto", "serve", "como", "objetivo", "explicacao",
                "exemplo_comentado", "erro_comum",
            ))
            texto += " " + chave_topico.replace("_", " ")
            for erro in topico.get("erros_comuns", []):
                texto += " " + str(erro.get("equivoco", "")) + " " + str(erro.get("causa", ""))
            pontuacao = _pontuar(consulta, texto)
            if pontuacao >= 0.34:
                resultados.append({
                    "tipo": "topico", "id": chave_topico, "topico_id": chave_topico,
                    "titulo": str(topico.get("assunto") or chave_topico),
                    "resumo": str(topico.get("objetivo") or topico.get("serve") or ""),
                    "pontuacao": pontuacao,
                })

    if escopo in {"todos", "exercicios"}:
        for chave_topico, topico in catalogo.items():
            if topico_id is not None and chave_topico != topico_id:
                continue
            if chave_topico not in liberados:
                continue
            for exercicio in topico.get("exercicios", []):
                texto = " ".join(str(exercicio.get(campo, "")) for campo in (
                    "id", "habilidade", "enunciado", "explicacao", "tipo_exercicio",
                ))
                pontuacao = _pontuar(consulta, texto)
                if pontuacao >= 0.34:
                    resultados.append({
                        "tipo": "exercicio", "id": exercicio.get("id", ""),
                        "topico_id": chave_topico,
                        "titulo": str(exercicio.get("enunciado") or exercicio.get("id")),
                        "resumo": f"{topico.get('assunto', chave_topico)} · {exercicio.get('tipo_exercicio', 'conceito')}",
                        "pontuacao": pontuacao,
                    })

    if escopo in {"todos", "oficina"}:
        for chave_topico, topico in catalogo.items():
            if topico_id is not None and chave_topico != topico_id:
                continue
            if chave_topico not in liberados:
                continue
            for desafio in construir_desafios(catalogo, chave_topico, progressos=progressos):
                texto = " ".join(str(desafio.get(campo, "")) for campo in (
                    "id", "objetivo", "classe_defeito", "formato",
                    "codigo_defeituoso", "explicacao",
                ))
                pontuacao = _pontuar(consulta, texto)
                if pontuacao >= 0.34:
                    resultados.append({
                        "tipo": "oficina", "id": desafio["id"],
                        "topico_id": chave_topico,
                        "titulo": str(desafio.get("objetivo") or desafio["id"]),
                        "resumo": f"{topico.get('assunto', topico_id)} · "
                                  f"{desafio.get('classe_defeito')} · {desafio.get('formato')}",
                        "pontuacao": pontuacao,
                    })

    if escopo in {"todos", "erros"} and topico_id is None:
        for nome, erro in TAXONOMIA_ERROS.items():
            texto = " ".join([
                nome, str(erro.get("nome", "")), str(erro.get("significado", "")),
                " ".join(erro.get("causas", [])), str(erro.get("primeiro_passo", "")),
            ])
            pontuacao = _pontuar(consulta, texto)
            if pontuacao >= 0.34:
                resultados.append({
                    "tipo": "erro", "id": nome, "topico_id": None,
                    "titulo": str(erro.get("nome") or nome),
                    "resumo": str(erro.get("significado") or ""),
                    "pontuacao": pontuacao,
                })

    resultados.sort(key=lambda item: (-item["pontuacao"], item["tipo"], item["id"]))
    return tuple(resultados[:limite])


def carregar_preferencias(caminho):
    padrao = {
        "schema_version": 1, "favoritos": [], "historico": [], "buscas": []
    }
    try:
        dados = ler_json(caminho)
    except (OSError, UnicodeDecodeError, ValueError):
        return padrao
    if not isinstance(dados, dict) or dados.get("schema_version") != 1:
        return padrao
    favoritos = dados.get("favoritos")
    historico = dados.get("historico")
    buscas = dados.get("buscas")
    favoritos = favoritos if isinstance(favoritos, list) else []
    historico = historico if isinstance(historico, list) else []
    buscas = buscas if isinstance(buscas, list) else []
    return {
        "schema_version": 1,
        "favoritos": list(dict.fromkeys(
            item for item in favoritos
            if isinstance(item, str) and item
        ))[:100],
        "historico": [
            item for item in historico
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        ][-20:],
        "buscas": [
            item for item in buscas
            if isinstance(item, str) and item
        ][-10:],
    }


def alternar_favorito(caminho, recurso_id):
    if not isinstance(recurso_id, str) or not recurso_id.strip():
        raise ValueError("recurso_id não pode ficar vazio.")
    dados = carregar_preferencias(caminho)
    favoritos = dados["favoritos"]
    if recurso_id in favoritos:
        favoritos.remove(recurso_id)
        ativo = False
    else:
        favoritos.append(recurso_id)
        ativo = True
    salvar_json_atomico(caminho, dados)
    return ativo


def registrar_acesso(caminho, recurso, consulta=None):
    if not isinstance(recurso, dict) or not isinstance(recurso.get("id"), str):
        raise ValueError("recurso precisa ter um id textual.")
    dados = carregar_preferencias(caminho)
    registro = {
        "id": recurso["id"],
        "tipo": str(recurso.get("tipo", "topico")),
        "topico_id": recurso.get("topico_id"),
    }
    dados["historico"] = [
        item for item in dados["historico"] if item["id"] != registro["id"]
    ] + [registro]
    dados["historico"] = dados["historico"][-20:]
    if isinstance(consulta, str) and consulta.strip():
        dados["buscas"] = [
            item for item in dados["buscas"] if item != consulta.strip()
        ] + [consulta.strip()]
        dados["buscas"] = dados["buscas"][-10:]
    salvar_json_atomico(caminho, dados)
    return dados
