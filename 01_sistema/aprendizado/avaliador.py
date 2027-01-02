"""Avaliacao deterministica de tentativas a partir do catalogo local.

Questoes conceituais abertas seguem avaliacao guiada e nunca contam como
evidencia independente. Nenhum codigo fornecido pelo aluno e executado.
"""
import ast
from difflib import SequenceMatcher
import re
import unicodedata
from contextlib import nullcontext
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Optional

from .modelo import (
    EvidenciaAprendizado,
    ProgressoTopico,
    registrar_evidencia,
)


@dataclass(frozen=True)
class ResultadoAvaliacao:
    """Resultado da tentativa e feedback didatico associado."""

    status: str
    correta: bool
    assistida: bool
    explicacao: str
    resposta_esperada: Optional[str]
    progresso: ProgressoTopico


def _normalizar_texto(valor):
    """Normaliza caixa, acentos e espacos sem procurar texto dentro da resposta."""
    texto = unicodedata.normalize("NFKD", str(valor))
    texto = "".join(caractere for caractere in texto if not unicodedata.combining(caractere))
    return " ".join(texto.casefold().split())


def _numero(valor):
    texto = str(valor).strip().replace("R$", "").strip()
    # Formato pt-BR com milhar e decimal: 1.234,56 vale 1234.56.
    if re.fullmatch(r"[+-]?\d{1,3}(?:\.\d{3})+,\d+", texto):
        texto = texto.replace(".", "").replace(",", ".")
        return Decimal(texto)
    if not re.fullmatch(r"[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)", texto):
        raise InvalidOperation
    return Decimal(texto.replace(",", "."))


def _resposta_correta(tipo, resposta, esperada, tolerancia, respostas_aceitas=()):
    if tipo == "texto":
        aceitas = (esperada,) + tuple(respostas_aceitas)
        resposta_normalizada = _normalizar_texto(resposta)
        return any(
            resposta_normalizada == _normalizar_texto(item)
            for item in aceitas
        )
    if tipo == "numero":
        try:
            return abs(_numero(resposta) - _numero(esperada)) <= tolerancia
        except (InvalidOperation, TypeError, ValueError):
            return False
    if tipo == "codigo":
        try:
            aluno = ast.parse(str(resposta))
            gabarito = ast.parse(str(esperada))
        except (SyntaxError, ValueError, TypeError):
            return False
        return ast.dump(aluno, include_attributes=False) == ast.dump(
            gabarito, include_attributes=False
        )
    if tipo == "saida":
        return _linhas_saida(resposta) == _linhas_saida(esperada)
    return _normalizar_texto(resposta) == _normalizar_texto(esperada)


def _linhas_saida(valor):
    """Saida como aparece na tela: sem aspas em volta e sem espacos extras."""
    linhas = []
    for linha in str(valor).strip().splitlines():
        limpa = " ".join(linha.strip().strip("\"'").split())
        if limpa:
            linhas.append(limpa)
    return linhas


def _resposta_quase_correta(tipo, resposta, questao, tolerancia):
    """Sinaliza proximidade sem transformar quase-acerto em evidencia correta."""
    esperada = questao["resposta_esperada"]
    if tipo == "numero":
        try:
            diferenca = abs(_numero(resposta) - _numero(esperada))
            return tolerancia < diferenca <= tolerancia * 5
        except (InvalidOperation, TypeError, ValueError):
            return False
    if tipo == "saida":
        # Diferenca so de caixa/acento e quase; a forma exata continua exigida.
        aluno = [_normalizar_texto(linha) for linha in _linhas_saida(resposta)]
        gabarito = [_normalizar_texto(linha) for linha in _linhas_saida(esperada)]
        return bool(aluno) and aluno == gabarito
    if tipo == "texto":
        aluno = _normalizar_texto(resposta)
        if not aluno:
            return False
        alvos = (esperada,) + tuple(questao.get("respostas_aceitas") or ())
        for item in alvos:
            alvo = _normalizar_texto(item)
            if alvo and len(aluno) <= len(alvo) + 2 and \
                    SequenceMatcher(None, aluno, alvo).ratio() >= 0.90:
                return True
        return False
    if tipo == "codigo":
        try:
            aluno = ast.dump(ast.parse(str(resposta)))
            gabarito = ast.dump(ast.parse(str(esperada)))
        except (SyntaxError, ValueError, TypeError):
            return False
        return aluno != gabarito and \
            SequenceMatcher(None, aluno, gabarito).ratio() >= 0.90
    return False


