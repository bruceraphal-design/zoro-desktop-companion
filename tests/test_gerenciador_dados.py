"""Testes do DataManager com persistencia injetada."""
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


DataManager = importlib.import_module("01_sistema.gerenciador_dados").DataManager
ROOT = Path(__file__).resolve().parents[1]


class TestDataManager(unittest.TestCase):
    def criar_manager(self, dados, logger=None):
        chamadas = []

        def carregar(arquivo, padrao):
            chamadas.append(("carregar", arquivo, padrao))
            return dados

        def salvar(arquivo, conteudo):
            chamadas.append(("salvar", arquivo, conteudo))

        manager = DataManager(
            "dados.json",
            carregar,
            salvar,
            logger=logger,
        )
        return manager, chamadas

    def test_normaliza_listas_filtrando_itens_invalidos(self):
        dados = {
            "notas": [{"texto": "ok"}, "invalido"],
            "lembretes": "nao e lista",
            "flashcards": [{"pergunta": "q"}, None],
            "historico": [{"u": "oi"}, 3],
            "foco_total": 4.9,
        }

        manager, chamadas = self.criar_manager(dados)

        self.assertEqual(manager.dados["notas"], [{"texto": "ok"}])
        self.assertEqual(manager.dados["lembretes"], [])
        self.assertEqual(manager.dados["flashcards"], [{"pergunta": "q"}])
        self.assertEqual(manager.dados["historico"], [{"u": "oi"}])
        self.assertEqual(manager.dados["foco_total"], 4)
        self.assertEqual(chamadas[0][0], "carregar")

    def test_foco_total_invalido_bool_ou_negativo_vira_zero(self):
        for valor in (True, False, "10", None, -5, -0.5):
            with self.subTest(valor=valor):
                manager, _ = self.criar_manager({"foco_total": valor})
                self.assertEqual(manager.dados["foco_total"], 0)

    def test_salvar_delega_conteudo_ao_servico_injetado(self):
        manager, chamadas = self.criar_manager({"notas": [{"texto": "teste"}]})

        manager.salvar()

        self.assertEqual(chamadas[-1][0], "salvar")
        self.assertEqual(chamadas[-1][1], "dados.json")
        self.assertIs(chamadas[-1][2], manager.dados)

    def test_erro_de_gravacao_e_registrado_sem_interromper(self):
        logs = []

        def carregar(arquivo, padrao):
            return {"notas": []}

        def salvar(arquivo, conteudo):
            raise OSError("disco indisponivel")

        manager = DataManager(
            "dados.json",
            carregar,
            salvar,
            logger=lambda *args: logs.append(args),
        )

        manager.salvar()

        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0][0], "Erro ao salvar dados:")

    def test_lock_e_reentrante(self):
        manager, _ = self.criar_manager({"historico": []})

        with manager.lock:
            with manager.lock:
                self.assertTrue(True)

    def test_importacao_nao_carrega_tkinter_ou_pillow(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.gerenciador_dados'); "
                "assert 'tkinter' not in sys.modules; "
                "assert 'PIL' not in sys.modules; "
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
