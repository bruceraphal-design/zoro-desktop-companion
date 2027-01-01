# Relatório independente — Auditoria da Etapa 2

- **Data:** 2027-01-01
- **Repositório:** `bruceraphal-design/zoro-desktop-companion`
- **Commit auditado:** `3f37315eb7df2b02f0a68b205be038e4763ee7f4`
- **Escopo:** inspeção estática dos arquivos, testes existentes e execução do workflow de CI associado ao commit.
- **Resultado:** **Etapa 2 não aprovada nesta auditoria.**
- **Importante:** este relatório registra achados e pendências. Não altera o código do aplicativo nem substitui validação manual no computador.

## 1. Resumo executivo

| Área | Resultado |
|---|---|
| Catálogo de Python | Estrutura e verificações automatizadas conferidas |
| Lógica de aprendizagem | Implementação e testes relevantes inspecionados |
| Persistência | Escrita atômica e proteção contra concorrência no processo inspecionadas |
| Oficina de consertos | Restrição por AST e execução isolada inspecionadas; há risco relevante no Windows |
| Interface e janelas | Testes com Tk simulado aprovados no job Windows; validação visual real pendente |
| CI | Workflow geral reprovado: Windows passou, Python 3.12 falhou, Python 3.10 e 3.11 foram cancelados |

## 2. Achado prioritário — limite de memória da Oficina no Windows

**Severidade: alta. Corrigir antes de considerar a Etapa 2 aprovada.**

Arquivo: `01_sistema/aprendizado/oficina.py`.

O executor da Oficina aplica limites via módulo `resource` apenas quando `sys.platform != "win32"`. Nesse caminho, configura limites de CPU, memória virtual, tamanho de arquivo e descritores. No Windows, esse bloco é ignorado.

O processo filho ainda recebe um timeout máximo de dois segundos, código validado por AST, builtins restritos e limite de tamanho/complexidade do código. Isso reduz bastante a superfície de ataque, mas **não substitui um limite de memória**. Um laço ou crescimento de coleção permitido pelo subconjunto pode consumir memória rapidamente antes do timeout.

**Recomendação:** implementar isolamento com limite efetivo de memória no Windows (por exemplo, Windows Job Objects com limites apropriados), garantir encerramento do processo em caso de violação e criar testes específicos para consumo excessivo de memória. Não tratar o timeout como proteção suficiente.

## 3. Catálogo — 59 tópicos e 245 exercícios

O teste `tests/test_etapa2_catalogo_auditoria.py` verifica, entre outros pontos:

- 59 tópicos e 245 exercícios;
- IDs únicos;
- pelo menos três exercícios independentes por tópico;
- pré-requisitos posicionados antes do tópico dependente;
- compilação dos exemplos comentados;
- aceitação dos gabaritos e variantes pelo avaliador;
- compilação dos exercícios classificados como código, sem placeholder;
- ausência de enunciados duplicados dentro de cada tópico;
- correções pontuais de gabaritos conhecidamente problemáticos.

A inspeção do teste e do catálogo sustenta a consistência estrutural dessas verificações. Isso **não equivale a uma revisão pedagógica manual completa, questão por questão**, nem prova que toda resposta alternativa concebível será aceita.

## 4. Aprendizagem e persistência

Foram inspecionados os módulos de avaliação, serviço, repositório, modelo e Oficina, além dos testes de auditoria lógica.

Pontos positivos cobertos pelos testes incluem:

- evidência assistida não deve virar evidência independente após reabrir no mesmo dia;
- questões guiadas não entram como domínio independente;
- revisão antecipada não deve avançar a agenda;
- BKT separa habilidades por tópico;
- gravações concorrentes no mesmo processo não devem apagar evidências;
- migração legada valida datas e normaliza identificadores;
- leitura com BOM é tratada;
- gravação usa arquivo temporário e substituição atômica.

**Risco residual observado:** o repositório usa trava por caminho dentro do processo, mas não uma trava entre processos. Duas instâncias independentes gravando o mesmo arquivo de progresso podem sobrescrever uma à outra. O aplicativo tenta impedir instâncias duplicadas no Windows por mutex, o que reduz o cenário no uso normal, mas não substitui coordenação interprocessos no armazenamento.

