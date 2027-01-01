# Etapa 2 — Sistema central de aprendizagem

**Estado:** fechamento técnico/documental da 2.12 preparado para revisão final de Ludo; validação visual/de desempenho por Raphael pendente.  
**PR:** #15 (Draft, aberta, sem merge)  
**Branch:** `stage2/sistema-aprendizagem`  
**Base congelada da Etapa 1:** `5de96d2c9bac0a62cb95a000d82bbddacefd4170`  
**Commit da organização 2.11 por Ludo:** `5399ca39edd1c98905dc263bc48188cb1c5af783` (ancestral do head documental 2.10/2.11).

## 1. Objetivo

Manter um único registro local e verificável da evolução do aluno: assuntos estudados e dominados, revisões, tentativas, acertos, erros recorrentes, dificuldades, níveis e pré-requisitos. Abrir ou ler uma aula não pode ser confundido com aprender ou dominar o assunto.

A Etapa 2 constrói o núcleo pedagógico e integra esse núcleo à sala de estudos e aos agentes locais. Não inclui sincronização em nuvem, base web ou execução livre de código.

## 2. Auditoria dos critérios do plano mestre

| Critério | Evidência | Resultado |
|---|---|---|
| Modelo central de progresso e estados | `aprendizado/modelo.py` e testes do modelo | Implementado |
| Domínio objetivo | Cinco evidências independentes, 80%, três questões distintas e dois dias distintos | Implementado |
| Revisões e revisões vencidas | `modelo.py`, `estrategias.py` | Implementado |
| Dificuldades e erros recorrentes por habilidade | modelo, estratégias e serviço | Implementado |
| Tentativas e acertos | `avaliador.py`, `servico.py` | Implementado |
| Níveis e pré-requisitos | `recomendador.py` | Implementado |
| Leitura não concede domínio | transições do serviço e testes | Implementado |
| Persistência central e migração | `repositorio.py`, `persistencia.py` | Implementado |
| Integração com aulas e agentes | `aulas*.py`, `agentes/base.py`, `aplicacao.py` | Implementado |
| Painel e mapa de aprendizagem | `painel.py`, `mapa.py`, `aulas_recursos.py` | Implementado |
| Sessão mista e adaptação | `estrategias.py`, `aulas_sessoes.py` | Implementado |
| Depuração guiada | `oficina.py`, `oficina_modelos.py` | Implementado |
| Contratos entre interface, serviço, agentes e catálogo | `tests/test_aprendizado_contratos.py` | Implementado na 2.12 |

### Regra objetiva de domínio

O padrão do modelo exige cinco evidências independentes, aproveitamento mínimo de 80%, pelo menos três IDs de questões distintas e atividade em dois dias distintos. Respostas reveladas, dicas fortes e atividades assistidas não contam como evidência independente. O domínio oficial permanece separado da estimativa gradual por habilidade inspirada em BKT.

Abrir uma aula registra estudo; concluir a leitura registra o estado estudado. Nenhuma dessas ações, isoladamente, concede domínio. Um erro em revisão pode reabrir a prática e inicia novo ciclo de comprovação, preservando o histórico.

## 3. Suficiência do catálogo após a subetapa 2.10

- **59 tópicos** Python.
- **246 exercícios:** 190 independentes e 56 guiados; 215 de conceito e 31 de prática.
- Todos os 59 tópicos têm pelo menos três exercícios avaliáveis independentemente.
- **213 exercícios de conceito** e **32 de prática**; a sessão mista usa essa classificação.
- **118 desafios-base** da Oficina: dois por tópico.
- Novo tópico `expressoes_regulares` (nível 4): cinco exercícios independentes, exemplos, erros comuns e dois desafios de conserto.
- A validação de e-mail é didática: verifica formato aproximado, não existência de domínio, caixa postal ou entrega.

## 4. Subetapa 2.10 — reciclagem de referências

Auditoria item a item em `docs/RECICLAGEM_REFERENCIAS_2_10.md`.

- **roadmap.sh:** mapa local de tópicos com estados, pré-requisitos, motivos de bloqueio, próximo passo e nós futuros HTML/CSS/JavaScript sem conteúdo antecipado.
- **DevDocs:** busca offline fuzzy sobre tópicos, erros, exercícios e Oficina; filtro por assunto; Ctrl+F; favoritos e histórico em arquivo local ignorado pelo Git.
- **regex101:** explicação linha a linha sob demanda em exemplos/desafios, referência contextual e tópico de regex.
- **Exercism:** tipos conceito/prática, stubs de código, analisador AST leve e sugestões opcionais de refatoração após resposta correta.

