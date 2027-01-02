"""Nucleo de dominio e persistencia do sistema de aprendizagem do Zoro."""
from .modelo import (
    CriterioDominio,
    CriterioDificuldade,
    EstadoTopico,
    EvidenciaAprendizado,
    ProgressoTopico,
    registrar_evidencia,
    revisao_vencida,
    habilidades_com_dificuldade,
)
from .avaliador import ResultadoAvaliacao, avaliar_tentativa
from .servico import ServicoAprendizado
from .recomendador import (
    CatalogoAprendizadoInvalido,
    ResultadoRecomendacao,
    recomendar_topicos,
    validar_catalogo,
)
from .repositorio import (
    DadosAprendizadoInvalidos,
    RepositorioAprendizado,
    migrar_dados_legados,
)

__all__ = [
    "CriterioDominio",
    "CatalogoAprendizadoInvalido",
    "ResultadoRecomendacao",
    "CriterioDificuldade",
    "DadosAprendizadoInvalidos",
    "EstadoTopico",
    "EvidenciaAprendizado",
    "ResultadoAvaliacao",
    "ServicoAprendizado",
    "avaliar_tentativa",
    "ProgressoTopico",
    "RepositorioAprendizado",
    "migrar_dados_legados",
    "registrar_evidencia",
    "recomendar_topicos",
    "validar_catalogo",
    "revisao_vencida",
    "habilidades_com_dificuldade",
]
