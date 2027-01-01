"""Agente 5: escolhe qual agente deve tratar cada solicitacao."""
from importlib import import_module
import unicodedata

from ..base import buscar_comando, nivel_atual, pode_mostrar


def _normalizar(texto):
    texto = "".join(
        caractere
        for caractere in unicodedata.normalize("NFKD", str(texto).casefold())
        if not unicodedata.combining(caractere)
    )
    return texto


def selecionar_agente(pergunta):
    texto = _normalizar(pergunta)
    if any(palavra in texto for palavra in ("corrigir", "corrige", "erro", "bug", "sintaxe")):
        return "corretor"
    if any(palavra in texto for palavra in ("memoria", "progresso", "meu nivel", "nivel atual")):
        return "memoria"
    if any(palavra in texto for palavra in ("animacao", "emocao", "boneco", "movimento")):
        return "boneco"
    return "professor"


def processar(pergunta, codigo=None):
    if codigo is not None:
        corretor = import_module("01_sistema.agentes.agente1_corretor.agente1")
        return {"agente": "corretor", "resposta": corretor.analisar_codigo(codigo)}

    agente = selecionar_agente(pergunta)
    if agente == "corretor":
        modulo = import_module("01_sistema.agentes.agente1_corretor.agente1")
        resposta = modulo.responder(pergunta)
    elif agente == "memoria":
        modulo = import_module("01_sistema.agentes.agente4_memoria.agente4")
        resposta = modulo.responder()
    elif agente == "boneco":
        resposta = (
            "A interface e as animações são controladas "
            "pelo módulo visual. Clique duas vezes no Zoro para abrir o menu."
        )
    else:
        modulo = import_module("01_sistema.agentes.agente2_professor.agente2")
        nome, comando = buscar_comando(pergunta)
        if comando and not pode_mostrar(comando, nivel_atual()):
            resposta = (
                f"Agente 2 Professor: {nome} esta no nivel "
                f"{comando.get('nivel', 1)}. Nivel atual: {nivel_atual()}."
            )
        else:
            resposta = modulo.responder(pergunta, nivel_atual())

    return {"agente": agente, "resposta": resposta}


def responder(pergunta):
    return processar(pergunta)["resposta"]
