# Oficina de Consertos

A Oficina ensina a investigar e corrigir defeitos de código, integrada ao progresso central do Zoro. Ela não substitui as aulas: transforma o que foi estudado em prática de depuração.

## Fluxo de estudo

1. Leia o objetivo e observe o código defeituoso.
2. Registre a previsão de saída ou erro antes de executar.
3. Aponte a linha suspeita e escreva uma hipótese.
4. Faça uma alteração por vez no editor.
5. Execute os testes visíveis e ocultos.
6. Leia o resultado, a tradução do erro e o rastreio de variáveis.
7. Se necessário, peça uma dica. Dicas só são liberadas depois de uma tentativa independente.

A interface oferece desafios de conserto, previsão de erro, localização de linha, complemento e Parsons (linhas embaralhadas para reordenar).

## Base e validação

- O catálogo atual recebe pelo menos dois desafios por tópico, ligados ao nível e ao histórico daquele tópico.
- A base cobre defeitos de sintaxe, execução e lógica silenciosa.
- Cada desafio tem código defeituoso, referência corrigida, objetivo, habilidade, dicas em camadas e casos visíveis e ocultos.
- Um desafio só é aceito quando o código defeituoso falha em pelo menos um caso e a referência passa em todos.
- Variantes adicionais podem ser geradas por mutação de exemplos comentados. Só entram quando a referência produz resultados reproduzíveis e a mutação é detectada por casos distintos.
- O banco inicial usa exemplos curtos de contexto cotidiano (idade, pedidos, preços e totais); variantes do manual aproximam os exercícios do tópico estudado.

## Execução restrita

O código é executado em subprocesso temporário, com tempo máximo curto, diretório de trabalho temporário, sem importações, sem open, eval, exec ou acesso a atributos especiais. Um subconjunto explícito de sintaxe e funções básicas é permitido; o processo é encerrado se exceder o tempo.

Isso não é uma sandbox de sistema operacional de propósito geral. Por isso a Oficina executa somente desafios didáticos e suas correções dentro do subconjunto validado. Não aceita projetos arbitrários, arquivos do aluno, bibliotecas externas ou código livre para execução.

## Evidências de aprendizagem

Uma tentativa de conserto registra uma evidência no mesmo histórico do tópico, com habilidade de depuração própria. Acerto independente participa dos critérios existentes de domínio, revisão e dificuldade. Uso de dica torna a tentativa assistida e ela não conta para domínio. A sessão mista e os indicadores de dificuldade podem consumir essas evidências.

## Taxonomia local

O catálogo explica em pt-BR erros comuns (SyntaxError, IndentationError, NameError, TypeError, ValueError, IndexError, KeyError, AttributeError, ZeroDivisionError, ModuleNotFoundError e RecursionError) e defeitos silenciosos como comparação incorreta, acumulador reiniciado, limite de range, alias de lista, retorno ausente e argumento mutável padrão. O agente Professor consulta a mesma taxonomia sem depender de rede ou IA externa.

## Limites conhecidos

- A base inicial é gerada por modelos didáticos curtos, não é uma importação dos datasets QuixBugs ou BugsInPy.
- A mutação automática depende de exemplos comentados que possam ser executados no subconjunto seguro e que tenham entradas/saídas observáveis; exemplos não compatíveis são ignorados.
- A visualização de variáveis é um rastreio textual leve, não um depurador gráfico completo.
- Não há execução de código arbitrário colado fora dos desafios.
- A validação visual e de desempenho no notebook real continua sendo responsabilidade do Raphael.
