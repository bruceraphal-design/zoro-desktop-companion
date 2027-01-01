"""Modelo puro de dominio para o progresso de aprendizagem do Zoro.

Este modulo nao acessa arquivos, interface grafica, rede ou provedores de IA.
As regras de persistencia e integracao serao adicionadas em subetapas posteriores.
"""
from dataclasses import dataclass, replace
from datetime import date, datetime
from enum import Enum
from typing import Tuple


class EstadoTopico(str, Enum):
    """Estado principal do estudo; revisao e dificuldade sao sinais derivados."""

    NAO_INICIADO = "nao_iniciado"
    ESTUDANDO = "estudando"
    ESTUDADO = "estudado"
    PRATICANDO = "praticando"
    DOMINADO = "dominado"


class TransicaoAprendizadoInvalida(ValueError):
    """Operacao incompatível com o estado atual do topico."""


@dataclass(frozen=True)
class CriterioDominio:
    """Limiares configuraveis para reconhecer dominio por evidencias independentes."""

    minimo_evidencias: int = 5
    aproveitamento_minimo_percentual: int = 80
    minimo_questoes_distintas: int = 3
    minimo_dias_distintos: int = 2

    def __post_init__(self):
        if isinstance(self.minimo_evidencias, bool) or not isinstance(self.minimo_evidencias, int) or self.minimo_evidencias < 1:
            raise ValueError("minimo_evidencias deve ser inteiro maior que zero.")
        if isinstance(self.aproveitamento_minimo_percentual, bool) or not isinstance(self.aproveitamento_minimo_percentual, int) or not 1 <= self.aproveitamento_minimo_percentual <= 100:
            raise ValueError("aproveitamento_minimo_percentual deve ser inteiro entre 1 e 100.")
        if isinstance(self.minimo_questoes_distintas, bool) or not isinstance(self.minimo_questoes_distintas, int) or self.minimo_questoes_distintas < 1:
            raise ValueError("minimo_questoes_distintas deve ser inteiro maior que zero.")
        if isinstance(self.minimo_dias_distintos, bool) or not isinstance(self.minimo_dias_distintos, int) or self.minimo_dias_distintos < 1:
            raise ValueError("minimo_dias_distintos deve ser inteiro maior que zero.")


@dataclass(frozen=True)
class EvidenciaAprendizado:
    """Uma tentativa avaliada; sessao_id identifica uma execucao do aplicativo.

    A sessao nao substitui o espaçamento entre dias exigido para dominio.
    """

    topico_id: str
    questao_id: str
    habilidade_id: str
    correta: bool
    data: date
    sessao_id: str
    resposta_revelada: bool = False
    dica_forte: bool = False
    revisao: bool = False
    avaliacao_guiada: bool = False

    def __post_init__(self):
        for campo in ("topico_id", "questao_id", "habilidade_id", "sessao_id"):
            valor = getattr(self, campo)
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(f"{campo} deve ser um texto nao vazio.")
        if not isinstance(self.correta, bool):
            raise TypeError("correta deve ser bool.")
        if not isinstance(self.data, date) or isinstance(self.data, datetime):
            raise TypeError("data deve ser datetime.date, sem horario.")
        for campo in ("resposta_revelada", "dica_forte", "revisao", "avaliacao_guiada"):
            if not isinstance(getattr(self, campo), bool):
                raise TypeError(f"{campo} deve ser bool.")

    @property
    def independente(self):
        """Somente respostas sem revelacao ou dica forte contam para dominio."""
        return not self.resposta_revelada and not self.dica_forte and not self.avaliacao_guiada


