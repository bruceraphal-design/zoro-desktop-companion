"""Resolucao centralizada de caminhos do projeto, sem I/O durante a importacao."""
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CaminhosProjeto:
    """Agrupa caminhos locais e permite injetar uma raiz em testes."""

    raiz: Path

    def __post_init__(self):
        object.__setattr__(
            self,
            "raiz",
            Path(self.raiz).expanduser().absolute(),
        )

    @classmethod
    def do_projeto(cls):
        """Descobre a raiz a partir deste modulo, sem consultar arquivos."""
        return cls(Path(__file__).absolute().parents[1])

    @property
    def sprites(self):
        return self.raiz / "sprites" / "zoro"

    @property
    def dados(self):
        return self.raiz / "robo_dados.json"

    @property
    def config(self):
        return self.raiz / "config.json"

    @property
    def chaves(self):
        return self.raiz / "chaves_locais.json"

    @property
    def manual_padrao(self):
        return self.raiz / "02_estudo" / "manual_python"

    @property
    def arquivo_manual_padrao(self):
        return self.manual_padrao / "comandos.json"

    @property
    def arquivo_memoria_padrao(self):
        return self.manual_padrao / "memoria.json"

    @property
    def arquivo_observador_padrao(self):
        return self.manual_padrao / "observador.json"

    @property
    def arquivo_progresso_aulas_padrao(self):
        return self.manual_padrao / "progresso_aulas.json"

    @property
    def arquivo_progresso_aprendizado(self):
        """Arquivo canonico do progresso de aprendizagem, separado dos legados."""
        return self.raiz / "progresso_aprendizado.json"

    @property
    def pastas_manual(self):
        return (
            self.manual_padrao,
            self.raiz / "manual",
            self.raiz / "manual_python",
            self.raiz / "02_estudo",
        )

    def localizar_manual(self):
        """Preserva a ordem de busca legada; só consulta o disco ao ser chamado."""
        for pasta in self.pastas_manual:
            if (pasta / "comandos.json").is_file():
                return pasta
        return self.manual_padrao

    def localizar_imagem_personagem(self):
        """Retorna a primeira imagem-base existente, sem criar ou alterar arquivos."""
        for nome in ("zoro.png", "zoro.jpg", "zoro.jpeg", "zoro.webp"):
            caminho = self.raiz / nome
            if caminho.is_file():
                return caminho
        return None
