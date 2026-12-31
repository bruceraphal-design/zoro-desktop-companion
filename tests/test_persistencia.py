"""Testes das primitivas compartilhadas de persistencia JSON."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from importlib import import_module


PERSISTENCIA = import_module("01_sistema.persistencia")
ROOT = Path(__file__).resolve().parents[1]


class TestPersistencia(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.raiz = Path(self.pasta.name)

    def tearDown(self):
        self.pasta.cleanup()

    def test_le_json_sem_impor_tipo_ao_conteudo(self):
        objeto = self.raiz / "objeto.json"
        lista = self.raiz / "lista.json"
        objeto.write_text('{"nivel": 2}', encoding="utf-8")
        lista.write_text('[1, 2, 3]', encoding="utf-8")

        self.assertEqual(PERSISTENCIA.ler_json(objeto), {"nivel": 2})
        self.assertEqual(PERSISTENCIA.ler_json(lista), [1, 2, 3])

    def test_arquivo_ausente_recebe_copia_profunda_do_padrao(self):
        caminho = self.raiz / "ausente.json"
        padrao = {"preferencias": {"fps": 30}}

        resultado = PERSISTENCIA.ler_json_com_backup(caminho, padrao)
        resultado["preferencias"]["fps"] = 20

        self.assertEqual(padrao["preferencias"]["fps"], 30)
        self.assertFalse(caminho.exists())

    def test_recuperacao_cria_backup_e_notifica_sem_perder_o_original(self):
        caminho = self.raiz / "config.json"
        original = "{invalido"
        caminho.write_text(original, encoding="utf-8")
        avisos = []
        padrao = {"preferencias": {"fps": 30}}

        resultado = PERSISTENCIA.ler_json_com_backup(
            caminho, padrao, ao_criar_backup=avisos.append
        )

        self.assertEqual(resultado, padrao)
        self.assertIsNot(resultado, padrao)
        self.assertIsNot(resultado["preferencias"], padrao["preferencias"])
        backups = list(self.raiz.glob("config.corrompido_*.json"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding="utf-8"), original)
        self.assertEqual(avisos, backups)

    def test_backups_corrompidos_no_mesmo_segundo_nao_colidem(self):
        caminho = self.raiz / "config.json"
        original = "{invalido"
        caminho.write_text(original, encoding="utf-8")

        primeiro = PERSISTENCIA.ler_json_com_backup(caminho, {})
        segundo = PERSISTENCIA.ler_json_com_backup(caminho, {})

        backups = sorted(self.raiz.glob("config.corrompido_*.json"))
        self.assertEqual(primeiro, {})
        self.assertEqual(segundo, {})
        self.assertEqual(len(backups), 2)
        self.assertNotEqual(backups[0].name, backups[1].name)
        self.assertTrue(all(item.read_text(encoding="utf-8") == original for item in backups))

    def test_json_valido_com_tipo_incorreto_usa_padrao_sem_backup(self):
        caminho = self.raiz / "config.json"
        caminho.write_text("[1, 2, 3]", encoding="utf-8")
        padrao = {"fps": 30}

        resultado = PERSISTENCIA.ler_json_com_backup(caminho, padrao)

        self.assertEqual(resultado, padrao)
        self.assertIsNot(resultado, padrao)
        self.assertEqual(list(self.raiz.glob("*.corrompido_*.json")), [])

    def test_leitura_propaga_erro_para_o_chamador_decidir(self):
        ausente = self.raiz / "ausente.json"
        corrompido = self.raiz / "corrompido.json"
        corrompido.write_text("{invalido", encoding="utf-8")

        with self.assertRaises(FileNotFoundError):
            PERSISTENCIA.ler_json(ausente)
        with self.assertRaises(json.JSONDecodeError):
            PERSISTENCIA.ler_json(corrompido)

    def test_gravacao_atomica_cria_pasta_e_json_valido(self):
        destino = self.raiz / "dados" / "subpasta" / "estado.json"
        conteudo = {"nome": "Zoro", "nivel": 3, "itens": [1, 2]}

        PERSISTENCIA.salvar_json_atomico(destino, conteudo)

        self.assertEqual(json.loads(destino.read_text(encoding="utf-8")), conteudo)
        self.assertFalse(destino.with_suffix(destino.suffix + ".tmp").exists())

    def test_importacao_nao_cria_arquivos_ou_carrega_interface(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.persistencia'); "
                "assert 'tkinter' not in sys.modules; "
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
