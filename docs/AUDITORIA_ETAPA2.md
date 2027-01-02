# Auditoria profunda da Etapa 2

Auditoria séria, item a item, pedida por Raphael antes de abrir o programa. Três frentes: catálogo, telas/botões/comandos e lógica de aprendizagem. Cada correção tem teste de regressão.

## 1. Catálogo (59 tópicos, 245 exercícios)
# Auditoria profunda do catalogo Etapa 2 - comandos.json
Base: clone ~/workspace/.zoro-review/repo, catalogo identico ao head 278172c (md5 c19894b3...).
Metodo: leitura integral dos 59 topicos; execucao de todos os exemplos comentados (56 executaveis; tkinter/git/venv sao janela/terminal);
execucao/conferencia computacional das respostas numero/saida/codigo e das afirmacoes verificaveis; restante conferido contra a semantica do Python e do avaliador (texto=igualdade exata normalizada, codigo=AST exato, saida=linhas exatas, guiada=autoavaliacao).

## Achados transversais
- Texto de frase longa com igualdade exata: 27 exercicios; adicionadas respostas_aceitas (36 exercicios com variantes no total, mesclando as 9 pre-existentes).
- Backticks de markdown nas explicacoes de 33 topicos apareciam literais no rotulo Tk (sem renderizacao): removidos.
- 13 exemplos 'comentados' nao tinham comentario: adicionados.
- Dicas: catalogo nao tem campo dicas; a tela gera 3 dicas (objetivo / habilidade / erro_comum). A 3a entrega a resposta em ~20 exercicios de recordacao (ex.: erro_comum contem 'break'/'elif'/'ValueError') e a 2a ('procure a habilidade X') e vazia. CORRIGIDO na camada 4 (desempenho e entrada): gerar_dicas apaga a resposta (inclusive sem acento) e a habilidade aparece legivel; provado nos 246 exercicios. Guiada idem: gabarito mostrado antes da autoavaliacao (dois passos).
- Guiada: a tela pede autoavaliacao sem mostrar o gabarito antes (so a explicacao no feedback). Decisao de desenho, registrada.
- Ordem/nivel: ordem da camada 1 mantida (testes fixam inicio/if/tkinter). Pre-requisitos todos antes do topico. Previsoes pontuais (indentacao usa if, erros_comuns usa try) glossadas em vez de reordenar.
- serve/como/exemplo sem acentos em varios topicos (ficha rapida ASCII) e exemplos-fragmento com nomes indefinidos: mantidos por serem ficha de referencia; gabaritos visiveis corrigidos.
- mini_projeto ausente em 26 topicos: registrado, nao inventado nesta auditoria.

## Item a item (59)
1. print | Print — mostrar na tela | nivel 1 | pre [] | 3 exercicios
   CORRIGIDO: explicacao dizia que tudo entre parenteses aparece (sep/end nao aparecem); print_02 enunciado 'o que muda' nao pedia a saida que o gabarito cobra.
