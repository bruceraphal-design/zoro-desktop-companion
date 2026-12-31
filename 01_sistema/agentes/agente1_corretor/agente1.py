"""Agente 1: identifica erros comuns documentados no manual."""
from pathlib import Path
import importlib
import sys

try:
    from ..base import carregar_comandos, buscar_comando, nivel_atual, pode_mostrar
except ImportError:
    raiz = Path(__file__).resolve().parents[3]
    if str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    _base = importlib.import_module("01_sistema.agentes.base")
    carregar_comandos = _base.carregar_comandos
    buscar_comando = _base.buscar_comando
    nivel_atual = _base.nivel_atual
    pode_mostrar = _base.pode_mostrar

def buscar(termo):
    return buscar_comando(termo)


def responder(pergunta):
    nome, comando = buscar(pergunta)
    if not comando:
        return "Agente 1 Corretor: nao encontrei esse assunto no manual."
    erro = comando.get("erro_comum", "O manual ainda nao registra um erro comum.")
    return f"Agente 1 Corretor: erro comum de {nome} -> {erro}"

def analisar_codigo(codigo):
    """Verifica sintaxe sem executar o codigo enviado."""
    if not isinstance(codigo, str) or not codigo.strip():
        return "Agente 1 Corretor: envie um trecho de codigo para analisar."
    try:
        compile(codigo, "<codigo_do_usuario>", "exec")
    except SyntaxError as erro:
        linha = erro.lineno or "desconhecida"
        return (
            f"Agente 1 Corretor: encontrei um erro de sintaxe na linha {linha}: "
            f"{erro.msg}. Revise a linha indicada e a indentacao."
        )
    return (
        "Agente 1 Corretor: a sintaxe esta valida. "
        "Isso nao garante que a logica esteja correta; preciso analisar o comportamento."
    )
