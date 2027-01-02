"""Ponte local entre a extensao do VS Code e o nucleo do Zoro.

Protocolo: uma linha JSON por pedido em stdin, uma linha JSON por resposta
em stdout. Sem rede, sem chave, sem internet: a extensao roda o processo
Python do proprio projeto e conversa por pipe.

A logica de aprendizagem NAO e duplicada aqui: tudo passa pelo
ServicoAprendizado e pela projecao montar_dados_painel, os mesmos do
programa principal. A resposta esperada dos exercicios nunca vai no
payload da aula; so aparece no fluxo guiado de comparar, depois de
registrada a revelacao (mesma regra da Sala de Estudos).
"""
import json
import sys
from pathlib import Path

from .aprendizado.painel import montar_dados_painel
from .aprendizado.servico import ServicoAprendizado
from .aulas_base import gerar_dicas, mensagem_feedback, texto_jornada, titulo_topico
from .caminhos import CaminhosProjeto


def criar_servico(raiz=None):
    caminhos = CaminhosProjeto(Path(raiz)) if raiz else CaminhosProjeto.do_projeto()
    manual = caminhos.localizar_manual()
    return ServicoAprendizado(
        manual / "comandos.json",
        caminhos.arquivo_progresso_aprendizado,
        legado_aulas_path=manual / "progresso_aulas.json",
        legado_memoria_path=manual / "memoria.json",
        legado_observador_path=manual / "observador.json",
    )