2. comentarios | Comentários | nivel 1 | pre [] | 4 exercicios
   CORRIGIDO: comentarios_04 duplicava comentarios_01 (mesma pergunta/resposta #); reescrito para comentario no fim da linha.
3. variaveis | Variáveis | nivel 1 | pre ['print'] | 4 exercicios
   CORRIGIDO: variaveis_04 cobrava += sem a explicacao ensinar; frase adicionada.
4. tipos | Tipos de valores | nivel 1 | pre ['variaveis'] | 3 exercicios
   CORRIGIDO: comentarios do exemplo '# str/# int' nao batiam com a saida real <class 'str'>.
5. input | Input — perguntar ao usuário | nivel 1 | pre ['print'] | 3 exercicios
   CORRIGIDO: input_02 cobrava strip() nao ensinado; explicacao ganhou o truque input().strip(). input_02 era codigo com gabarito input(...).strip() (AST exato recusaria input('Nome: ').strip() correto) -> texto com variantes.
6. conversao | Conversão de tipos | nivel 1 | pre ['input', 'tipos'] | 3 exercicios
   CORRIGIDO: explicacao nao dizia que int() trunca sem arredondar nem ensinava replace usado no exemplo/exercicio.
7. contas | Contas e operadores | nivel 1 | pre ['tipos', 'variaveis'] | 3 exercicios
   CORRIGIDO ERRO DE PYTHON: '// divide descartando as casas' e falso p/ negativos (-7//2=-4); agora 'arredondando para baixo'.
8. fstring | F-string — texto com valores | nivel 1 | pre ['variaveis', 'tipos'] | 3 exercicios
   CORRIGIDO: nivel 2 antes de acumular nivel 1 -> nivel 1. fstring_02 frase longa em texto exato ganhou variantes.
9. acumular | Contadores e acumuladores | nivel 1 | pre ['variaveis', 'contas'] | 4 exercicios
   CORRIGIDO: exemplo/explicacao dependiam de for+tupla (topicos 19/34) e de 'laco' nao ensinado; exemplo sequencial com += e explicacao reescrita.
10. indentacao | Indentação | nivel 1 | pre [] | 4 exercicios
   CORRIGIDO: causa garbled 'Misture nao;'; exemplo usa if/>= antes de comparacoes -> comentario-glossa adicionado. indentacao_02 variantes ampliadas (mescladas as existentes).
11. erros_comuns | Erros comuns | nivel 1 | pre ['variaveis', 'tipos', 'indentacao', 'conversao'] | 6 exercicios
   CORRIGIDO: serve listava Index/Key/Attribute/ModuleNotFound antes de colecoes/import; exemplo usa try/except (topico 24) -> nota de previa na explicacao.
12. comparacoes | Comparações | nivel 2 | pre ['tipos', 'variaveis'] | 3 exercicios
   CORRIGIDO: erro comum vago/impreciso sobre texto x numero ('5'==5 e False, '5'>5 e TypeError); comparacoes_02 enunciado ambiguo (retorna True/False x bool) -> pede o tipo.
13. if_elif_else | If, elif e else — decisões | nivel 2 | pre ['comparacoes', 'indentacao'] | 4 exercicios
   OK conteudo; if_elif_else_02 variantes ampliadas.
14. varios_if | Vários if seguidos | nivel 2 | pre ['comparacoes', 'indentacao'] | 4 exercicios
   OK; varios_if_03 variantes. Nota: varios_if_04 e recordacao simples de 'if' (padrao de preenchimento, mantido).
15. and_or_not | And, or e not | nivel 2 | pre ['comparacoes', 'if_elif_else'] | 4 exercicios
   OK; and_or_not_03 aceita Falso/nao alem de False.
16. in_is | In e is | nivel 2 | pre ['tipos', 'comparacoes'] | 3 exercicios
   CORRIGIDO: exemplo usava tupla nao ensinada -> lista. in_is_01 aceita Verdadeiro/sim.
17. while | While — repetir com condição | nivel 2 | pre ['comparacoes', 'indentacao'] | 6 exercicios
   CORRIGIDO: while_06 cobrava break nao mencionado -> frase na explicacao apontando o proximo topico.
18. while_true_break | While True e break | nivel 2 | pre ['while', 'if_elif_else'] | 6 exercicios
   CORRIGIDO: if nome: (truthiness) e strip sem explicacao -> glossas adicionadas.
19. for | For — repetir para cada item | nivel 2 | pre ['indentacao'] | 4 exercicios
   CORRIGIDO: exemplo usava tupla -> lista (explicacao fala em lista). for_01 variantes.
20. range | Range — sequência de números | nivel 2 | pre ['for', 'contas'] | 3 exercicios
   CORRIGIDO GABARITO: range_01/02 esperavam '2, 3, 4' mas list(range) exibe [2, 3, 4] (resposta certa com colchetes era recusada); range_02 enunciado nao citava list(). range_03 variantes.
21. continue | Continue | nivel 2 | pre ['for', 'if_elif_else'] | 3 exercicios
   CORRIGIDO: exemplo tupla -> lista; continue_03 variantes mescladas.
22. pass | Pass | nivel 2 | pre ['indentacao', 'if_elif_else'] | 4 exercicios
   OK.
23. palavras_reservadas | Palavras reservadas | nivel 2 | pre ['variaveis', 'if_elif_else', 'for'] | 3 exercicios
   CORRIGIDO: palavras_reservadas_03 cobrava modulo keyword nao ensinado (e import e topico 46) -> frase na explicacao; exemplo tupla -> lista. serve == keyword.kwlist conferido; match/case sao soft keywords (nao listadas, correto).
24. try_except | Try e except — tratar erros | nivel 2 | pre ['input', 'conversao', 'if_elif_else'] | 4 exercicios
   CORRIGIDO: como citava else/finally sem explicacao -> frase adicionada.
25. depuracao | Depuração | nivel 3 | pre ['erros_comuns', 'try_except', 'print', 'variaveis', 'if_elif_else'] | 6 exercicios
   CORRIGIDO: depuracao_06 duplicava depuracao_03 (erro logico) -> reescrito p/ print temporario, citado na explicacao.
26. match_case | Match e case | nivel 3 | pre ['if_elif_else', 'comparacoes'] | 4 exercicios
   OK (3.10+ correto); match_case_01 variantes mescladas.
27. ternario | Operador ternário | nivel 3 | pre ['comparacoes', 'if_elif_else'] | 4 exercicios
   CORRIGIDO: ternario_01 cobrava frase-placeholder exata -> enunciado pede so o 1o espaco; ternario_02 tipo saida inadequado (pergunta valor, nao saida) -> texto.
28. else_no_laco | Else no laço | nivel 3 | pre ['for', 'while', 'if_elif_else'] | 4 exercicios
   CORRIGIDO: exemplo tupla -> lista; else_no_laco_01 variantes mescladas.
29. indice_fatia | Índice e fatia de texto | nivel 3 | pre ['tipos', 'for', 'comparacoes'] | 3 exercicios
   OK conteudo; indice_fatia_02 variantes de formato.
30. juntar_repetir | Juntar e repetir textos | nivel 3 | pre ['tipos', 'for', 'contas'] | 4 exercicios
   CORRIGIDO: juntar_repetir_03 gabarito com aspas ('-----') recusava ----- -> gabarito sem aspas + variante; _01 variantes.
31. metodos_str | Métodos de texto | nivel 3 | pre ['tipos', 'conversao', 'juntar_repetir'] | 3 exercicios
   OK; strip/lower/find conferidos executando.
32. listas | Listas | nivel 3 | pre ['variaveis', 'tipos', 'for', 'range'] | 4 exercicios
   OK; sort x sorted correto.
33. metodos_list | Métodos de lista | nivel 3 | pre ['listas', 'for', 'comparacoes'] | 4 exercicios
   OK; metodos_list_02 variantes.
34. tuplas | Tuplas | nivel 3 | pre ['listas', 'variaveis', 'tipos'] | 4 exercicios
   OK; nota de que a virgula define a tupla ja existia na explicacao do exercicio.
35. conjuntos | Conjuntos | nivel 3 | pre ['listas', 'tipos', 'for'] | 3 exercicios
   CORRIGIDO: print(set) sem aviso de ordem variavel -> comentario.
36. dicionarios | Dicionários | nivel 3 | pre ['tipos', 'listas', 'comparacoes'] | 4 exercicios
   CORRIGIDO: jargao 'hashable' sem glossario p/ iniciante; dicionarios_02 variantes.
37. metodos_dict | Métodos de dicionário | nivel 3 | pre ['dicionarios', 'for', 'comparacoes'] | 6 exercicios
   CORRIGIDO: exemplo imprimia dict_items([...]) cru -> laco campo/valor; metodos_dict_01 gabarito/enunciado sem acento -> com acento ('não informado') (normalizacao ja aceitava).
38. enumerate_zip | Enumerate e zip | nivel 3 | pre ['for', 'range', 'listas', 'tuplas'] | 3 exercicios
   OK; enumerate_zip_01 variantes.
39. funcoes_nativas | Funções nativas | nivel 3 | pre ['tipos', 'variaveis', 'for', 'range', 'listas', 'dicionarios'] | 5 exercicios
   CORRIGIDO: como='268 fichas no guia de comandos' (numero nao conferivel, sem sentido p/ aluno) -> resumo real. Explicacao cita open/with antes do topico 48 (previa aceitavel, mantida).
40. compreensao | Compreensão de lista | nivel 4 | pre ['listas', 'for', 'if_elif_else'] | 3 exercicios
   CORRIGIDO: compreensao_01 codigo com placeholders (AST exato) -> texto+variantes; exemplo comentado nao tinha comentario.
41. def_return | Funções com def e return | nivel 4 | pre ['variaveis', 'tipos'] | 4 exercicios
   CORRIGIDO: exemplo sem comentario; def_return_01/02 variantes (mescladas).
42. parametros | Parâmetros de função | nivel 4 | pre ['def_return', 'tipos', 'conversao'] | 6 exercicios
   CORRIGIDO: exemplo sem comentario; faltava o erro classico de padrao mutavel -> aviso na explicacao.
43. escopo | Escopo de variáveis | nivel 4 | pre ['def_return', 'variaveis', 'parametros'] | 5 exercicios
   CORRIGIDO: exemplo 'global x' solto -> funcao completa que compila; exemplo comentado sem comentario.
44. lambda | Lambda | nivel 4 | pre ['def_return', 'listas', 'metodos_list'] | 3 exercicios
   CORRIGIDO: exemplo atribuia lambda a nome (contra a propria licao/PEP8) -> sorted(key=lambda...); lambda_01 placeholder em codigo -> texto+variantes.
45. raise_assert | Raise e assert | nivel 4 | pre ['def_return', 'if_elif_else', 'try_except'] | 4 exercicios
   CORRIGIDO: exemplo sem comentario; raise_assert_03 enunciado confuso reescrito; _01 variantes.
46. import | Import — usar módulos | nivel 4 | pre ['variaveis', 'tipos', 'erros_comuns'] | 6 exercicios
   CORRIGIDO: nivel 3 depois de topicos nivel 4 -> nivel 4.
47. modulos_projeto | Módulos e organização do projeto | nivel 4 | pre ['import', 'def_return'] | 4 exercicios
   CORRIGIDO: exemplo comentado executava import de pacote inexistente (ModuleNotFound ao copiar) -> linhas comentadas; _01 variantes mescladas.
48. open_with | Arquivos com open e with | nivel 4 | pre ['def_return', 'try_except', 'metodos_str'] | 4 exercicios
   CORRIGIDO: exemplo sem comentario; open_with_02 variantes. Nota: exemplo grava nota.txt na pasta atual (efeito colateral ao testar).
49. json_arquivos | JSON e arquivos | nivel 4 | pre ['open_with', 'import', 'dicionarios', 'listas'] | 6 exercicios
   CORRIGIDO imprecisao: tupla em JSON nao 'nao preserva' generico -> vira lista na leitura; set/datetime exigem conversao. Exemplo grava agendamentos.json.
50. math | Biblioteca math | nivel 4 | pre ['import', 'contas', 'funcoes_nativas'] | 3 exercicios
   CORRIGIDO: exemplo sem comentario. sqrt(81)=9.0 e ceil(4.1)=5 executados.
51. random | Biblioteca random | nivel 4 | pre ['import', 'listas', 'funcoes_nativas'] | 5 exercicios
   CORRIGIDO: exemplo sem comentario; random_02 variantes mescladas.
52. datetime_time | Data e hora | nivel 4 | pre ['import', 'metodos_str', 'funcoes_nativas'] | 4 exercicios
   CORRIGIDO: exemplo sem comentario.
53. expressoes_regulares | Expressões regulares básicas | nivel 4 | pre ['metodos_str', 'try_except', 'funcoes_nativas'] | 5 exercicios
   CORRIGIDO BUG: expressoes_regulares_03 gabarito tinha barra-n literal (True\nFalse, 11 chars) -> quebra real; stubs idem; _04 gabarito 'nao' -> 'Não'. Padroes executados: telefone/email True, curto False. Nota: _01/_02 codigo AST exato recusa padrao equivalente ([0-9]{11}); enunciado especifica o padrao, mantido e registrado.
54. morsa | Operador morsa (:=) | nivel 4 | pre ['input', 'while', 'comparacoes'] | 5 exercicios
   CORRIGIDO: exemplo sem comentario.
55. metodos_set | Métodos de conjunto | nivel 4 | pre ['conjuntos', 'for'] | 6 exercicios
   CORRIGIDO: pre_requisito 'import' sem relacao removido; exemplo sem comentario e print(set) sem aviso de ordem. Nota pedagogica: topico 55, longe de conjuntos (35) - ordem da camada 1 mantida.
56. git_github | Git e GitHub | nivel 4 | pre ['depuracao', 'import'] | 6 exercicios
   CORRIGIDO: faltava clone/init -> frase. Exemplo e de terminal (nao compila como Python, intencional e comentado no exemplo comentado).
57. venv_pip | Ambiente virtual e pip | nivel 5 | pre ['import', 'open_with', 'modulos_projeto'] | 4 exercicios
   CORRIGIDO: explicacao nao dava o comando de ativacao -> Windows/Linux adicionados; _01/_02/_04 variantes.
58. classes_objetos | Classes e objetos | nivel 5 | pre ['def_return', 'parametros', 'dicionarios', 'modulos_projeto'] | 6 exercicios
   OK.
59. tkinter | Tkinter — janelas | nivel 5 | pre ['import', 'def_return', 'listas', 'datetime_time'] | 4 exercicios
   CORRIGIDO: exemplo sem comentario; tkinter_01 gabarito 'mainloop()' ensinava chamada errada e recusava janela.mainloop() -> gabarito/enunciado corrigidos; tkinter_03/_04 duplicavam 'after' -> _04 virou classe Tk; _02 variantes.

## Contagens conferidas
59 topicos; 245 exercicios; ids unicos 245; tipos apos correcao: texto 159, guiada 56, codigo 12, numero 12, saida 6;
cada topico com >=3 exercicios independentes; 56/56 exemplos comentados executaveis rodam sem erro (input simulado, arquivos em pasta temporaria).
Suite relevante verde: test_etapa2_catalogo_auditoria (novo, 5 testes) + camada1 + camadas2_3 + manual_python + avaliador = 49 testes OK;
test_aprendizado* = 156 OK; base_conhecimento+manual+etapa2 = 37 OK.

## 2. Telas, botões e comandos
# Auditoria de telas/botões/comandos — Etapa 2 do Zoro
Base: working tree = conteúdo de 278172c (HEAD destacado 5d414ad + alterações locais idênticas a 278172c; origin/stage2 já em 340e7f1 só com testes novos). Sem publicação/merge/main.
Método: leitura de cada tela/botão/handler + testes com fakes (sem janela real) + suíte unittest.

## Inventário conferido
- Menu inicial/jornada: painel_tarefas.py + controller (jornada, conversar, notas, flashcards, colaborador, caminhar/correr/pular, treinar, espada, descansar, pausar, ocultar, sair, ×, Esc, roda do mouse).
- Sala de estudos: aulas_montagem (lateral: treino misto, oficina, progresso, mapa, busca, referência; rodapé anterior/concluir/próxima), aulas.py (explicar linhas, copiar código, outro exercício, mapa visual).
- Exercício/feedback/dicas: aulas_exercicio (entendi/preciso rever, conferir, dica, contestar, ver resposta).
- Sessões: aulas_sessoes (diagnóstico, treino misto, oficina: seletor, testar, dica 1-3, explicar linhas, catálogo de erros).
- Mapa/busca/progresso/referência: aulas_recursos + aulas_progresso (buscar, favoritar, abrir, consultar, abrir aula/referência, atualizar, fechar, diagnóstico).
- Colaborador: agentes/colaborador/interface (criar, atualizar, ler respostas, duplo clique).
- Caixa de conversa + visualizador de código: dialogos_tk (enviar, Enter, Esc, fechar imagem).
- Comandos de texto: comandos_locais (youtube/canal/tocar/spotify/whatsapp/notepad/calculadora/downloads/google/pesquisar/site/backup/código/nota/minhas notas/histórico/limpar+confirmar+cancelar/lembrar/foco/organizar+confirmar/resumo do dia/revisar), cerebro (criar flashcards, corrigir código), responder_tarefas (o que é/como usar/me ensina...).
- Atalhos: Ctrl+Shift+Q/P, Ctrl+Alt+Z global, Esc/Enter/Ctrl+Enter/Ctrl+F/Ctrl+R por tela, clique duplo/botão direito no Zoro, arrastar.

## Achados e correções (item a item)
1. Menu/jornada (painel): ação desconhecida fechava o painel em silêncio -> erro visível, painel fica. Erro dentro do `after` (ação/colaborador) era perdido -> messagebox. "Sair" sem confirmação -> confirma. Roda do mouse só no canvas -> janela toda. Subtítulos sem acento corrigidos; rodapé ensina Ctrl+Alt+Z.
2. Sala de estudos: `bind_all(MouseWheel)` rolava a sala atrás de busca/progresso/etc e trackpad (delta<120) não rolava -> bind na própria janela + unidades_rolagem (delta/num4/5) em sala/busca/mapa/referência/progresso/painel. Título "Aula {indice+1}" divergia da jornada (posição no catálogo) -> só título. Sem aulas: conteúdo antigo ficava e "concluir" quebrava (IndexError) -> limpa, orienta, desabilita botões, concluir com guarda. "LEITURA REGISTRADA" era apagado pelo exibir_aula -> depois. selecionar() de aula fora da lista falhava em silêncio -> entra e abre. fechar() idempotente, sem unbind_all global. Atalhos novos: Esc, Ctrl+F, Alt+←/→ + dica na lateral; botões laterais com wraplength; objetivo/recomendação 920px (não corta em 980).
3. Código da aula: barra vertical empacotada depois do editor (layout torto) -> ordem corrigida. Copiar sem tratamento -> "CÓDIGO COPIADO"/erro. Mapa visual sem wraplength -> quebra. Explicação linha a linha empilhava janelas -> substitui.
4. Exercício: categoria crua maiúscula colada no enunciado ("PRATICA · ...") -> rótulo pt-BR separado. Feedback acima da entrada (longe do clique) -> depois dos botões. 4 botões empilhados -> linha única (idem Entendi/Preciso rever). Sem Enter -> Enter/KP_Enter (texto) e Ctrl+Enter (código) + dica. Stub com `\n` literal -> quebra real. Dica: lista parcial quebrava (IndexError) e recusa do serviço derrubava a tela -> total real + feedback. Contestar cancelado sem retorno -> retorno. Ver resposta: KeyError sem gabarito e botão travava se avaliar falhasse -> .get + só marca após sucesso; 2º clique orienta. Corrigir com erro do serviço -> feedback. Feedback assistida/guiada em pt claro.
5. `\n` literal na tela (dois backslashes) em busca/mapa/sessão/exercício -> quebra de linha real.
6. Diagnóstico: sem questões = botão morto silencioso -> estado visível. Fim: botão desabilitado sem Fechar -> vira Fechar. Janela duplicava a cada clique -> única (idem treino misto, oficina, catálogo, busca, mapa, progresso; referência substitui).
7. Treino misto: progresso mostrava id interno e tipo cru -> título da aula + categoria pt-BR. Fim/vazio sem saída -> Fechar. Foco no botão (digitar não ia pra entrada) -> foco na entrada. Botão indica Ctrl+Enter.
8. Oficina: sem desafios quebrava (IndexError) -> aviso. Sem teste visível quebrava -> texto orientativo. Seletor/objetivo com id e classe crus -> "Desafio N — tipo de defeito". Dica e campos vazios em popup modal empilhado -> feedback na tela. Sem Esc -> Esc. Catálogo de erros duplicava, sem Esc/Fechar/fundo -> única com Fechar/Esc. Título com título da aula; instrução cita Ctrl+Enter.
9. Busca: escopo cru ("topicos") e assunto com id -> rótulos pt-BR. Favoritos/recentes só após busca com resultado e com rótulo "tipo:id" -> aparecem ao abrir/sem resultado, rótulo legível; item salvo sumido era clique morto -> status. Acesso registrado mesmo se bloqueado -> só após abrir. Exercício abria aula sem dizer -> estado "EXERCÍCIO NESTA AULA" e botão "Abrir aula". KeyRelease em qualquer tecla reconstruía a lista -> ignora modificadores/Esc/Enter. Ctrl+F/Esc/roda + status com atalhos.
10. Mapa: pré-requisitos com ids -> títulos. Estado desconhecido quebrava (KeyError) -> rótulo derivado. "Abrir recurso" vago -> "Abrir aula". Sem Fechar/roda -> Fechar (Esc) + roda.
11. Referência rápida: retorno silencioso se bloqueada/sem aula -> estado visível. Conteúdo estourava a janela sem rolagem (botão fora da tela) -> canvas rolável + Fechar.
12. Progresso: habilidades com id cru -> legível. Diagnóstico oferecido em aula bloqueada -> só liberada. Ctrl+R maiúsculo também; botão indica atalho; roda do mouse.
13. Colaborador: cada abertura duplicava janela -> singleton levanta a existente. Duplo clique durante operação disparava 2ª chamada -> guarda ocupado. Seleção fora da lista quebrava -> aviso. Resultado chegando após fechar tocava widget destruído -> guarda fechada. Texto genérico pré-preenchido criava Issue vazia de conteúdo -> campo vazio + orientação + validação com foco. Messagebox sem parent (atrás da janela topmost) -> parent. Estado [open] -> [aberta]. Sem Esc/Fechar -> ambos. Acentos.
14. Caixa de conversa: Enter vazio fechava fingindo envio -> fica aberta com dica. Reabrir não focava a entrada -> deiconify+lift+foco. Sem botão Fechar -> Fechar; KP_Enter; Esc na janela.
15. Visualizador de código: botão Fechar empacotado por último (espremido) -> primeiro embaixo; sem Esc/roda -> ambos; "CODIGO CERTO"/nome com id -> acento e nome legível.
16. Comandos de texto: sem ajuda -> "ajuda/comandos" lista tudo. Argumento por posição fixa de letra ("youtube: x" ia pra busca genérica com ":") -> por palavra + dois-pontos aceito. Sem argumento (tocar/pesquisar/canal/site/lembrar/foco) -> exemplo. "abrir site oi" abria https://oi -> valida. Calculadora/bloco de notas só com "abrir" -> direto também. Notas: "Sem notas." seco e lista com "|" -> ensina a criar e lista numerada com data; "anotar:" aceito. Lembrete "em 2 horas" virava 2 minutos -> unidade horas/min. Foco só "foco 25" -> "foco de 25"/"foco 1 hora". "confirmar organizar" sem pedido movia arquivos -> exige pedido prévio em 30s e explica. Resumo do dia quebrava sem chaves -> .get + frase clara. Flashcard só pergunta, sem resposta -> "mostrar resposta", vazio ensina a criar. Acentos em histórico/downloads/organização.
17. Criar flashcards: sem tema chamava IA e "Criei 0" seco -> pede tema; zero resultado explica. IA indisponível orienta "ajuda".
18. Texto para telas: "abrir sala de estudos/estudar/aula de hoje" e "abrir menu/painel" não tinham handler -> responder+eventos abrem sala (sem tópico) e painel. Bloqueado citava id -> título. Agentes memória/corretor/boneco: texto seco sem acento -> pt-BR com orientação.
19. Atalhos: Ctrl+Shift+Q/P só minúsculas (com Shift o keysym é maiúsculo: nunca disparava) -> ambas as formas. desativar() não desligava os locais -> flag ativo; registrar idempotente. Fala "Aulas: Ctrl+Alt+Z" errada (é mostrar/ocultar) -> corrigida. Clique simples no Zoro sem retorno -> dica do menu. Botão do meio também abre menu.
20. Testes antigos atualizados onde fixavam o comportamento quebrado: atalhos (bindings/fala), interface (Button-2).
## Testes
- Novo: tests/test_auditoria_telas_comandos.py (33 testes).
- Suíte completa: 554 testes, 2 skipped, 1 falha alheia/concorrente (test_aprendizado_mapa: outro agente mudou revisao_vencida em modelo.py no mesmo clone e o teste ainda não acompanhou) — arquivos aprendizado/*, persistencia, comandos.json e testes de auditoria lógica/catálogo não são desta auditoria.
- Sem janela real (fakes): validação visual no notebook continua pendente, como já estava.

## 3. Lógica de aprendizagem
# Auditoria profunda — lógica de aprendizagem Etapa 2 (head 278172c)

Clone `~/workspace/.zoro-review/repo`, working tree = conteúdo de 278172c
(HEAD local 5d414ad + alterações não commitadas idênticas a 278172c).
Remoto `origin/stage2/sistema-aprendizagem` já estava em 340e7f1
(278172c + 2 commits de teste ef1b978/340e7f1, fora da árvore auditada).
Sem publicação, sem merge, sem main. Outros agentes editavam UI/catálogo
em paralelo na mesma árvore; esta auditoria só tocou
`01_sistema/aprendizado/*`, `01_sistema/persistencia.py` e testes.

Legenda: [CORRIGIDO] com regressão em `tests/test_auditoria_logica_etapa2.py`
(24 testes novos) ou teste existente atualizado · [OK] verificado ·
[RESIDUAL] decisão de desenho/risco documentado, sem mudança de regra.

## 1. Domínio (5 evidências, 80%, 3 questões, 2 dias)
- [CORRIGIDO] Aproveitamento era sobre todo o ciclo: 10 erros do começo +
  5 acertos = 33%; aluno precisaria de 40 acertos para dominar. Agora
  `CriterioDominio.janela_evidencias=10`: 80% nas 10 evidências
  independentes recentes (mín. 5, 3 questões e 2 dias dentro da janela,
  contados só de acertos independentes, como antes).
- [OK] 4/5 = 80% exato passa; 3/5 não; mesma questão repetida não conta
  3 distintas; sessões diferentes no mesmo dia não substituem 2 dias;
  assistida/guiada/revelada/dica/quase fora do numerador e denominador;
  leitura/abertura nunca domina; erro em revisão reabre ciclo novo sem
  apagar histórico e evidência antiga não redomina sozinha.
- [RESIDUAL] `quase` fora do denominador: 4 acertos + 1 erro + 20 quase
  domina. Quase também não alimenta dificuldade/leech/BKT. Desenho atual
  ("não punir detalhe"); se quiserem rigor, quase deveria ser erro
  independente — decisão de regra, não mudei.
- [RESIDUAL] Retry após feedback: explicação é mostrada após erro e contém
  a resposta literal em parte do catálogo; repetir a mesma questão na
  mesma sessão/dia conta independente. Contaminar retry mudaria a
  semântica de prática; registrado para decisão.
- [RESIDUAL] Relógio do sistema é a fonte dos "2 dias" (adiantar relógio
  fabrica dia distinto). Sem fonte confiável local; aceito.

## 2. Revisão adaptativa
- [CORRIGIDO] Acerto de revisão antes de vencer avançava a agenda: 6
  acertos no mesmo dia empurravam proxima_revisao e o índice ao máximo.
  Agora acerto antecipado só entra no histórico; agenda só avança vencida
  (ou dominado sem agenda). No serviço, prática antecipada em dominado
  nem é marcada `revisao`: deslize voluntário não derruba domínio, só
  erro na revisão vencida derruba.
- [CORRIGIDO] Dominado persistido sem `proxima_revisao` nunca vencia.
  Ao carregar, ganha agenda = última evidência + 1 dia (sem evidência,
  vence de imediato).
- [OK] Intervalos 3/7/14 e platô, bônus de atraso com teto, intervalo
  máx. 60, erro reduz estabilidade à metade e sobe dificuldade,
  assistida/quase em revisão não derruba domínio nem agenda,
  transferência não é revisão.
- [RESIDUAL] Platô de 14 dias com dificuldade 0,3 (fator 1,0): revisão
  madura nunca espaça além de ~14–16 dias salvo atraso/dificuldade baixa.
  Agendador leve declarado; não é FSRS.

## 3. Dificuldade / BKT
- [CORRIGIDO] BKT juntava habilidade de tópicos diferentes (rótulos
  repetidos: "uso" em 4 tópicos, "escolha" em 7). Chave agora
  `(topico_id, habilidade_id)`; painel exibe "Nome do tópico · habilidade".
- [CORRIGIDO] BKT ordenava mesmo dia por `sessao_id`: erro→acerto valia
  0,566 ou 0,284 conforme o UUID da sessão. Ordem estável por data/
  histórico. Leech idem.
- [CORRIGIDO] Painel contava acerto assistido/guiado em tentativas/
  acertos; agora só independentes.
- [OK] Dificuldade = 2+ erros independentes da habilidade na janela de 5
  evidências recentes do tópico; assistida não ativa.
- [RESIDUAL] Janela de dificuldade é global do tópico: 5 acertos de outra
  habilidade apagam o sinal de erros repetidos (teste existente consagra).
  BKT sem esquecimento temporal.

## 4. Evidência assistida vs independente
- [CORRIGIDO] Revelar/dica contaminava só a sessão: fechar e reabrir no
  mesmo dia transformava gabarito memorizado em evidência independente.
  Contaminação agora é sessão OU mesmo dia; outro dia volta a contar
  (retenção). Teste existente atualizado com justificativa.
- [CORRIGIDO] Dica da oficina era só memória do processo: dica + restart
  no mesmo dia = conserto "independente". `dica_conserto` persiste
  marcador assistido (1x/dia) e `avaliar_conserto` lê o histórico.
- [CORRIGIDO] `usar_dica` recusava quem tinha só tentativa `quase`;
  quase agora libera dica. Questão não canônica validada antes.
- [OK] Dica exige tentativa prévia; guiada nunca independente mesmo com
  autoavaliação; gabarito só devolvido quando revelado.

## 5. Avaliador (texto/numero/codigo/saida/guiada, quase, contestação)
- [CORRIGIDO] Resposta não-texto virava texto: `None` acertava gabarito
  "None". Resposta deve ser `str`.
- [CORRIGIDO] `tipo_resposta` por parâmetro rebaixava questão guiada a
  texto independente. Divergência do tipo declarado = erro.
- [CORRIGIDO] Quase: texto ignorava `respostas_aceitas`; codigo nunca era
  quase; saida só diferia por caixa. Agora sinônimo próximo, AST similar
  (≥0,90, não igual) e saida sem acento/caixa são quase.
- [CORRIGIDO] Número pt-BR com milhar: "R$ 1.234,56" = 1234.56.
- [CORRIGIDO] IDs com espaços (" q1 ") eram identidade distinta para
  questões distintas/contaminação; modelo normaliza (strip) ids.
  `quase=True` + `correta=True` é contradição rejeitada.
- [CORRIGIDO] Contestação: data inválida quebrava com AttributeError;
  duplicada idêntica pendente duplicava registro. Valida data e deduplica.
  Contestação continua sem mudar gabarito/evidência (triagem).
- [OK] Texto exato normalizado (caixa/acento/espaço), sem substring;
  número com tolerância e rejeita texto com número dentro; codigo por
  AST sem executar; saida por linhas sem aspas; guiada assistida.
- [RESIDUAL] Codigo exige AST idêntica (nome de variável e forma da
  expressão contam; `a=1+b` ≠ `a=b+1` vira quase, não acerto). Número:
  tolerância absoluta 0,01 (quase só até 0,05; errar por 1 não é quase);
  "1.234" lê 1.234, não milhar. Saida colapsa espaços internos e ignora
  linhas em branco (desenho camada 2).

## 6. Oficina de consertos
- [CORRIGIDO] `listar_desafios_conserto` entregava `codigo_referencia`,
  `testes_ocultos`, `dicas` e `explicacao` apesar da docstring "sem expor
  testes ocultos". Visão pública sem gabarito; completo só interno
  (`_desafios_completos`). UI usa campos preservados.
- [CORRIGIDO] `testar_conserto` sem casos aprovava qualquer código
  (`all([])`); agora erro. Timeout NaN/texto/None vira ValueError claro.
  Dicas vazias invalidam desafio.
- [CORRIGIDO] Saída do conserto comparava só strip: espaços extras
  reprovavam; agora equivalente à regra de saida do avaliador.
- [OK] Executor restrito (AST allowlist, subprocesso, timeout, limites),
  defeito precisa falhar e referência passar, testes ocultos não revelam
  saída esperada no resultado, tópico bloqueado não aceita conserto.
- [RESIDUAL] Conserto conta para domínio (habilidade depuracao_<topico>);
  com só 2 desafios-base, 3 questões distintas exigem variante/exercício.
  Erro de conserto em revisão vencida derruba domínio, como exercício.

## 7. Migração legada
- [CORRIGIDO] Chave legada " base " virava tópico fantasma; agora strip
  (vazia ignorada). `data_migracao="ontem"` era aceita; agora exige ISO.
- [OK] Legado nunca sobrescrito/apagado; concluida→estudado (nunca
  dominado), aberta→estudando, truthy não-True não conclui; destino
  existente válido não remigra; destino inválido = erro sem substituir;
  estatísticas antigas não comprovam domínio.
- [RESIDUAL] Legado ilegível (qualquer dos 3) aborta a construção do
  serviço: app não abre até corrigir o arquivo. Seguro, mas duro.

## 8. Persistência atômica
- [CORRIGIDO] Escritas concorrentes no processo se apagavam (4 tópicos x
  30 evidências → 22/16/13/10). Trava por caminho (RLock) em
  salvar_progresso/contestação/migração e em carregar-alterar-salvar do
  avaliador/serviço (abrir, concluir, conserto).
- [CORRIGIDO] Arquivo com BOM (editor Windows) era "ilegível"; leitura
  utf-8-sig no repositório e no catálogo. fsync do diretório após rename
  (best-effort).
- [CORRIGIDO] Validação: chave de tópico com espaços e `evidencias` não
  lista rejeitados com erro claro.
- [OK] Temporário exclusivo no mesmo volume + fsync + replace; falha de
  serialização/escrita preserva destino; documento inválido preservado.
- [RESIDUAL] Sem trava entre processos (dois Zoro abertos: último vence,
  sem corrupção). Histórico cresce sem teto e cada tentativa relê/revalida
  o documento inteiro — ok na escala atual, vigiar desempenho.

## 9. Pré-requisitos / níveis
- [CORRIGIDO] `validar_catalogo` recursivo estourava com cadeia longa
  (1500 tópicos); DFS iterativo. Exercícios validados (lista de objetos,
  id presente e único no tópico, tipo_resposta conhecido) — catálogo real
  passa.
- [OK] Pré-requisito só libera dominado; ciclo e nível superior rejeitados;
  nível = maior nível dominado (1 sem domínio); revisão vencida separada
  e priorizada; agentes/UI só pelo serviço.
- [RESIDUAL] Pré-requisito revogado (erro em revisão) bloqueia de novo
  dependente já praticando/estudado (evidências ficam, acesso fecha);
  dependente já dominado continua liberado. Mapa mostra ids internos no
  motivo de bloqueio (camada de tela).

## 10. Diagnóstico
- [CORRIGIDO] `avaliar(diagnostico=True)` aceitava qualquer questão do
  tópico bloqueado; agora só o conjunto de test-out (3 questões).
- [CORRIGIDO] Diagnóstico pegava as 3 primeiras corrigíveis mesmo com a
  mesma habilidade; prefere habilidades distintas.
- [OK] Só questões corrigíveis (sem guiada), evidência real registrada,
  domínio continua exigindo 2 dias; diagnóstico não libera a aula.

## 11. Sessão mista
- [CORRIGIDO] Fila escolhia exercício guiado (1º conceito guiado em 15
  tópicos do catálogo auditado): item que nunca gera evidência, inclusive
  em revisão vencida. Guiada fora de revisão/transferência/reforço/novo/
  reforço-de-pré-requisito.
- [CORRIGIDO] Teto diário contava evidências: 5 questões do mesmo tópico
  consumiam as 5 vagas. Conta tópicos distintos revisados hoje.
- [CORRIGIDO] Revisões vencidas entravam em ordem de catálogo; mais
  vencida primeiro antes do teto. Exercício malformado = erro claro,
  recomendação com tópico fora do catálogo não quebra a fila.
- [OK] Intercala revisão/reforço/transferência/novo, backlog acima do
  teto suprime novo/transferência, prática na transferência e conceito
  no novo, transferência marcada.
- [RESIDUAL] Praticando sem habilidade fraca e dificuldade <0,4 não entra
  na fila (só reforço de fraco); `revisoes_diarias=0` com vencidas suprime
  novos para sempre na fila (aula normal continua).

## 12. Leech
- [CORRIGIDO] Leech de tópico fora do catálogo quebrava a fila (KeyError);
  reforço de pré-requisito podia duplicar tópico já na fila — agora
  promove "novo" a reforço e não duplica revisão/transferência.
- [OK] 3 erros independentes nas 5 tentativas recentes da questão;
  assistido/quase não conta; questão pausada sai da fila e reforça
  pré-requisito; acertos recentes tiram do leech pela janela.

## Testes
- Novos: `tests/test_auditoria_logica_etapa2.py` — 24 testes, todos os
  [CORRIGIDO] acima com reprodução do caso-limite.
- Atualizados com justificativa: revelação outra sessão mesmo dia
  (avaliador), chave BKT e teto por tópico (estratégias), gabarito fora
  da listagem (oficina no serviço).
- Suíte completa: **555 testes, OK, 2 skips** (`python3 -m unittest
  discover -s tests`). Baseline dos módulos de aprendizagem antes: 131 OK.


## 13. Reforço independente do ChatGPT — após o head 3f37315

**Head revisado após correções:** `cc6e6c64a7d08f8062a8283d7485e3dd1d94070f` (branch `stage2/sistema-aprendizagem`, PR #15 Draft).

### Divergências e correções

- O relatório original registra 555 testes. No workflow associado ao head `3f37315`, o log do GitHub registrou **561 testes, 2 falhas e 2 skips**. As falhas eram expectativas textuais desatualizadas nos testes de dica e de revelação do gabarito. Os testes foram alinhados às mensagens atuais.
- A auditoria de funções públicas havia sido enfraquecida para contagem de ocorrências em texto; comentários e documentação poderiam fingir ser chamadores. Foi restaurada a busca por referências AST, com regressões para comentário isolado e chamada real.
- O exemplo comentado de `for` usava uma lista antes da aula de listas. Agora usa texto, e o tópico declara `tipos` e `variaveis` como pré-requisitos.
- `if_elif_else` tinha exercícios independentes majoritariamente de recordação. Foi acrescentado `if_elif_else_05`, uma questão prática de rastreamento de cadeia; `if_elif_else_01` e `variaveis_03` foram reclassificados como conceito.
- O mapa de decisão rotulava todos os ramos como “Se”, apagando a relação de alternativa do `elif`. Agora o ramo seguinte aparece como “Senão, se”, com regressão que simula a saída correta.
- O motivo de bloqueio do mapa da trilha mostrava IDs internos dos pré-requisitos. Agora mostra os nomes legíveis.
- A cobertura de comandos locais foi ampliada: ajuda, argumentos inválidos, resposta de flashcard, resumo do histórico, lembretes/foco em horas, backup em pasta temporária, abertura do editor simulada, Downloads com abertura simulada e organização com confirmação em diretório temporário. A limpeza do histórico também prova que notas e flashcards permanecem.
- Foi acrescentado teste do ciclo de vida das janelas secundárias: reuso/elevação da janela existente, limpeza do registro no fechamento e verificação AST de guarda (ou substituição controlada) + registro para cada `Toplevel` secundário.
- A Oficina não limitava memória do subprocesso no Windows. Foi extraído `oficina_windows.py`: Job Object com limite de 160 MiB, processo recebe o código somente após entrar no Job Object, falha fechada se o isolamento não puder ser aplicado, timeout preservado. A saída foi limitada a 10.000 caracteres e a representação de variáveis passou a usar `reprlib` limitada.

### Contagens atuais do catálogo

59 tópicos; **246 exercícios** (190 independentes, 56 guiados); 215 classificados como conceito e 31 como prática. Os 245 IDs anteriores foram preservados; foi acrescentado `if_elif_else_05`.

### CI após o reforço

Workflow [#53164709259](https://github.com/bruceraphal-design/zoro-desktop-companion/actions/runs/53164709259), no head `cc6e6c64a7d08f8062a8283d7485e3dd1d94070f`: **581 testes, 2 skips, OK** em Python 3.10, 3.11 e 3.12; job Windows aprovado, incluindo os testes de memória, saída limitada e timeout da Oficina.

### Limites que continuam sem prova completa

- O teste novo cobre a lógica comum de ciclo de vida e verifica estruturalmente todos os `Toplevel` secundários; ainda não é uma execução gráfica real. A suíte usa Tk falso em grande parte dos testes e não substitui inspeção visual/desempenho no Windows 10.
- Os comandos locais têm navegador/programas simulados nos testes. Não foi feita execução real contra os arquivos pessoais; organização de Downloads continua sem teste destrutivo.
- O teste automatizado dos exemplos comentados compila os exemplos; a execução 56/56 descrita na auditoria original foi um procedimento manual em pasta temporária e não foi reproduzida independentemente nesta rodada. A suíte completa foi confirmada pela CI, não executada localmente por mim.
- O teste de gabaritos verifica a resposta cadastrada e uma resposta-sentinela errada. Isso não prova que todas as respostas equivalentes ou todos os erros plausíveis sejam tratados perfeitamente. Código continua sujeito à regra AST e pode rejeitar uma solução semanticamente equivalente com estrutura diferente.
- Permanecem os residuais de aprendizagem/persistência já listados nas seções anteriores: agenda e janela de dificuldade, relógio local, lock apenas dentro do processo, legado ilegível e decisões de fila. São riscos documentados, não declarados corrigidos nesta rodada.

## 14. Revisão do ChatGPT sobre coerência — base no head dac178a

Correções aplicadas sobre o head `dac178a` (Issue #13), sem sair da Etapa 2:

- Catálogo: aula 9 `acumular_02` sem `for`; aula 10 indentação sem cobrar `if` nos exercícios; aula 17 `while` sem `break` (movido para `while_true_break_07`, com `while_07` de saída para manter evidências independentes); aula 20 `range` sem `list()`; aulas 21 e 28 com pré-requisito `while_true_break`; aula 51 `random` sem `secrets`; aula 52 data/hora sem Tkinter/`after`/`sleep`; aula 54 morsa simplificada, sem `.strip()`/`.lower()`.
- Oficina de Consertos: cada modelo declara `topico_id` avaliado e `habilidade_id` específica; seleção padrão só entrega modelos do próprio tópico (`modo='aula_atual'`), reforço de pré-requisito só com pedido explícito e marcado `modo='reforco'`. Cobertura mínima de 2 modelos específicos distintos por tópico nos 59 tópicos = **118 modelos**, sem desafio genérico repetido como substituto.
- Treino misto: sem contexto novo, não afirma transferência — a fila de tópico dominado virou prática (`pratica_dominado`) e a evidência não é marcada como transferência.
- Testes de coerência cobrem exemplo, enunciado, explicação da aula, explicação/feedback do exercício, dicas geradas e stub, sem assunto de aula futura.

### Contagens atuais

59 tópicos; **247 exercícios** (193 independentes, 54 guiados; 212 de conceito e 35 de prática); **118 modelos** da Oficina (2 por tópico). Suíte completa: **524 testes, 1 skip, OK** (`python3 -m unittest discover -s tests`).

## 15. Bloqueadores da auditoria sobre o head 4c4fbff — Oficina

Correções aplicadas sobre o head `4c4fbff` (Issue #13), Etapa 2 apenas:

- **Seleção valida `requer` contra o progresso real.** `construir_desafios(..., progressos=...)`: na aula atual, todo requisito fora do próprio tópico precisa estar **dominado**; no reforço, o tópico avaliado também. Sem informação de progresso, nada é presumido (só modelo que usa apenas a própria aula). Serviço e busca offline passam o progresso real; variantes de mutação também são filtradas. Cenários provados em teste: Contas sem Input/Conversão dominados não recebe o modelo que os exige (recebe o elegível, sem substituto genérico); Morsa sem While True/break dominados recebe os dois modelos reais com `:=`, sem `break`.
- **Recurso real em vez de simulação.** Executor restrito ganhou lista fechada segura: imports didáticos (`math`, `random` com seed, `datetime`, `re`, `json`, `keyword`, módulo do projeto `precos`), `:=`, `match/case`, `try/except/finally`, `lambda` como `key`, `raise`/`assert`, `class` com `__init__`/`self`, `open/with` real confinado à pasta temporária, `type()` de um argumento, `setdefault`/`union`/`discard`. Sistema/rede/dunder/`type()` criador de classe continuam bloqueados. Modelos reescritos com o recurso de verdade: morsa, math, random, datetime, regex, metodos_set, classes, match, try, lambda, raise/assert, import/alias, módulos do projeto, open/with, json, setdefault, tipos com `type()`, conjuntos observável, escopo local, parâmetros com `*args`/`**kwargs`/nomeado, `not` em and_or_not.
- **Simulação só onde não há prática segura:** git_github, venv_pip e tkinter (6 modelos) marcados `natureza='analise_simulacao'`, objetivo com prefixo “Análise de simulação:”, `avaliacao_pratica=False`; a evidência fica no histórico como guiada, fora do domínio. Lista fechada em teste impede simulação silenciosa nova.
- **Correspondência semântica habilidade/código** (`oficina_recurso.py`): predicado AST por habilidade exigido na referência (`validar_desafio`) e no código do aluno (`testar_conserto`); comentário citando o recurso não conta e imprimir a saída esperada sem usar o recurso não aprova (exceção natural: aula de print, cujo recurso é o próprio print). `oficina.py` dividido em `oficina_execucao.py`/`oficina_recurso.py` pelo limite de tamanho.

### Contagens atuais

59 tópicos; **247 exercícios**; **118 modelos** da Oficina (112 de prática real + 6 de análise de simulação). Suíte completa: **533 testes, 1 skip, OK** (`python3 -m unittest discover -s tests`).

## 16. Bloqueador da auditoria sobre o head fd1bf4f — variantes da Oficina

Correção aplicada sobre o head `fd1bf4f` (Issue #13), Etapa 2 apenas:

- **Variante automática detecta todos os conceitos do exemplo.** Novo `oficina_conceitos.py`: mapeia a AST do exemplo comentado para os tópicos do catálogo — import/módulos (math, random, datetime, re, json, keyword, precos, tkinter), listas/tuplas/conjuntos/dicionários, métodos de str/list/dict/set/arquivo (ambíguos exigem todos os tópicos possíveis), match, try, with/open, morsa, compreensão, lambda, classes, escopo, parâmetros, raise/assert, ternário, in/is, and/or/not, break/continue/pass, else no laço, enumerate/zip, funções nativas, f-string, acumuladores, comentários e demais construções.
- **Falha fechada:** construção, builtin, método ou módulo não reconhecido devolve `None` e nenhuma variante é gerada, em vez de presumir domínio.
- **Seleção e `requer` coerentes:** `gerar_variantes_do_catalogo` só entrega variante se todo conceito detectado for a própria aula ou estiver dominado no progresso real; a variante carrega `requer` com todos os conceitos detectados (antes era só o tópico). `gerar_variantes` direto também detecta e falha fechado.
- Regressões em `tests/test_oficina_variantes_conceitos.py`: detector cobre cada conceito; desconhecido falha fechado; variante bloqueada sem domínio e liberada com domínio para import, listas, dicionários, métodos de str, match, try, morsa, compreensão, lambda e classes; no catálogo real, sem progresso, nenhuma variante exige além da própria aula.

### Contagens atuais

59 tópicos; **247 exercícios**; **118 modelos** da Oficina. Suíte completa: **548 testes, 1 skip, OK** (`python3 -m unittest discover -s tests`).

## 17. Relatório Claude (head 4076b33) + P2 Codex — correções

Reproduzidos antes de corrigir: `while` DOMINADO só com respostas curtas;
2 processos gravando progresso perdiam evidências (43/60).

- **Domínio exige programar:** critério novo `minimo_evidencias_codigo=2` —
  pelo menos 2 questões distintas de código escrito e executado, corretas e
  independentes (conserto prático da Oficina ou exercício `codigo`), contadas
  no ciclo inteiro. Repetir a mesma questão ou só resposta curta não domina.
  Evidência ganhou `codigo_executado` persistido. Critério à parte para
  git_github/venv_pip/tkinter (análise de simulação, sem prática executável).
  Teste de suficiência: seguindo a trilha, toda aula tem ≥2 fontes de código
  alcançáveis (modelos da Oficina + variantes + exercícios codigo).
- **Trava entre processos:** `travado()` agora também trava arquivo
  `.lock` (fcntl/msvcrt), reentrante na mesma thread; salvar progresso/
  documento/contestação passa pela mesma trava. Teste com 2 processos reais
  (40+40 gravações, nada perdido). Programa principal e ponte VS Code
  compartilham o arquivo sem apagar a escrita um do outro.
- **Busca não expõe tópico bloqueado (P2 Codex):** `buscar_recursos` filtra
  por tópicos liberados (pré-requisitos dominados) antes de expor enunciado
  de exercício/oficina/tópico; sem progresso, falha fechada.
- **Detalhes:** `iniciar_windows()` morta removida; `LICENSE` MIT adicionada.

### Itens avaliados, sem expandir escopo (decisão/registro)

3. Oficina na thread da interface: medir no Windows do Raphael; se passar de
   0,5 s, tirar da thread principal. Pendente de medição real.
4. Exercício `codigo` por AST idêntica recusa equivalente: trocar para
   execução+saída é mudança de avaliador; propor como rodada própria.
5. CI: resultado por job publicado no relatório da Issue a cada head.
6. Plano de merge (só proposta, sem executar): após revisão do Raphael no
   PC, merge da pilha na ordem #1,#2,#4,#5,#6,#7,#8,#9,#11,#15 com README de
   portfólio, aprovação separada dele; PR #3 fechar como superada.
7. Escopo a decidir pelo Raphael: painel VS Code, acompanhar ao vivo,
   organizador, limpador, comandos que não ensinam.
8. Texto em frase longa por igualdade: variantes aceitas já cobrem parte;
   ampliar só com casos reais de falso negativo.

### Contagem atual (única)

59 tópicos; 247 exercícios; 118 modelos da Oficina. Suíte completa:
**555 testes, 1 skip, OK** (`python3 -m unittest discover -s tests`).
Contagens anteriores neste documento são históricas, por seção.
