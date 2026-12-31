# Quem controla o que voce ve sao os AGENTES, nao a pasta
NIVEL_ATUAL = 1
def agente2_pode_mostrar(comando):
    return comando["nivel"] <= NIVEL_ATUAL
# Agente1 le tudo pra corrigir, mas nao ensina nivel acima
# Agente5 le tudo pra conferir
