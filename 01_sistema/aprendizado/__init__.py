"""Nucleo de dominio e persistencia do sistema de aprendizagem do Zoro."""
from .modelo import (
    CriterioDominio,
    EstadoTopico,
    EvidenciaAprendizado,
    ProgressoTopico,
    registrar_evidencia,
)
from .avaliador import ResultadoAvaliacao, avaliar_tentativa
from .repositorio import (
    DadosAprendizadoInvalidos,
    RepositorioAprendizado,
    migrar_dados_legados,
)

__all__ = [
    "CriterioDominio",
    "DadosAprendizadoInvalidos",
    "EstadoTopico",
    "EvidenciaAprendizado",
    "ResultadoAvaliacao",
    "avaliar_tentativa",
    "ProgressoTopico",
    "RepositorioAprendizado",
    "migrar_dados_legados",
    "registrar_evidencia",
]
