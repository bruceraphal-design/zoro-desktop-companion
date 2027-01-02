"""Constantes e ajudantes puros da composicao do aplicativo."""
import json
import unicodedata


def sem_acento(texto):
    return "".join(
        c
        for c in unicodedata.normalize("NFKD", str(texto).lower())
        if not unicodedata.combining(c)
    ).strip(" ?!.")


def carregar_chaves(caminho):
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        return dados if isinstance(dados, dict) else {}
    except Exception:
        return {}


def validar_config(config, padrao, fps_maximo):
    for chave, valor in padrao.items():
        config.setdefault(chave, valor)
    # Avatar removido (decisao do Raphael, 2027-01-01): chaves antigas
    # de avatar saem da config salva, sem afetar o restante.
    for chave_antiga in ("avatar_live2d", "avatar_live2d_migracao_desligado", "animacoes"):
        config.pop(chave_antiga, None)
    try:
        config["fps"] = max(10, min(fps_maximo, int(config["fps"])))
        config["velocidade"] = max(0.25, min(2.0, float(config["velocidade"])))
        for chave in ("som", "pausado"):
            if type(config[chave]) is not bool:
                config[chave] = padrao[chave]
    except (TypeError, ValueError):
        config.update(padrao)
    return config


FPS_MAXIMO = 30
CONFIG_PADRAO = {"velocidade":1.0,"fps":30,"som":False,"pausado":False}
LARGURA_JANELA, ALTURA_JANELA = 420, 600