Não foram copiadas documentações ou implementações de terceiros. Não há requisições de rede nem execução de código arbitrário.

## 5. Subetapa 2.11 — organização da esteira

Ludo publicou o commit `5399ca39edd1c98905dc263bc48188cb1c5af783`, ancestral do head atual da PR, preservando o trabalho da 2.10.

- `aulas.py`: fachada de 358 linhas, preservando `JanelaAulas` e helpers públicos.
- Mixins separados: `aulas_base.py`, `aulas_exercicio.py`, `aulas_montagem.py`, `aulas_progresso.py`, `aulas_recursos.py`, `aulas_sessoes.py`.
- `aplicacao.py`: 597 linhas (limite CI: 600); constantes em `aplicacao_constantes.py`; ciclo de vida em `ciclo_vida.py`.
- `oficina.py`: 452 linhas; modelos didáticos em `oficina_modelos.py`.
- `tests/test_organizacao_tamanhos.py`: trava para módulos até 600 linhas e classes até 400, sem exceções.
- `colaboracao/ESTEIRA_ETAPA2.md` e `docs/INVENTARIO_FUNCOES_ETAPA_2.md`: responsabilidades, chamadores, testes, funções sem chamador e dívidas residuais.
- A interface e os agentes usam o serviço central para catálogo, nível, bloqueios e erros. Sem serviço configurado, agentes não carregam catálogo nem liberam conteúdo.
- Dívida residual documentada: callbacks do runtime permanecem locais em `_executar` por dependência de closure; extração adicional exigiria explicitar o contexto do runtime.

## 6. Subetapa 2.12 — fechamento técnico/documental

- Auditoria consolidada dos critérios do plano mestre e da suficiência.
- Inventário função a função em `docs/INVENTARIO_FUNCOES_ETAPA_2.md`.
- Testes de contrato interface↔serviço, serviço↔agentes, catálogo↔esquema e compatibilidade da fachada.
- Remoção de `JanelaAulas._linha_a_linha`, função privada sem chamadores; explicação atual ocorre sob demanda.
- Agentes não leem mais catálogo/nível legado diretamente; usam o serviço central.
- Roteiro visual conjunto em `validacao_visual/etapas_1_2/ROTEIRO.md`.

## 7. Testes, limites e validação pendente

CI #53090506308 no head 88bc, após o commit 2.11:
- Python 3.10: **443 testes, 2 skips esperados**.
- Python 3.11: **443 testes, 2 skips esperados**.
- Python 3.12: **443 testes, 2 skips esperados**.
- Windows: job de compatibilidade aprovado.

A execução #53091015236 no head adc1 falhou por uma expressão regular inválida no novo teste de contrato. O arquivo foi reconstruído no commit 740f; Ludo corrigiu a expectativa do nome localizado do erro no commit 8bc3a00. Ludo reportou **452 testes, 2 skips, OK** no head 8bc3a00. Os commits posteriores `f6ae948` e `4a8e824` são descendentes de 8bc3a00: o primeiro altera apenas uma docstring e o segundo apenas esta documentação. Ludo reportou a execução local de 452 testes/2 skips no código do commit 8bc3a00. Não há execução GitHub Actions registrada no head documental atual; o resultado 452/2 é evidência local reportada por Ludo, não CI. Nenhum teste local foi alegado por ChatGPT.

### Limites conhecidos

1. **Validação visual e de desempenho real:** pendente no notebook Windows 10 de Raphael (4 GB RAM e HD). O roteiro não é um relatório de teste executado.
2. CPU, RAM, disco, responsividade e FPS precisam ser observados no equipamento; não há medição real nesta entrega.
3. A interface ainda precisa de inspeção em resolução real, inclusive busca, mapa, editor multilinha e janelas auxiliares.
4. O executor da Oficina é restrito ao subconjunto didático validado; não é sandbox genérica.
5. BKT é estimativa gradual com parâmetros fixos, não diagnóstico científico nem substituto do critério oficial de domínio. O agendador é leve, não FSRS completo.
6. A extração de callbacks de `aplicacao.py` permanece dívida documentada; o módulo está abaixo do limite de tamanho da CI.

## 8. Processo de revisão e publicação

