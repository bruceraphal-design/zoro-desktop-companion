"""Servico de aplicacao que integra catalogo, avaliacao e progresso.

A migracao dos arquivos legados ocorre na construcao, antes de qualquer
operacao que possa salvar progresso novo. O modulo nao depende de Tkinter
nem de provedores externos.
"""
import json
from datetime import date, datetime
from pathlib import Path
from uuid import uuid4

from .avaliador import avaliar_tentativa
from .modelo import (
    EstadoTopico,
    abrir_topico,
    marcar_estudado,
)
from .recomendador import recomendar_topicos, validar_catalogo
from .repositorio import (
    RepositorioAprendizado,
    migrar_dados_legados,
)


class ServicoAprendizado:
    """Orquestra o ciclo de aprendizagem usando dependencias injetaveis."""

    def __init__(
        self,
        catalogo_path,
        progresso_path,
        legado_aulas_path=None,
        legado_memoria_path=None,
        legado_observador_path=None,
        data_provider=None,
        session_factory=None,
    ):
        self.catalogo_path = Path(catalogo_path)
        self.repositorio = RepositorioAprendizado(progresso_path)
        self._data_provider = data_provider or date.today
        self.sessao_id = (session_factory or (lambda: uuid4().hex))()
        if not isinstance(self.sessao_id, str) or not self.sessao_id.strip():
            raise ValueError("session_factory deve retornar um identificador nao vazio.")

        try:
            self.catalogo = json.loads(self.catalogo_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as erro:
            raise ValueError("nao foi possivel carregar o catalogo de aprendizagem.") from erro
        validar_catalogo(self.catalogo)

        # Importante: migrar antes de expor metodos que gravam progresso.
        migrar_dados_legados(
            self.repositorio.caminho,
            legado_aulas_path,
            legado_memoria_path,
            legado_observador_path,
            data_migracao=self.hoje().isoformat(),
        )

    def hoje(self):
        """Obtem a data real na borda; testes podem injetar um calendario."""
        valor = self._data_provider()
        if not isinstance(valor, date) or isinstance(valor, datetime):
            raise TypeError("data_provider deve retornar datetime.date.")
        return valor

    def carregar_progresso(self, topico_id):
        if topico_id not in self.catalogo:
            raise KeyError(f"topico desconhecido: {topico_id}")
        return self.repositorio.carregar_progresso(topico_id)

    def carregar_progressos(self):
        documento = self.repositorio.carregar_documento()
        from .repositorio import registro_para_progresso

        return {
            topico_id: registro_para_progresso(topico_id, registro)
            for topico_id, registro in documento["topicos"].items()
            if topico_id in self.catalogo
        }

    def recomendacao(self):
        return recomendar_topicos(self.catalogo, self.carregar_progressos(), self.hoje())

    def nivel_atual(self):
        return self.recomendacao().nivel_atual

    def topicos_disponiveis(self):
        """Retorna topicos liberados na ordem pedagogica do catalogo."""
        resultado = self.recomendacao()
        liberados = list(resultado.topicos_revisao) + list(resultado.proximos_topicos)
        return tuple(dict.fromkeys(liberados))

    def topico_liberado(self, topico_id):
        if topico_id not in self.catalogo:
            return False
        progresso = self.carregar_progresso(topico_id)
        return (
            progresso.estado == EstadoTopico.DOMINADO
            or topico_id in self.topicos_disponiveis()
        )

    def abrir(self, topico_id):
        if not self.topico_liberado(topico_id):
            raise PermissionError(f"topico bloqueado pelos pre-requisitos: {topico_id}")
        progresso = abrir_topico(self.carregar_progresso(topico_id))
        return self.repositorio.salvar_progresso(progresso)

    def concluir_leitura(self, topico_id):
        if not self.topico_liberado(topico_id):
            raise PermissionError(f"topico bloqueado pelos pre-requisitos: {topico_id}")
        progresso = marcar_estudado(self.carregar_progresso(topico_id))
        return self.repositorio.salvar_progresso(progresso)

    def avaliar(
        self,
        topico_id,
        questao,
        resposta="",
        dica_forte=False,
        resposta_revelada=False,
        autoavaliacao=None,
    ):
        if topico_id not in self.catalogo:
            raise KeyError(f"topico desconhecido: {topico_id}")
        if not self.topico_liberado(topico_id):
            raise PermissionError(f"topico bloqueado pelos pre-requisitos: {topico_id}")
        if not isinstance(questao, dict):
            raise TypeError("questao deve ser um objeto do catalogo.")
        questoes = self.catalogo[topico_id].get("exercicios", [])
        if not isinstance(questoes, list) or questao not in questoes:
            raise ValueError("a questao nao corresponde ao catalogo canonico do topico.")

        progresso = self.carregar_progresso(topico_id)
        return avaliar_tentativa(
            self.repositorio,
            topico_id,
            questao,
            resposta,
            self.sessao_id,
            self.hoje(),
            dica_forte=dica_forte,
            resposta_revelada=resposta_revelada,
            revisao=(progresso.estado == EstadoTopico.DOMINADO),
            tipo_resposta=questao.get("tipo_resposta"),
            autoavaliacao=autoavaliacao,
        )

    def resumo(self):
        recomendacao = self.recomendacao()
        progressos = self.carregar_progressos()
        dominados = sum(
            progresso.estado == EstadoTopico.DOMINADO
            for progresso in progressos.values()
        )
        return {
            "nivel": recomendacao.nivel_atual,
            "dominados": dominados,
            "total_topicos": len(self.catalogo),
            "revisoes": recomendacao.topicos_revisao,
            "proximos": recomendacao.proximos_topicos,
            "dificuldades": recomendacao.dificuldades,
        }
