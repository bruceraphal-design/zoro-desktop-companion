# Etapa 2 — Sistema central de aprendizagem

**Estado:** fechamento técnico documentado; revisão independente aprovada; validação visual/de desempenho por Raphael pendente.  
**PR:** #15 (Draft, sem merge)  
**Branch:** `stage2/sistema-aprendizagem`  
**Checkpoint da Etapa 1:** `5de96d2c9bac0a62cb95a000d82bbddacefd4170`  
**Head de implementação 2.9 revisado:** `f9db02fca137db0a53c631c6adad1e5a9b118121`

## 1. Objetivo

Manter um único registro local e verificável da evolução do aluno: assuntos estudados e dominados, revisões, tentativas, acertos, erros recorrentes, dificuldades, níveis e pré-requisitos. Abrir ou ler uma aula não pode ser confundido com aprender ou dominar o assunto.

A Etapa 2 constrói o núcleo pedagógico e integra esse núcleo à sala de estudos e aos agentes locais. Ela não inclui uma base web, sincronização em nuvem ou execução livre de código.

## 2. Auditoria dos critérios do plano mestre

| Critério | Evidência no código/testes | Resultado |
|---|---|---|
| Modelo central de progresso | `aprendizado/modelo.py`, `test_aprendizado_modelo.py` | Implementado |
| Estados de assunto estudado/praticando/dominado | `EstadoTopico`, transições e testes do modelo | Implementado |
| Revisões e revisões vencidas | `aprendizado/modelo.py`, `estrategias.py`, `test_aprendizado_revisao_dificuldade.py` | Implementado |
| Erros recorrentes e dificuldades por habilidade | `modelo.py`, `estrategias.py`, serviço e testes de recursos adaptativos | Implementado |
| Registro de tentativas e acertos | `avaliador.py`, `servico.py`, testes do avaliador/serviço | Implementado |
| Níveis e pré-requisitos | `recomendador.py`, `test_aprendizado_recomendador.py` | Implementado |
| Critério objetivo para avançar | `CriterioDominio` e testes do modelo | Implementado |
| Leitura/abertura não concede domínio | transições do serviço e testes de integração | Implementado |
| Persistência central e migração sem sobrescrever legados | `repositorio.py`, `persistencia.py`, testes do repositório/serviço | Implementado |
| Integração com aulas e agentes | `aulas.py`, agentes Professor/Memória, testes de serviço/agentes | Implementado |
| Painel de progresso | `painel.py`, `test_aprendizado_painel.py` | Implementado |
| Aprendizagem adaptativa e sessão mista | `estrategias.py`, testes de estratégias/recursos 2.8 | Implementado |
| Prática de depuração integrada | `oficina.py`, `test_oficina_consertos.py`, `test_aprendizado_oficina_servico.py` | Implementado |

### Regra objetiva de domínio

O padrão do modelo exige cinco evidências independentes, aproveitamento mínimo de 80%, pelo menos três IDs de questões distintas e atividade em dois dias distintos. Respostas reveladas, dicas fortes e atividades assistidas não contam como evidência independente. O domínio binário oficial permanece separado da estimativa gradual por habilidade inspirada em BKT.

Abrir uma aula registra estudo; concluir a leitura registra o estado estudado. Nenhuma dessas ações, isoladamente, concede domínio. Um erro em revisão pode reabrir a prática e inicia novo ciclo de comprovação, preservando o histórico.

## 3. Auditoria de suficiência do conteúdo e das ferramentas

### Catálogo e exercícios

- Catálogo auditado: **58 tópicos**.
- Banco: **240 exercícios**, sendo **184 independentes** e **56 guiados**.
- Todos os 58 tópicos possuem pelo menos três exercícios que podem ser avaliados independentemente; questões conceituais abertas permanecem guiadas em vez de receber uma correção textual artificial.
- O avaliador é determinístico e não executa código do aluno. Tipos avaliados incluem texto, número, código e saída; respostas textuais alternativas usam igualdade normalizada, não busca por substring.

### Oficina de Consertos

- Cobertura: **58/58 tópicos**, dois desafios-base por tópico, total de **116 desafios**.
- **15 padrões** de defeito cobrem sintaxe, execução e lógica silenciosa.
- O teste de esquema exige que o exemplo defeituoso falhe em pelo menos um caso e que a referência corrigida passe em todos; casos ocultos complementam os visíveis.
- Variantes por mutação só são aceitas quando reproduzíveis e detectadas por casos de teste.
- A execução usa subprocesso temporário, timeout e AST restrita. **Não é uma sandbox de sistema operacional genérica** e não deve ser usada para código arbitrário, projetos externos ou arquivos do aluno.

### Persistência e privacidade

- `progresso_aprendizado.json` é o destino canônico das novas evidências.
- Migração lê os legados antes de qualquer gravação central e preserva os arquivos originais.
- Dados locais reais de Raphael não foram lidos, migrados, copiados ou publicados nesta entrega.
- Questões contestadas e progresso permanecem locais; não há sincronização em nuvem.

## 4. Testes e revisão independente

No head `f9db02fca137db0a53c631c6adad1e5a9b118121`:

- CI #53087843089: sucesso.
- Python 3.10: **422 testes, 2 skips esperados**.
- Python 3.11: **422 testes, 2 skips esperados**.
- Python 3.12: **422 testes, 2 skips esperados**.
- Windows: job de compatibilidade aprovado; os três conjuntos de testes da Oficina também passaram (12 + 7 + 2 testes).
- Ludo reproduziu a suíte completa no mesmo head: **422 testes, 2 skips, OK**; não encontrou bloqueadores nem achados altos ou médios.

Esses resultados são da CI e da reprodução independente registrada por Ludo. Não são testes locais executados por ChatGPT e não substituem a inspeção visual no notebook.

## 5. Dívidas e limites conhecidos

1. **Validação visual e de desempenho real:** pendente no notebook Windows 10 de Raphael (4 GB de RAM e HD). É condição antes de qualquer merge da pilha.
2. **Medições:** CPU, RAM, disco, estabilidade, responsividade e FPS precisam ser observados no equipamento; não há medição real nesta entrega.
3. **Interface:** testes automatizados usam modelos/widgets falsos quando aplicável. Não comprovam contraste, escala, legibilidade ou comportamento visual em resolução real.
4. **Executor da Oficina:** proteção restrita ao subconjunto didático validado; não equivale a isolamento completo de sistema operacional.
5. **Algoritmos adaptativos:** BKT é uma estimativa gradual com parâmetros fixos, não diagnóstico científico nem substituto do critério oficial de domínio. O agendador é leve, não FSRS completo.
6. **Cobertura da Oficina:** os 15 padrões e 116 desafios-base são uma base inicial; mutação não cobre exemplos sem entrada/saída observável ou fora do subconjunto permitido.
7. **Conteúdo futuro:** bases de HTML, CSS e JavaScript, sincronização web, IRT/ML, FSRS completo e depurador gráfico ficam fora desta etapa.
8. **Composição do runtime:** dívidas de arquitetura já registradas na documentação da Etapa 1 não são declaradas resolvidas por esta etapa.

## 6. Decisão de fechamento

O fechamento **técnico/documental** da Etapa 2 está preparado e a revisão de Ludo está aprovada. A etapa não deve ser considerada integralmente validada nem integrada até Raphael concluir o roteiro visual/de desempenho em `validacao_visual/etapas_1_2/ROTEIRO.md` e registrar sua decisão.

A PR #15 deve permanecer Draft, aberta e sem merge. A base congelada da Etapa 1, a `main`, a PR #3, o stash protegido e os dados locais permanecem fora do escopo.
