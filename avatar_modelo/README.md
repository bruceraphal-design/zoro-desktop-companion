# Avatar Live2D do Zoro — palco pronto, modelo e SDK são seus

O design de verdade vem de um modelo Live2D rigado (Cubism): respira,
pisca, segue o mouse com olhos e cabeça, mexe a boca ao falar e muda de
expressão por estado. O palco já está implementado em `palco/` e o lançador
em `01_sistema/avatar_live2d.py`. Faltam só dois arquivos que **só você pode
baixar**, porque o Cubism SDK e os modelos têm licença própria e não podem
ser embutidos nem versionados neste repositório (o `.gitignore` garante).

## Passo a passo (uma vez só)

### 1. Cubism SDK for Web (grátis, aceitando os termos)

1. Abra https://www.live2d.com/sdk/download/web/
2. Aceite os termos e baixe o **Cubism SDK for Web**.
3. Dentro do ZIP, pegue `Core/live2dcubismcore.min.js` e copie para:

   ```
   avatar_modelo/sdk/live2dcubismcore.min.js
   ```

### 2. Modelo de exemplo oficial (grátis para usuário geral)

1. Abra https://www.live2d.com/en/learn/sample/
2. Escolha um modelo **Cubism 4** (ex.: **Hiyori** ou **Haru**) e baixe
   aceitando os **Termos de Uso dos Dados de Exemplo** da Live2D.
3. Descompacte e copie a pasta inteira do modelo para dentro de
   `avatar_modelo/modelo/`, mantendo todos os arquivos juntos
   (`*.model3.json`, `*.moc3`, texturas, physics, motions, expressions):

   ```
   avatar_modelo/
     modelo/
       hiyori/
         hiyori.model3.json
         hiyori.moc3
         hiyori.2048/...
     sdk/
       live2dcubismcore.min.js
     palco/          (já vem no projeto)
   ```

> **Copyright:** os modelos de exemplo continuam sendo da Live2D Inc.
> Os termos exigem exibir o aviso de copyright deles onde o modelo for
> usado/publicado (ex.: "© Live2D Inc." conforme os termos vigentes) e
> proíbem uso comercial sem licença separada. Confira os termos atuais na
> página de download antes de publicar qualquer vídeo/print com o modelo.
> Para uso pessoal no seu notebook, o uso é o previsto pelos termos de
> usuário geral.

### 3. Abrir o palco

No terminal do VS Code, na pasta do projeto:

```powershell
python organizador.py avatar
```

Ele diagnostica (modelo? SDK? palco?) e, estando tudo presente, abre a
janela do avatar. Sem modelo/SDK, ele só mostra o que falta e onde colocar
— o programa segue normal, sem personagem quebrado.
Só diagnóstico, sem abrir janela: `python organizador.py avatar --so-diagnostico`

## Como funciona

- **Palco** (`palco/index.html` + `palco.js` + `palco.css`): fundo
  transparente, carrega o SDK Core de `../sdk/` e o modelo de `../modelo/`.
  Renderização com PixiJS 6.5.10 + pixi-live2d-display 0.4.0 via CDN
  (ambos licença MIT). Sem internet depois da primeira vez? Baixe os dois
  arquivos MIT, coloque em `palco/vendor/` e troque os `src` no
  `index.html` — o resto não muda.
- **Comportamento** (o mesmo aprovado antes, via parâmetros do modelo):
  respiração (`ParamBreath`), piscar automático do runtime, olhos e cabeça
  seguindo o mouse (`ParamEyeBallX/Y`, `ParamAngleX/Y/Z`), boca com
  abertura de sílabas ao falar (`ParamMouthOpenY`) e expressões por estado
  (arquivo `.exp3.json` do modelo se existir; senão ajuste de parâmetros).
- **Ponte** com o programa Python (`01_sistema/avatar_live2d.py`):
  `PonteAvatar.definir_estado/falar/mostrar/ocultar`; o palco lê
  `/estado.json` do servidor local e também aceita `postMessage`
  (`{tipo:"estado",estado:"THINK"}`, `{tipo:"falar",duracao:1.6}`,
  `{tipo:"mostrar"}`, `{tipo:"ocultar"}`).
- **Janela**: pywebview se estiver instalado (opcional, não é dependência);
  senão o navegador em modo aplicativo quando possível. Nenhuma dependência
  nova obrigatória e nada da Etapa 2 foi tocado.

## Caminho futuro: modelo próprio

Quando quiser um personagem só nosso: encomendar/criar a arte rigada no
Cubism Editor (ou contratar um rigger), exportar o `*.model3.json` com
motions/expressions nomeados como os estados do programa
(`neutro, feliz, pensando, ensinando, erro, surpreso, dormindo, falando`)
e colocar em `avatar_modelo/modelo/`. O palco e a ponte não mudam; aí o
aviso de copyright passa a ser o do nosso próprio modelo.
