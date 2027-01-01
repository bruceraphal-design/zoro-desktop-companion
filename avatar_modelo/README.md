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

Ele diagnostica (modelo? SDK? palco? casca?) e, estando tudo presente,
abre a janela do avatar na melhor casca disponível. Sem modelo/SDK, ele só mostra o que falta e onde colocar
— o programa segue normal, sem personagem quebrado.
Só diagnóstico, sem abrir janela: `python organizador.py avatar --so-diagnostico`

### 4. No programa principal (automático)

Com modelo e SDK instalados, não precisa abrir o palco na mão: ao abrir o
Zoro (`python robo.py` ou `python organizador.py abrir`/`acompanhar`), o
avatar Live2D abre junto e vira o personagem — o avatar procedural fica
escondido. Ele recebe em tempo real o estado do personagem (pensando,
ensinando, dormindo, erro, feliz) e a fala do balão com lip-sync por
vogal, acompanha mostrar/ocultar o Zoro e fecha junto quando o Zoro fecha.
Fechar a janela do avatar não derruba o Zoro: o personagem procedural volta.
Se um palco já estiver aberto (ex.: pelo comando acima), o programa
reaproveita esse palco em vez de duplicar. Para desligar e usar só o
procedural, coloque `"avatar_live2d": false` no `config.json`.

## Como funciona

- **Palco** (`palco/index.html` + `palco.js` + `palco.css`): fundo
  transparente, carrega o SDK Core de `../sdk/` e o modelo de `../modelo/`.
  Renderização com PixiJS 6.5.10 + pixi-live2d-display 0.4.0 locais em
  `palco/vendor/` (ambos licença MIT, sem CDN — origem e hashes no
  README da pasta vendor). Erro tardio depois do modelo carregado vira
  aviso em `logs/avatar.log` e não derruba o avatar.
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

## Casca transparente leve

A janela do avatar usa a melhor casca disponível, nesta ordem:

1. **Casca Tauri compilada** (`casca/`, opcional): janela transparente de
   verdade, sem borda, sempre no topo, clique atravessando os pixels vazios
   e arrastar pelo personagem. Usa o WebView2 do Windows, leve pro notebook.
   Compilar exige Rust+Node instalados por você — passo a passo em
   `casca/README.md`. Nada é baixado sem você mandar.
2. **pywebview** (se instalado): transparente, sem borda, sempre no topo.
3. **Navegador em modo aplicativo** no canto da tela: funciona sem instalar
   nada, mas **sem transparência real** — o fundo do palco fica visível.
   É o limite honesto do navegador, não defeito do palco.

Ao falar com texto (`PonteAvatar.falar(texto="...")`), a boca faz lip-sync
por vogal: cada vogal (a/e/i/o/u) tem forma própria de boca, na ordem do
texto. Sem texto, vale a abertura irregular de sílabas.


## Instalacao automatica pelo organizador

Baixe os ZIPs oficiais e deixe na pasta Downloads. Depois:

```powershell
python organizador.py avatar instalar
```

O organizador descompacta com seguranca, guarda o SDK em `sdk/` e o
modelo em `modelo/`, faz backup com data se ja houver modelo, nao apaga
os ZIPs originais, diagnostica e abre o avatar quando estiver pronto.


## Posicao da janela

A janela do avatar abre no canto inferior direito da tela, acima da barra
de tarefas, trazida para a frente e sempre no topo no Windows (Win32 via
ctypes, sem dependencia nova). Palco ja aberto e reaproveitado tambem e
trazido para a frente quando o Zoro abre. Se o Windows nao deixar, o
programa segue sem cair.

## Se o avatar nao aparecer

O erro exato fica em `logs/avatar.log`. Diagnostico completo (inclui o
ultimo erro do palco): `python organizador.py avatar --so-diagnostico`.
Palco antigo na porta e encerrado sozinho ao abrir; fechar aba velha
nao e trabalho seu.
