import time
from datetime import datetime
from pathlib import Path
class Agente1:
    def __init__(self, chaves, pasta):
        self.chaves=chaves
        self.provedores=['groq','gemini','nvidia','cohere']
        self.atual=0
        self.falhas={n:0 for n in self.provedores}
        self.bloqueado={n:0 for n in self.provedores}
        self.log_arq=Path(pasta)/'logs'/'agente_log.txt'
    def ordem(self):
        return self.provedores[self.atual:]+self.provedores[:self.atual]
    def tem_chave(self,nome):
        return bool(self.chaves.get(nome))
    def anotar(self,texto):
        try:
            self.log_arq.parent.mkdir(exist_ok=True)
            with self.log_arq.open('a',encoding='utf-8') as f:
                f.write(f'[{datetime.now():%d/%m %H:%M:%S}] [AGENTE1] {texto}\n')
        except OSError: pass
    def sucesso(self,nome):
        self.falhas[nome]=0
        print(f'[AGENTE1] Respondeu: {nome}')
    def falhou(self,nome,erro):
        self.falhas[nome]+=1
        self.anotar(f'FALHA {nome}: {erro}')
        if '429' in str(erro) or 'quota' in str(erro).lower():
            self.bloqueado[nome]=time.time()+600
            print(f'[AGENTE1] {nome} sem cota')
            self.trocar()
        elif self.falhas[nome]>=3:
            self.trocar()
    def trocar(self):
        for _ in range(4):
            self.atual=(self.atual+1)%4
            nome=self.provedores[self.atual]
            if self.tem_chave(nome) and time.time()>=self.bloqueado[nome]:
                print(f'[AGENTE1] IA ativa: {nome}')
                return nome
