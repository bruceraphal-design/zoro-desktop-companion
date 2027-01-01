# Remoção do avatar/boneco — recomeço limpo

Decisão do Raphael com o ChatGPT em 2027-01-01: remover a opção de
avatar e boneco do programa para recomeçar do zero depois, com um
modelo 3D realista totalmente novo, sem as coisas antigas atrapalhando
as novas — e sem atrapalhar funcionalidades, design nem o progresso
da Etapa 2.

## O que saiu

- Personagem desenhado em código (avatar vivo vetorial), estados,
  movimento, animação, gestos, renderizador e balão do boneco.
- Avatar Live2D inteiro: palco, casca transparente, instalador,
  diagnóstico, integração, bibliotecas vendor e comando
  `python organizador.py avatar`.
- Opções de personagem no menu (caminhar, correr, pular, treinar,
  espada, descansar) e a configuração `avatar_live2d`.
- Agente "boneco" renomeado para agente de exemplos; rota visual
  morta do supervisor removida.

## O que ficou intacto

- Central de tarefas abrindo direto ao iniciar o programa, com
  jornada de aprendizagem, conversa, notas, flashcards, colaborador,
  pausar, ocultar (Ctrl+Alt+Z) e sair.
- Sala de aulas, sistema de aprendizagem e progresso da Etapa 2,
  agentes, comandos locais, organizador, limpador e acompanhar ao vivo.
- Modelo/SDK Live2D que estiverem no PC do Raphael: fora do Git,
  protegidos pelo limpador/organizador, nunca apagados por esta remoção.

## Ponto de partida pro futuro avatar 3D

Nenhum código de avatar antigo permanece no programa. O novo avatar
nasce como módulo isolado, com decisão e validação próprias no
notebook do Raphael antes de entrar no caminho principal.
