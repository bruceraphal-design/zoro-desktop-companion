"""Persistencia e migracao segura do progresso de aprendizagem.

O modulo preserva os arquivos legados: apenas os le, nunca os sobrescreve
ou remove. O novo documento e gravado por substituicao atomica.
"""
import copy
import json
import os
import threading
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

from ..persistencia import ler_json, salvar_json_atomico
from .modelo import (
    EstadoTopico,
    EvidenciaAprendizado,
    ProgressoTopico,
)


VERSAO_SCHEMA_APRENDIZADO = 1

# Trava por caminho dentro do processo + trava de arquivo entre processos:
# programa principal e ponte do VS Code gravam o mesmo progresso; sem a
# trava de arquivo, ler-alterar-gravar de um apaga a escrita do outro.
_TRAVAS = {}
_TRAVAS_GUARDA = threading.Lock()


def _travar_arquivo(arquivo):
    if os.name == "nt":
        import msvcrt
        arquivo.seek(0)
        msvcrt.locking(arquivo.fileno(), msvcrt.LK_LOCK, 1)
    else:
        import fcntl
        fcntl.flock(arquivo.fileno(), fcntl.LOCK_EX)


def _destravar_arquivo(arquivo):
    if os.name == "nt":
        import msvcrt
        arquivo.seek(0)
        msvcrt.locking(arquivo.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(arquivo.fileno(), fcntl.LOCK_UN)


def _trava_para(caminho):
    chave = str(Path(caminho).expanduser().resolve())
    with _TRAVAS_GUARDA:
        return _TRAVAS.setdefault(chave, threading.RLock())
ESTADOS_VALIDOS = {estado.value for estado in EstadoTopico}


class DadosAprendizadoInvalidos(ValueError):
    """Documento de progresso ausente de estrutura ou versao suportada."""


def documento_vazio():
    """Retorna um documento novo, sem progresso nem dados legados."""
    return {
        "schema_version": VERSAO_SCHEMA_APRENDIZADO,
        "topicos": {},
        "legado": {},
        "migracao": None,
        "contestacoes": [],
    }


def validar_documento(documento):
    """Valida a estrutura externa antes de qualquer leitura ou escrita."""
    if not isinstance(documento, dict):
        raise DadosAprendizadoInvalidos("o documento deve ser um objeto JSON.")
    versao = documento.get("schema_version")
    if type(versao) is not int or versao != VERSAO_SCHEMA_APRENDIZADO:
        raise DadosAprendizadoInvalidos("versao do progresso de aprendizagem desconhecida.")
    if not isinstance(documento.get("topicos"), dict):
        raise DadosAprendizadoInvalidos("topicos deve ser um objeto.")
    if not isinstance(documento.get("legado"), dict):
        raise DadosAprendizadoInvalidos("legado deve ser um objeto.")
    contestacoes = documento.get("contestacoes", [])
    if not isinstance(contestacoes, list) or any(not isinstance(item, dict) for item in contestacoes):
        raise DadosAprendizadoInvalidos("contestacoes deve ser uma lista de objetos.")
    migracao = documento.get("migracao")
    if migracao is not None and not isinstance(migracao, dict):
        raise DadosAprendizadoInvalidos("migracao deve ser um objeto ou null.")
    for topico_id, registro in documento["topicos"].items():
        if not isinstance(topico_id, str) or not topico_id.strip() \
                or topico_id != topico_id.strip():
            raise DadosAprendizadoInvalidos("id de topico invalido.")
        estado = registro.get("estado") if isinstance(registro, dict) else None
        if not isinstance(estado, str) or estado not in ESTADOS_VALIDOS:
            raise DadosAprendizadoInvalidos(f"registro invalido para o topico {topico_id}.")
        try:
            registro_para_progresso(topico_id, registro)
        except (TypeError, ValueError) as erro:
            raise DadosAprendizadoInvalidos(
                f"evidencias invalidas para o topico {topico_id}: {erro}"
            ) from erro
    return documento


def progresso_para_registro(progresso):
    """Converte o modelo imutavel para valores serializaveis em JSON."""
    if not isinstance(progresso, ProgressoTopico):
        raise TypeError("progresso deve ser ProgressoTopico.")
    return {
        "estado": progresso.estado.value,
        "inicio_ciclo_dominio": progresso.inicio_ciclo_dominio,
        "proxima_revisao": (
            progresso.proxima_revisao.isoformat()
            if progresso.proxima_revisao is not None else None
        ),
        "indice_intervalo_revisao": progresso.indice_intervalo_revisao,
        "estabilidade_dias": progresso.estabilidade_dias,
        "dificuldade_revisao": progresso.dificuldade_revisao,
        "evidencias": [
            {
                "topico_id": item.topico_id,
                "questao_id": item.questao_id,
                "habilidade_id": item.habilidade_id,
                "correta": item.correta,
                "data": item.data.isoformat(),
                "sessao_id": item.sessao_id,
                "resposta_revelada": item.resposta_revelada,
                "dica_forte": item.dica_forte,
                "revisao": item.revisao,
                "avaliacao_guiada": item.avaliacao_guiada,
                "transferencia": item.transferencia,
                "quase": item.quase,
                "codigo_executado": item.codigo_executado,
            }
            for item in progresso.evidencias
        ],
    }


def registro_para_progresso(topico_id, registro):
    """Reconstrui e valida o modelo imutavel a partir de um registro JSON."""
    if not isinstance(registro, dict):
        raise DadosAprendizadoInvalidos("registro do topico deve ser um objeto.")
    if not isinstance(registro.get("evidencias", []), list):
        raise DadosAprendizadoInvalidos(
            f"evidencias do topico {topico_id} deve ser uma lista."
        )
    try:
        evidencias = tuple(
            EvidenciaAprendizado(
                topico_id=item["topico_id"],
                questao_id=item["questao_id"],
                habilidade_id=item["habilidade_id"],
                correta=item["correta"],
                data=date.fromisoformat(item["data"]),
                sessao_id=item["sessao_id"],
                resposta_revelada=item.get("resposta_revelada", False),
                dica_forte=item.get("dica_forte", False),
                revisao=item.get("revisao", False),
                avaliacao_guiada=item.get("avaliacao_guiada", False),
                transferencia=item.get("transferencia", False),
                quase=item.get("quase", False),
                codigo_executado=item.get("codigo_executado", False),
            )
            for item in registro.get("evidencias", [])
        )
        estado = EstadoTopico(registro["estado"])
        proxima_revisao = (
            date.fromisoformat(registro["proxima_revisao"])
            if registro.get("proxima_revisao") is not None else None
        )
        if estado == EstadoTopico.DOMINADO and proxima_revisao is None:
            # Registro antigo/manual sem agenda nunca venceria revisao:
            # agenda a partir da ultima evidencia (ou vence de imediato).
            proxima_revisao = (
                max(item.data for item in evidencias) + timedelta(days=1)
                if evidencias else date.min
            )
        return ProgressoTopico(
            topico_id=topico_id,
            estado=estado,
            evidencias=evidencias,
            inicio_ciclo_dominio=registro.get("inicio_ciclo_dominio", 0),
            proxima_revisao=proxima_revisao,
            indice_intervalo_revisao=registro.get("indice_intervalo_revisao", 0),
            estabilidade_dias=registro.get("estabilidade_dias", 1.0),
            dificuldade_revisao=registro.get("dificuldade_revisao", 0.3),
        )
    except (KeyError, TypeError, ValueError) as erro:
        raise DadosAprendizadoInvalidos(
            f"registro invalido para o topico {topico_id}: {erro}"
        ) from erro


class RepositorioAprendizado:
    """Repositorio JSON pequeno, com caminho injetavel para testes."""

    def __init__(self, caminho):
        self.caminho = Path(caminho)
        self._trava = _trava_para(self.caminho)
        self._trava_arquivo_local = threading.local()
        # Cache do documento validado: reler+revalidar o arquivo inteiro a
        # cada tela/acao custa dezenas de ms quando o historico cresce
        # (notebook modesto, HD). A chave (mtime, tamanho) detecta escrita
        # externa; o documento em cache nunca e entregue direto ao chamador.
        self._cache_chave = None
        self._cache_documento = None
        self._cache_progressos = {}

    @contextmanager
    def travado(self):
        """Serializa carregar-alterar-salvar dentro e entre processos.

        Reentrante na mesma thread: salvar dentro de travado() nao trava
        de novo no arquivo (flock/msvcrt nao sao reentrantes).
        """
        with self._trava:
            profundidade = getattr(self._trava_arquivo_local, "profundidade", 0)
            if profundidade:
                self._trava_arquivo_local.profundidade = profundidade + 1
                try:
                    yield
                finally:
                    self._trava_arquivo_local.profundidade = profundidade
                return
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            caminho_trava = self.caminho.with_name(self.caminho.name + ".lock")
            with open(caminho_trava, "a+b") as arquivo_trava:
                _travar_arquivo(arquivo_trava)
                self._trava_arquivo_local.profundidade = 1
                try:
                    yield
                finally:
                    self._trava_arquivo_local.profundidade = 0
                    _destravar_arquivo(arquivo_trava)

    def _chave_arquivo(self):
        try:
            info = self.caminho.stat()
        except FileNotFoundError:
            return None
        # ctime/inode ajudam a detectar substituicao externa mesmo quando
        # tamanho e mtime foram preservados. Outros erros de acesso nao podem
        # ser confundidos com "arquivo ausente".
        return (
            info.st_mtime_ns,
            info.st_ctime_ns,
            info.st_size,
            getattr(info, "st_ino", None),
        )

    def _guardar_cache(self, documento, progressos=None, chave=None):
        self._cache_documento = documento
        self._cache_progressos = progressos if progressos is not None else {
            topico_id: registro_para_progresso(topico_id, registro)
            for topico_id, registro in documento["topicos"].items()
        }
        self._cache_chave = self._chave_arquivo() if chave is None else chave

    def _documento_cacheado(self):
        """Documento validado em cache; relê só se o arquivo mudou fora."""
        with self._trava:
            chave = self._chave_arquivo()
            if self._cache_documento is not None and chave == self._cache_chave:
                return self._cache_documento
            # Um editor externo pode substituir o arquivo durante a leitura.
            # Só publica no cache se a identidade do arquivo ficar estável.
            for _tentativa in range(3):
                if chave is None:
                    documento = documento_vazio()
                    depois = self._chave_arquivo()
                else:
                    try:
                        documento = ler_json(self.caminho)
                    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as erro:
                        raise DadosAprendizadoInvalidos(
                            "arquivo de aprendizagem ilegivel; original preservado."
                        ) from erro
                    validar_documento(documento)
                    depois = self._chave_arquivo()
                if chave == depois:
                    self._guardar_cache(documento, chave=depois)
                    return documento
                chave = depois
            raise DadosAprendizadoInvalidos(
                "arquivo de aprendizagem mudou durante a leitura; tente novamente."
            )

    def carregar_documento(self):
        # Copia profunda: quem recebe pode alterar sem envenenar o cache.
        return copy.deepcopy(self._documento_cacheado())

    def salvar_documento(self, documento):
        with self.travado():
            validar_documento(documento)
            salvar_json_atomico(self.caminho, documento)
            self._guardar_cache(copy.deepcopy(documento))

    def _salvar_documento_conhecido(self, documento, progressos=None):
        """Salva documento montado a partir do cache ja validado + um
        registro novo valido por construcao, sem revalidar nem reconstruir
        o historico inteiro a cada evidencia."""
        salvar_json_atomico(self.caminho, documento)
        self._guardar_cache(documento, progressos)

    def carregar_progresso(self, topico_id):
        self._documento_cacheado()
        return self._cache_progressos.get(topico_id) or ProgressoTopico(topico_id)

    def carregar_progressos(self):
        """Progressos ja reconstruidos (imutaveis), sem reler o arquivo."""
        self._documento_cacheado()
        return dict(self._cache_progressos)

    def registrar_contestacao(self, topico_id, questao_id, motivo, data_registro):
        """Armazena contestacao local para triagem; nao muda o gabarito."""
        if not all(isinstance(item, str) and item.strip() for item in (topico_id, questao_id, motivo)):
            raise ValueError("topico, questao e motivo devem ser textos nao vazios.")
        if not isinstance(data_registro, date) or isinstance(data_registro, datetime):
            raise TypeError("data_registro deve ser datetime.date.")
        nova = {
            "topico_id": topico_id.strip(),
            "questao_id": questao_id.strip(),
            "motivo": motivo.strip()[:1000],
            "data": data_registro.isoformat(),
            "estado": "pendente",
        }
        with self.travado():
            atual = self._documento_cacheado()
            contestacoes = list(atual.get("contestacoes", []))
            # Repetir a mesma contestacao pendente nao duplica o registro.
            if nova not in contestacoes:
                contestacoes.append(nova)
                documento = {**atual, "contestacoes": contestacoes}
                self._salvar_documento_conhecido(
                    documento, dict(self._cache_progressos))
            return len(contestacoes)

    def salvar_progresso(self, progresso):
        if not isinstance(progresso, ProgressoTopico):
            raise TypeError("progresso deve ser ProgressoTopico.")
        with self.travado():
            atual = self._documento_cacheado()
            documento = {
                **atual,
                "topicos": {
                    **atual["topicos"],
                    progresso.topico_id: progresso_para_registro(progresso),
                },
            }
            progressos = dict(self._cache_progressos)
            progressos[progresso.topico_id] = progresso
            self._salvar_documento_conhecido(documento, progressos)
        return progresso


def _ler_legado(caminho, nome):
    if caminho is None:
        return None, {"arquivo": None, "estado": "nao_configurado"}
    arquivo = Path(caminho)
    if not arquivo.exists():
        return None, {"arquivo": arquivo.name, "estado": "ausente"}
    try:
        dados = ler_json(arquivo)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as erro:
        raise DadosAprendizadoInvalidos(
            f"arquivo legado {nome} ilegivel; nenhum dado foi migrado."
        ) from erro
    if not isinstance(dados, dict):
        raise DadosAprendizadoInvalidos(
            f"arquivo legado {nome} deve conter um objeto JSON."
        )
    return dados, {"arquivo": arquivo.name, "estado": "lido"}


def migrar_dados_legados(
    caminho_destino,
    caminho_progresso_aulas=None,
    caminho_memoria=None,
    caminho_observador=None,
    data_migracao=None,
):
    """Migra os legados uma unica vez, sem alterar nenhum arquivo de origem.

    Se o destino ja contiver um documento valido, ele e retornado sem ler
    nem sobrescrever os arquivos legados. Um destino existente e invalido
    provoca erro, para evitar substituir silenciosamente dados recuperaveis.
    """
    repositorio = RepositorioAprendizado(caminho_destino)
    destino = Path(caminho_destino)
    with repositorio.travado():
        return _migrar_sem_trava(
            repositorio, destino, caminho_progresso_aulas,
            caminho_memoria, caminho_observador, data_migracao,
        )


def _migrar_sem_trava(repositorio, destino, caminho_progresso_aulas,
                      caminho_memoria, caminho_observador, data_migracao):
    if destino.exists():
        return repositorio.carregar_documento()

    aulas, origem_aulas = _ler_legado(caminho_progresso_aulas, "progresso_aulas")
    memoria, origem_memoria = _ler_legado(caminho_memoria, "memoria")
    observador, origem_observador = _ler_legado(caminho_observador, "observador")

    aulas = aulas or {}
    registros_aulas = aulas.get("aulas", {})
    if not isinstance(registros_aulas, dict):
        raise DadosAprendizadoInvalidos("campo aulas do legado deve ser um objeto.")

    documento = documento_vazio()
    for topico_id, legado in registros_aulas.items():
        if not isinstance(legado, dict) or not str(topico_id).strip():
            continue
        if legado.get("concluida") is True:
            estado = EstadoTopico.ESTUDADO.value
        elif legado.get("aberta") is True:
            estado = EstadoTopico.ESTUDANDO.value
        else:
            estado = EstadoTopico.NAO_INICIADO.value
        documento["topicos"][str(topico_id).strip()] = {
            "estado": estado,
            "inicio_ciclo_dominio": 0,
            "evidencias": [],
        }

    instante = data_migracao or datetime.now().astimezone()
    if isinstance(instante, (date, datetime)):
        instante = instante.isoformat()
    if not isinstance(instante, str) or not instante.strip():
        raise TypeError("data_migracao deve ser date, datetime ou texto ISO nao vazio.")
    try:
        datetime.fromisoformat(instante.strip())
    except ValueError:
        try:
            date.fromisoformat(instante.strip())
        except ValueError as erro:
            raise TypeError(
                "data_migracao deve ser date, datetime ou texto ISO nao vazio."
            ) from erro
    instante = instante.strip()

    documento["legado"] = {
        "progresso_aulas": aulas,
        "memoria": memoria or {},
        "observador": observador or {},
    }
    documento["migracao"] = {
        "data": instante,
        "origens": {
            "progresso_aulas": origem_aulas,
            "memoria": origem_memoria,
            "observador": origem_observador,
        },
        "politica": "legados preservados; estatisticas antigas nao comprovam dominio",
    }
    repositorio.salvar_documento(documento)
    return documento
