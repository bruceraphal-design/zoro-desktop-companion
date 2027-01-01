"""Carregamento e normalizacao de sprites sem dependencia da janela Tk."""
from collections import Counter, deque
from pathlib import Path


class SpriteManager:
    """Carrega quadros e prepara sprites usando dependencias de imagem injetadas."""

    TAMANHO_FOLHA = (880, 840)
    COLUNAS_FOLHA = 4
    LINHAS_FOLHA = 3
    ESTADOS_FOLHA = ("walk", "run", "sword")

    def __init__(
        self,
        pasta_sprites,
        estados,
        largura_personagem,
        altura_personagem,
        canvas_size,
        image_module,
        preparar_sequencia,
        logger=None,
    ):
        self.pasta_sprites = Path(pasta_sprites)
        self.estados = tuple(estados)
        self.largura_personagem = largura_personagem
        self.altura_personagem = altura_personagem
        self.canvas_size = tuple(canvas_size)
        self.image_module = image_module
        self.preparar_sequencia = preparar_sequencia
        self.logger = logger or print
        self.arquivo_animacoes = self.pasta_sprites / "animacoes.webp"
        self.sem_sprite = set()

    def _remover_fundo_bordas(self, imagem):
        largura, altura = imagem.size
        pixels = imagem.load()
        borda = (
            [(x, 0) for x in range(largura)]
            + [(x, altura - 1) for x in range(largura)]
            + [(0, y) for y in range(altura)]
            + [(largura - 1, y) for y in range(altura)]
        )
        fundo = Counter(
            tuple(valor // 16 for valor in pixels[x, y][:3])
            for x, y in borda
        ).most_common(1)[0][0]
        fundo = tuple(valor * 16 + 8 for valor in fundo)
        visitado = bytearray(largura * altura)
        pilha = deque()
        for x, y in borda:
            if not visitado[y * largura + x]:
                visitado[y * largura + x] = 1
                pilha.append((x, y))

        while pilha:
            x, y = pilha.popleft()
            vermelho, verde, azul, alpha = pixels[x, y]
            if (
                alpha
                and abs(vermelho - fundo[0]) < 36
                and abs(verde - fundo[1]) < 36
                and abs(azul - fundo[2]) < 36
            ):
                pixels[x, y] = (0, 0, 0, 0)
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if (
                        0 <= nx < largura
                        and 0 <= ny < altura
                        and not visitado[ny * largura + nx]
                    ):
                        visitado[ny * largura + nx] = 1
                        pilha.append((nx, ny))
        return imagem

    @staticmethod
    def _binarizar_alpha(imagem, limiar=128):
        """Alpha parcial mistura com a cor transparente e cria contorno rosa.

        A janela usa cor transparente solida; pixels semitransparentes da
        borda do sprite viram franja colorida. Binarizar elimina a franja.
        """
        alpha = imagem.getchannel("A").point(
            lambda valor: 255 if valor >= limiar else 0
        )
        imagem.putalpha(alpha)
        return imagem

    def preparar_imagem(self, imagem):
        imagem = self._binarizar_alpha(imagem.convert("RGBA"))
        caixa = imagem.getchannel("A").getbbox()
        if caixa:
            imagem = imagem.crop(caixa)
        imagem.thumbnail(
            (self.largura_personagem, self.altura_personagem),
            self.image_module.Resampling.LANCZOS,
        )
        quadro = self.image_module.new(
            "RGBA", self.canvas_size, (0, 0, 0, 0)
        )
        quadro.alpha_composite(
            imagem,
            (
                (self.canvas_size[0] - imagem.width) // 2,
                self.canvas_size[1] - imagem.height,
            ),
        )
        return quadro

    def preparar(self, caminho):
        with self.image_module.open(caminho) as original:
            tem_alpha = (
                original.mode in ("RGBA", "LA")
                or (
                    original.mode == "P"
                    and "transparency" in original.info
                )
            )
            imagem = original.convert("RGBA")
        if not tem_alpha:
            imagem = self._remover_fundo_bordas(imagem)
        return self.preparar_imagem(imagem)

    def carregar(self, base):
        self.sem_sprite = set()
        resultado = {}
        extensoes = (".png", ".webp", ".jpg", ".jpeg")

        for nome in self.estados:
            pasta = self.pasta_sprites / nome
            quadros = []
            if pasta.is_dir():
                arquivos = [
                    arquivo
                    for arquivo in pasta.iterdir()
                    if arquivo.is_file() and arquivo.suffix.lower() in extensoes
                ]
                arquivos.sort(
                    key=lambda arquivo: (
                        (0, int(arquivo.stem))
                        if arquivo.stem.isdigit()
                        else (1, arquivo.name.lower())
                    )
                )
                imagens = []
                for arquivo in arquivos:
                    try:
                        with self.image_module.open(arquivo) as original:
                            tem_alpha = (
                                original.mode in ("RGBA", "LA")
                                or (
                                    original.mode == "P"
                                    and "transparency" in original.info
                                )
                            )
                            imagem = original.convert("RGBA")
                        if not tem_alpha:
                            imagem = self._remover_fundo_bordas(imagem)
                        imagens.append(imagem)
                    except Exception as erro:
                        self.logger(f"Sprite ignorado ({arquivo.name}): {erro}")
                if imagens:
                    quadros = self.preparar_sequencia(
                        imagens,
                        self.largura_personagem,
                        self.altura_personagem,
                        self.canvas_size,
                    )
            if quadros:
                resultado[nome] = quadros

        # Folha opcional: 4 quadros por estado (andar, correr e espada).
        if self.arquivo_animacoes.is_file():
            try:
                with self.image_module.open(self.arquivo_animacoes) as original:
                    folha = original.convert("RGBA")
                if folha.size != self.TAMANHO_FOLHA:
                    self.logger(
                        "AVISO sprite: folha de animacoes deve medir "
                        f"{self.TAMANHO_FOLHA}, recebeu {folha.size}."
                    )
                else:
                    largura = folha.width // self.COLUNAS_FOLHA
                    altura = folha.height // self.LINHAS_FOLHA
                    for linha, nome in enumerate(self.ESTADOS_FOLHA):
                        imagens = []
                        for coluna in range(self.COLUNAS_FOLHA):
                            caixa = (
                                coluna * largura,
                                linha * altura,
                                (coluna + 1) * largura,
                                (linha + 1) * altura,
                            )
                            imagens.append(folha.crop(caixa))
                        quadros = self.preparar_sequencia(
                            imagens,
                            self.largura_personagem,
                            self.altura_personagem,
                            self.canvas_size,
                            recortar_alpha=False,
                        )
                        if len(quadros) > 1:
                            resultado[nome] = quadros
                            self.logger(
                                f"Animacao avancada carregada: {nome} "
                                f"({len(quadros)} quadros)."
                            )
            except Exception as erro:
                self.logger("Aviso: folha de animacoes ignorada:", erro)

        resultado.setdefault("idle", [base])
        for nome in self.estados:
            resultado.setdefault(nome, resultado["idle"])
        for nome in self.estados:
            if len(resultado[nome]) <= 1:
                self.sem_sprite.add(nome)
                self.logger(
                    f"AVISO sprite: '{nome}' tem {len(resultado[nome])} "
                    "quadro(s), nao e animacao real."
                )
        return resultado
