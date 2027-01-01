# Remoção do avatar/boneco

Decisão do Raphael em 2027-01-01: retirar o personagem visual do Zoro.
O escopo é manter o programa principal simples e estável, sem avatar
procedural, Live2D ou substituto 3D.

## Remoção do repositório

A limpeza remove os módulos exclusivos do personagem, a implementação
Live2D, o palco web, a casca Tauri, bibliotecas de renderização vendorizadas,
o antigo agente visual, documentação de implementação do avatar e os
testes que validavam esses componentes.

O controlador genérico de visibilidade da janela foi preservado:
`01_sistema/visibilidade_tk.py` e seu teste não implementam personagem.
A janela principal e a Central de tarefas continuam com seus próprios
atalhos e controles.

## Funcionalidades preservadas

- Central de tarefas, conversa, aulas, aprendizagem e progresso.
- Diálogos, notas, flashcards, atalhos e encerramento do programa.
- Painel do VS Code, usando o mesmo serviço de aprendizagem e progresso.
- Dados locais e configurações do usuário, sem migração ou exclusão.

## Dados locais

Nenhum arquivo pessoal local, modelo ou SDK fora do Git foi alterado.
A remoção se limita aos arquivos rastreados listados no commit de limpeza.

## Decisão futura

Não há projeto de avatar 3D aprovado, nem tarefa de substituição em andamento.
Qualquer retomada desse assunto exige uma nova decisão explícita do Raphael.
