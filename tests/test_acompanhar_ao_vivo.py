"""Testes do modo acompanhar ao vivo (sem tela, sem processo real)."""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
spec = importlib.util.spec_from_file_location(
    "acompanhar_ao_vivo", RAIZ / "01_sistema" / "acompanhar_ao_vivo.py")
MOD = importlib.util.module_from_spec(spec)
spec.loader.exec_module(MOD)


class ProcessoFalso:
    def __init__(self):
        self.encerrado = False

    def poll(self):
        return 0 if self.encerrado else None

    def terminate(self):
        self.encerrado = True

    def wait(self, timeout=None):
        return 0


class TestDeteccao(unittest.TestCase):
    def test_ignora_pastas_e_dados_locais(self):
        for caminho in (".git/config.py", ".venv/lib/x.py", "logs/a.py",
                        "avatar_modelo/modelo.json", "__pycache__/a.py",
                        "progresso_aprendizado.json", "chaves_locais.json",
                        "01_sistema/memoria.json", "foto.png", "README.md"):
            self.assertFalse(MOD.arquivo_vigiado(Path(caminho)), caminho)
        for caminho in ("robo.py", "01_sistema/aulas.py",
                        "02_estudo/manual_python/comandos.json"):
            self.assertTrue(MOD.arquivo_vigiado(Path(caminho)), caminho)

    def test_foto_e_comparacao(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "robo.py").write_text("x = 1\n", encoding="utf-8")
            (raiz / "progresso_aprendizado.json").write_text("{}", encoding="utf-8")
            foto1 = MOD.tirar_foto(raiz)
            self.assertEqual(list(foto1), ["robo.py"])
            (raiz / "robo.py").write_text("x = 22222\n", encoding="utf-8")
            (raiz / "novo.py").write_text("y = 2\n", encoding="utf-8")
            mudancas = MOD.comparar(foto1, MOD.tirar_foto(raiz))
            self.assertEqual(mudancas, ["novo: novo.py", "alterado: robo.py"])
            (raiz / "novo.py").unlink()
            self.assertIn("removido: novo.py",
                          MOD.comparar({"novo.py": (1, 1)}, MOD.tirar_foto(raiz)))

    def test_validar_sintaxe(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "ok.py").write_text("x = 1\n", encoding="utf-8")
            (raiz / "ruim.py").write_text("def f(:\n", encoding="utf-8")
            (raiz / "ruim.json").write_text("{quebrado", encoding="utf-8")
            erros = MOD.validar_sintaxe(
                raiz, ["alterado: ok.py", "alterado: ruim.py", "alterado: ruim.json"])
            self.assertEqual(len(erros), 2)
            self.assertIn("sintaxe", erros[0])
            self.assertIn("JSON", erros[1])


class TestAcompanhar(unittest.TestCase):
    def _projeto(self, tmp):
        raiz = Path(tmp)
        (raiz / "robo.py").write_text("x = 1\n", encoding="utf-8")
        (raiz / "organizador.py").write_text("y = 1\n", encoding="utf-8")
        return raiz

    def test_reinicia_ao_mudar_e_fecha_no_fim(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = self._projeto(tmp)
            lancados, saidas = [], []

            def lancar(r):
                processo = ProcessoFalso()
                lancados.append(processo)
                return processo

            def dormir(segundos):
                if segundos == MOD.INTERVALO_POLLING and len(lancados) == 1:
                    (raiz / "robo.py").write_text("x = 22222\n", encoding="utf-8")

            codigo = MOD.acompanhar(
                raiz=raiz, lancar=lancar, dormir=dormir,
                executar=lambda *a, **k: type("R", (), {"stdout": "", "returncode": 0})(),
                imprimir=saidas.append, max_ciclos=2)
            self.assertEqual(codigo, 0)
            self.assertEqual(len(lancados), 2)
            self.assertTrue(all(p.encerrado for p in lancados))
            texto = "\n".join(saidas)
            self.assertIn("alterado: robo.py", texto)
            self.assertIn("reiniciado", texto)

    def test_erro_de_sintaxe_nao_derruba_nem_reinicia(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = self._projeto(tmp)
            lancados, saidas = [], []

            def lancar(r):
                processo = ProcessoFalso()
                lancados.append(processo)
                return processo

            def dormir(segundos):
                if segundos == MOD.INTERVALO_POLLING:
                    (raiz / "robo.py").write_text("def f(:\n", encoding="utf-8")

            codigo = MOD.acompanhar(
                raiz=raiz, lancar=lancar, dormir=dormir,
                executar=lambda *a, **k: type("R", (), {"stdout": "", "returncode": 0})(),
                imprimir=saidas.append, max_ciclos=1)
            self.assertEqual(codigo, 0)
            self.assertEqual(len(lancados), 1)
            self.assertIn("Nao reiniciei", "\n".join(saidas))

    def test_ctrl_c_fecha_o_zoro(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = self._projeto(tmp)
            lancados = []

            def lancar(r):
                processo = ProcessoFalso()
                lancados.append(processo)
                return processo

            def dormir(segundos):
                raise KeyboardInterrupt

            codigo = MOD.acompanhar(
                raiz=raiz, lancar=lancar, dormir=dormir,
                executar=lambda *a, **k: type("R", (), {"stdout": "", "returncode": 0})(),
                imprimir=lambda *a: None)
            self.assertEqual(codigo, 0)
            self.assertTrue(lancados[0].encerrado)


if __name__ == "__main__":
    unittest.main()