@dataclass(frozen=True)
class ProgressoTopico:
    """Estado e historico imutavel de um unico topico."""

    topico_id: str
    estado: EstadoTopico = EstadoTopico.NAO_INICIADO
    evidencias: Tuple[EvidenciaAprendizado, ...] = ()
    inicio_ciclo_dominio: int = 0

    def __post_init__(self):
        if not isinstance(self.topico_id, str) or not self.topico_id.strip():
            raise ValueError("topico_id deve ser um texto nao vazio.")
        if not isinstance(self.estado, EstadoTopico):
            raise TypeError("estado deve ser EstadoTopico.")
        if not isinstance(self.evidencias, tuple):
            raise TypeError("evidencias deve ser uma tupla imutavel.")
        if any(not isinstance(item, EvidenciaAprendizado) for item in self.evidencias):
            raise TypeError("todas as evidencias devem ser EvidenciaAprendizado.")
        if any(item.topico_id != self.topico_id for item in self.evidencias):
            raise ValueError("a evidencia pertence a outro topico.")
        if isinstance(self.inicio_ciclo_dominio, bool) or not isinstance(self.inicio_ciclo_dominio, int):
            raise TypeError("inicio_ciclo_dominio deve ser inteiro.")
        if not 0 <= self.inicio_ciclo_dominio <= len(self.evidencias):
            raise ValueError("inicio_ciclo_dominio fora do historico de evidencias.")


CRITERIO_DOMINIO_PADRAO = CriterioDominio()


def evidencias_independentes(evidencias):
    """Filtra evidencias elegiveis; tentativas assistidas ficam no historico."""
    return tuple(item for item in evidencias if item.independente)


def criterio_dominio_atingido(evidencias, criterio=CRITERIO_DOMINIO_PADRAO):
    """Avalia dominio sem usar tentativas assistidas ou repeticoes de uma so questao."""
    validas = evidencias_independentes(evidencias)
    total = len(validas)
    if total < criterio.minimo_evidencias:
        return False

    corretas = sum(1 for item in validas if item.correta)
    if corretas * 100 < total * criterio.aproveitamento_minimo_percentual:
        return False

    evidencias_corretas = tuple(item for item in validas if item.correta)
    questoes = {item.questao_id for item in evidencias_corretas}
    if len(questoes) < criterio.minimo_questoes_distintas:
        return False

    dias = {item.data for item in evidencias_corretas}
    return len(dias) >= criterio.minimo_dias_distintos


def abrir_topico(progresso):
    """Registra que o conteudo foi aberto, sem declarar estudo ou dominio."""
    if not isinstance(progresso, ProgressoTopico):
        raise TypeError("progresso deve ser ProgressoTopico.")
    if progresso.estado == EstadoTopico.NAO_INICIADO:
        return replace(progresso, estado=EstadoTopico.ESTUDANDO)
    return progresso


def marcar_estudado(progresso):
    """Marca leitura concluida; nunca transforma leitura em dominio."""
    if not isinstance(progresso, ProgressoTopico):
        raise TypeError("progresso deve ser ProgressoTopico.")
    if progresso.estado == EstadoTopico.ESTUDANDO:
        return replace(progresso, estado=EstadoTopico.ESTUDADO)
    if progresso.estado == EstadoTopico.ESTUDADO:
        return progresso
    if progresso.estado in (EstadoTopico.PRATICANDO, EstadoTopico.DOMINADO):
        return progresso
    raise TransicaoAprendizadoInvalida(
        "abra o topico antes de marca-lo como estudado."
    )


def registrar_evidencia(
    progresso,
    evidencia,
    criterio=CRITERIO_DOMINIO_PADRAO,
):
    """Acrescenta uma tentativa e recalcula o estado sem apagar historico."""
    if not isinstance(progresso, ProgressoTopico):
        raise TypeError("progresso deve ser ProgressoTopico.")
    if not isinstance(evidencia, EvidenciaAprendizado):
        raise TypeError("evidencia deve ser EvidenciaAprendizado.")
    if evidencia.topico_id != progresso.topico_id:
        raise ValueError("a evidencia pertence a outro topico.")

    historico = progresso.evidencias + (evidencia,)

    # Uma revisao errada retira o dominio e inicia um novo ciclo de comprovacao.
    if (
        progresso.estado == EstadoTopico.DOMINADO
        and evidencia.revisao
        and evidencia.independente
        and not evidencia.correta
    ):
        return replace(
            progresso,
            estado=EstadoTopico.PRATICANDO,
            evidencias=historico,
            inicio_ciclo_dominio=len(historico),
        )

    ciclo_atual = historico[progresso.inicio_ciclo_dominio:]
    if criterio_dominio_atingido(ciclo_atual, criterio):
        novo_estado = EstadoTopico.DOMINADO
    else:
        novo_estado = EstadoTopico.PRATICANDO

    return replace(
        progresso,
        estado=novo_estado,
        evidencias=historico,
    )
