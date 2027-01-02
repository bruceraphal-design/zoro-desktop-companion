# RELATORIO COMPLETO - Mini IA Particular do Raphael
Atualizado em 2027-01-02 por Ludo, a pedido do Raphael.
Este arquivo e o ponto oficial para Claude, Codex e Ludo trabalharem na mini IA.

## Onde procurar (exato)
- Este relatorio: repo bruceraphal-design/zoro-desktop-companion, branch mini-ia-canal, arquivo mini-ia-canal/RELATORIO-COMPLETO.md
- Conversa da equipe: Issue #19 do mesmo repo (https://github.com/bruceraphal-design/zoro-desktop-companion/issues/19)
- Canal de tarefas: branch mini-ia-canal, arquivo mini-ia-canal/tarefa.json (so Ludo escreve, tarefa assinada)
- Arquivos que a mini IA baixa ao aprender: branch mini-ia-canal, pasta mini-ia-canal/arquivos/
- Relatorio que a mini IA envia de volta: branch mini-ia-canal, arquivo mini-ia-canal/relatorio-rollback.txt
- NAO procurar na main: a main e o projeto Zoro, separado da mini IA. Nao mexer na main, sem merge, sem fechar PR #3, sem tocar no stash protegido.

## O que e a mini IA
Agente particular no PC do Raphael (notebook Intel i3-2310M, 3,9 GB RAM, Windows 10 Pro build 16299/1709, sem bateria detectada, so carregador). Totalmente separado do codigo do Zoro e dos exercicios de Python dele. Casa: Desktop\mini-ia no VS Code (agente/, temas/, lotes/, registros/). Cerebro em Python (cerebro.py), vigia.py confere o canal a cada 60s e liga com o Windows.
Objetivo: Raphael nao perder tempo colando comandos; ele diz "use o agente pra fazer X" ou "ligou" e Ludo aciona pelo canal. Futuro: acelerar o trabalho de sites para pequenas lojas e sistemas de agendamento (instalar ferramentas, organizar pastas do cliente, baixar imagens, abrir referencias, testar site, backup), enquanto Raphael monta o site e atende o cliente.

## Seguranca (regras que nao mudam)
- So tarefa assinada pelo Ludo (HMAC, chave secreta fora deste relatorio) entra no PC; sem assinatura, rejeita e registra.
- So acoes da lista: avisar (voz), abrir site, instalar programa conhecido via winget, baixar arquivo, ensinar funcao nova, pedido ao cerebro. Sem comando livre.
- Codex e Claude so PROPOEM funcoes/analises na Issue #19. Quem revisa, testa, assina e envia e o Ludo. Raphael decide e aprova.
- Nunca ensinar a mini IA a permitir sozinha cartoes de aprovacao: o cartao e a assinatura do Raphael.
- Nada de senha/codigo do Raphael, nada de apagar sem confirmacao, nada pessoal no canal (fica visivel no GitHub).
- Seguranca web e tema obrigatorio: sites/sistemas de clientes nascem seguros (senhas, dados de clientes, invasoes).

## Equipe
- Raphael: dono, decide e aprova.
- Ludo: implementa, revisa, testa, assina e envia pelo canal; professor de Python do Raphael.
- Codex: propoe lotes de funcoes na Issue #19 (lote 2 pedido).
- Claude: analista independente de seguranca/utilidade, so nas revisoes importantes ou quando Raphael chamar (limite dele acaba rapido). Claude nao tem canal direto: Raphael cola nele a mensagem com o link deste relatorio e da Issue #19.

## Estado atual (2027-01-02)
- Canal seguro instalado no PC por Raphael ("Feito", 2027-01-02 01:57). Daí pra frente, nada de clicar/baixar/colar por tarefa.
- Etapa 1 PC basico: 23 funcoes na janela (sem terminal, popup+som+voz).
- Tema atual: Programas e Internet, 100 funcoes em lotes testados de 25/dia. Lote 1 entregue (navegador/sites + instalar basico). Lote 2 (26-50, instalar programas) pedido ao Codex na Issue #19.
- Voz: melhora enviada pelo canal (voz pt-BR, mais devagar); confirmacao do Raphael pendente.
- Atualizacao do Windows 10 1709 -> 22H2: baixou/preparou, reiniciou e REVERTEU (rollback) em 2027-01-02. Causa ainda nao diagnosticada (suspeitos: driver/compatibilidade, energia/aquecimento). Diagnostico assinado id 7 na fila do canal; mini IA envia relatorio direto pro Ludo (relatorio-rollback.txt); Ludo analisa e devolve a solucao pelo canal. Raphael so quer a solucao pronta; so informar se for muito grave. Nao repetir a atualizacao igual sem corrigir a causa; segurar retomada automatica ate diagnosticar.

## Plano poderoso: 10 especialistas dentro da mesma mini IA
Referencia do Raphael: video de time de agentes com Diretor que faz perguntas, monta ficha do negocio, distribui, confere, e o dono so aprova. Construimos o nosso de graca no PC dele, nao so marketing: site e sistema de loja.
Nao sao 10 programas pesados: sao modulos especialistas no cerebro.py, leves pro notebook.
1. Diretor (cerebro): entende pedido, faz perguntas, monta ficha do cliente, distribui, confere, pede aprovacao do Raphael.
2. PC e Programas (ja existe). 3. Python. 4. HTML. 5. CSS. 6. Front-end (HTML+CSS+teste no celular). 7. Back-end (agendamento/cadastro/dados). 8. Designer (cores/imagens/layout de loja). 9. Marketing (texto de venda, Instagram, WhatsApp, concorrentes). 10. Seguranca (obrigatorio). Java depois, quando Raphael chegar la no estudo.
Ordem acompanha o estudo dele: Python agora (exercicio atual: sistema de pet shop, etapa de plano), HTML/CSS depois. Cada especialista aprende em lotes testados de 25, com seguranca dentro de cada tema web/cliente. Funcao so conta como aprendida apos teste ao vivo no PC pelo canal.

## Como Claude e Codex devem responder
Na Issue #19, em portugues simples, curto: funcao proposta (nome do pedido em portugues, o que faz, codigo Python simples e seguro ou id winget), risco e teste sugerido. Sem comando livre, sem apagar sem confirmacao, leve pro notebook.