O protocolo `colaboracao/PROTOCOLO.md` inclui checklist de revisão especializada (arquitetura, segurança, falhas silenciosas, testes e simplificação) e portão pré-publicação: diff/branch/head, suíte e CI no SHA exato, trava de tamanho, inspeção de arquivos e varredura de segredos/dados pessoais. É um processo de equipe, sem novos agentes no runtime e sem automação de modelos.

## 9. Decisão de integração

O fechamento técnico/documental da Etapa 2 está preparado, sujeito à revisão independente final de Ludo. Depois da aprovação técnica, Raphael ainda precisa executar e registrar a validação visual/de desempenho antes de a Etapa 2 ser considerada concluída.

A PR #15 permanece Draft, aberta e sem merge. A base congelada da Etapa 1, `main`, PR #3, stash protegido, organizador/limpador e dados locais permanecem fora do escopo. A Etapa 3 não deve começar antes da aprovação final e da validação visual de Raphael.

## 10. Zoro Path Assistant — diagnóstico de caminhos

A pedido de Raphael durante a validação visual, o organizador ganhou o comando
somente leitura `python organizador.py caminhos [nome]`, implementado em
`01_sistema/assistente_caminhos.py` sem duplicar `01_sistema/caminhos.py` e sem
tocar na inicialização do Zoro. Ele mostra a pasta atual do terminal, a raiz do
projeto, se o terminal está na pasta certa, o Python e o ambiente virtual em uso,
o comando para entrar na pasta certa e localiza arquivos/pastas pelo nome
ignorando `.git`, `.venv`, `__pycache__` e backups. Não apaga, move, renomeia
nem modifica nada; qualquer alteração continua dependendo de autorização expressa.

## 11. Reforma visual da Etapa 2

Apos a validacao no notebook (menu de tarefas seco, caixa de conversa mal
feita, painel cortado na borda), a Etapa 2 ganhou um tema central em
`01_sistema/tema_tk.py` (cores, fontes, espacamentos e posicionamento puro
testavel), reutilizado pela sala de estudos, pelo painel de tarefas e pela
caixa de conversa. O painel virou cards com icone, titulo e subtitulo, com a
proxima acao em destaque no topo e hierarquia por secoes, sem gamificacao
punitiva. A caixa de conversa ficou maior (420x150), com titulo, placeholder
que nunca e enviado, botao de envio claro, Enter envia, Esc fecha e foco
automatico. Janelas sao limitadas a area da tela (`limitar_posicao`), o que
corrige o painel cortado; a caixa sobe acima do personagem quando nao cabe
abaixo. Nenhum comportamento de aprendizagem mudou.

## 12. Revisão geral — parte do Ludo

Verificação independente item a item: toda opção do painel de tarefas
(aulas, conversar, notas, flashcards, colaborador, caminhar, correr, pular,
treinar, espada, descansar, pausar, ocultar, sair) tem ação real no
controlador, executa sem erro e o painel não duplica ao reabrir — provado por
`tests/test_revisao_geral_ludo.py`. Correções visuais: alpha do sprite
binarizado (pixel semitransparente misturava com a cor transparente da janela
e criava o contorno rosa), largura de texto da sala de estudos dinâmica e
redesenho forçado do canvas rolável após reconstruir o conteúdo (texto
fantasma/duplicado). Segurança conferida: dados locais no `.gitignore`,
organizador em simulação por padrão e aplicação só com frase de autorização
digitada; nenhuma dependência nova ou custo para o notebook de 4 GB.
Pendente de confirmação visual no notebook: fantasma e contorno após a
correção, desempenho/CPU/RAM e menu do botão direito.

### Comando `abrir` — tudo sozinho

`python organizador.py abrir` faz o trabalho manual por Raphael: diagnostica os
caminhos, encerra somente a instância antiga do Zoro (processo Python rodando
`robo.py`, nunca outros Pythons), atualiza com `git pull --ff-only` apenas se a
árvore estiver limpa (com alterações locais, avisa e não força nada) e abre o
Zoro desacoplado do terminal, explicando cada passo em português. O comando
`caminhos` continua somente leitura.

## 13. Etapa 2 refeita camada por camada — camada 1

