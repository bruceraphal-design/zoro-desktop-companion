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
    # Migracao unica (decisao do Raphael, 2027-01-01): Live2D desligado
    # por padrao. Config antiga salva com true nao reabre a janela; quem
    # quiser religar depois coloca avatar_live2d=true de novo (a marca
    # abaixo impede a migracao de desligar outra vez).
    if config.get("avatar_live2d_migracao_desligado") is not True:
        config["avatar_live2d"] = False
        config["avatar_live2d_migracao_desligado"] = True
    try:
        config["fps"] = max(10, min(fps_maximo, int(config["fps"])))
        config["velocidade"] = max(0.25, min(2.0, float(config["velocidade"])))
        for chave in ("animacoes", "som", "pausado", "avatar_live2d"):
            if type(config[chave]) is not bool:
                config[chave] = padrao[chave]
    except (TypeError, ValueError):
        config.update(padrao)
    return config


FPS_MAXIMO = 30
FUNDO_TRANSPARENTE = "#FF00FF"
CONFIG_PADRAO = {"velocidade":1.0,"fps":30,"animacoes":True,"som":False,"pausado":False,"avatar_live2d":False}
# Registro central: (duracao_total_segundos, repetir, estado_apos_concluir).
# Sem sprites: o tempo e o movimento corporal alimentam o avatar vivo.
ANIMATION_REGISTRY = {
 "idle": (1.36, True, None), "walk": (0.64, True, None),
 "run": (0.42, True, None), "jump": (0.39, False, "fall"),
 "fall": (0.32, True, None), "land": (0.36, False, "idle"),
 "sleep": (1.10, True, None), "wake": (0.48, False, "idle"),
 "think": (0.60, True, None), "happy": (0.54, True, None),
 "angry": (0.40, True, None), "surprised": (0.32, False, "idle"),
 "blink": (0.12, False, "idle"), "training": (0.76, False, "idle"),
 "sword": (0.33, False, "idle"),
}
ANIMACOES = ANIMATION_REGISTRY
ANIMACAO_DO_ESTADO = {"IDLE":"idle","WALK":"walk","RUN":"run","JUMP":"jump","FALL":"fall","LAND":"land",
 "SLEEP":"sleep","WAKE":"wake","THINK":"think","HAPPY":"happy","ANGRY":"angry","SURPRISED":"surprised",
 "TRAINING":"training","ATTACK":"sword","BLINK":"blink","DRAGGING":"surprised","TALK":"idle"}
TRANSICOES = {
 "IDLE":{"WALK","RUN","JUMP","SLEEP","THINK","HAPPY","ANGRY","SURPRISED","TRAINING","ATTACK","DRAGGING","TALK","BLINK","IDLE"},
 "WALK":{"IDLE","RUN","JUMP","DRAGGING","WALK","THINK","HAPPY","TALK"},
 "RUN":{"IDLE","WALK","JUMP","DRAGGING","RUN","TALK"},
 "JUMP":{"FALL","DRAGGING"}, "FALL":{"LAND","DRAGGING"},
 "LAND":{"IDLE","WALK","RUN","DRAGGING","JUMP","TALK"},
 "SLEEP":{"WAKE","DRAGGING"}, "WAKE":{"IDLE","DRAGGING","TALK"},
 "THINK":{"IDLE","DRAGGING","HAPPY","ANGRY","TALK"}, "HAPPY":{"IDLE","WALK","TALK","DRAGGING"},
 "ANGRY":{"IDLE","DRAGGING","TALK"}, "SURPRISED":{"IDLE","DRAGGING","TALK"},
 "TRAINING":{"IDLE","ATTACK","DRAGGING","TALK"}, "ATTACK":{"IDLE","DRAGGING","TALK"},
 "DRAGGING":{"IDLE","FALL","JUMP","LAND"}, "TALK":{"IDLE","DRAGGING","HAPPY","ANGRY","THINK"},
}
PROTEGIDOS = {"WAKE", "LAND", "JUMP", "FALL"}

LARGURA_JANELA, ALTURA_JANELA = 320, 480
LARGURA_PERSONAGEM, ALTURA_PERSONAGEM = 260, 340
