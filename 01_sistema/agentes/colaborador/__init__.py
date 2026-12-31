"""Agente Colaborador: comunicacao sob demanda entre OpenAI e Claude."""
from .servico import ColaboradorError, executar_colaboracao, formatar_relatorio

__all__ = ["ColaboradorError", "executar_colaboracao", "formatar_relatorio"]
