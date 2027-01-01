"""Testes do Zoro Path Assistant: diagnostico somente leitura."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ASSISTENTE = importlib.import_module("01_sistema.assistente_caminhos")


class TestAssistenteCaminhos(unittest.TestCase):
    def setUp(self):
        self._pasta = tempfile.TemporaryDirectory()
        self.raiz = Path(self._pasta.name)
        (self.raiz / "robo.py").write_text("# robo\n", encoding="utf-8")
        (self.raiz / "organizador.py").write_text("# organizador\n", encoding="utf-8")
        (self.raiz / "01_sistema").mkdir()
        (self.raiz / "01_sistema" / "__init__.py").write_text("", encoding="utf-8")
        (self.raiz / "01_sistema" / "caminhos.py").write_text("# caminhos\n", encoding="utf-8")
        (self.raiz / ".venv").mkdir()
        (self.raiz / ".venv" / "caminhos.py").write_text("# ignorado\n", encoding="utf-8")

    def tearDown(self):
        self._pasta.cleanup()

    def test_encontra_raiz_subindo_das_subpastas(self):
        self.assertEqual(ASSISTENTE.encontrar_raiz(self.raiz / "01_sistema"), self.raiz.resolve())

    def test_sem_marcadores_nao_inventa_raiz(self):
        with tempfile.TemporaryDirectory() as outra:
            self.assertIsNone(ASSISTENTE.encontrar_raiz(outra))

    def test_diagnostico_terminal_dentro_e_fora(self):
        dentro = ASSISTENTE.diagnosticar(self.raiz, ambiente_virtual="")
        self.assertTrue(dentro["terminal_na_pasta_certa"])
        self.assertIn("robo.py", dentro["comando_para_rodar"])
        fora = ASSISTENTE.diagnosticar(
            self.raiz.parent,
            ambiente_virtual="",
            raiz_projeto=self.raiz,
        )
        self.assertFalse(fora["terminal_na_pasta_certa"])
        self.assertIn("Set-Location", fora["comando_para_entrar"])

    def test_localizar_ignora_venv_e_respeita_limite(self):
        achados = ASSISTENTE.localizar("caminhos.py", self.raiz)
        self.assertEqual(achados, [(self.raiz / "01_sistema" / "caminhos.py").resolve()])
        self.assertEqual(len(ASSISTENTE.localizar("py", self.raiz, limite=2)), 2)

    def test_formatar_declara_somente_leitura(self):
        texto = ASSISTENTE.formatar(ASSISTENTE.diagnosticar(self.raiz, ambiente_virtual=""))
        self.assertIn("somente leitura", texto)
        self.assertIn("Nada foi apagado, movido ou modificado.", texto)

    def test_diagnostica_modulo_ao_lado_com_import_relativo(self):
        constantes = self.raiz / "01_sistema" / "aplicacao_constantes.py"
        constantes.write_text("VALOR = 1", encoding="utf-8")
        resultado = ASSISTENTE.diagnosticar_importacao(
            self.raiz,
            "aplicacao_constantes",
            origem="01_sistema/aplicacao.py",
        )
        self.assertEqual(resultado["status"], "provavel_import_relativo")
        self.assertEqual(resultado["sugestao"], "from .aplicacao_constantes import ...")
        self.assertEqual(resultado["candidatos"], [constantes.resolve()])

    def test_classifica_module_not_found_e_encontra_modulo_no_pacote(self):
        constantes = self.raiz / "01_sistema" / "aplicacao_constantes.py"
        constantes.write_text("VALOR = 1", encoding="utf-8")
        resultado = ASSISTENTE.classificar_erro_importacao(
            "ModuleNotFoundError: No module named 'aplicacao_constantes'",
            self.raiz,
            origem="01_sistema/aplicacao.py",
        )
        self.assertEqual(resultado["tipo"], "modulo_nao_encontrado_no_caminho_de_importacao")
        self.assertEqual(resultado["status"], "provavel_import_relativo")
        self.assertEqual(resultado["candidatos"], [constantes.resolve()])

    def test_modulo_ausente_nao_inventa_sugestao(self):
        resultado = ASSISTENTE.diagnosticar_importacao(self.raiz, "modulo_inexistente")
        self.assertEqual(resultado["status"], "nao_encontrado")
        self.assertIsNone(resultado["sugestao"])

    def test_subcomando_do_organizador_diagnostica_import(self):
        raiz = Path(__file__).resolve().parents[1]
        resultado = subprocess.run(
            [
                sys.executable,
                str(raiz / "organizador.py"),
                "caminhos",
                "--modulo",
                "aplicacao_constantes",
                "--origem",
                "01_sistema/aplicacao.py",
            ],
            cwd=raiz,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(
            resultado.returncode,
            0,
            msg=f"stdout: {resultado.stdout}\\nstderr: {resultado.stderr}",
        )
        self.assertIn("provavel_import_relativo", resultado.stdout)
        self.assertIn("from .aplicacao_constantes import", resultado.stdout)

    def test_comando_powershell_escapa_apostrofo(self):
        caminho = self.raiz / "Pasta d' teste"
        comando = ASSISTENTE.comando_powershell_entrar(caminho)
        self.assertIn("''", comando)
        self.assertTrue(comando.startswith("Set-Location -LiteralPath '"))


if __name__ == "__main__":
    unittest.main()
