import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from organizador import (
    aplicar_organizacao_pastas,
    planejar_organizacao_pastas,
    restaurar_organizacao_pastas,
    preparar_pacote_revisao,
)


class TestOrganizacaoPastas(unittest.TestCase):
    def test_plano_nao_move_nada(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "agente1").mkdir()
            (raiz / "agente1" / "medico.py").write_text("class Agente1: pass", encoding="utf-8")
            plano = planejar_organizacao_pastas(raiz)
            self.assertTrue((raiz / "agente1" / "medico.py").is_file())
            item = next(x for x in plano if x["origem"] == "agente1")
            self.assertEqual(item["status"], "mover")
            self.assertEqual(item["arquivos"], 1)

    def test_conflito_de_destino_bloqueia_movimentacao(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "agente1").mkdir()
            (raiz / "agente1" / "medico.py").write_text("original", encoding="utf-8")
            (raiz / "arquivo" / "legado" / "agentes" / "agente1").mkdir(parents=True)
            plano = planejar_organizacao_pastas(raiz)
            item = next(x for x in plano if x["origem"] == "agente1")
            self.assertEqual(item["status"], "conflito_destino_existente")
            with self.assertRaises(RuntimeError):
                aplicar_organizacao_pastas(raiz)
            self.assertTrue((raiz / "agente1" / "medico.py").is_file())

    def test_restauracao_rejeita_caminho_fora_do_projeto(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "backup").mkdir()
            destino = raiz / "arquivo" / "movido"
            destino.mkdir(parents=True)
            manifesto = raiz / "backup" / "manifesto_invalido.json"
            manifesto.write_text(json.dumps({
                "raiz": str(raiz),
                "movimentos": [{
                    "origem": "../fora_do_projeto",
                    "destino": "arquivo/movido",
                    "arquivos": [],
                }],
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                restaurar_organizacao_pastas(manifesto, raiz)
            self.assertTrue(destino.is_dir())

    def test_move_preserva_hash_e_manifesto_restaura(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "agente1").mkdir()
            (raiz / "agente1" / "medico.py").write_text("conteudo original", encoding="utf-8")
            (raiz / "exercicios" / "mundo1").mkdir(parents=True)
            (raiz / "exercicios" / "mundo1" / "README.txt").write_text("exercicios", encoding="utf-8")
            manifesto = aplicar_organizacao_pastas(raiz)
            self.assertFalse((raiz / "agente1").exists())
            self.assertTrue((raiz / "arquivo" / "legado" / "agentes" / "agente1" / "medico.py").is_file())
            dados = json.loads(manifesto.read_text(encoding="utf-8"))
            self.assertEqual(len(dados["movimentos"]), 2)
            total = restaurar_organizacao_pastas(manifesto, raiz)
            self.assertEqual(total, 2)
            self.assertEqual((raiz / "agente1" / "medico.py").read_text(encoding="utf-8"), "conteudo original")
            self.assertEqual((raiz / "exercicios" / "mundo1" / "README.txt").read_text(encoding="utf-8"), "exercicios")


    def test_execucao_sem_comando_mostra_ajuda_sem_alterar_projeto(self):
        origem = Path(__file__).resolve().parents[1] / "organizador.py"
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            script = raiz / "organizador.py"
            shutil.copy2(origem, script)
            robo = raiz / "robo.py"
            robo.write_text("conteudo original\\n", encoding="utf-8")
            gitignore = raiz / ".gitignore"
            gitignore.write_text("regra original\\n", encoding="utf-8")

            resultado = subprocess.run(
                [sys.executable, str(script)],
                cwd=raiz, capture_output=True, text=True, timeout=10,
            )

            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertIn("Uso: python organizador.py", resultado.stdout)
            self.assertIn("Nenhuma alteracao foi feita.", resultado.stdout)
            self.assertEqual(robo.read_text(encoding="utf-8"), "conteudo original\\n")
            self.assertEqual(gitignore.read_text(encoding="utf-8"), "regra original\\n")
            self.assertFalse((raiz / "backup").exists())
            self.assertFalse((raiz / "chaves_locais.json").exists())

    def test_pacote_revisao_inclui_arquivos_e_exclui_segredos_e_cache(self):
        import zipfile

        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "zoro"
            raiz.mkdir()
            (raiz / "robo.py").write_text("print('zoro')", encoding="utf-8")
            (raiz / "referencias.txt").write_text("avatar_modelo/modelo/a.png", encoding="utf-8")
            (raiz / "chaves_locais.json").write_text('{"GROQ":"gsk_1234567890abcdefghij"}', encoding="utf-8")
            (raiz / ".env").write_text("TOKEN=segredo", encoding="utf-8")
            cache = raiz / "__pycache__"
            cache.mkdir()
            (cache / "cache.bin").write_bytes(b"cache")
            modelo = raiz / "avatar_modelo" / "modelo"
            modelo.mkdir(parents=True)
            (modelo / "a.png").write_bytes(b"imagem")

            resultado = preparar_pacote_revisao(raiz)
            self.assertTrue(resultado["pacote"].is_file())
            with zipfile.ZipFile(resultado["pacote"]) as pacote:
                nomes = set(pacote.namelist())
                self.assertIn("projeto/robo.py", nomes)
                self.assertIn("projeto/referencias.txt", nomes)
                self.assertFalse(any("avatar_modelo" in nome for nome in nomes))
                self.assertIn("RELATORIO_AUDITORIA.json", nomes)
                self.assertFalse(any("chaves_locais.json" in nome for nome in nomes))
                self.assertFalse(any(".env" in nome for nome in nomes))
                self.assertFalse(any("__pycache__" in nome for nome in nomes))
            self.assertTrue((raiz / "robo.py").is_file())
            self.assertTrue((raiz / "avatar_modelo" / "modelo" / "a.png").is_file())



if __name__ == "__main__":
    unittest.main()
