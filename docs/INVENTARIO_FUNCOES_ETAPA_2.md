# Inventário de funções e contratos — Etapa 2

**Código auditado:** commit `8bc3a00a258905de14e99a5dcba54ccd4789d5d0` (correções finais de contrato por Ludo; 2.10 e 2.11 preservadas). Os commits posteriores `f6ae948` e `4a8e824` não alteram comportamento da aplicação.  
**Objetivo:** registrar dono, chamador e evidência de teste; identificar duplicação e código sem chamador.  
**Escopo:** módulos da sala de estudos, runtime, serviço central, Oficina e agentes.

## 1. Sala de estudos

| Arquivo | Função/método | Responsabilidade e chamador |
|---|---|---|
| `aulas.py` | `JanelaAulas.__init__` | Inicializa fachada, serviço obrigatório, catálogo e janela; chamado por `aplicacao.py:abrir_aulas`. |
| `aulas.py` | `_registro` | Projeta progresso de um tópico para a interface. |
| `aulas.py` | `_atualizar_lista_aulas` | Atualiza tópicos liberados e seleção atual. |
| `aulas.py` | `_atualizar_progresso_ui`, `_atualizar_recomendacao` | Atualizam indicadores e recomendação depois de ações do aluno. |
| `aulas.py` | `_atualizar_rolagem`, `_redimensionar_conteudo`, `_rolar` | Mantêm a área de conteúdo navegável. |
| `aulas.py` | `_secao`, `_texto`, `_codigo`, `_desenho` | Constroem blocos de aula; `_codigo` oferece explicação sob demanda. |
| `aulas.py` | `_mostrar_explicacao_linhas` | Abre explicação linha a linha de exemplo/desafio quando solicitado. |
| `aulas.py` | `_colorir`, `_copiar` | Apresentação e cópia de código. |
| `aulas.py` | `exibir_aula` | Monta o conteúdo do tópico selecionado. |
| `aulas.py` | `concluir` | Registra leitura pelo serviço; não concede domínio. |
| `aulas.py` | `selecionar`, `anterior`, `proxima` | Navegação entre tópicos liberados. |
| `aulas.py` | `fechar` | Encerra a janela da sala. |
| `aulas_exercicio.py` | `_exercicio` | Apresenta questão e stub de código; chama `_corrigir_exercicio`. |
| `aulas_exercicio.py` | `_mostrar_dica` | Solicita dica ao serviço, respeitando tentativa independente. |
| `aulas_exercicio.py` | `_contestar_questao` | Registra contestação no serviço central. |
| `aulas_exercicio.py` | `_mostrar_resposta` | Revela resposta e marca a tentativa como assistida. |
| `aulas_exercicio.py` | `_corrigir_exercicio` | Chama avaliação central e, após acerto de código, oferece sugestões AST. |
| `aulas_montagem.py` | `_montar` | Cria a janela, barra lateral e comandos de navegação. |
| `aulas_progresso.py` | `mostrar_progresso` | Exibe painel de indicadores do serviço. |
| `aulas_recursos.py` | `mostrar_busca_local` | Busca offline, filtro por assunto, favoritos e histórico. |
| `aulas_recursos.py` | `mostrar_mapa_trilha` | Mostra estados, dependências, motivos e próximos passos; nós futuros não abrem conteúdo. |
| `aulas_recursos.py` | `mostrar_referencia_rapida` | Abre objetivo, explicação e erros frequentes do tópico. |
| `aulas_sessoes.py` | `abrir_diagnostico` | Abre diagnóstico/test-out do serviço. |
| `aulas_sessoes.py` | `mostrar_sessao_mista` | Consome fila mista e apresenta conceito/prática e stubs. |
| `aulas_sessoes.py` | `mostrar_oficina` | Apresenta desafios e envia avaliação/dicas ao serviço. |
| `aulas_base.py` | `ler_json`, `salvar_json` | Compatibilidade de persistência da interface; escrita atômica delegada ao módulo compartilhado. |
| `aulas_base.py` | `explicar_linha` | Explica sintaxe e tokens regex comuns; usado por `_mostrar_explicacao_linhas`. |
| `aulas_base.py` | `avaliar_expressao` | Interpretador AST restrito usado por `simular_saida`; não executa código arbitrário. |
| `aulas_base.py` | `simular_saida` | Simula subconjunto de exemplos; testado em `test_sala_aulas.py`. |
| `aulas_base.py` | `exercicio_para` | Adaptador de exercícios do catálogo, preservado na API pública. |

