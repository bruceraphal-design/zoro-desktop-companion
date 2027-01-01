# Análise atual — programa e Etapa 2

Data: 2027-01-01. Head publicado: `0f0a19b` (PR #15, Draft, sem merge).

## Estado da remoção do avatar

A decisão do Raphael é manter o Zoro sem personagem visual. No commit
`0f0a19b` foram removidos **46 arquivos rastreados** exclusivos do
avatar procedural/Live2D, incluindo palco, casca Tauri, vendor, agente
visual, módulos de animação/movimento/renderização e testes específicos.

O workflow Windows foi ajustado para não executar os testes removidos.
O controlador genérico de visibilidade da janela
(`01_sistema/visibilidade_tk.py`) e seu teste foram preservados. Os
atalhos e a visibilidade da Central continuam sob responsabilidade da
aplicação principal.

README e `docs/REMOCAO_AVATAR.md` foram corrigidos: não há substituto 3D
aprovado nem tarefa de avatar futuro em andamento. Arquivos locais
ignorados, modelos/SDKs pessoais e stash protegido não foram tocados.

## CI — ainda pendente

A última execução disponível é a do head anterior `b57ab28`,
workflow `#53183342083`. Ela **falhou**: 627 testes, 4 falhas, 3 erros e
1 skip no job Python 3.12; Python 3.10 também falhou e Python 3.11 foi
cancelado. O job Windows passou, mas ainda executava os testes antigos
do avatar.

Não há execução de CI associada ao novo head `0f0a19b` até esta análise.
Portanto, a limpeza foi publicada, mas não está aprovada por CI. A suíte
completa precisa ser executada novamente em Python 3.10, 3.11, 3.12 e
Windows antes do acesso de validação do Raphael.

## Revisão independente do painel VS Code

- `01_sistema/ponte_vscode.py` usa o mesmo `ServicoAprendizado` e o
  mesmo arquivo de progresso do programa principal; não duplica a lógica
  pedagógica.
- O payload de `aula` envia enunciados e metadados dos exercícios, mas
  não envia `resposta_esperada`. O teste
  `test_aula_sem_resposta_esperada` confirma isso.
- A resposta esperada só é devolvida pelo comando explícito `revelar`,
  depois de registrar a revelação no serviço de aprendizagem.
- `vscode-zoro/extension.js` inicia a ponte Python por processo local e
  pipe JSON por linha; não usa rede nem envia chaves.

## Funcionalidades centrais a preservar

Aprendizagem, aulas, progresso, avaliador, domínio/revisão, recomendação,
persistência, Oficina de Consertos, comandos, Central de tarefas,
diálogos, notas, flashcards, atalhos e painel VS Code.

## Próxima ação

Ludo deve disparar uma nova execução de CI para o head `0f0a19b` e
publicar o resultado de cada job. Se algum teste falhar, corrigir antes
de Raphael atualizar o PC e iniciar a revisão manual.

## Limites

Não iniciar Etapa 3, não criar avatar novo, não fazer merge, não alterar
`main`, não fechar PR #3 e não tocar no stash protegido nem em dados,
modelos ou SDKs locais do Raphael.
