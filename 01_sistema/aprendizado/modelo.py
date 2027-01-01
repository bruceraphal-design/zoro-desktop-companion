"""Modelo puro de dominio para o progresso de aprendizagem do Zoro.

Este modulo nao acessa arquivos, interface grafica, rede ou provedores de IA.
"""
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Tuple


class EstadoTopico(str, Enum):
    """Estado principal; revisao e dificuldade sao sinais derivados."""

    NAO_INICIADO = "nao_iniciado"
    ESTUDANDO = "estudando"
    ESTUDADO = "estudado"
    PRATICANDO = "praticando"
    DOMINADO = "dominado"


class TransicaoAprendizadoInvalida(ValueError):
    """Operacao incompativel com o estado atual do topico."""


@dataclass(frozen=True)
class CriterioDominio:
    """Limiares configuraveis para reconhecer dominio por evidencias independentes."""

    minimo_evidencias: int = 5
    aproveitamento_minimo_percentual: int = 80
    minimo_questoes_distintas: int = 3
    minimo_dias_distintos: int = 2
    # Aproveitamento e medido nas evidencias independentes recentes: erros
    # do comeco do aprendizado nao podem exigir dezenas de acertos depois
    # que o aluno ja domina o assunto.
    janela_evidencias: int = 10
    # Dominio exige programar: pelo menos 2 questoes distintas de codigo
    # escrito e executado de verdade (Oficina pratica, que roda testes),
    # corretas e independentes. Exercicio codigo do avaliador compara ASTs
    # sem executar e nao conta aqui. Resposta curta repetida nao basta.
    minimo_evidencias_codigo: int = 2

    def __post_init__(self):
        limites = (
            ("minimo_evidencias", self.minimo_evidencias, 1, None),
            ("aproveitamento_minimo_percentual", self.aproveitamento_minimo_percentual, 1, 100),
            ("minimo_questoes_distintas", self.minimo_questoes_distintas, 1, None),
            ("minimo_dias_distintos", self.minimo_dias_distintos, 1, None),
            ("janela_evidencias", self.janela_evidencias, 1, None),
            ("minimo_evidencias_codigo", self.minimo_evidencias_codigo, 0, None),
        )
        for nome, valor, minimo, maximo in limites:
            if isinstance(valor, bool) or not isinstance(valor, int):
                raise ValueError(f"{nome} deve ser inteiro.")
            if valor < minimo or (maximo is not None and valor > maximo):
                raise ValueError(f"{nome} fora do limite permitido.")
        if self.janela_evidencias < self.minimo_evidencias:
            raise ValueError("janela_evidencias nao pode ser menor que minimo_evidencias.")


@dataclass(frozen=True)
class CriterioDificuldade:
    """Regra para sinalizar erros recorrentes recentes por habilidade."""

    minimo_erros: int = 2
    janela_evidencias: int = 5

    def __post_init__(self):
        for nome, valor in (
            ("minimo_erros", self.minimo_erros),
            ("janela_evidencias", self.janela_evidencias),
        ):
            if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
                raise ValueError(f"{nome} deve ser inteiro maior que zero.")
        if self.minimo_erros > self.janela_evidencias:
            raise ValueError("minimo_erros nao pode superar a janela de evidencias.")


@dataclass(frozen=True)
class EvidenciaAprendizado:
    """Uma tentativa; sessao_id identifica uma execucao do aplicativo."""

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
    transferencia: bool = False
    quase: bool = False
    codigo_executado: bool = False

    def __post_init__(self):
        for campo in ("topico_id", "questao_id", "habilidade_id", "sessao_id"):
            valor = getattr(self, campo)
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(f"{campo} deve ser um texto nao vazio.")
            # " q1 " e "q1" sao a mesma questao; espacos nao criam identidade nova.
            object.__setattr__(self, campo, valor.strip())
        if not isinstance(self.correta, bool):
            raise TypeError("correta deve ser bool.")
        if not isinstance(self.data, date) or isinstance(self.data, datetime):
            raise TypeError("data deve ser datetime.date, sem horario.")
        for campo in ("resposta_revelada", "dica_forte", "revisao", "avaliacao_guiada", "transferencia", "quase", "codigo_executado"):
            if not isinstance(getattr(self, campo), bool):
                raise TypeError(f"{campo} deve ser bool.")
        if self.quase and self.correta:
            raise ValueError("evidencia quase nao pode ser correta.")

    @property
    def independente(self):
        """Tentativas assistidas ficam no historico, mas nao contam para dominio."""
        return not self.resposta_revelada and not self.dica_forte and not self.avaliacao_guiada and not self.quase


