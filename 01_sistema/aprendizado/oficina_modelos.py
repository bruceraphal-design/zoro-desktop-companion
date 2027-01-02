"""Registro dos modelos da Oficina de Consertos.

Dois modelos especificos por topico do catalogo, na ordem da trilha.
Os dados ficam nos modulos por trecho da trilha para nenhum arquivo
passar do limite de tamanho; aqui eles sao reunidos e conferidos.
"""
from .oficina_modelos_bibliotecas import MODELOS as _BIBLIOTECAS
from .oficina_modelos_colecoes import MODELOS as _COLECOES
from .oficina_modelos_comum import _casos  # noqa: F401  (reexportado)
from .oficina_modelos_controle import MODELOS as _CONTROLE
from .oficina_modelos_fundamentos import MODELOS as _FUNDAMENTOS
from .oficina_modelos_funcoes import MODELOS as _FUNCOES

_TODOS = _FUNDAMENTOS + _CONTROLE + _COLECOES + _FUNCOES + _BIBLIOTECAS


def _conferir_registro(modelos):
    ids = [modelo["id"] for modelo in modelos]
    habilidades = [modelo["habilidade_id"] for modelo in modelos]
    if len(set(ids)) != len(ids) or len(set(habilidades)) != len(habilidades):
        raise ValueError("modelo da oficina com id ou habilidade duplicado")
    return modelos


def _todos_modelos():
    """Todos os modelos, cada um com topico_id e habilidade_id proprios."""
    return list(_conferir_registro(_TODOS))


def _modelos(indice):
    modelos = _todos_modelos()
    return modelos[indice % len(modelos)]


def _modelos_do_topico(topico_id):
    return [modelo for modelo in _todos_modelos()
            if modelo["topico_id"] == topico_id]
