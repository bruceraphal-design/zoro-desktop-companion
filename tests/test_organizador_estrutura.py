import json
import tempfile
import unittest
from pathlib import Path

from organizador import (
    aplicar_organizacao_pastas,
    planejar_organizacao_pastas,
    restaurar_organizacao_pastas,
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


if __name__ == "__main__":
    unittest.main()
