# Bibliotecas locais do palco (vendor)

Sem CDN: script cross-origin mascarava qualquer erro como
"Script error" genérico e derrubava o avatar. As duas bibliotecas de
renderização ficam locais, versionadas, licença MIT.

| Arquivo | Pacote | Versão | Origem oficial | Tamanho | SHA-256 |
|---|---|---|---|---|---|
| `pixi.min.js` | PixiJS | 6.5.10 | https://cdn.jsdelivr.net/npm/pixi.js@6.5.10/dist/browser/pixi.min.js | 460333 | `403f2f2ee8145fa17f60c5c89403056efe2680e5096ec2762036486914ed19c5` |
| `cubism4.min.js` | pixi-live2d-display (build Cubism 4) | 0.4.0 | https://cdn.jsdelivr.net/npm/pixi-live2d-display@0.4.0/dist/cubism4.min.js | 119922 | `af1267e6d52759b245766c578d905bfa025b532d5c3cc727c370957c4409e21b` |

Licenças MIT em `LICENSE-pixi.txt` e `LICENSE-pixi-live2d-display.txt`.
Para atualizar: baixar a nova versão da origem oficial, conferir
tamanho/hash, trocar os arquivos e atualizar esta tabela e os testes.
O Cubism SDK Core **não** fica aqui: é arquivo do usuário em
`../../sdk/`, com licença própria da Live2D.