## 5. Interface, janelas e comandos

Foram inspecionados os controladores de interface, ciclo de vida, atalhos, abertura da sala de aulas e os testes de auditoria de telas/comandos.

Os testes cobrem situações como:

- reabrir janelas sem criar duplicatas;
- impedir duplo envio durante operação;
- não atualizar widgets depois de a janela ser fechada;
- tratar seleção inválida e ações desconhecidas;
- confirmar saída;
- desativar atalhos;
- não deixar eventos globais de rolagem interferirem em outras telas.

**Limitação importante:** o job Windows usa Tk simulado/fakes para grande parte dessas verificações. Portanto, aprovação nesse job não comprova posicionamento, legibilidade, escala, foco e comportamento visual em uma sessão real do Windows. Essa validação no notebook continua pendente.

## 6. CI — workflow 53160460993

Resultado observado no commit auditado:

| Job | Resultado |
|---|---|
| `teste-windows` | Aprovado |
| `testes (3.12)` | Falhou |
| `testes (3.11)` | Cancelado |
| `testes (3.10)` | Cancelado |

As duas falhas reportadas em Python 3.12 estão em `tests/test_aulas_exercicio_comportamento.py`:

1. `test_dica_exige_tentativa_e_para_na_terceira`: o teste procura a expressão “três pistas” após esgotar as dicas; a implementação responde “Você já recebeu todas as pistas desta questão...”.
2. `test_gabarito_e_revelado_uma_unica_vez_e_marca_tentativa_assistida`: o teste espera “Gabarito revelado” na segunda tentativa; a implementação responde “A resposta já está logo acima...”.

A evidência aponta para **divergência entre o texto esperado pelo teste e o texto atual da interface**. Não é, por si só, prova de defeito na regra que limita dicas ou impede revelar o gabarito mais de uma vez. Ainda assim, o job Python 3.12 está vermelho e precisa ser reconciliado: atualizar o teste se o texto atual for intencional, ou ajustar a mensagem se o contrato do teste for o desejado.

Os números de testes registrados no run devem ser conferidos novamente após a correção e uma execução completa em todas as versões suportadas. Os jobs cancelados não contam como aprovação.

## 7. Documento de auditoria existente

O arquivo `docs/AUDITORIA_ETAPA2.md` contém histórico útil, mas mistura referências a outros commits/árvores de trabalho e resultados de execuções anteriores. Os números e a base descritos nele não correspondem integralmente ao commit auditado aqui.

**Recomendação:** manter o histórico, mas acrescentar a referência explícita ao commit e separar resultados históricos dos resultados atuais. Este relatório foi criado em arquivo separado para não apagar o histórico existente.

## 8. Pendências para aprovação

1. Implementar limite de memória efetivo para o subprocesso da Oficina no Windows e testar o caso de consumo excessivo.
2. Resolver as duas divergências dos testes em Python 3.12.
3. Executar novamente a matriz completa de CI em Python 3.10, 3.11 e 3.12 (ou nas versões oficialmente suportadas).
4. Fazer validação manual no Windows real: abrir/fechar/reabrir cada janela, verificar foco, escala, rolagem, atalhos, botões e encerramento.
5. Reconciliar `docs/AUDITORIA_ETAPA2.md` com o commit e os resultados atuais.

## 9. Limites desta auditoria

Esta revisão foi feita por inspeção dos arquivos disponíveis no commit e leitura dos testes/logs do CI. Não foi executada uma sessão gráfica real do aplicativo no computador do usuário, não foram repetidos localmente todos os 561 testes e não foi feita revisão manual integral dos 245 enunciados e gabaritos. Onde os testes automatizados sustentam uma conclusão, isso foi indicado; onde falta validação, a pendência foi mantida explícita.

**Conclusão:** a Etapa 2 apresenta uma base de testes e separação de responsabilidades considerável, mas não deve ser marcada como concluída enquanto o risco de memória no Windows, o CI vermelho e a validação visual real permanecerem pendentes.
