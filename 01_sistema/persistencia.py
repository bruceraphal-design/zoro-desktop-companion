"""Primitivas JSON e recuperacao do runtime; demais fallbacks ficam nos chamadores."""
import json
import shutil
from datetime import datetime
from pathlib import Path


def ler_json(caminho):
    """Le um arquivo JSON e propaga erros para o chamador decidir o fallback."""
    arquivo = Path(caminho)
    return json.loads(arquivo.read_text(encoding="utf-8"))


def salvar_json_atomico(caminho, conteudo):
    """Grava JSON em arquivo temporario e substitui o destino ao concluir."""
    arquivo = Path(caminho)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    temporario = arquivo.with_suffix(arquivo.suffix + ".tmp")
    temporario.write_text(
        json.dumps(conteudo, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporario.replace(arquivo)


def _copiar_padrao(padrao):
    return json.loads(json.dumps(padrao))


def ler_json_com_backup(caminho, padrao, ao_criar_backup=None):
    """Aplica a politica legada do runtime: dict valido ou padrao profundo.

    Se o arquivo existente estiver ilegivel/corrompido, tenta preservar uma copia
    com timestamp antes de devolver o padrao. O callback opcional recebe o backup.
    """
    arquivo = Path(caminho)
    if not arquivo.exists():
        return _copiar_padrao(padrao)

    try:
        dados = ler_json(arquivo)
        return dados if isinstance(dados, dict) else _copiar_padrao(padrao)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        try:
            backup = arquivo.with_suffix(
                f".corrompido_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            )
            shutil.copy2(arquivo, backup)
            if ao_criar_backup is not None:
                ao_criar_backup(backup)
        except OSError:
            pass
        return _copiar_padrao(padrao)
