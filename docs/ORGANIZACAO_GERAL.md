# Organização geral — relatório

Geral completa pedida por Raphael em 2027-01-01, antes de ligar o avatar
Live2D ao programa principal: nada solto, tudo organizado, usando
limpador/organizador/agentes. Sem tocar na lógica da Etapa 2 nem no avatar
instalado (modelo/SDK do usuário não estão no repositório).

## Diagnóstico (simulação primeiro)

- `python limpador.py analisar`: 375 arquivos auditados, 204 candidatos
  para revisão, nenhum arquivo movido ou apagado.
- `python organizador.py organizar-pastas` (simulação): plano com 7
  movimentos — `agente1`–`agente5` para `arquivo/legado/agentes/`,
  `exercicios` e `projetos` para `02_estudo/`.
- `python organizador.py caminhos`: somente leitura, pasta certa.

## Inventário

- Raiz: `robo.py`, `organizador.py`, `limpador.py`, `Iniciar_Zoro.bat`,
  `manutencao.ps1`, `requirements.txt`, `README.md` e os utilitários
  `animation_timing.py`, `canvas_cache.py`, `physics_math.py`,
  `runtime_guard.py` — todos em uso ativo (importados por
  `01_sistema/aplicacao.py` e cobertos por testes), ficam na raiz.
- Pastas vazias: nenhuma.
- Duplicados por conteúdo (SHA-256): nenhum.
- Documentos: 8 em `docs/`, `colaboracao/PROTOCOLO.md` e
  `colaboracao/ESTEIRA_ETAPA2.md`, `validacao_visual/etapas_1_2/ROTEIRO.md`,
  `avatar_modelo/README.md`. Faltava índice — criado no README.
- Testes órfãos: nenhum; os 3 testes do motor de sprites já estavam
  removidos junto com o motor.
- Código morto comprovado: agentes legados `agente1`–`agente5` da raiz
  (substituídos por `01_sistema/agentes/`, sem nenhum import ativo) e
  `logs/erros.log` vazio versionado (pasta `logs/` já é ignorada).
- Referências quebradas: só menções históricas em documentos de etapa
  (`sprite_utils.py` nas Etapas 0/1), que registram o estado da época.
- `.gitignore`: cobre chaves, dados locais, progresso, logs, caches,
  backups e modelo/SDK Live2D do usuário. Faltava a exceção da casca
  (`avatar_modelo/casca/`) no remoto — incluída.

## O que foi organizado

1. Plano do organizador aplicado com a frase de autorização e manifesto
   de restauração em `backup/` (ignorado pelo Git):
   - `agente1`–`agente5` → `arquivo/legado/agentes/`
   - `exercicios` → `02_estudo/exercicios`
   - `projetos` → `02_estudo/projetos`
2. `logs/erros.log` (vazio) removido do versionamento; a pasta `logs/`
   continua ignorada e é recriada pelo programa quando precisar.
3. Índice de documentos adicionado ao README.
4. Exceção da casca Live2D no `.gitignore` (código versionado;
   `node_modules/`, `target/` e `gen/` fora).
5. `manual/` (fases antigas) e utilitários da raiz permanecem nos
   caminhos atuais, como o README já documentava.

## Pendente e por quê

- Deleções já aprovadas aguardando publicação pelo canal de escrita:
  sprites/imagens do Zoro (49 arquivos), motor de sprites e seus testes,
  e agora os caminhos antigos dos movimentos acima (`agente1`–`agente5`,
  `exercicios/`, `projetos/`, `logs/erros.log` na raiz antiga). O conteúdo
  novo já está nos lugares certos; falta só o `git rm` dos caminhos
  antigos, que o conector de publicação não faz em lote.
- `.github/workflows/testes.yml`: ajuste de nome de etapa de CI aguardando
  publicação (o canal de escrita não altera workflows).
- Documentos históricos das Etapas 0/1 citam `sprite_utils.py`: mantidos
  como registro da época, sem reescrever história.
- Achado da geral: `python organizador.py` sem subcomando ainda roda o
  modo antigo de preparação, que reescreve o `robo.py` para ler
  `chaves_locais.json` e cria backup — efeito colateral surpreendente
  para quem só queria ajuda. Recomendado: sem subcomando, mostrar ajuda
  e não alterar nada. Não corrigido nesta geral para não mexer no
  comportamento sem decisão do Raphael/ChatGPT.
