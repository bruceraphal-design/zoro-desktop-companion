# Revisão geral da Etapa 2 — prova item a item

Parte do implementador (executada pelo Ludo a pedido de Raphael). Evidência: `tests/test_revisao_geral_comandos.py`, `tests/test_revisao_geral_ludo.py`, `tests/test_atalhos_tk.py` e suíte completa.

## Menu de tarefas e botão direito

| Item | Resultado | Evidência |
|---|---|---|
| opção `aulas` | ação real, executa sem erro, painel não duplica | test_revisao_geral_ludo |
| opção `caminhar` | ação real, executa sem erro, painel não duplica | test_revisao_geral_ludo |
| opção `colaborador` | ação real, executa sem erro, painel não duplica | test_revisao_geral_ludo |
| opção `conversar` | ação real, executa sem erro, painel não duplica | test_revisao_geral_ludo |
| opção `correr` | ação real, executa sem erro, painel não duplica | test_revisao_geral_ludo |
| opção `descansar` | ação real, executa sem erro, painel não duplica | test_revisao_geral_ludo |
| opção `espada` | ação real, executa sem erro, painel não duplica | test_revisao_geral_ludo |
| opção `flashcards` | ação real, executa sem erro, painel não duplica | test_revisao_geral_ludo |
| opção `notas` | ação real, executa sem erro, painel não duplica | test_revisao_geral_ludo |
| opção `ocultar` | ação real, executa sem erro, painel não duplica | test_revisao_geral_ludo |
| opção `pausar` | ação real, executa sem erro, painel não duplica | test_revisao_geral_ludo |
| opção `pular` | ação real, executa sem erro, painel não duplica | test_revisao_geral_ludo |
| opção `sair` | ação real, executa sem erro, painel não duplica | test_revisao_geral_ludo |
| opção `treinar` | ação real, executa sem erro, painel não duplica | test_revisao_geral_ludo |
| botão direito no robô | abre o painel de tarefas | test_revisao_geral_comandos |
| clique duplo no robô | abre o painel de tarefas | interacoes_tk + teste de gestos |

## Comandos de texto locais e atalhos

| Item | Resultado | Evidência |
|---|---|---|
| `pesquisar no youtube X` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `abrir canal X` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `tocar X` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `youtube` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `spotify` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `whatsapp` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `abrir bloco de notas` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `abrir calculadora` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `pesquisar no google X` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `pesquisar X` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `abrir site X` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `google` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `nota: X` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `minhas notas` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `resumo da conversa` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `limpar historico + confirmar/cancelar` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `lembrar X em N` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `foco N` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `organizar downloads (pede confirmação)` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `resumo do meu dia` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `revisar` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| `negação (nao abrir...)` | responde e executa (navegador/programa simulados) | test_revisao_geral_comandos |
| atalho Ctrl+Shift+Q fechar | handler registrado e executa | test_atalhos_tk / test_revisao_geral_comandos |
| atalho Ctrl+Shift+P pausar | handler registrado e executa | test_atalhos_tk / test_revisao_geral_comandos |
| atalho Ctrl+Alt+Z mostrar/ocultar (Windows) | handler registrado e executa | test_atalhos_tk / test_revisao_geral_comandos |
| atalho Ctrl+F busca | handler registrado e executa | test_atalhos_tk / test_revisao_geral_comandos |
| atalho Ctrl+R atualizar progresso | handler registrado e executa | test_atalhos_tk / test_revisao_geral_comandos |
| atalho Ctrl+Enter enviar sessão/oficina | handler registrado e executa | test_atalhos_tk / test_revisao_geral_comandos |
| atalho Enter/Esc caixa de conversa e janelas | handler registrado e executa | test_atalhos_tk / test_revisao_geral_comandos |

## Funções públicas dos módulos da Etapa 2

