"""Palco Live2D: deteccao, ponte e servidor local, tudo sem tela."""
import importlib
import json
import tempfile
import unittest
import urllib.request
from pathlib import Path

live2d = importlib.import_module("01_sistema.avatar_live2d")


def montar_raiz(tmp, com_modelo=False, com_sdk=False, com_palco=True):
    raiz = Path(tmp)
    base = raiz / "avatar_modelo"
    (base / "modelo" / "hiyori").mkdir(parents=True)
    (base / "sdk").mkdir(parents=True)
    (base / "palco").mkdir(parents=True)
    if com_modelo:
        (base / "modelo" / "hiyori" / "hiyori.model3.json").write_text(
            "{}", encoding="utf-8")
    if com_sdk:
        (base / "sdk" / "live2dcubismcore.min.js").write_text(
            "// sdk do usuario", encoding="utf-8")
    if com_palco:
        (base / "palco" / "index.html").write_text("<html></html>", encoding="utf-8")
    return raiz


class TestDeteccao(unittest.TestCase):
    def test_sem_nada_lista_o_que_falta_com_instrucoes(self):
        with tempfile.TemporaryDirectory() as tmp:
            diag = live2d.detectar(montar_raiz(tmp, com_palco=False))
            self.assertFalse(diag.pronto)
            self.assertEqual(len(diag.faltando), 3)
            texto = live2d.formatar_diagnostico(diag)
            self.assertIn("live2d.com/sdk/download/web", texto)
            self.assertIn("avatar_modelo/modelo/", texto)

    def test_completo_fica_pronto_e_url_relativa(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = montar_raiz(tmp, com_modelo=True, com_sdk=True)
            diag = live2d.detectar(raiz)
            self.assertTrue(diag.pronto, diag.faltando)
            self.assertEqual(diag.url_modelo(),
                             "modelo/hiyori/hiyori.model3.json")

    def test_sdk_vazio_conta_como_faltando(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = montar_raiz(tmp, com_modelo=True)
            (raiz / "avatar_modelo/sdk/live2dcubismcore.min.js").write_text("")
            self.assertFalse(live2d.detectar(raiz).pronto)


class TestPonte(unittest.TestCase):
    def test_estado_fala_e_visibilidade(self):
        ponte = live2d.PonteAvatar()
        ponte.definir_estado("think")
        ponte.falar(2.5)
        ponte.ocultar()
        foto = ponte.foto()
        self.assertEqual(foto["estado"], "THINK")
        self.assertEqual(foto["falar"], 2.5)
        self.assertFalse(foto["visivel"])
        # Pedido de fala e consumido uma vez so.
        self.assertEqual(ponte.foto()["falar"], 0.0)
        ponte.mostrar()
        self.assertTrue(ponte.foto()["visivel"])


class TestServidorEPalco(unittest.TestCase):
    def test_abrir_sem_modelo_nao_quebra_e_retorna_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = montar_raiz(tmp)
            self.assertEqual(live2d.abrir_palco(raiz), 1)

    def test_servidor_serve_palco_config_estado_e_comando(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = montar_raiz(tmp, com_modelo=True, com_sdk=True)
            urls = []
            codigo = live2d.abrir_palco(
                raiz,
                abrir_janela=lambda url: urls.append(url) or object(),
                aguardar=False)
            self.assertEqual(codigo, 0)
            self.assertIn("/palco/index.html", urls[0])

            servidor, ponte = live2d.criar_servidor(raiz)
            import threading
            fio = threading.Thread(target=servidor.serve_forever, daemon=True)
            fio.start()
            try:
                porta = servidor.server_address[1]
                base = "http://127.0.0.1:%d" % porta
                with urllib.request.urlopen(base + "/config.json") as r:
                    cfg = json.loads(r.read())
                self.assertEqual(cfg["modelo"],
                                 "../modelo/hiyori/hiyori.model3.json")
                req = urllib.request.Request(
                    base + "/comando",
                    data=json.dumps({"tipo": "estado", "estado": "HAPPY"}).encode(),
                    headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req) as r:
                    self.assertTrue(json.loads(r.read())["ok"])
                with urllib.request.urlopen(base + "/estado.json") as r:
                    self.assertEqual(json.loads(r.read())["estado"], "HAPPY")
                # Fora do palco nao serve arquivo do projeto.
                with self.assertRaises(urllib.error.HTTPError):
                    urllib.request.urlopen(base + "/../organizador.py")
            finally:
                servidor.shutdown()
                servidor.server_close()


if __name__ == "__main__":
    unittest.main()
