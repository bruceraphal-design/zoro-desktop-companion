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
        return "Não encontrei esse assunto no manual. Tente o nome do comando, por exemplo: erro comum de while."
    erro = comando.get("erro_comum", "O manual ainda não registra um erro comum.")
    return f"Erro comum de {comando.get('titulo', nome)}: {erro}"

def analisar_codigo(codigo):
    """Verifica sintaxe sem executar o codigo enviado."""
    if not isinstance(codigo, str) or not codigo.strip():
        return "Envie um trecho de código para analisar. Exemplo: corrigir codigo: print(oi)"
    try:
        compile(codigo, "<codigo_do_usuario>", "exec")
    except SyntaxError as erro:
        linha = erro.lineno or "desconhecida"
        return (
            f"Encontrei um erro de sintaxe na linha {linha}: "
            f"{erro.msg}. Revise a linha indicada e a indentação."
        )
    return (
        "A sintaxe está válida. "
        "Isso não garante que a lógica esteja correta; confira também o comportamento."
    )
