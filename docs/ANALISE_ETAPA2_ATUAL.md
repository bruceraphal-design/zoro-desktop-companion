# Análise atual — programa e Etapa 2

Data: 2027-01-01. Head publicado: `c4144d8` (PR #15, Draft, sem merge).
Suíte reproduzida nesta análise: **513 testes, 1 skip, OK**.

## Estado real

- Etapa 2 tecnicamente fechada e refeita camada por camada: sistema de
  aprendizagem com evidência independente, domínio (5 evidências, ≥80% na
  janela recente, ≥3 questões, ≥2 dias), revisão adaptativa, Oficina de
  Consertos, base de 59 tópicos e 246 exercícios, telas simples com uma
  aula de cada vez.
- Avatar/boneco removido por decisão do Raphael: programa abre direto na
  Central de tarefas, sem janela extra. Painel dentro do VS Code
  (`python organizador.py vscode`) usa o mesmo núcleo e o mesmo progresso.
- Organização: nenhum arquivo de código acima de 508 linhas; raiz limpa;
  referências a avatar no código ativo são só comentários, limpeza de
  config antiga e proteção da pasta local `avatar_modelo/`.

## O que funciona (provado por teste)

Aprendizagem, avaliador, domínio/revisão, recomendação, persistência,
Oficina, comandos e menu item a item, organizador/limpador em simulação,
acompanhar ao vivo, ponte do painel VS Code sem gabarito no payload.

## O que falta

1. **Revisão geral do Raphael no PC** — regra dele: só pula etapa com
   revisão dele. Painel VS Code nascendo à direita, tema e atualização ao
   vivo só se provam no notebook dele.
2. **ChatGPT apagar os 70 arquivos antigos do avatar no Git** e ajustar a
   CI: no head publicado eles ainda existem no repositório, só não são
   mais usados pelo programa. Até lá, quem clonar vê resíduo.
3. Depois da revisão: corrigir achados, plano de merge da pilha com
   README de portfólio para aprovação separada, então Etapa 3.

## Riscos honestos

- CI verde não prova interface real no Windows 10/4 GB do Raphael.
- Avaliador por AST pode recusar solução equivalente; resíduo conhecido.
- Pilha de PRs grande e antiga: merge exige plano e aprovação, não pressa.
- Nada de avatar novo nem Etapa 3 antes da revisão dele no PC.
