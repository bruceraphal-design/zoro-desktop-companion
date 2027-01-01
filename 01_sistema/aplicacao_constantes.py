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
    try:
        config["fps"] = max(10, min(fps_maximo, int(config["fps"])))
        config["velocidade"] = max(0.25, min(2.0, float(config["velocidade"])))
        for chave in ("animacoes", "som", "pausado", "avatar_vivo"):
            if type(config[chave]) is not bool:
                config[chave] = padrao[chave]
    except (TypeError, ValueError):
        config.update(padrao)
    return config


CANVAS_SPRITE = (280, 360)
FPS_MAXIMO = 30
FUNDO_TRANSPARENTE = "#FF00FF"
CONFIG_PADRAO = {"velocidade":1.0,"fps":30,"animacoes":True,"som":False,"pausado":False,"avatar_vivo":True}
# Registro central: (duracao_por_frame, repetir, estado_apos_concluir).
ANIMATION_REGISTRY = {
 "idle": (0.34, True, None), "walk": (0.16, True, None),
 "run": (0.105, True, None), "jump": (0.13, False, "fall"),
 "fall": (0.16, True, None), "land": (0.12, False, "idle"),
 "sleep": (0.55, True, None), "wake": (0.16, False, "idle"),
 "think": (0.30, True, None), "happy": (0.18, True, None),
 "angry": (0.20, True, None), "surprised": (0.16, False, "idle"),
 "blink": (0.12, False, "idle"), "training": (0.19, False, "idle"),
 "sword": (0.11, False, "idle"),
}
ANIMACOES = ANIMATION_REGISTRY
ESTADOS_SPRITE = tuple(ANIMACOES)
SPRITE_DO_ESTADO = {"IDLE":"idle","WALK":"walk","RUN":"run","JUMP":"jump","FALL":"fall","LAND":"land",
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