A pedido de Raphael após a validação no notebook, a Etapa 2 está sendo refeita
camada por camada, reaproveitando o que funciona. Camada 1: catálogo reordenado
em sequência pedagógica real (print → comentários → variáveis → tipos → input →
conversão → contas → f-string → acumuladores → indentação → erros comuns →
comparações → if/elif/else na posição 13 → vários if → and/or/not → in/is →
while → while True/break → for → range → continue → pass → palavras reservadas →
try/except → depuração → textos → coleções → funções → import/módulos →
bibliotecas → arquivos/JSON → regex → morsa → Git → venv → classes → Tkinter),
sem nenhum pré-requisito depois do seu tópico e sem perder tópicos ou exercícios
(59 tópicos, 246 exercícios; os 245 IDs anteriores foram preservados e o exercício prático `if_elif_else_05` foi acrescentado). Cada tópico ganhou `titulo` claro,
as explicações de nível 1–2 foram fortalecidas em pt-BR simples (if/elif/else
como escada de perguntas) e `erro_comum` está preenchido em todos. O mapa
visual deriva do exemplo do próprio tópico, sem genérico de outro assunto, e a
tela da aula ficou simples: objetivo, conceito, exemplo e um exercício por vez.

## 14. Reforma camada 2 — jornada e exercícios

Cabeçalho da jornada em uma linha só ("Aula 1 de 59 · praticando · 0
concluída(s)"), próxima aula única com nome claro (nunca id interno) e
feedback de exercício imediato e unificado: certo, quase (com o detalhe e
exemplo da forma correta) ou errado (com como escrever), um exercício por
vez e dica em camadas sem entregar a resposta.

## 15. Reforma camada 3 — telas restantes simples

Lateral da sala sem textos empilhados, estado do Zoro em português
(PENSANDO/TREINANDO), botões com nome direto (Treino misto, Buscar assunto),
títulos de janela com nome da aula em vez de id interno e painel de
progresso com seções claras: Onde você está, Sua próxima aula, Revisar
agora, Todas as aulas. Cada tela, um objetivo.

## 16. Reforma camada 4 — desempenho e entrada

Sem o Claude (limite dele acaba rápido): Ludo e ChatGPT seguem a reforma.
Medições nesta máquina (mediana; no notebook com HD o ganho de leitura é
maior), progresso vazio e progresso cheio simulado (59 tópicos × 40
evidências, arquivo de ~976 KB):

| caminho | antes | depois |
| --- | --- | --- |
| recomendação (vazio) | 0,89 ms | 0,34 ms |
| abertura da sala (vazio) | 0,97 ms | 0,34 ms |
| recomendação (cheio) | 31,9 ms | 0,79 ms |
| carregar progressos (cheio) | 31,8 ms | 0,01 ms |
| resumo (cheio) | 62,6 ms | 0,79 ms |
| abertura + resumo (cheio) | 145,5 ms | 1,61 ms |
| busca de comando inexistente | 0,63 ms | 0,14 ms |
| contexto do professor | 0,95 ms | 0,33 ms |

O que mudou, sem mudar comportamento:

- O repositório guarda o documento de progresso validado em cache e só
  relê se o arquivo mudar fora do processo (mtime+tamanho); progressos já
  reconstruídos são reutilizados. Salvar uma evidência não revalida nem
  reconstrói o histórico inteiro.
- O serviço valida o catálogo uma vez na construção e guarda o grafo;
  recomendar não revalida os 246 exercícios a cada tela.
- Exibir uma aula já aberta (ou concluir de novo) não reescreve o arquivo
  de progresso inteiro no HD.
- Mapa visual e saída simulada ficam em cache por tópico; a busca dos
  agentes usa índice normalizado montado uma vez.
- Import frio medido: serviço de aprendizagem ~97 ms, sala de aulas
  ~72 ms, painel ~26 ms (inclui a subida do Python); catálogo de 195 KB
  lê e valida em ~2,4 ms na construção do serviço.

Entrada mais simples: painel inicial pergunta "O que você quer fazer
agora?", jornada em destaque com "Sua aula de agora, um passo de cada
vez", seções sem descrição empilhada e personagem em linhas compactas
(420×600, menos rolagem), mantendo todas as ações ligadas. Na sala, o
cabeçalho não anuncia a próxima aula (uma de cada vez); só a revisão
vencida aparece, porque ela vem antes de avançar.

Residuais da auditoria fechados: as dicas geradas pela tela
(`gerar_dicas`) nunca contêm a resposta esperada — nem sem acento, nem
como `set` de `set()` — e a habilidade aparece legível, sem id interno;
provado nos 246 exercícios. A pergunta guiada agora é em dois passos:
primeiro "Comparar com a resposta esperada" mostra gabarito e explicação,
só depois aparecem "Entendi"/"Preciso rever".
