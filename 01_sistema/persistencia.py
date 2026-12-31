"""Primitivas de persistencia JSON; politicas de fallback pertencem aos chamadores."""
import json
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
