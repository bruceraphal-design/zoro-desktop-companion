import tempfile
import unittest
from pathlib import Path

from assistente_caminhos import (
    classificar_erro_importacao,
    comando_powershell_entrar,
    diagnosticar_importacao,
    localizar_arquivo,
    resolver_raiz_projeto,
)


class TestAssistenteCaminhos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)
        (self.raiz / "robo.py").write_text("# entrada", encoding="utf-8")
        (self.raiz / "organizador.py").write_text("# organizador", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_resolve_raiz_subindo_a_partir_de_subpasta(self):
        subpasta = self.raiz / "01_sistema" / "agentes"
        subpasta.mkdir(parents=True)
        self.assertEqual(resolver_raiz_projeto(subpasta), self.raiz)

    def test_nao_confunde_pasta_externa_com_raiz(self):
        with tempfile.TemporaryDirectory() as externo:
            outra = Path(externo)
            self.assertIsNone(resolver_raiz_projeto(outra))

    def test_busca_arquivo_ignora_venv_e_git(self):
        alvo = self.raiz / "01_sistema" / "aplicacao_constantes.py"
        alvo.parent.mkdir()
        alvo.write_text("VALOR = 1", encoding="utf-8")
        (self.raiz / ".venv" / "Lib").mkdir(parents=True)
        (self.raiz / ".venv" / "Lib" / "aplicacao_constantes.py").write_text("", encoding="utf-8")
        resultados = localizar_arquivo(self.raiz, "aplicacao_constantes.py")
        self.assertEqual(resultados, [alvo])

    def test_identifica_import_relativo_quando_modulo_esta_ao_lado(self):
        pasta = self.raiz / "01_sistema"
        pasta.mkdir()
        modulo = pasta / "aplicacao_constantes.py"
        modulo.write_text("VALOR = 1", encoding="utf-8")
        origem = pasta / "aplicacao.py"
        origem.write_text("", encoding="utf-8")
        resultado = diagnosticar_importacao(
            self.raiz,
            "aplicacao_constantes",
            origem="01_sistema/aplicacao.py",
        )
        self.assertEqual(resultado["status"], "provavel_import_relativo")
        self.assertEqual(resultado["sugestao"], "from .aplicacao_constantes import ...")
        self.assertEqual(resultado["candidatos"], [modulo])

    def test_classifica_module_not_found_e_encontra_arquivo_no_pacote(self):
        pasta = self.raiz / "01_sistema"
        pasta.mkdir()
        modulo = pasta / "aplicacao_constantes.py"
        modulo.write_text("VALOR = 1", encoding="utf-8")
        resultado = classificar_erro_importacao(
            "ModuleNotFoundError: No module named 'aplicacao_constantes'",
            self.raiz,
            origem="01_sistema/aplicacao.py",
        )
        self.assertEqual(resultado["tipo"], "modulo_nao_encontrado_no_caminho_de_importacao")
        self.assertEqual(resultado["status"], "provavel_import_relativo")
        self.assertEqual(resultado["candidatos"], [modulo])

    def test_classifica_modulo_realmente_ausente(self):
        resultado = diagnosticar_importacao(self.raiz, "modulo_que_nao_existe")
        self.assertEqual(resultado["status"], "nao_encontrado")
        self.assertIsNone(resultado["sugestao"])

    def test_escapa_apostrofo_em_comando_powershell(self):
        caminho = self.raiz / "Pasta d' teste"
        comando = comando_powershell_entrar(caminho)
        self.assertIn("''", comando)
        self.assertTrue(comando.startswith("Set-Location -LiteralPath '"))


if __name__ == "__main__":
    unittest.main()
