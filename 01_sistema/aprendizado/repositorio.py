"""Persistencia e migracao segura do progresso de aprendizagem.

O modulo preserva os arquivos legados: apenas os le, nunca os sobrescreve
ou remove. O novo documento e gravado por substituicao atomica.
"""
import json
from datetime import date, datetime
from pathlib import Path

from ..persistencia import ler_json, salvar_json_atomico
from .modelo import (
    EstadoTopico,
    EvidenciaAprendizado,
    ProgressoTopico,
)


VERSAO_SCHEMA_APRENDIZADO = 1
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
        if not isinstance(topico_id, str) or not topico_id.strip():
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
                "transferencia": item.transferencia,
            }
            for item in progresso.evidencias
        ],
    }


def registro_para_progresso(topico_id, registro):
    """Reconstrui e valida o modelo imutavel a partir de um registro JSON."""
    if not isinstance(registro, dict):
        raise DadosAprendizadoInvalidos("registro do topico deve ser um objeto.")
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
                transferencia=item.get("transferencia", False),
            )
            for item in registro.get("evidencias", [])
        )
        return ProgressoTopico(
            topico_id=topico_id,
            estado=EstadoTopico(registro["estado"]),
            evidencias=evidencias,
            inicio_ciclo_dominio=registro.get("inicio_ciclo_dominio", 0),
            proxima_revisao=(
                date.fromisoformat(registro["proxima_revisao"])
                if registro.get("proxima_revisao") is not None else None
            ),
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

    def carregar_documento(self):
        if not self.caminho.exists():
            return documento_vazio()
        try:
            documento = ler_json(self.caminho)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as erro:
            raise DadosAprendizadoInvalidos(
                "arquivo de aprendizagem ilegivel; original preservado."
            ) from erro
        return validar_documento(documento)

    def salvar_documento(self, documento):
        validar_documento(documento)
        salvar_json_atomico(self.caminho, documento)

    def carregar_progresso(self, topico_id):
        documento = self.carregar_documento()
        registro = documento["topicos"].get(topico_id)
        if registro is None:
            return ProgressoTopico(topico_id)
        return registro_para_progresso(topico_id, registro)

    def registrar_contestacao(self, topico_id, questao_id, motivo, data_registro):
        """Armazena contestacao local para triagem; nao muda o gabarito."""
        if not all(isinstance(item, str) and item.strip() for item in (topico_id, questao_id, motivo)):
            raise ValueError("topico, questao e motivo devem ser textos nao vazios.")
        documento = self.carregar_documento()
        contestacoes = documento.setdefault("contestacoes", [])
        contestacoes.append({
            "topico_id": topico_id,
            "questao_id": questao_id,
            "motivo": motivo.strip()[:1000],
            "data": data_registro.isoformat(),
            "estado": "pendente",
        })
        self.salvar_documento(documento)
        return len(contestacoes)

    def salvar_progresso(self, progresso):
        if not isinstance(progresso, ProgressoTopico):
            raise TypeError("progresso deve ser ProgressoTopico.")
        documento = self.carregar_documento()
        documento["topicos"][progresso.topico_id] = progresso_para_registro(progresso)
        self.salvar_documento(documento)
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
        if not isinstance(legado, dict):
            continue
        if legado.get("concluida") is True:
            estado = EstadoTopico.ESTUDADO.value
        elif legado.get("aberta") is True:
            estado = EstadoTopico.ESTUDANDO.value
        else:
            estado = EstadoTopico.NAO_INICIADO.value
        documento["topicos"][str(topico_id)] = {
            "estado": estado,
            "inicio_ciclo_dominio": 0,
            "evidencias": [],
        }

    instante = data_migracao or datetime.now().astimezone()
    if isinstance(instante, (date, datetime)):
        instante = instante.isoformat()
    if not isinstance(instante, str) or not instante.strip():
        raise TypeError("data_migracao deve ser date, datetime ou texto ISO nao vazio.")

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