@dataclass(frozen=True)
class ProgressoTopico:
    """Estado e historico imutavel de um unico topico."""

    topico_id: str
    estado: EstadoTopico = EstadoTopico.NAO_INICIADO
    evidencias: Tuple[EvidenciaAprendizado, ...] = ()
    inicio_ciclo_dominio: int = 0
    proxima_revisao: date = None
    indice_intervalo_revisao: int = 0
    estabilidade_dias: float = 1.0
    dificuldade_revisao: float = 0.3

    def __post_init__(self):
        if not isinstance(self.topico_id, str) or not self.topico_id.strip():
            raise ValueError("topico_id deve ser um texto nao vazio.")
        object.__setattr__(self, "topico_id", self.topico_id.strip())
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
        if self.proxima_revisao is not None and (
            not isinstance(self.proxima_revisao, date) or isinstance(self.proxima_revisao, datetime)
        ):
            raise TypeError("proxima_revisao deve ser datetime.date ou None.")
        if not isinstance(self.estabilidade_dias, (int, float)) or isinstance(self.estabilidade_dias, bool) or not 1 <= self.estabilidade_dias <= 60:
            raise ValueError("estabilidade_dias deve estar entre 1 e 60.")
        if not isinstance(self.dificuldade_revisao, (int, float)) or isinstance(self.dificuldade_revisao, bool) or not 0 <= self.dificuldade_revisao <= 1:
            raise ValueError("dificuldade_revisao deve estar entre 0 e 1.")
        if (
            isinstance(self.indice_intervalo_revisao, bool)
            or not isinstance(self.indice_intervalo_revisao, int)
            or not 0 <= self.indice_intervalo_revisao <= 3
        ):
            raise ValueError("indice_intervalo_revisao deve ser inteiro entre 0 e 3.")


CRITERIO_DOMINIO_PADRAO = CriterioDominio()
# Topicos sem pratica executavel segura (analise de simulacao na Oficina):
# criterio a parte, sem exigencia de codigo executado.
TOPICOS_SEM_CODIGO_EXECUTAVEL = frozenset({"git_github", "venv_pip", "tkinter"})
CRITERIO_DIFICULDADE_PADRAO = CriterioDificuldade()
INTERVALOS_REVISAO_DIAS = (1, 3, 7, 14)


def evidencias_independentes(evidencias):
    """Filtra evidencias elegiveis; tentativas assistidas ficam no historico."""
    return tuple(item for item in evidencias if item.independente)


def criterio_dominio_atingido(evidencias, criterio=CRITERIO_DOMINIO_PADRAO):
    """Avalia dominio sem usar tentativas assistidas ou repeticoes de uma so questao."""
    validas = evidencias_independentes(evidencias)[-criterio.janela_evidencias:]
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
    if len(dias) < criterio.minimo_dias_distintos:
        return False
    topico_id = evidencias_corretas[0].topico_id if evidencias_corretas else None
    if topico_id in TOPICOS_SEM_CODIGO_EXECUTAVEL:
        return True
    # Codigo conta no ciclo inteiro (nao so na janela): programar certo uma
    # vez nao some porque depois vieram respostas curtas.
    questoes_codigo = {
        item.questao_id
        for item in evidencias_independentes(evidencias)
        if item.correta and item.codigo_executado
    }
    return len(questoes_codigo) >= criterio.minimo_evidencias_codigo


def revisao_vencida(progresso, hoje):
    """Retorna sinal derivado; nao altera o estado principal do topico."""
    if not isinstance(progresso, ProgressoTopico):
        raise TypeError("progresso deve ser ProgressoTopico.")
    if not isinstance(hoje, date) or isinstance(hoje, datetime):
        raise TypeError("hoje deve ser datetime.date.")
    return (
        progresso.estado == EstadoTopico.DOMINADO
        and progresso.proxima_revisao is not None
        and hoje >= progresso.proxima_revisao
    )


