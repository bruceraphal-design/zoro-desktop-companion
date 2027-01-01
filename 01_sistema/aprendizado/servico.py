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
from .modelo import EvidenciaAprendizado, registrar_evidencia
from .oficina import construir_desafios, gerar_variantes_do_catalogo, validar_desafio, testar_conserto, rastrear_codigo, TAXONOMIA_ERROS
from .modelo import (
    EstadoTopico,
    abrir_topico,
    marcar_estudado,
)
from .recomendador import recomendar_topicos, validar_catalogo
from .estrategias import (diagnostico_topico, estimar_dominio_habilidades, montar_fila_mista, progresso_de_constancia, questoes_problematicas)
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
        self._consertos_assistidos = set()
        self.repositorio = RepositorioAprendizado(progresso_path)
        self._data_provider = data_provider or date.today
        self.sessao_id = (session_factory or (lambda: uuid4().hex))()
        if not isinstance(self.sessao_id, str) or not self.sessao_id.strip():
            raise ValueError("session_factory deve retornar um identificador nao vazio.")

        try:
            self.catalogo = json.loads(self.catalogo_path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as erro:
            raise ValueError("nao foi possivel carregar o catalogo de aprendizagem.") from erro
        # Valida uma vez e guarda o grafo: recomendar nao revalida o
        # catalogo inteiro (246 exercicios) a cada tela/acao.
        self._grafo = validar_catalogo(self.catalogo)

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
        return {
            topico_id: progresso
            for topico_id, progresso in self.repositorio.carregar_progressos().items()
            if topico_id in self.catalogo
        }

    def recomendacao(self, progressos=None):
        if progressos is None:
            progressos = self.carregar_progressos()
        return recomendar_topicos(
            self.catalogo, progressos, self.hoje(), grafo=self._grafo)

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
        with self.repositorio.travado():
            atual = self.carregar_progresso(topico_id)
            progresso = abrir_topico(atual)
            if progresso == atual:
                # Ja estava aberta: exibir a aula de novo nao reescreve o
                # arquivo de progresso inteiro no HD.
                return atual
            return self.repositorio.salvar_progresso(progresso)

    def concluir_leitura(self, topico_id):
        if not self.topico_liberado(topico_id):
            raise PermissionError(f"topico bloqueado pelos pre-requisitos: {topico_id}")
        with self.repositorio.travado():
            atual = self.carregar_progresso(topico_id)
            progresso = marcar_estudado(atual)
            if progresso == atual:
                return atual
            return self.repositorio.salvar_progresso(progresso)

    def avaliar(
        self,
        topico_id,
        questao,
        resposta="",
        dica_forte=False,
        resposta_revelada=False,
        autoavaliacao=None,
        transferencia=False,
        diagnostico=False,
    ):
        if topico_id not in self.catalogo:
            raise KeyError(f"topico desconhecido: {topico_id}")
        if not diagnostico and not self.topico_liberado(topico_id):
            raise PermissionError(f"topico bloqueado pelos pre-requisitos: {topico_id}")
        if not isinstance(questao, dict):
            raise TypeError("questao deve ser um objeto do catalogo.")
        questoes = self.catalogo[topico_id].get("exercicios", [])
        if not isinstance(questoes, list) or questao not in questoes:
            raise ValueError("a questao nao corresponde ao catalogo canonico do topico.")
        if diagnostico and questao.get("id") not in {
            item.get("id") for item in diagnostico_topico(self.catalogo, topico_id)
        }:
            # Diagnostico libera so o conjunto de test-out, nao o topico inteiro.
            raise ValueError("a questao nao faz parte do diagnostico do topico.")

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
            revisao=self._revisao_devida(progresso) and not transferencia,
            tipo_resposta=questao.get("tipo_resposta"),
            autoavaliacao=autoavaliacao,
            transferencia=transferencia,
        )

    def _revisao_devida(self, progresso):
        """Revisao e a vencida (ou dominado sem agenda); pratica antecipada em
        topico dominado nao avanca a agenda nem derruba o dominio por um deslize."""
        return progresso.estado == EstadoTopico.DOMINADO and (
            progresso.proxima_revisao is None
            or self.hoje() >= progresso.proxima_revisao
        )

    def fila_estudo_mista(self, revisoes_diarias=5, limite_total=12, progressos=None):
        if progressos is None:
            progressos = self.carregar_progressos()
        return montar_fila_mista(
            self.catalogo, progressos, self.hoje(),
            revisoes_diarias=revisoes_diarias,
            limite_total=limite_total,
            recomendacao=self.recomendacao(progressos),
        )

    def diagnosticar(self, topico_id):
        """Retorna questoes independentes mesmo se o topico ainda estiver bloqueado."""
        return diagnostico_topico(self.catalogo, topico_id)

    def usar_dica(self, topico_id, questao, nivel):
        """Registra uma tentativa assistida antes de exibir a dica solicitada."""
        if type(nivel) is not int or nivel not in (1, 2, 3):
            raise ValueError("nivel da dica deve ser 1, 2 ou 3.")
        if not isinstance(questao, dict) or questao not in \
                self.catalogo.get(topico_id, {}).get("exercicios", []):
            raise ValueError("a questao nao corresponde ao catalogo canonico do topico.")
        progresso = self.carregar_progresso(topico_id)
        # Quase tambem e tentativa de verdade: quem quase acertou pode pedir dica.
        tentativa_previa = any(
            item.questao_id == questao.get("id")
            and (item.sessao_id == self.sessao_id or item.data == self.hoje())
            and (item.independente or item.quase)
            for item in progresso.evidencias
        )
        if not tentativa_previa:
            raise PermissionError("faça uma tentativa independente antes de pedir uma dica.")
        return self.avaliar(topico_id, questao, resposta="", dica_forte=True)

    def registrar_contestacao(self, topico_id, questao, motivo):
        if topico_id not in self.catalogo or questao not in self.catalogo[topico_id].get("exercicios", []):
            raise ValueError("a questao contestada nao pertence ao catalogo canonico.")
        return self.repositorio.registrar_contestacao(
            topico_id, questao["id"], motivo, self.hoje()
        )

    def indicadores_adaptativos(self, progressos=None):
        if progressos is None:
            progressos = self.carregar_progressos()
        return {
            "dominio_habilidades": estimar_dominio_habilidades(progressos),
            "questoes_problematicas": questoes_problematicas(progressos),
            "constancia": progresso_de_constancia(progressos),
        }

    def _desafios_completos(self, topico_id):
        if topico_id not in self.catalogo:
            raise KeyError(f"topico desconhecido: {topico_id}")
        # Requer conferido contra o progresso real: desafio que usa assunto
        # ainda nao dominado nao e entregue ao aluno.
        progressos = self.carregar_progressos()
        desafios = list(construir_desafios(
            self.catalogo, topico_id, progressos=progressos))
        desafios.extend(gerar_variantes_do_catalogo(
            self.catalogo, topico_id, progressos=progressos))
        for desafio in desafios:
            validar_desafio(desafio)
        return tuple(desafios)

    def listar_desafios_conserto(self, topico_id):
        """Desafios do topico sem gabarito: nada de codigo de referencia,
        testes ocultos, dicas ou explicacao na visao entregue a interface."""
        publicos = []
        for desafio in self._desafios_completos(topico_id):
            publico = {
                chave: valor for chave, valor in desafio.items()
                if chave not in {
                    "codigo_referencia", "testes_ocultos", "dicas", "explicacao",
                }
            }
            publicos.append(publico)
        return tuple(publicos)

    def explicar_erro_python(self, nome):
        """Consulta a taxonomia local de erros, sem IA ou rede."""
        chave = str(nome).split(":", 1)[0].strip()
        return TAXONOMIA_ERROS.get(chave) or TAXONOMIA_ERROS.get(
            chave.casefold(), {
                "nome": "Erro não catalogado",
                "significado": "O programa encontrou uma falha que ainda não está na lista.",
                "causas": ["O contexto e a linha apontada precisam ser analisados."],
                "primeiro_passo": "Leia a última linha do traceback e confira a linha indicada.",
            }
        )

    def buscar_erro_python(self, termo):
        """Busca um erro na taxonomia local sem expor o catálogo aos agentes."""
        texto = str(termo).casefold()
        for nome, item in TAXONOMIA_ERROS.items():
            rotulo = str(item.get("nome", nome)).casefold()
            if nome.casefold() in texto or rotulo in texto:
                return self.explicar_erro_python(nome)
        return None

    def rastrear_codigo(self, codigo, entradas=()):
        """Tabela leve de rastreio para a Oficina, pela fachada central."""
        return rastrear_codigo(codigo, entradas)

    def dica_conserto(self, topico_id, desafio_id, nivel):
        """Libera dica em camadas somente depois de uma tentativa independente."""
        if type(nivel) is not int or nivel not in (1, 2, 3):
            raise ValueError("nivel da dica deve ser 1, 2 ou 3.")
        desafios = self._desafios_completos(topico_id)
        desafio = next((item for item in desafios if item["id"] == desafio_id), None)
        if desafio is None:
            raise ValueError("desafio nao pertence ao topico.")
        progresso = self.carregar_progresso(topico_id)
        tentativa = any(
            item.questao_id == desafio_id
            and item.sessao_id == self.sessao_id
            and item.independente
            for item in progresso.evidencias
        )
        if not tentativa:
            raise PermissionError("faça uma tentativa independente antes de pedir uma dica.")
        self._consertos_assistidos.add(desafio_id)
        # Marcador persistido: fechar/reabrir no mesmo dia nao apaga a dica.
        ja_marcado = any(
            item.questao_id == desafio_id and item.dica_forte
            and (item.sessao_id == self.sessao_id or item.data == self.hoje())
            for item in progresso.evidencias
        )
        if not ja_marcado:
            marcador = EvidenciaAprendizado(
                topico_id=topico_id,
                questao_id=desafio_id,
                habilidade_id=desafio["habilidade"],
                correta=False,
                data=self.hoje(),
                sessao_id=self.sessao_id,
                dica_forte=True,
                revisao=self._revisao_devida(progresso),
            )
            self.repositorio.salvar_progresso(
                registrar_evidencia(progresso, marcador)
            )
        return desafio["dicas"][nivel - 1]

    def avaliar_conserto(self, topico_id, desafio_id, codigo_aluno):
        """Testa a correcao e registra evidencia no progresso central do topico."""
        if topico_id not in self.catalogo:
            raise KeyError(f"topico desconhecido: {topico_id}")
        if not self.topico_liberado(topico_id):
            raise PermissionError(f"topico bloqueado pelos pre-requisitos: {topico_id}")
        desafios = self._desafios_completos(topico_id)
        desafio = next((item for item in desafios if item["id"] == desafio_id), None)
        if desafio is None:
            raise ValueError("desafio nao pertence ao topico.")
        resultado = testar_conserto(desafio, codigo_aluno)
        with self.repositorio.travado():
            return self._registrar_conserto(
                topico_id, desafio, desafio_id, resultado)

    def _registrar_conserto(self, topico_id, desafio, desafio_id, resultado):
        progresso = self.carregar_progresso(topico_id)
        assistida = desafio_id in self._consertos_assistidos or any(
            item.questao_id == desafio_id and item.dica_forte
            and (item.sessao_id == self.sessao_id or item.data == self.hoje())
            for item in progresso.evidencias
        )
        evidencia = EvidenciaAprendizado(
            topico_id=topico_id,
            questao_id=desafio_id,
            habilidade_id=desafio["habilidade"],
            correta=resultado["correto"],
            data=self.hoje(),
            sessao_id=self.sessao_id,
            dica_forte=assistida,
            revisao=self._revisao_devida(progresso),
            # Analise de simulacao (git/venv/tkinter) nao e pratica do
            # recurso: fica no historico como guiada, fora do dominio.
            avaliacao_guiada=not desafio.get("avaliacao_pratica", True),
            # Conserto da Oficina: codigo escrito pelo aluno e executado
            # nos testes (simulacao marcada nao conta).
            codigo_executado=bool(desafio.get("avaliacao_pratica", True)),
        )
        novo_progresso = registrar_evidencia(progresso, evidencia)
        self.repositorio.salvar_progresso(novo_progresso)
        resultado["assistida"] = assistida
        resultado["avaliacao_pratica"] = bool(
            desafio.get("avaliacao_pratica", True))
        resultado["progresso"] = novo_progresso
        return resultado

    def resumo(self):
        progressos = self.carregar_progressos()
        recomendacao = self.recomendacao(progressos)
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