### Código removido

- `JanelaAulas._linha_a_linha` foi removido na 2.12: a busca de chamadores encontrou somente a definição. A explicação atual é `_mostrar_explicacao_linhas`, sob demanda.
- Imports explícitos redundantes de helpers em `aulas_exercicio.py`, `aulas_recursos.py` e `aulas_sessoes.py` foram removidos; os mixins usam a base compartilhada.

## 2. Runtime e ciclo de vida

| Arquivo | Função | Responsabilidade e evidência |
|---|---|---|
| `aplicacao.py` | `main` | Compõe `CicloVidaAplicacao`, chama `_executar` e garante `encerrar` em `finally`. |
| `aplicacao.py` | `_executar` | Inicializa runtime, serviço central, agentes, janela e callbacks. |
| `aplicacao.py` | `_garantir_instancia_unica`, `_liberar_instancia_unica` | Mutex/lock da instância do aplicativo. |
| `aplicacao.py` | `carregar_json`, `salvar_json_atomico`, `salvar_config` | Leitura e persistência de configuração/runtime. |
| `aplicacao.py` | `enviar_ui`, `texto_protegido`, `obter_historico_ia` | Comunicação com a UI e histórico protegido. |
| `aplicacao.py` | `abrir_programa`, `aguardar_cerebro` | Integração de comandos e fila do cérebro. |
| `aplicacao.py` | `pos_x`, `pos_y`, `_fonte`, `formatar_linhas_codigo` | Geometria e apresentação. |
| `aplicacao.py` | `falar`, `mostrar_codigo`, `abrir_caixa`, `preparar_caixa`, `finalizar_caixa`, `enviar_texto_caixa` | Interação visual/voz e caixa de entrada. |
| `aplicacao.py` | `fechar_programa`, `fechar_codigo` | Fechamento de janelas e delegação ao ciclo de vida. |
| `aplicacao.py` | `abrir_aulas` | Constrói `JanelaAulas` com o serviço central. |
| `aplicacao.py` | `iniciar_windows`, `alternar_pausa`, `ocultar_zoro`, `mostrar_zoro`, `alternar_visibilidade_zoro`, `acao_menu`, `abrir_painel_tarefas` | Callbacks de controles, menus e eventos do personagem. |
| `aplicacao_constantes.py` | `sem_acento`, `carregar_chaves`, `validar_config` | Helpers puros e configuração. |
| `ciclo_vida.py` | `CicloVidaAplicacao.__init__`, `encerrando`, `registrar_limpeza`, `registrar_limpeza_antes_de_ativar`, `_executar_limpeza`, `encerrar` | Registro ordenado, idempotente e centralizado de limpeza; `main` usa o contrato em `finally`. |

**Limite residual:** os callbacks do runtime continuam como funções locais dentro de `_executar`, porque fecham sobre janela, filas, estado e recursos do runtime. A extração para um objeto de callbacks exigiria explicitar esse contexto e é uma refatoração separada. `aplicacao.py` tem 597 linhas, dentro do limite de 600; a trava de CI impede crescimento silencioso.

## 3. Oficina de Consertos

| Arquivo | Função | Responsabilidade |
|---|---|---|
| `oficina.py` | `entrada_segura`, `saida_segura`, `rastrear` | Entrada/saída e rastreio do subprocesso didático. |
| `oficina.py` | `validar_codigo_restrito`, `executar_codigo_isolado` | AST allowlist, timeout e subprocesso restrito. |
| `oficina.py` | `construir_desafios`, `gerar_variantes_do_catalogo`, `validar_desafio` | Geração e validação de desafios. |
| `oficina.py` | `_executar_caso`, `testar_conserto` | Casos visíveis/ocultos e correção do aluno. |
| `oficina.py` | `traduzir_erro`, `rastrear_codigo` | Tradução didática e rastreio textual. |
| `oficina.py` | `gerar_variantes` | Mutação reproduzível de exemplos compatíveis. |
| `oficina_modelos.py` | `_casos`, `_modelos` | Dados/padrões didáticos separados da execução. |