def habilidades_com_dificuldade(
    evidencias, criterio=CRITERIO_DIFICULDADE_PADRAO
):
    """Habilidades com erros independentes repetidos na janela mais recente."""
    recentes = evidencias_independentes(evidencias)[-criterio.janela_evidencias:]
    erros_por_habilidade = {}
    for item in recentes:
        if not item.correta:
            erros_por_habilidade[item.habilidade_id] = (
                erros_por_habilidade.get(item.habilidade_id, 0) + 1
            )
    return tuple(sorted(
        habilidade
        for habilidade, total in erros_por_habilidade.items()
        if total >= criterio.minimo_erros
    ))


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
    raise TransicaoAprendizadoInvalida("abra o topico antes de marca-lo como estudado.")


def registrar_evidencia(progresso, evidencia, criterio=CRITERIO_DOMINIO_PADRAO):
    """Registra tentativa, agenda revisoes e preserva o historico."""
    if not isinstance(progresso, ProgressoTopico):
        raise TypeError("progresso deve ser ProgressoTopico.")
    if not isinstance(evidencia, EvidenciaAprendizado):
        raise TypeError("evidencia deve ser EvidenciaAprendizado.")
    if evidencia.topico_id != progresso.topico_id:
        raise ValueError("a evidencia pertence a outro topico.")

    historico = progresso.evidencias + (evidencia,)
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
            proxima_revisao=None,
            indice_intervalo_revisao=0,
            estabilidade_dias=max(1.0, progresso.estabilidade_dias * 0.5),
            dificuldade_revisao=min(1.0, progresso.dificuldade_revisao + 0.12),
        )

    # Revisao adaptativa leve: atraso e estabilidade influenciam o proximo intervalo.
    # Acerto antecipado (antes de vencer) fica no historico, mas nao avanca a
    # agenda: repetir no mesmo dia nao pode empurrar a revisao para longe.
    if progresso.estado == EstadoTopico.DOMINADO:
        vencida = (
            progresso.proxima_revisao is None
            or evidencia.data >= progresso.proxima_revisao
        )
        if evidencia.revisao and evidencia.independente and evidencia.correta and vencida:
            atraso = max(0, (evidencia.data - (progresso.proxima_revisao or evidencia.data)).days)
            intervalo_base = INTERVALOS_REVISAO_DIAS[min(progresso.indice_intervalo_revisao + 1, 3)]
            fator_dificuldade = 1.15 - (progresso.dificuldade_revisao * 0.5)
            intervalo = min(60, max(1, round(max(progresso.estabilidade_dias, intervalo_base) * (1 + min(atraso, 14) / 28) * fator_dificuldade)))
            estabilidade = float(intervalo)
            dificuldade = progresso.dificuldade_revisao + (0.3 - progresso.dificuldade_revisao) * 0.1
            indice = min(progresso.indice_intervalo_revisao + 1, 3)
            return replace(
                progresso,
                evidencias=historico,
                proxima_revisao=evidencia.data + timedelta(days=intervalo),
                indice_intervalo_revisao=indice,
                estabilidade_dias=estabilidade,
                dificuldade_revisao=dificuldade,
            )
        return replace(progresso, evidencias=historico)

    ciclo_atual = historico[progresso.inicio_ciclo_dominio:]
    if criterio_dominio_atingido(ciclo_atual, criterio):
        return replace(
            progresso,
            estado=EstadoTopico.DOMINADO,
            evidencias=historico,
            proxima_revisao=evidencia.data + timedelta(days=INTERVALOS_REVISAO_DIAS[0]),
            indice_intervalo_revisao=0,
            estabilidade_dias=max(1.0, progresso.estabilidade_dias),
        )
    dificuldade = progresso.dificuldade_revisao
    if evidencia.independente:
        dificuldade = (
            min(1.0, dificuldade + 0.08)
            if not evidencia.correta
            else max(0.0, dificuldade + (0.3 - dificuldade) * 0.05)
        )
    return replace(
        progresso,
        estado=EstadoTopico.PRATICANDO,
        evidencias=historico,
        dificuldade_revisao=dificuldade,
    )