| Item | Resultado | Evidência |
|---|---|---|
| `analisador.py:analisar_codigo` | chamador real ou teste (13 referências externas) | test_revisao_geral_comandos |
| `avaliador.py:ResultadoAvaliacao` | chamador real ou teste (2 referências externas) | test_revisao_geral_comandos |
| `avaliador.py:avaliar_tentativa` | chamador real ou teste (16 referências externas) | test_revisao_geral_comandos |
| `estrategias.py:estimar_dominio_habilidades` | chamador real ou teste (4 referências externas) | test_revisao_geral_comandos |
| `estrategias.py:questoes_problematicas` | chamador real ou teste (10 referências externas) | test_revisao_geral_comandos |
| `estrategias.py:montar_fila_mista` | chamador real ou teste (8 referências externas) | test_revisao_geral_comandos |
| `estrategias.py:progresso_de_constancia` | chamador real ou teste (3 referências externas) | test_revisao_geral_comandos |
| `estrategias.py:diagnostico_topico` | chamador real ou teste (3 referências externas) | test_revisao_geral_comandos |
| `mapa.py:montar_mapa_trilha` | chamador real ou teste (5 referências externas) | test_revisao_geral_comandos |
| `modelo.py:EstadoTopico` | chamador real ou teste (85 referências externas) | test_revisao_geral_comandos |
| `modelo.py:TransicaoAprendizadoInvalida` | chamador real ou teste (3 referências externas) | test_revisao_geral_comandos |
| `modelo.py:CriterioDominio` | chamador real ou teste (6 referências externas) | test_revisao_geral_comandos |
| `modelo.py:CriterioDificuldade` | chamador real ou teste (4 referências externas) | test_revisao_geral_comandos |
| `modelo.py:EvidenciaAprendizado` | chamador real ou teste (21 referências externas) | test_revisao_geral_comandos |
| `modelo.py:ProgressoTopico` | chamador real ou teste (73 referências externas) | test_revisao_geral_comandos |
| `modelo.py:evidencias_independentes` | chamador real ou teste (7 referências externas) | test_revisao_geral_comandos |
| `modelo.py:criterio_dominio_atingido` | chamador real ou teste (11 referências externas) | test_revisao_geral_comandos |
| `modelo.py:revisao_vencida` | chamador real ou teste (17 referências externas) | test_revisao_geral_comandos |
| `modelo.py:habilidades_com_dificuldade` | chamador real ou teste (8 referências externas) | test_revisao_geral_comandos |
| `modelo.py:abrir_topico` | chamador real ou teste (10 referências externas) | test_revisao_geral_comandos |
| `modelo.py:marcar_estudado` | chamador real ou teste (8 referências externas) | test_revisao_geral_comandos |
| `modelo.py:registrar_evidencia` | chamador real ou teste (27 referências externas) | test_revisao_geral_comandos |
| `oficina.py:CodigoDesafioInvalido` | chamador real ou teste (1 referências externas) | test_revisao_geral_comandos |
| `oficina.py:executar_codigo_isolado` | chamador real ou teste (4 referências externas) | test_revisao_geral_comandos |
| `oficina.py:construir_desafios` | chamador real ou teste (11 referências externas) | test_revisao_geral_comandos |
| `oficina.py:gerar_variantes_do_catalogo` | chamador real ou teste (3 referências externas) | test_revisao_geral_comandos |
| `oficina.py:validar_desafio` | chamador real ou teste (8 referências externas) | test_revisao_geral_comandos |
| `oficina.py:testar_conserto` | chamador real ou teste (5 referências externas) | test_revisao_geral_comandos |
| `oficina.py:traduzir_erro` | chamador real ou teste (2 referências externas) | test_revisao_geral_comandos |
| `oficina.py:rastrear_codigo` | chamador real ou teste (3 referências externas) | test_revisao_geral_comandos |
| `oficina.py:gerar_variantes` | chamador real ou teste (4 referências externas) | test_revisao_geral_comandos |
| `painel.py:montar_dados_painel` | chamador real ou teste (8 referências externas) | test_revisao_geral_comandos |
| `recomendador.py:CatalogoAprendizadoInvalido` | chamador real ou teste (8 referências externas) | test_revisao_geral_comandos |
| `recomendador.py:ResultadoRecomendacao` | chamador real ou teste (2 referências externas) | test_revisao_geral_comandos |
| `recomendador.py:validar_catalogo` | chamador real ou teste (11 referências externas) | test_revisao_geral_comandos |
| `recomendador.py:recomendar_topicos` | chamador real ou teste (16 referências externas) | test_revisao_geral_comandos |
| `recursos.py:buscar_recursos` | chamador real ou teste (11 referências externas) | test_revisao_geral_comandos |
| `recursos.py:carregar_preferencias` | chamador real ou teste (5 referências externas) | test_revisao_geral_comandos |
| `recursos.py:alternar_favorito` | chamador real ou teste (4 referências externas) | test_revisao_geral_comandos |
| `recursos.py:registrar_acesso` | chamador real ou teste (3 referências externas) | test_revisao_geral_comandos |
| `repositorio.py:DadosAprendizadoInvalidos` | chamador real ou teste (8 referências externas) | test_revisao_geral_comandos |
| `repositorio.py:documento_vazio` | chamador real ou teste (2 referências externas) | test_revisao_geral_comandos |
| `repositorio.py:validar_documento` | chamador real ou teste (3 referências externas) | test_revisao_geral_comandos |
| `repositorio.py:progresso_para_registro` | chamador real ou teste (2 referências externas) | test_revisao_geral_comandos |
| `repositorio.py:registro_para_progresso` | chamador real ou teste (6 referências externas) | test_revisao_geral_comandos |
| `repositorio.py:RepositorioAprendizado` | chamador real ou teste (10 referências externas) | test_revisao_geral_comandos |
| `repositorio.py:migrar_dados_legados` | chamador real ou teste (13 referências externas) | test_revisao_geral_comandos |
| `servico.py:ServicoAprendizado` | chamador real ou teste (11 referências externas) | test_revisao_geral_comandos |

## Correções desta rodada

- `oficina.rastrear_codigo` estava pública sem chamador: ligada à fachada central `ServicoAprendizado.rastrear_codigo`.
- Helpers internos expostos como públicos foram privatizados: `_normalizar_texto`, `_normalizar_busca`, `_validar_codigo_restrito`, `_ResultadoExecucao`.
- Nenhuma função morta restante; nenhuma opção de menu sem ação; nenhum comando local sem resposta.
- Comandos que mexem em arquivos (`downloads`, `fazer backup do codigo`, `ver codigo`, `confirmar organizar`) não foram executados de verdade na prova automatizada para não tocar nos arquivos do usuário; o caminho de confirmação de `organizar downloads` foi provado.
