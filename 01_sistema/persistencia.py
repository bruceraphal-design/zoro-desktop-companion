"""Primitivas JSON e recuperacao do runtime; demais fallbacks ficam nos chamadores."""
import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path


def ler_json(caminho):
    """Le um arquivo JSON e propaga erros para o chamador decidir o fallback."""
    arquivo = Path(caminho)
    return json.loads(arquivo.read_text(encoding="utf-8-sig"))


def salvar_json_atomico(caminho, conteudo):
    """Grava JSON em temporario exclusivo no mesmo volume e substitui o destino."""
    arquivo = Path(caminho)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    temporario = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=arquivo.parent,
            prefix=f".{arquivo.name}.",
            suffix=".tmp",
            delete=False,
        ) as arquivo_temporario:
            temporario = Path(arquivo_temporario.name)
            json.dump(conteudo, arquivo_temporario, ensure_ascii=False, indent=2)
            arquivo_temporario.flush()
            os.fsync(arquivo_temporario.fileno())
        temporario.replace(arquivo)
        # Durabilidade do rename apos queda de energia (best-effort; no
        # Windows abrir o diretorio pode nao ser suportado).
        try:
            descritor_dir = os.open(arquivo.parent, os.O_RDONLY)
            try:
                os.fsync(descritor_dir)
            finally:
                os.close(descritor_dir)
        except OSError:
            pass
    finally:
        if temporario is not None:
            try:
                temporario.unlink(missing_ok=True)
            except OSError:
                pass


def _copiar_padrao(padrao):
    return json.loads(json.dumps(padrao))


def _criar_backup_unico(arquivo):
    """Reserva um nome exclusivo antes de copiar o arquivo corrompido."""
    instante = datetime.now().strftime("%Y%m%d_%H%M%S")
    indice = 0
    while True:
        sufixo = "" if indice == 0 else f"_{indice}"
        backup = arquivo.with_name(
            f"{arquivo.stem}.corrompido_{instante}{sufixo}{arquivo.suffix}"
        )
        try:
            descritor = os.open(
                backup,
                os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                0o600,
            )
        except FileExistsError:
            indice += 1
            continue
        os.close(descritor)
        try:
            shutil.copy2(arquivo, backup)
        except OSError:
            try:
                backup.unlink()
            except OSError:
                pass
            raise
        return backup


def ler_json_com_backup(caminho, padrao, ao_criar_backup=None):
    """Aplica a politica legada: dict valido ou copia profunda do padrao.

    Se o arquivo existente estiver ilegivel/corrompido, preserva uma copia
    com nome exclusivo antes de devolver o padrao. O callback opcional recebe
    o caminho do backup criado.
    """
    arquivo = Path(caminho)
    if not arquivo.exists():
        return _copiar_padrao(padrao)

    try:
        dados = ler_json(arquivo)
        return dados if isinstance(dados, dict) else _copiar_padrao(padrao)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        try:
            backup = _criar_backup_unico(arquivo)
            if ao_criar_backup is not None:
                ao_criar_backup(backup)
        except OSError:
            pass
        return _copiar_padrao(padrao)