def avaliar_tentativa(
    repositorio,
    topico_id,
    questao,
    resposta,
    sessao_id,
    data_tentativa,
    dica_forte=False,
    resposta_revelada=False,
    revisao=False,
    tipo_resposta=None,
    tolerancia_numerica=Decimal("0.01"),
    autoavaliacao=None,
    transferencia=False,
):
    """Avalia e persiste uma tentativa.

    questao deve conter id, habilidade, resposta_esperada e explicacao.
    tipo_resposta aceita texto, numero, codigo, saida ou guiada. A data e a
    sessao sao obrigatoriamente injetadas pelo chamador para testes previsiveis.
    """
    campos = ("id", "habilidade", "resposta_esperada", "explicacao")
    if not isinstance(questao, dict) or any(
        not isinstance(questao.get(campo), str) or not questao[campo].strip()
        for campo in campos
    ):
        raise ValueError("questao deve conter id, habilidade, resposta_esperada e explicacao.")
    if not isinstance(resposta, str):
        raise TypeError("resposta deve ser texto.")
    if not isinstance(topico_id, str) or not topico_id.strip():
        raise ValueError("topico_id deve ser texto nao vazio.")
    topico_id = topico_id.strip()
    if not isinstance(sessao_id, str) or not sessao_id.strip():
        raise ValueError("sessao_id deve ser texto nao vazio.")
    if not isinstance(data_tentativa, date) or hasattr(data_tentativa, "hour"):
        raise TypeError("data_tentativa deve ser datetime.date.")
    for nome, valor in (("dica_forte", dica_forte), ("resposta_revelada", resposta_revelada),
                        ("revisao", revisao), ("transferencia", transferencia)):
        if not isinstance(valor, bool):
            raise TypeError(f"{nome} deve ser bool.")
    if autoavaliacao is not None and not isinstance(autoavaliacao, bool):
        raise TypeError("autoavaliacao deve ser bool ou None.")
    try:
        tolerancia = Decimal(str(tolerancia_numerica))
    except (InvalidOperation, TypeError, ValueError) as erro:
        raise ValueError("tolerancia_numerica deve ser decimal nao negativo.") from erro
    if not tolerancia.is_finite() or tolerancia < 0:
        raise ValueError("tolerancia_numerica deve ser decimal nao negativo.")

    tipo_declarado = questao.get("tipo_resposta")
    if tipo_resposta is not None and tipo_declarado is not None \
            and tipo_resposta != tipo_declarado:
        # Nao rebaixar questao guiada a evidencia independente por parametro.
        raise ValueError("tipo_resposta diverge do tipo declarado na questao.")
    tipo = tipo_resposta or tipo_declarado or "texto"
    if tipo not in {"texto", "numero", "codigo", "saida", "guiada"}:
        raise ValueError("tipo_resposta deve ser texto, numero, codigo, saida ou guiada.")
    respostas_aceitas = questao.get("respostas_aceitas", [])
    if (
        not isinstance(respostas_aceitas, list)
        or any(not isinstance(item, str) or not item.strip() for item in respostas_aceitas)
        or (respostas_aceitas and tipo != "texto")
    ):
        raise ValueError("respostas_aceitas deve ser uma lista de textos nao vazios apenas em questoes texto.")

    trava = getattr(repositorio, "travado", None)
    with trava() if callable(trava) else nullcontext():
        progresso = repositorio.carregar_progresso(topico_id)
        questao_id = questao["id"].strip()

        def _contaminada(atributo):
            # Revelar/dica contamina a questao na sessao e no mesmo dia: fechar e
            # reabrir o aplicativo nao transforma memoria do gabarito em evidencia
            # independente. Em outro dia, lembrar passa a ser retencao de verdade.
            return any(
                item.questao_id == questao_id
                and (item.sessao_id == sessao_id.strip() or item.data == data_tentativa)
                and getattr(item, atributo)
                for item in progresso.evidencias
            )

        ja_revelada_na_sessao = _contaminada("resposta_revelada")
        ja_dica_na_sessao = _contaminada("dica_forte")
        ja_assistida_na_sessao = any(
            _contaminada(atributo)
            for atributo in ("resposta_revelada", "dica_forte", "avaliacao_guiada")
        )
        guiada = tipo == "guiada"
        assistida = bool(dica_forte or resposta_revelada or ja_assistida_na_sessao or guiada)

        if guiada:
            correta = bool(autoavaliacao) if autoavaliacao is not None else False
        else:
            correta = _resposta_correta(
                tipo, resposta, questao["resposta_esperada"], tolerancia,
                respostas_aceitas=respostas_aceitas,
            )

        quase = bool(not correta and _resposta_quase_correta(tipo, resposta, questao, tolerancia))
        evidencia = EvidenciaAprendizado(
            topico_id=topico_id,
            questao_id=questao["id"],
            habilidade_id=questao["habilidade"],
            correta=correta,
            data=data_tentativa,
            sessao_id=sessao_id,
            resposta_revelada=resposta_revelada or ja_revelada_na_sessao,
            dica_forte=dica_forte or ja_dica_na_sessao,
            revisao=revisao,
            avaliacao_guiada=guiada,
            transferencia=transferencia,
            quase=quase,
            # Questao codigo compara ASTs sem executar a resposta: nao
            # satisfaz o requisito de codigo executado (so a Oficina,
            # que roda testes de verdade, marca codigo_executado).
            codigo_executado=False,
        )
        novo_progresso = registrar_evidencia(progresso, evidencia)
        repositorio.salvar_progresso(novo_progresso)

    if guiada:
        status = "guiada"
    elif quase:
        # Quase por caixa/formato nao e ajuda: mostrar o detalhe primeiro.
        status = "quase"
    elif assistida:
        status = "assistida"
    elif correta:
        status = "correta"
    else:
        status = "incorreta"

    return ResultadoAvaliacao(
        status=status,
        correta=correta,
        assistida=assistida,
        explicacao=questao["explicacao"],
        resposta_esperada=(
            questao["resposta_esperada"]
            if resposta_revelada or ja_revelada_na_sessao
            else None
        ),
        progresso=novo_progresso,
    )
