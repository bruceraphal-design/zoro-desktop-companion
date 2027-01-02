class Agente5:
    def validar(self,texto):
        proibido=('CHAVE_GROQ','CHAVE_GEMINI','CHAVE_NVIDIA','CHAVE_COHERE','os.remove','shutil.rmtree')
        return not any(p in str(texto) for p in proibido)
