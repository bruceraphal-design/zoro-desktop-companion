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

## Estado final da organização

- Removidos do Git os caminhos antigos `agente1/`–`agente5/`,
  `exercicios/`, `projetos/` e `logs/erros.log`. As cópias dos agentes
  permanecem em `arquivo/legado/agentes/`; os materiais de estudo permanecem
  em `02_estudo/`. O histórico Git preserva os arquivos anteriores.
- Os 49 arquivos legados de sprites/imagens e o motor de sprites já haviam
  sido removidos em commit anterior, conforme a lista aprovada.
- `.github/workflows/testes.yml` já aponta o teste Windows para
  `test_avatar_vivo.py`; não havia ajuste adicional pendente nesse arquivo.
- Documentos históricos das Etapas 0/1 citam `sprite_utils.py`: menções
  mantidas como registro da época, sem reescrever a história.
- A execução de `python organizador.py` sem subcomando agora mostra ajuda e
  termina sem alterar arquivos. Comando desconhecido também é rejeitado sem
  executar o modo legado. Há teste de regressão que verifica ausência de
  backup, criação de chaves e alterações em `robo.py`/`.gitignore`.