def _serializavel(valor):
    if isinstance(valor, dict):
        return {str(k): _serializavel(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_serializavel(v) for v in valor]
    if isinstance(valor, (set, frozenset)):
        return sorted(str(v) for v in valor)
    if hasattr(valor, "isoformat"):
        return valor.isoformat()
    return valor


def _questao(servico, topico_id, questao_id):
    for exercicio in servico.catalogo.get(topico_id, {}).get("exercicios", []):
        if exercicio.get("id") == questao_id:
            return exercicio
    raise ValueError("questao nao encontrada nesta aula.")


class PonteVsCode:
    """Despacha comandos do painel usando o servico central."""

    def __init__(self, servico):
        self.servico = servico

    # -- leituras ------------------------------------------------------
    def estado(self):
        painel = montar_dados_painel(self.servico)
        topicos = []
        for posicao, (topico_id, item) in enumerate(
                self._itens_ordenados(painel), start=1):
            topicos.append({**item, "posicao": posicao,
                            "titulo": titulo_topico(self.servico.catalogo, topico_id)})
        proximo = painel.get("proximo_topico")
        concluidas = painel["contagens"].get("dominado", 0)
        jornada = None
        if proximo:
            posicao = next(t["posicao"] for t in topicos if t["id"] == proximo["id"])
            jornada = texto_jornada(posicao, painel["total_topicos"],
                                    proximo["estado"], concluidas)
        return _serializavel({
            "nivel": painel["nivel"],
            "total_topicos": painel["total_topicos"],
            "dominados": painel["dominados"],
            "contagens": painel["contagens"],
            "constancia": painel["constancia"],
            "revisoes": painel["revisoes"],
            "dificuldades": painel["dificuldades"],
            "proximo_topico": proximo,
            "jornada": jornada,
            "topicos": topicos,
        })

    def _itens_ordenados(self, painel):
        # Ordem pedagogica do catalogo, com o item do painel de cada topico.
        por_id = {}
        for itens in painel["por_estado"].values():
            for item in itens:
                por_id[item["id"]] = item
        return [(tid, por_id[tid]) for tid in self.servico.catalogo if tid in por_id]

    def aula(self, topico_id=None):
        if not topico_id:
            proximo = montar_dados_painel(self.servico).get("proximo_topico")
            if not proximo:
                raise ValueError("nenhuma aula recomendada agora.")
            topico_id = proximo["id"]
        if topico_id not in self.servico.catalogo:
            raise ValueError("aula desconhecida.")
        self.servico.abrir(topico_id)  # PermissionError se bloqueada
        comando = self.servico.catalogo[topico_id]
        progresso = self.servico.carregar_progresso(topico_id)
        exercicios = [{
            "id": e.get("id"),
            "enunciado": e.get("enunciado", ""),
            "tipo_resposta": e.get("tipo_resposta", "texto"),
            "tipo_exercicio": e.get("tipo_exercicio", "conceito"),
            "guiada": e.get("tipo_resposta") == "guiada",
        } for e in comando.get("exercicios", [])]
        return {
            "id": topico_id,
            "titulo": titulo_topico(self.servico.catalogo, topico_id),
            "objetivo": comando.get("objetivo", ""),
            "explicacao": comando.get("explicacao") or comando.get("serve", ""),
            "exemplo_comentado": comando.get("exemplo_comentado")
                or comando.get("exemplo", ""),
            "erro_comum": comando.get("erro_comum", ""),
            "estado": progresso.estado.value,
            "exercicios": exercicios,
        }

    # -- acoes ---------------------------------------------------------
    def responder(self, topico_id, questao_id, resposta):
        exercicio = _questao(self.servico, topico_id, questao_id)
        resultado = self.servico.avaliar(topico_id, exercicio, resposta=resposta)
        return self._feedback(resultado, exercicio)

    def dica(self, topico_id, questao_id, nivel):
        exercicio = _questao(self.servico, topico_id, questao_id)
        self.servico.usar_dica(topico_id, exercicio, int(nivel))
        dicas = gerar_dicas(self.servico.catalogo[topico_id], exercicio)
        indice = min(int(nivel), len(dicas)) - 1
        return {"dica": dicas[indice] if dicas else "", "nivel": int(nivel)}

    def revelar(self, topico_id, questao_id):
        """Fluxo guiado: registra a revelacao antes de mostrar a resposta."""
        exercicio = _questao(self.servico, topico_id, questao_id)
        self.servico.avaliar(topico_id, exercicio, resposta="",
                             resposta_revelada=True)
        return {"resposta_esperada": exercicio.get("resposta_esperada", ""),
                "explicacao": exercicio.get("explicacao", "")}

    def autoavaliar(self, topico_id, questao_id, entendeu):
        exercicio = _questao(self.servico, topico_id, questao_id)
        resultado = self.servico.avaliar(
            topico_id, exercicio, resposta="", autoavaliacao=bool(entendeu))
        return self._feedback(resultado, exercicio, guiada=True)

    def concluir_leitura(self, topico_id):
        progresso = self.servico.concluir_leitura(topico_id)
        return {"estado": progresso.estado.value}

    def _feedback(self, resultado, exercicio, guiada=False):
        status = "guiada" if guiada else resultado.status
        return {
            "status": status,
            "mensagem": mensagem_feedback(
                status, exercicio.get("tipo_resposta"), resultado.explicacao),
            "estado": resultado.progresso.estado.value,
        }

    # -- protocolo -----------------------------------------------------
    def despachar(self, pedido):
        if not isinstance(pedido, dict):
            raise ValueError("pedido deve ser um objeto JSON.")
        comando = pedido.get("comando")
        if comando == "estado":
            return self.estado()
        if comando == "aula":
            return self.aula(pedido.get("topico_id"))
        if comando == "responder":
            return self.responder(pedido["topico_id"], pedido["questao_id"],
                                  str(pedido.get("resposta", "")))
        if comando == "dica":
            return self.dica(pedido["topico_id"], pedido["questao_id"],
                             pedido.get("nivel", 1))
        if comando == "revelar":
            return self.revelar(pedido["topico_id"], pedido["questao_id"])
        if comando == "autoavaliar":
            return self.autoavaliar(pedido["topico_id"], pedido["questao_id"],
                                    pedido.get("entendeu", False))
        if comando == "concluir_leitura":
            return self.concluir_leitura(pedido["topico_id"])
        raise ValueError(f"comando desconhecido: {comando}")


def servir(ponte, entrada=None, saida=None):
    entrada = entrada or sys.stdin
    saida = saida or sys.stdout
    for linha in entrada:
        linha = linha.strip()
        if not linha:
            continue
        identificador = None
        try:
            pedido = json.loads(linha)
            identificador = pedido.get("id") if isinstance(pedido, dict) else None
            resposta = {"id": identificador, "ok": True,
                        "dados": ponte.despachar(pedido)}
        except Exception as erro:  # erro vira mensagem, nunca derruba a ponte
            resposta = {"id": identificador, "ok": False, "erro": str(erro)}
        saida.write(json.dumps(resposta, ensure_ascii=False) + "\n")
        saida.flush()
    return 0


def main():
    return servir(PonteVsCode(criar_servico()))


if __name__ == "__main__":
    raise SystemExit(main())
