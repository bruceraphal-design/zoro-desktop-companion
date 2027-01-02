"""Agente 2: ensina somente conteudo liberado para o nivel atual."""
from pathlib import Path
import importlib
import sys

try:
    from ..base import carregar_comandos, buscar_comando, nivel_atual, pode_mostrar, contexto_aprendizado, consultar_erro_python
except ImportError:
    raiz = Path(__file__).resolve().parents[3]
    if str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    _base = importlib.import_module("01_sistema.agentes.base")
    carregar_comandos = _base.carregar_comandos
    buscar_comando = _base.buscar_comando
    nivel_atual = _base.nivel_atual
    pode_mostrar = _base.pode_mostrar
    contexto_aprendizado = _base.contexto_aprendizado
    consultar_erro_python = _base.consultar_erro_python

def buscar(termo):
    return buscar_comando(termo)


def responder(pergunta, nivel=None):
    erro = consultar_erro_python(pergunta)
    if erro:
        return (
            f"Agente 2 Professor — {erro['nome']}: {erro['significado']} "
            f"Causas comuns: {'; '.join(erro['causas'])} "
            f"Primeiro passo: {erro['primeiro_passo']}"
        )
    nome, comando = buscar(pergunta)
    if not comando:
        return "Agente 2 Professor: nao encontrei esse assunto no manual."

    nivel_usuario = nivel_atual() if nivel is None else nivel
    if not pode_mostrar(comando, nivel_usuario):
        return (
            f"Agente 2 Professor: {nome} e nivel "
            f"{comando.get('nivel', 1)}, voce esta no nivel {nivel_usuario}. Ainda nao."
        )

    contexto = contexto_aprendizado()
    return (
        f"Agente 2 Professor - {nome}:\n"
        f"Serve: {comando.get('serve', '')}\n"
        f"Como: {comando.get('como', '')}\n"
        f"Exemplo: {comando.get('exemplo', '')}"
        + (f"\nContexto de aprendizagem: {contexto}" if contexto else "")
    )
