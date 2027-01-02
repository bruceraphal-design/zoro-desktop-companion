class Agente4:
    def fps(self,estado):
        return 15 if estado in ('IDLE','SLEEP') else 60
    def limpar_historico(self,dados,salvar):
        if len(dados.get('historico',[]))>30:
            dados['historico']=dados['historico'][-30:]
            salvar()
