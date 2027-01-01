# Avatar realista e natural — estudo e implementação

Pedido do Raphael (2027-01-01): o personagem por imagens trocando de quadro
é método antigo e feio; pode ser outro avatar, não precisa ser o Zoro de
anime; usar métodos atualizados, sem bagunçar a Etapa 2. Restrições reais:
Python/Tkinter, só Pillow+requests, notebook Windows 10 com 4 GB de RAM e HD,
nenhuma API paga, nenhum SDK/modelo de terceiros embutido no repositório.

## Comparação dos métodos atuais

| Método | Naturalidade | Peso no notebook | Licença/custo | Encaixe no nosso programa |
| --- | --- | --- | --- | --- |
| **Live2D (2.5D)** | Alta: respira, pisca, segue o mouse, lip-sync, expressões. Padrão de VTuber e de companions como Project AIRI e OpenAmadeus, que rodam sem GPU | Leve (WebGL/Canvas) | Cubism SDK tem licença própria: o usuário baixa aceitando os termos; **não pode ser embutido no repo**. Exige modelo rigado (arte preparada), que não temos | Janela webview separada falando com o núcleo Python; fachada igual à atual |
| **VRM (3D)** | Alta, gira e gesticula | Médio/alto para 4 GB + HD; three.js/WebGL contínuo | Formato aberto, mas exige modelo 3D pronto | Idem Live2D, mais pesado |
| **Rive/Spine (vetor)** | Média/alta, fluido | Leve | Rive tem runtime aberto e editor com plano gratuito; Spine é pago. Exige arte animada no editor | Runtime web/JS em webview |
| **Procedural vetorial (Canvas)** | Média: respiração, piscar, olhar, cabeça, boca e expressões calculados em tempo real | **Mínimo: 0,019 ms/frame medidos** | Nenhuma: código nosso, sem arte externa | Direto no Canvas Tkinter atual, sem dependência nova |
| Sprite (removido) | Baixa: imagem trocando, franja, quadros secos | Leve, mas carrega/reescala imagens | Arte antiga | Removido na limpeza pré-avatar; histórico Git preserva |

## Caminho escolhido

1. **Agora: avatar vivo procedural** (`01_sistema/avatar_vivo.py`), desenhado
   em vetor em tempo real a ~30 fps no mesmo Canvas: respiração, balanço
   idle, piscar natural (fecha rápido, abre devagar, intervalo aleatório),
   olhos seguindo o mouse com sacadas quando ele some, cabeça acompanhando
   levemente, boca com abertura irregular de sílabas ao falar e expressões
   por estado (neutro, feliz, pensando, ensinando, erro, surpreso,
   dormindo, falando) com transição suave entre elas. É outro avatar — um
   mentor amigável — como o Raphael autorizou.
2. **Depois, com modelo próprio: Live2D** atrás da mesma fachada
   (`definir_estado`, `falar`, `mostrar`, `ocultar`, `desenhar_frame`),
   usando a pasta `avatar_modelo/` já preparada e ignorada pelo Git.
   Plano: encomendar/criar arte rigada do personagem, baixar o Cubism SDK
   aceitando a licença, protótipo em webview medindo CPU/RAM no notebook
   do Raphael e só então aposentar o procedural. Nenhum modelo de exemplo
   de terceiros entra no repositório.

## Integração sem bagunçar a Etapa 2

- Módulo novo e isolado; aulas, progresso, domínio e revisão não foram
  tocados.
- É o único personagem: imagens e sprites do Zoro foram removidos
  (`sprites/zoro/**`, `zoro.jpg`, `zoro.png` e o motor de sprites), sem
  fallback de imagem. Se o avatar falhar em qualquer frame, ele se oculta
  com aviso no log e o programa continua — não cai.
- Itens do Canvas são criados uma vez e reaproveitados; por frame só
  coordenadas e configuração mudam. Custo medido da lógica+desenho:
  **0,019 ms/frame** (orçamento de 33 ms a 30 fps), sem leitura de arquivo
  nem alocação relevante no caminho quente.
- Quando a janela está pausada/oculta, o renderizador existente já não
  desenha; o avatar acompanha esse comportamento.

## Testes

`tests/test_avatar_vivo.py`: respiração/balanço variam, pisca e reabre,
olhos e cabeça seguem o mouse nos dois sentidos, boca mexe ao falar e
fecha depois, expressões por estado (feliz sorri, dormindo fecha os
olhos), desenho reaproveita itens, ocultar/mostrar funciona e custo por
frame abaixo de 1 ms. Validação visual final é do Raphael no notebook.

## Live2D ligado ao programa principal

O Live2D vem DESLIGADO por padrão (decisão do Raphael em 2027-01-01:
janela separada só pro avatar ocupa tela e é perda de tempo). O programa
abre só com o personagem procedural e o menu de tarefas, sem janela de
navegador. Ligando `"avatar_live2d": true` no `config.json`, com
modelo+SDK instalados pelo usuário em `avatar_modelo/`, o personagem do
programa passa a ser o modelo Live2D: `AvatarIntegrado`
(`01_sistema/avatar_integrado.py`) abre o palco junto com o Zoro, esconde o
procedural e sincroniza estado/expressão/fala a cada frame (com
deduplicação; ocupado vira pensando, emoção do balão vira expressão, texto
novo vira fala com lip-sync por vogal). Fechar o Zoro fecha o palco; fechar
o palco devolve o procedural sem derrubar o programa; palco já aberto na
porta fixa é reaproveitado, sem duplicar no modo acompanhar. Sem
modelo/SDK, com falha ou com `"avatar_live2d": false` no `config.json`, o
programa segue com o procedural e aviso claro em pt-BR. Testes sem tela em
`tests/test_avatar_live2d.py` (decisão, ponte, fechamento, reaproveitamento).
