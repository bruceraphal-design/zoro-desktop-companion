# Casca transparente leve do avatar (Tauri/WebView2, opcional)

Janela sem borda, transparente, sempre no topo e com clique atravessando os
pixels vazios, mostrando o palco Live2D local (`../palco/`). Método inspirado
no echan/Hikari/Chibikko (MIT); código próprio, nada copiado de projeto AGPL.

**É opcional.** Sem compilar nada, `python organizador.py avatar` usa a
melhor reserva disponível: pywebview transparente se instalado, senão o
navegador em modo aplicativo no canto da tela (sem transparência real — o
fundo do palco fica visível, limite honesto do navegador).

## Compilar a casca (uma vez, quando quiser)

Pré-requisitos que **você** instala, se quiser: Rust (rustup) e Node.js,
conforme https://tauri.app/start/prerequisites/ — no Windows a casca usa o
WebView2 que já vem com o sistema, por isso é leve (dezenas de MB, não os
150–300 MB de um Electron).

```powershell
cd avatar_modelo\casca
npm install
npm run tauri build
```

O executável sai em `src-tauri\target\release\zoro-avatar-casca.exe`.
A partir daí, `python organizador.py avatar` detecta a casca compilada e a
prefere automaticamente. Nada é baixado pelo programa sem você mandar.

## Como funciona

- A casca abre `http://127.0.0.1:8765/palco/index.html` (servidor local do
  lançador Python; porta fixa só para a casca saber onde conectar).
- O palco lê o pixel sob o mouse: se for transparente, pede à casca
  (`definir_click_through`) para o clique atravessar; sobre o personagem, o
  clique volta a valer (arrastar pela área do personagem).
- Estado/fala continuam vindo da ponte Python (`/estado.json`), igual às
  outras cascas. Trocar de casca não muda comportamento nem a Etapa 2.
