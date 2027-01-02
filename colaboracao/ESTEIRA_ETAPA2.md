# Esteira da Etapa 2 — mapa de módulos

Fluxo único, sem atalhos:

```
catálogo (comandos.json + oficina) -> validação de esquema/suficiência
aluno -> interface (aulas*/painel/mapa) -> ServicoAprendizado (única porta)
  -> avaliador | oficina | estrategias | recomendador | analisador/recursos
  -> modelo (evidência/estado) -> repositorio (JSON versionado, migração)
```

## Responsabilidade de cada módulo

| Módulo | Responsabilidade |
|---|---|
| `aprendizado/modelo.py` | Domínio puro: estados, evidência, critério de domínio |
| `aprendizado/repositorio.py` | Persistência JSON versionada e migração de legados |
| `aprendizado/avaliador.py` | Correção determinística de respostas |
| `aprendizado/recomendador.py` | Pré-requisitos, nível demonstrado, próximo tópico |
| `aprendizado/estrategias.py` | Revisão adaptativa, BKT, sessão mista, diagnóstico, leech |
| `aprendizado/oficina.py` | Oficina de Consertos: execução restrita, mutação, taxonomia |
| `aprendizado/oficina_modelos.py` | Modelos didáticos de desafios (dados) |
| `aprendizado/analisador.py` | Anti-padrões leves com feedback gentil |
| `aprendizado/recursos.py` | Busca local, mapa da trilha, referência rápida |
| `aprendizado/painel.py` / `mapa.py` | Projeções puras para a interface |
| `aprendizado/servico.py` | Fachada única: interface e agentes só falam com ela |
| `aulas.py` + `aulas_*.py` | Interface da sala de aulas por responsabilidade |
| `aplicacao.py` | Composição do runtime e callbacks; ciclo de vida delegado a `ciclo_vida.py` |
| `aplicacao_constantes.py` | Constantes, configuração e ajudantes puros |
| `ciclo_vida.py` | Registro ordenado e idempotente de limpeza/encerramento |
| `comandos_locais.py` | Comandos sem IA (navegador, notas, lembretes) |
| `responder_tarefas.py` | Respostas do manual Python e dos agentes |
| `cerebro.py` | Fila de tarefas, respostas e lembretes |

## Inventário de funções e contratos

O inventário função a função, com chamadores, testes, duplicações, código sem chamador e dívidas residuais está em `docs/INVENTARIO_FUNCOES_ETAPA_2.md`.

A interface e os agentes usam `ServicoAprendizado` como única porta para progresso, catálogo, nível, bloqueios e taxonomia de erros. Sem serviço configurado, o agente não carrega o catálogo nem libera conteúdo. Observações do Agente Memória são um domínio separado.

## Onde informação nova entra

- Tópico/exercício novo: catálogo, pelo esquema validado e padrão de suficiência.
- Desafio de conserto novo: modelos da oficina, com teste provando que o
  defeituoso falha e a referência passa.
- Regra de aprendizagem nova: módulo dono da regra, exposta pela fachada.
- Tela nova: módulo de interface próprio, falando só com a fachada.

## Proibições

- Contador paralelo de progresso: evidência é a moeda única.
- Interface ou agente lendo JSON legado/catálogo cru direto.
- Sinal derivado (domínio, dificuldade, leech, BKT) gravado em duplicidade.
- Módulo acima de 600 linhas ou classe acima de 400 sem justificativa
  registrada em `tests/test_organizacao_tamanhos.py`.
- Função nova sem chamador real na interface, no serviço ou em teste.
