"""Testes do Zoro Path Assistant: diagnostico somente leitura."""
import importlib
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
        (self.raiz / "01_sistema" / "caminhos.py").write_text("# caminhos\n", encoding="utf-8")
        (self.raiz / ".venv").mkdir()
        (self.raiz / ".venv" / "caminhos.py").write_text("# ignorado\n", encoding="utf-8")

    def tearDown(self):
        self._pasta.cleanup()

    def test_encontra_raiz_subindo_das_subpastas(self):
        self.assertEqual(ASSISTENTE.encontrar_raiz(self.raiz / "01_sistema"), self.raiz)

    def test_sem_marcadores_nao_inventa_raiz(self):
        with tempfile.TemporaryDirectory() as outra:
            self.assertIsNone(ASSISTENTE.encontrar_raiz(outra))

    def test_diagnostico_terminal_dentro_e_fora(self):
        dentro = ASSISTENTE.diagnosticar(self.raiz, ambiente_virtual="")
        self.assertTrue(dentro["terminal_na_pasta_certa"])
        self.assertEqual(dentro["comando_para_rodar"], "python robo.py")
        fora = ASSISTENTE.diagnosticar(self.raiz.parent, ambiente_virtual="")
        self.assertFalse(fora["terminal_na_pasta_certa"])

    def test_localizar_ignora_venv_e_respeita_limite(self):
        achados = ASSISTENTE.localizar("caminhos.py", self.raiz)
        self.assertEqual(achados, [self.raiz / "01_sistema" / "caminhos.py"])
        self.assertEqual(len(ASSISTENTE.localizar("py", self.raiz, limite=2)), 2)

    def test_formatar_declara_somente_leitura(self):
        texto = ASSISTENTE.formatar(ASSISTENTE.diagnosticar(self.raiz, ambiente_virtual=""))
        self.assertIn("somente leitura", texto)
        self.assertIn("Nada foi apagado, movido ou modificado.", texto)


if __name__ == "__main__":
    unittest.main()


class TestAbrirZoro(unittest.TestCase):
    def test_analisar_processos_e_decidir_so_robo(self):
        processos = ASSISTENTE.analisar_processos([
            "100|python robo.py",
            "101|python outro_script.py",
            "102|pythonw.exe C:\\\\meu robo\\\\robo.py",
            "linha invalida",
            "103|notepad robo.py",
        ])
        antigas = ASSISTENTE.instancias_antigas(processos, pid_proprio=100)
        self.assertEqual([p["pid"] for p in antigas], [102])

    def test_plano_abertura_respeita_arvore_suja(self):
        diagnostico = {"raiz_projeto": Path("/projeto")}
        plano = ASSISTENTE.plano_abertura(diagnostico, [], arvore_limpa=False)
        self.assertFalse(plano["atualizar"])
        self.assertTrue(plano["aviso_sem_atualizar"])
        self.assertTrue(plano["abrir"])
        sem_raiz = ASSISTENTE.plano_abertura({"raiz_projeto": None}, [], arvore_limpa=True)
        self.assertFalse(sem_raiz["abrir"])

    def test_abrir_com_mocks_nao_mata_processo_real(self):
        import subprocess as sp
        encerrados, lancados, mensagens = [], [], []

        def executar_falso(comando, capture_output=True, text=True):
            if comando[0] in ("powershell", "ps"):
                return sp.CompletedProcess(comando, 0, stdout="200|python robo.py\n201|python estudo.py\n")
            if comando[1:3] == ["-C", "/projeto"] and "status" in comando:
                return sp.CompletedProcess(comando, 0, stdout="")
            return sp.CompletedProcess(comando, 0, stdout="Already up to date.")

        codigo = ASSISTENTE.abrir_zoro(
            diagnostico={"raiz_projeto": Path("/projeto")},
            executar=executar_falso,
            encerrar=encerrados.append,
            lancar=lancados.append,
            imprimir=mensagens.append,
        )
        self.assertEqual(codigo, 0)
        self.assertEqual(encerrados, [200])
        self.assertEqual(lancados, [Path("/projeto")])
        self.assertTrue(any("Pronto" in m for m in mensagens))
