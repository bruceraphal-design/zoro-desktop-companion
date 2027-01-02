# Subetapa 2.10 — reciclagem de referências

**Estado:** implementação em revisão; aguardando CI e revisão independente de Ludo.  
**Escopo:** somente Etapa 2. Nenhum conteúdo de Etapa 3 foi antecipado.

## Inventário após a reciclagem

- **59 tópicos** no catálogo Python.
- **245 exercícios:** 189 independentes e 56 guiados. Cada tópico continua com pelo menos três exercícios avaliáveis independentemente.
- **118 desafios-base** da Oficina: dois por tópico.
- Busca local: tópicos, exercícios, taxonomia de erros e desafios da Oficina.
- **213 exercícios de conceito** e **32 de prática**, identificados explicitamente no catálogo.

## 1. roadmap.sh — mapa visual de trilha

| Item | Auditoria |
|---|---|
| Já existia | Grafo de pré-requisitos, níveis, estados de domínio e recomendador em `recomendador.py`; painel de progresso em `painel.py`. |
| Adicionado | `aprendizado/mapa.py` projeta cada tópico como nó com estado, pré-requisitos, motivo de bloqueio/liberação e indicação do próximo passo. A sala oferece o Mapa da Trilha; nós liberados abrem o recurso contextual. |
| Trilha futura | HTML, CSS e JavaScript aparecem somente como nós futuros sem conteúdo, exercícios ou desbloqueio. |
| Descartado | Importar roadmap externo, sincronizar mapas remotos ou criar conteúdo web nesta etapa. Isso exigiria rede e ampliaria o escopo antes da base Python estar fechada. |

O mapa distingue dominado, praticando, bloqueado, próximo passo, disponível e revisão vencida. A revisão vencida tem precedência visual sobre o estado dominado para não esconder uma revisão pendente.

## 2. DevDocs — referência local e busca rápida

| Item | Auditoria |
|---|---|
| Já existia | Catálogo local `comandos.json`, 58 tópicos anteriores e taxonomia local de erros da Oficina. |
| Adicionado | `aprendizado/recursos.py` busca por tópico, explicação, erro comum, exercício, erro Python e desafio da Oficina. A normalização ignora acentos/caixa e a pontuação tolera pequenos erros de digitação. |
| Navegação | A busca filtra por todos, tópicos, erros, exercícios ou Oficina; também permite restringir o resultado a um assunto/tópico específico. Atualiza enquanto o termo é digitado; Enter executa a busca e Ctrl+F foca o campo. |
| Preferências | Favoritos e histórico recente podem ser abertos novamente; um resultado da Oficina abre o desafio exato, e cada nó liberado do mapa oferece abertura do tópico e da referência contextual. São gravados atomicamente em `referencias_estudo.json`, arquivo local ignorado pelo Git. |
| Descartado | Baixar documentação externa em massa, criar índice de sites de terceiros, sincronizar favoritos ou usar serviço remoto. Isso aumentaria armazenamento, dependências e custo no notebook de 4 GB/HD; também não é necessário para pesquisar o catálogo próprio. |

A busca processa 59 tópicos, 245 exercícios, a taxonomia de erros e 118 desafios-base. Não faz requisições de rede nem executa código encontrado.

## 3. regex101 — explicação contextual e novo tópico

| Item | Auditoria |
|---|---|
| Já existia | Explicador heurístico de linhas, exemplos comentados, dicas em camadas e testes visíveis/ocultos na Oficina. |
| Adicionado | Botão de explicação linha a linha sob demanda no exemplo e no código defeituoso da Oficina; explicações contextuais para `re.fullmatch`, `re.search`, strings raw e tokens básicos `\d`, `\w`, conjuntos e quantificadores. |
| Referência | Botão Referência Rápida no tópico atual, com objetivo, uso, explicação e erros frequentes. |
| Novo tópico | `expressoes_regulares` (nível 4), com pré-requisitos, explicação, exemplo comentado válido, erros comuns e cinco exercícios independentes. Ensina formatos simples de telefone/e-mail com `re.fullmatch`. |
| Oficina | O novo tópico recebe dois desafios de conserto-base pelo gerador existente; teste dedicado valida os dois. |
| Limites | A regex de e-mail é didática: verifica formato aproximado, não existência de domínio, caixa postal ou entrega. |
| Descartado | Construir um IDE de regex em tempo real com motor de correspondências/grupos e visualizador completo. A reciclagem autorizada prioriza explicação sob demanda e fundamentos offline, sem criar uma ferramenta pesada paralela. |

