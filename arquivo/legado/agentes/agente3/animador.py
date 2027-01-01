import math
class Agente3:
    def __init__(self):
        self.squash=self.squash_alvo=1.0
        self.tilt=self.tilt_alvo=0.0
        self.breath=0.0
    def atualizar(self,dt,estado,agora):
        self.squash+=(self.squash_alvo-self.squash)*min(1.0,dt*10)
        self.tilt+=(self.tilt_alvo-self.tilt)*min(1.0,dt*8)
        self.breath=math.sin(agora*2.1)*0.012 if estado=='IDLE' else 0.0
    def antecipacao(self):
        self.squash,self.squash_alvo=0.82,1.0
    def impacto(self):
        self.squash,self.squash_alvo=0.72,1.0