## 4. Serviço central e agentes

| Camada | Funções/métodos | Contrato |
|---|---|---|
| `ServicoAprendizado` | `hoje`, `carregar_progresso`, `carregar_progressos`, `recomendacao`, `nivel_atual`, `topicos_disponiveis`, `topico_liberado` | Única fonte de progresso, nível, pré-requisitos e acesso. |
| `ServicoAprendizado` | `abrir`, `concluir_leitura`, `avaliar`, `fila_estudo_mista`, `diagnosticar`, `usar_dica`, `registrar_contestacao`, `indicadores_adaptativos`, `resumo` | Operações pedagógicas usadas pela interface. |
| `ServicoAprendizado` | `listar_desafios_conserto`, `explicar_erro_python`, `buscar_erro_python`, `dica_conserto`, `avaliar_conserto` | Fachada única da Oficina e da taxonomia. |
| `agentes/base.py` | `configurar_servico_aprendizado`, `contexto_aprendizado`, `consultar_erro_python`, `carregar_comandos`, `buscar_comando`, `nivel_atual`, `pode_mostrar` | Os agentes leem catálogo, nível, erros e bloqueios pelo serviço; sem serviço, não carregam catálogo nem liberam conteúdo. |
| `agentes/base.py` | `_ler_json`, `_salvar_json`, `consultar_observacao`, `registrar_observacao` | Persistência de observações/memória do agente; não é progresso de aprendizagem. |
| Agente Professor | `buscar`, `responder` | Consulta conteúdo liberado e erro pela base conectada ao serviço. |
| Agente Memória | `registrar_aprendizado`, `consultar_aprendizado`, `responder` | Observações e contexto de progresso do serviço. |

## 5. Duplicação, funções sem chamador e fronteiras

- Progresso: não há contador paralelo na interface/agentes; a fachada `ServicoAprendizado` é a única porta para evidências e domínio.
- Catálogo: agentes agora leem `ServicoAprendizado.catalogo`; não fazem leitura direta de `comandos.json`. Sem serviço configurado, não exibem conteúdo.
- Erros: busca da taxonomia é delegada a `ServicoAprendizado.buscar_erro_python`.
- Observações do Agente Memória continuam em seu arquivo próprio; não devem ser confundidas com progresso/domínio.
- `JanelaAulas._linha_a_linha` era função privada sem chamadores e foi removida.
- Imports redundantes de helpers nos mixins foram removidos.
- `aplicacao.py` mantém callbacks locais por dependência de closure; é uma dívida documentada, não uma função morta.
- `MEMORY_FILE` permanece como caminho legado exposto por compatibilidade, mas `nivel_atual` não lê esse arquivo: nível vem do serviço.
- A busca de texto no inventário não prova ausência global de uso dinâmico; callbacks Tkinter são conectados por `command=`, `bind` e closures.

## 6. Evidências de teste

- `test_aprendizado_contratos.py`: interface → API do serviço; aplicação → configuração do serviço para agentes; agente → catálogo/nível/erros do serviço; catálogo → esquema/suficiência; API pública da fachada de aulas.
- `test_agentes.py` e `test_agente_memoria.py`: bloqueio sem serviço, contexto e observações.
- `test_manual_python.py`, `test_base_conhecimento.py`: esquema, tipos, stubs e suficiência.
- `test_aprendizado_servico.py`: regras do serviço e persistência.
- `test_oficina_consertos.py`, `test_aprendizado_oficina_servico.py`: executor restrito, mutações e integração.
- `test_organizacao_tamanhos.py`: todos os módulos de `01_sistema` até 600 linhas e classes até 400, sem exceções.
- `test_sala_aulas.py`: simulador e explicação de linhas.

A CI #53090506308 passou no head 88bc: 443 testes, 2 skips esperados em Python 3.10, 3.11 e 3.12; Windows aprovado. A execução posterior #53091015236 falhou no head adc1 por regex inválida no teste de contrato. Ludo corrigiu os contratos e reportou execução local de **452 testes, 2 skips, OK** no head 8bc3a00. Essa execução não é CI. Não há GitHub Actions run registrada no head documental atual; a CI precisa ser confirmada no head final antes do encerramento.