Nenhum texto, exemplo ou código dos sites foi copiado. O conteúdo do tópico foi escrito para o catálogo do Zoro.

## 4. Exercism — conceito, prática e refatoração

| Item | Auditoria |
|---|---|
| Já existia | Pré-requisitos dominados, exercícios estruturados, avaliador determinístico, sessão mista e Oficina de Consertos. |
| Adicionado | Todos os 245 exercícios declaram `tipo_exercicio`: conceito ou prática. A sessão mista prioriza conceito em tópico novo/reforço/revisão e prática em transferência, com fallback para catálogos antigos. A interface mostra o tipo escolhido. |
| Stubs | Exercícios de código recebem um comentário inicial orientador em editor multilinha, tanto na aula quanto na sessão mista. O comentário não altera a comparação AST da resposta. |
| Analisador | `aprendizado/analisador.py` faz análise estática com AST, sem executar o código: acumulador reiniciado no laço (nível 1), comparação direta com booleano e variável não usada (nível 2), `print` no lugar de `return` (nível 4). |
| Feedback | O analisador só sugere melhorias depois de uma resposta aprovada; nunca reprova nem altera o resultado do avaliador. O aluno pode tentar uma segunda versão/refatoração. |
| Descartado | Linter completo, autoformatação e refatoração automática. O analisador é intencionalmente pequeno, didático e limitado aos padrões listados. |

## Testes adicionados/ampliados

- `tests/test_aprendizado_recursos.py`: busca com acentos/erros de digitação, escopos, oficina, favoritos e histórico.
- `tests/test_aprendizado_mapa.py`: estados, motivos de bloqueio, revisão vencida e nós futuros.
- `tests/test_aprendizado_analisador.py`: padrões por nível, análise sem execução e sintaxe inválida.
- `tests/test_manual_python.py` e `tests/test_base_conhecimento.py`: 59 tópicos, 245 exercícios, tipos conceito/prática, stubs, suficiência e exemplos regex compiláveis.
- `tests/test_aprendizado_estrategias.py`: seleção de conceito/prática na sessão mista.
- `tests/test_aprendizado_oficina_servico.py`: dois desafios para o novo tópico regex.
- `tests/test_sala_aulas.py`: explicação contextual de linhas regex.

## Limites e validação pendente

- Busca, mapa, favoritos, editor multilinha e janela de referência ainda precisam de validação visual no notebook Windows 10 de Raphael (4 GB RAM/HD).
- Não foram medidos tempo de busca, CPU, RAM, disco ou FPS nesta rodada.
- CI é necessária para validar sintaxe e compatibilidade; não substitui a medição real no notebook.
- O arquivo local `referencias_estudo.json` é ignorado pelo Git; não foi criado nem lido no equipamento de Raphael.
- Não foram adicionadas dependências externas nem chamadas de rede.

## Auditoria final de reciclagem

| Referência | Já existia | Adicionado nesta subetapa | Descartado |
|---|---|---|---|
| roadmap.sh | Grafo, níveis, recomendador | Mapa com estados/motivos, próximo passo e nós futuros | Importação/sincronização externa |
| DevDocs | Catálogo e taxonomia locais | Busca fuzzy offline, filtros, Ctrl+F, favoritos e recentes | Download/indexação de documentação externa |
| regex101 | Exemplos, explicador heurístico, testes da Oficina | Explicação sob demanda, referência contextual, tópico regex e dois consertos | IDE de regex completo em tempo real |
| Exercism | Pré-requisitos, exercícios, avaliador e sessão mista | Tipos conceito/prática, stubs, analisador AST gentil e convite de refatoração | Linter completo e auto-refatoração |

**Próxima etapa:** revisão independente de Ludo da subetapa 2.10. Somente depois da aprovação, executar a 2.11 de fechamento documental e handoff `AGUARDANDO_RAPHAEL`.
