import random
class Agente2:
    def decidir(self,estado,estado_atual,ocupado):
        if ocupado or estado_atual in ('WAKE','LAND','JUMP','FALL','SLEEP'): return None
        if estado.energia<0.30: return 'dormir'
        opcoes=['andar','pensar','feliz','parado']
        if estado.energia>0.60: opcoes+=['treinar','pular']
        if estado.tedio>0.55 and estado.energia>0.70: opcoes+=['correr','atacar']
        escolha=random.choice(opcoes)
        return 'parado' if estado.em_cooldown(escolha) else escolha
