"""Testes para a resolucao centralizada de caminhos."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from importlib import import_module


CaminhosProjeto = import_module("01_sistema.caminhos").CaminhosProjeto
ROOT = Path(__file__).resolve().parents[1]


class TestCaminhosProjeto(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.raiz = Path(self.pasta.name)
        self.caminhos = CaminhosProjeto(self.raiz)

    def tearDown(self):
        self.pasta.cleanup()

    def test_raiz_do_projeto_e_descoberta_a_partir_do_modulo(self):
        self.assertEqual(CaminhosProjeto.do_projeto().raiz, ROOT)

    def test_caminhos_padrao_sao_resolvidos_sem_misturar_dados(self):
        self.assertEqual(self.caminhos.sprites, self.raiz / "sprites" / "zoro")
        self.assertEqual(self.caminhos.dados, self.raiz / "robo_dados.json")
        self.assertEqual(self.caminhos.config, self.raiz / "config.json")
        self.assertEqual(self.caminhos.chaves, self.raiz / "chaves_locais.json")
        self.assertEqual(
            self.caminhos.arquivo_progresso_aprendizado,
            self.raiz / "progresso_aprendizado.json",
        )
        self.assertEqual(
            self.caminhos.arquivo_manual_padrao,
            self.raiz / "02_estudo" / "manual_python" / "comandos.json",
        )
        self.assertEqual(
            self.caminhos.arquivo_memoria_padrao,
            self.raiz / "02_estudo" / "manual_python" / "memoria.json",
        )
        self.assertEqual(
            self.caminhos.arquivo_observador_padrao,
            self.raiz / "02_estudo" / "manual_python" / "observador.json",
        )
        self.assertEqual(
            self.caminhos.arquivo_progresso_aulas_padrao,
            self.raiz / "02_estudo" / "manual_python" / "progresso_aulas.json",
        )

    def test_localiza_manual_preservando_ordem_legada(self):
        primeiro = self.raiz / "02_estudo" / "manual_python"
        segundo = self.raiz / "manual"
        primeiro.mkdir(parents=True)
        segundo.mkdir(parents=True)
        (primeiro / "comandos.json").write_text("{}", encoding="utf-8")
        (segundo / "comandos.json").write_text("{}", encoding="utf-8")

        self.assertEqual(self.caminhos.localizar_manual(), primeiro)

    def test_agentes_usam_a_mesma_busca_de_manual_em_raiz_temporaria(self):
        base = import_module("01_sistema.agentes.base")
        primeiro = self.raiz / "02_estudo" / "manual_python"
        alternativo = self.raiz / "manual"
        primeiro.mkdir(parents=True)
        alternativo.mkdir(parents=True)
        (primeiro / "comandos.json").write_text("{}", encoding="utf-8")
        (alternativo / "comandos.json").write_text("{}", encoding="utf-8")

        pasta, comandos, memoria, observador = base._resolver_arquivos_manual(
            self.caminhos
        )

        self.assertEqual(pasta, primeiro)
        self.assertEqual(comandos, primeiro / "comandos.json")
        self.assertEqual(memoria, primeiro / "memoria.json")
        self.assertEqual(observador, primeiro / "observador.json")

    def test_manual_ausente_retorna_caminho_padrao_sem_criar_pastas(self):
        resultado = self.caminhos.localizar_manual()

        self.assertEqual(resultado, self.raiz / "02_estudo" / "manual_python")
        self.assertFalse(resultado.exists())

    def test_imagem_personagem_respeita_prioridade_legada(self):
        jpg = self.raiz / "zoro.jpg"
        png = self.raiz / "zoro.png"
        jpg.write_bytes(b"jpg")
        png.write_bytes(b"png")

        self.assertEqual(self.caminhos.localizar_imagem_personagem(), png)

    def test_imagem_personagem_ausente_retorna_none(self):
        self.assertIsNone(self.caminhos.localizar_imagem_personagem())

    def test_importacao_nao_cria_arquivos_nem_carrega_runtime(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.caminhos'); "
                "assert 'tkinter' not in sys.modules; "
                "assert 'robo' not in sys.modules; "
                "assert list(Path.cwd().iterdir()) == []"
            )
            resultado = subprocess.run(
                [sys.executable, "-c", codigo],
                cwd=diretorio,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(
                resultado.returncode,
                0,
                msg=f"stdout: {resultado.stdout}\\nstderr: {resultado.stderr}",
            )
            self.assertEqual(resultado.stdout, "")
            self.assertEqual(resultado.stderr, "")


if __name__ == "__main__":
    unittest.main()
