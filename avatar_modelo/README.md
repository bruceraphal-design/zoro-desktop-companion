# Modelo Live2D do usuário (encaixe futuro)

Esta pasta é o encaixe preparado para um modelo Live2D próprio no futuro.
Nada aqui é baixado automaticamente e nenhum SDK ou modelo de terceiros
faz parte do repositório: o conteúdo desta pasta (exceto este README) é
ignorado pelo Git, porque o Cubism SDK e os modelos têm licença própria.

## Contrato esperado

Quando houver um modelo próprio (arte rigada encomendada/criada para o
projeto) e o SDK baixado pelo próprio usuário aceitando a licença da
Live2D, a estrutura esperada é:

```
avatar_modelo/
  modelo/
    personagem.model3.json
    personagem.moc3
    texturas/
    motions/        (idle, falar, pensar, feliz, erro, dormir)
    expressions/
  sdk/              (Cubism SDK baixado pelo usuário, nunca versionado)
```

O programa detectará `modelo/*.model3.json`; sem ele, usa o avatar vivo
vetorial (`01_sistema/avatar_vivo.py`), único personagem atual — não há
fallback de imagem/sprite.
A fachada continua a mesma: `definir_estado`, `falar`, `mostrar`,
`ocultar`, `desenhar_frame` — o restante do programa não muda.
