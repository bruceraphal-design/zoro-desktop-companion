"""Palco Live2D: deteccao, ponte e servidor local, tudo sem tela."""
import importlib
import json
import tempfile
import unittest
import urllib.request
import zipfile
from pathlib import Path

live2d = importlib.import_module("01_sistema.avatar_live2d")
integrado_mod = importlib.import_module("01_sistema.avatar_integrado")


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


class TestCascaELipSync(unittest.TestCase):
    def test_vogais_em_ordem_com_forma_propria_e_acento(self):
        seq = live2d.sequencia_vogais("Olá, Zoro! Eu vi vou")
        self.assertEqual([v for v, _, _ in seq],
                         ["o", "a", "o", "o", "e", "u", "i", "o", "u"])
        formas = dict((v, (a, f)) for v, a, f in seq)
        self.assertGreater(formas["a"][0], formas["i"][0])   # a abre mais
        self.assertLess(formas["u"][1], 0)                    # u: boca redonda
        self.assertEqual(live2d.sequencia_vogais("xyz"), [])

    def test_falar_com_texto_calcula_duracao_e_entrega_texto(self):
        ponte = live2d.PonteAvatar()
        ponte.falar(texto="a" * 24)
        foto = ponte.foto()
        self.assertEqual(foto["texto"], "a" * 24)
        self.assertAlmostEqual(foto["falar"], 2.0)
        self.assertEqual(ponte.foto()["texto"], "")

    def test_escolha_de_casca_por_disponibilidade(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = montar_raiz(tmp, com_modelo=True, com_sdk=True)
            # Sem nada: navegador, com limite honesto no diagnostico.
            casca = live2d.detectar_casca(raiz, tem_pywebview=False,
                                          navegador="msedge")
            self.assertEqual(casca["tipo"], "navegador")
            self.assertIn("sem transparencia real",
                          live2d.formatar_casca(casca))
            self.assertIn("avatar_modelo/casca/", live2d.formatar_casca(casca))
            # pywebview ganha do navegador.
            casca = live2d.detectar_casca(raiz, tem_pywebview=True)
            self.assertEqual(casca["tipo"], "pywebview")
            # Casca Tauri compilada ganha de tudo.
            exe = raiz / "avatar_modelo" / live2d.CASCA_TAURI
            exe.parent.mkdir(parents=True)
            exe.write_bytes(b"MZ")
            casca = live2d.detectar_casca(raiz, tem_pywebview=True)
            self.assertEqual(casca["tipo"], "tauri")
            self.assertEqual(casca["executavel"], exe)

    def test_casca_tauri_configurada_transparente(self):
        raiz = Path(live2d.__file__).resolve().parent.parent
        conf = json.loads((raiz / "avatar_modelo/casca/src-tauri"
                           / "tauri.conf.json").read_text(encoding="utf-8"))
        janela = conf["app"]["windows"][0]
        self.assertTrue(janela["transparent"])
        self.assertFalse(janela["decorations"])
        self.assertTrue(janela["alwaysOnTop"])
        self.assertIn("127.0.0.1:8765", janela["url"])
        palco = (raiz / "avatar_modelo/palco/palco.js").read_text(
            encoding="utf-8")
        self.assertIn("definir_click_through", palco)
        self.assertIn("sequenciaVogais", palco)


class TestPosicaoJanela(unittest.TestCase):
    def test_canto_inferior_direito_acima_da_barra(self):
        # Area util 1920x1040 (barra de tarefas fora): canto com margem.
        x, y = live2d.posicao_janela((0, 0, 1920, 1040))
        self.assertEqual((x, y), (1920 - 420 - 16, 1040 - 560 - 16))
        # Tela pequena: nunca sai da area.
        x, y = live2d.posicao_janela((0, 0, 800, 600))
        self.assertGreaterEqual(x, 0)
        self.assertGreaterEqual(y, 0)

    def test_argumentos_navegador_com_posicao_e_tamanho(self):
        args = live2d.argumentos_navegador(
            "chrome.exe", "http://127.0.0.1:8765/palco/index.html", (1484, 464))
        self.assertIn("--window-size=420,560", args)
        self.assertIn("--window-position=1484,464", args)
        self.assertIn("--app=http://127.0.0.1:8765/palco/index.html", args)
        # Perfil proprio: navegador nunca reaproveita janela/aba existente.
        perfil = [a for a in args if a.startswith("--user-data-dir=")]
        self.assertEqual(len(perfil), 1)
        self.assertIn(".perfil-navegador", perfil[0])
        self.assertIn("--no-first-run", args)

    def test_trazer_para_frente_windows_topmost(self):
        chamadas = []

        class User32Falso:
            def FindWindowW(self, classe, titulo):
                chamadas.append(("find", titulo)); return 123

            def ShowWindow(self, hwnd, comando):
                chamadas.append(("show", hwnd, comando))

            def SetWindowPos(self, hwnd, depois, x, y, larg, alt, flags):
                chamadas.append(("pos", hwnd, depois, x, y, larg, alt))

            def SetForegroundWindow(self, hwnd):
                chamadas.append(("fg", hwnd))

            def BringWindowToTop(self, hwnd):
                chamadas.append(("top", hwnd))

        self.assertTrue(live2d.trazer_para_frente(
            posicao=(1484, 464), user32=User32Falso()))
        self.assertIn(("pos", 123, -1, 1484, 464, 420, 560), chamadas)
        self.assertIn(("fg", 123), chamadas)

    def test_trazer_para_frente_sem_janela_nao_quebra(self):
        class User32Vazio:
            def FindWindowW(self, classe, titulo):
                return 0

        self.assertFalse(live2d.trazer_para_frente(user32=User32Vazio()))


class TestInstalarAvatar(unittest.TestCase):
    def _zip(self, caminho, arquivos):
        with zipfile.ZipFile(caminho, "w") as zf:
            for nome, conteudo in arquivos.items():
                zf.writestr(nome, conteudo)

    def test_instala_sdk_e_modelo_dos_zips(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "projeto"; downloads = Path(tmp) / "Downloads"
            (raiz / "avatar_modelo/palco").mkdir(parents=True)
            (raiz / "avatar_modelo/palco/index.html").write_text("x")
            downloads.mkdir()
            self._zip(downloads / "CubismSdkForWeb.zip",
                      {"CubismSdkForWeb/Core/live2dcubismcore.min.js": "core"})
            self._zip(downloads / "hiyori.zip",
                      {"hiyori/hiyori.model3.json": json.dumps(
                           {"FileReferences": {
                               "Moc": "hiyori.moc3",
                               "Textures": ["texturas/00.png"],
                               "Motions": {"Idle": [
                                   {"File": "motions/idle.motion3.json"}]},
                               "Expressions": [
                                   {"Name": "feliz",
                                    "File": "expressoes/feliz.exp3.json"}]}}),
                       "hiyori/hiyori.moc3": "moc",
                       "hiyori/texturas/00.png": "png",
                       "hiyori/motions/idle.motion3.json": "{}",
                       "hiyori/expressoes/feliz.exp3.json": "{}",
                       "hiyori/LEIA-ME.txt": "raiz completa preservada"})
            codigo = live2d.instalar_avatar(raiz, [downloads], abrir=False)
            self.assertEqual(codigo, 0)
            self.assertTrue((raiz / "avatar_modelo/sdk/live2dcubismcore.min.js").is_file())
            self.assertTrue((raiz / "avatar_modelo/modelo/hiyori.model3.json").is_file())
            self.assertTrue((raiz / "avatar_modelo/modelo/LEIA-ME.txt").is_file())
            self.assertTrue((raiz / "avatar_modelo/modelo/motions/idle.motion3.json").is_file())
            self.assertTrue((downloads / "hiyori.zip").exists())

    def test_zip_slip_recusado_e_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "projeto"; downloads = Path(tmp) / "Downloads"
            modelo = raiz / "avatar_modelo/modelo"; modelo.mkdir(parents=True)
            (modelo / "antigo.model3.json").write_text("{}")
            downloads.mkdir()
            self._zip(downloads / "mau.zip", {"../fora.model3.json": "{}"})
            self._zip(downloads / "novo.zip",
                      {"novo/novo.model3.json": json.dumps(
                           {"FileReferences": {"Moc": "novo.moc3",
                                               "Textures": ["00.png"]}}),
                       "novo/novo.moc3": "moc", "novo/00.png": "png"})
            live2d.instalar_avatar(raiz, [downloads], abrir=False)
            self.assertFalse((Path(tmp) / "fora.model3.json").exists())
            backups = list((raiz / "avatar_modelo").glob("modelo-backup-*"))
            self.assertEqual(len(backups), 1)

    def test_sem_zip_retorna_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(live2d.instalar_avatar(Path(tmp), [Path(tmp)], abrir=False), 1)


class ProcessoFalso:
    def __init__(self):
        self.encerrado = False
        self.terminado = False

    def poll(self):
        return 0 if self.encerrado else None

    def terminate(self):
        self.terminado = True
        self.encerrado = True


class TestAvatarIntegrado(unittest.TestCase):
    def _integrado(self, raiz, config=None, processo=None, logs=None,
                   palco_aberto=False, comandos=None):
        return integrado_mod.AvatarIntegrado(
            raiz=raiz,
            config=config if config is not None else {"avatar_live2d": True},
            abrir_janela=lambda url: processo or ProcessoFalso(),
            registrar_log=(logs.append if logs is not None else lambda *a: None),
            casca_fn=lambda raiz: {"tipo": "navegador", "executavel": None,
                                   "detalhe": "teste"},
            palco_aberto_fn=lambda: palco_aberto,
            enviar_comando=(comandos.append if comandos is not None else None),
        )

    def test_sem_modelo_nao_ativa_e_avisa_em_portugues(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = []
            integrado = self._integrado(montar_raiz(tmp), logs=logs)
            self.assertFalse(integrado.iniciar())
            self.assertFalse(integrado.ativo)
            self.assertIn("procedural", " ".join(logs))
            self.assertIn("avatar instalar", " ".join(logs))

    def test_desligado_por_padrao_sem_janela(self):
        # Decisao do Raphael: janela separada so pro avatar ocupa tela.
        # Sem ligar na config, nao abre palco nenhum.
        with tempfile.TemporaryDirectory() as tmp:
            raiz = montar_raiz(tmp, com_modelo=True, com_sdk=True)
            integrado = self._integrado(raiz, config={})
            self.assertFalse(integrado.iniciar())
            self.assertFalse(integrado.ativo)
            self.assertIn("desativado", integrado.motivo)
        constantes = importlib.import_module(
            "01_sistema.aplicacao_constantes")
        self.assertFalse(constantes.CONFIG_PADRAO["avatar_live2d"])
        # Config antiga salva com true: migracao desliga uma vez...
        antiga = {"avatar_live2d": True}
        constantes.validar_config(
            antiga, constantes.CONFIG_PADRAO, constantes.FPS_MAXIMO)
        self.assertFalse(antiga["avatar_live2d"])
        # ...e religar depois e respeitado.
        antiga["avatar_live2d"] = True
        constantes.validar_config(
            antiga, constantes.CONFIG_PADRAO, constantes.FPS_MAXIMO)
        self.assertTrue(antiga["avatar_live2d"])

    def test_desativado_na_configuracao(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = montar_raiz(tmp, com_modelo=True, com_sdk=True)
            integrado = self._integrado(raiz, config={"avatar_live2d": False})
            self.assertFalse(integrado.iniciar())
            self.assertIn("desativado", integrado.motivo)

    def test_inicia_sincroniza_estado_fala_e_fecha_junto(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = montar_raiz(tmp, com_modelo=True, com_sdk=True)
            processo = ProcessoFalso()
            integrado = self._integrado(raiz, processo=processo)
            self.assertTrue(integrado.iniciar())
            self.assertTrue(integrado.iniciar())  # sem duplicar palco
            self.assertTrue(integrado.sincronizar(
                "TALK", texto="Oi, vamos estudar Python!",
                emocao="feliz"))
            foto = integrado.ponte.foto()
            self.assertEqual(foto["estado"], "HAPPY")
            self.assertEqual(foto["texto"], "Oi, vamos estudar Python!")
            self.assertGreater(foto["falar"], 0)
            # Ocupado vira pensando; texto repetido nao refala.
            integrado.sincronizar("IDLE", texto="Oi, vamos estudar Python!",
                                  ocupado=True)
            foto = integrado.ponte.foto()
            self.assertEqual(foto["estado"], "THINK")
            self.assertEqual(foto["falar"], 0.0)
            integrado.fechar()
            self.assertTrue(processo.terminado)
            self.assertFalse(integrado.ativo)
            integrado.fechar()  # idempotente

    def test_fechar_palco_nao_derruba_e_sincronizar_avisa(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = montar_raiz(tmp, com_modelo=True, com_sdk=True)
            processo = ProcessoFalso()
            logs = []
            integrado = self._integrado(raiz, processo=processo, logs=logs)
            self.assertTrue(integrado.iniciar())
            processo.encerrado = True  # Raphael fechou a janela do avatar
            self.assertFalse(integrado.sincronizar("IDLE"))
            self.assertFalse(integrado.ativo)
            self.assertIn("continua aberto", " ".join(logs))

    def test_palco_antigo_e_encerrado_e_janela_nova_abre(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = montar_raiz(tmp, com_modelo=True, com_sdk=True)
            logs = []
            integrado = self._integrado(raiz, palco_aberto=True, logs=logs)
            encerramentos = []
            integrado._encerrar_antigo = lambda: encerramentos.append(True) or True
            self.assertTrue(integrado.iniciar())
            self.assertEqual(encerramentos, [True])  # antigo fora, sem reaproveitar
            self.assertFalse(integrado.remoto)
            self.assertIn("palco antigo encerrado", " ".join(logs))
            integrado.fechar()

    def test_erro_do_palco_registra_log_e_avisa(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = montar_raiz(tmp, com_modelo=True, com_sdk=True)
            logs = []
            integrado = self._integrado(raiz, logs=logs)
            self.assertTrue(integrado.iniciar())
            integrado.ponte.registrar_palco("erro", "modelo HTTP 404")
            self.assertFalse(integrado.sincronizar("IDLE"))
            self.assertIn("AVISO", " ".join(logs))
            self.assertIn("modelo HTTP 404", live2d.ultimo_erro_avatar(raiz))
    def test_aviso_tardio_nao_derruba_avatar(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = montar_raiz(tmp, com_modelo=True, com_sdk=True)
            logs = []
            integrado = self._integrado(raiz, logs=logs)
            self.assertTrue(integrado.iniciar())
            integrado.ponte.registrar_palco("carregado", "")
            integrado.ponte.registrar_palco(
                "aviso", "Erro no palco do avatar: Script error")
            self.assertTrue(integrado.sincronizar("IDLE"))
            self.assertTrue(integrado.ativo)  # nao voltou ao procedural
            self.assertIn("avatar Live2D mantido", " ".join(logs))
            self.assertIn("Script error", live2d.ultimo_erro_avatar(raiz))
            # Aviso consumido uma vez so; status segue carregado.
            self.assertEqual(integrado.ponte.palco_status()[0], "carregado")
            self.assertEqual(integrado.ponte.palco_aviso(), "")
            integrado.fechar()

    def test_bibliotecas_locais_sem_cdn(self):
        import hashlib
        raiz = Path(__file__).resolve().parent.parent
        html = (raiz / "avatar_modelo/palco/index.html").read_text()
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        self.assertIn("vendor/pixi.min.js", html)
        self.assertIn("vendor/cubism4.min.js", html)
        esperado = {
            "pixi.min.js": (460333,
                "403f2f2ee8145fa17f60c5c89403056efe2680e5096ec2762036486914ed19c5"),
            "cubism4.min.js": (119922,
                "af1267e6d52759b245766c578d905bfa025b532d5c3cc727c370957c4409e21b"),
        }
        for nome, (tamanho, sha) in esperado.items():
            dados = (raiz / "avatar_modelo/palco/vendor" / nome).read_bytes()
            self.assertEqual(len(dados), tamanho, nome)
            self.assertEqual(hashlib.sha256(dados).hexdigest(), sha, nome)
        self.assertIn(b"v6.5.10", (raiz /
            "avatar_modelo/palco/vendor/pixi.min.js").read_bytes()[:200])
        for licenca in ("LICENSE-pixi.txt",
                        "LICENSE-pixi-live2d-display.txt"):
            self.assertIn("MIT", (raiz / "avatar_modelo/palco/vendor"
                                  / licenca).read_text())
        js = (raiz / "avatar_modelo/palco/palco.js").read_text()
        self.assertIn("modeloCarregado", js)
        self.assertIn('confirmarPalco("aviso"', js)




if __name__ == "__main__":
    unittest.main()


class TestConfirmacaoPalco(unittest.TestCase):
    def test_palco_confirma_carregamento(self):
        ponte = live2d.PonteAvatar()
        ponte.registrar_palco("carregado")
        self.assertEqual(ponte.aguardar_palco(0.1), ("carregado", ""))
        logs = []
        self.assertTrue(live2d.diagnosticar_confirmacao(
            ponte, timeout=0.1, registrar=logs.append))
        self.assertIn("confirmado", logs[0])

    def test_sem_confirmacao_diagnostica(self):
        logs = []
        self.assertFalse(live2d.diagnosticar_confirmacao(
            live2d.PonteAvatar(), timeout=0.05, registrar=logs.append))
        texto = "\n".join(logs)
        self.assertIn("nao confirmou", texto)
        self.assertIn("organizador.py avatar", texto)

    def test_erro_do_palco_diagnostica(self):
        ponte = live2d.PonteAvatar()
        ponte.registrar_palco("erro", "CDN nao carregou")
        logs = []
        self.assertFalse(live2d.diagnosticar_confirmacao(
            ponte, timeout=0.1, registrar=logs.append))
        self.assertIn("CDN nao carregou", "\n".join(logs))

    def test_palco_fundo_escuro_e_confirmacao(self):
        raiz = Path(__file__).resolve().parent.parent
        css = (raiz / "avatar_modelo/palco/palco.css").read_text()
        js = (raiz / "avatar_modelo/palco/palco.js").read_text()
        self.assertIn("#101820", css)          # fundo escuro, nunca branco
        self.assertIn("body.transparente", css)
        self.assertIn("/palco-confirmacao", js)
        self.assertIn("interno.width", js)  # encaixe pelo tamanho original


class TestDiagnosticoAvatar(unittest.TestCase):
    def test_localiza_navegador_nas_pastas_do_windows(self):
        import os
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "Microsoft/Edge/Application/msedge.exe"
            exe.parent.mkdir(parents=True)
            exe.write_bytes(b"MZ")
            with mock.patch.dict(os.environ, {"ProgramFiles": tmp}, clear=False), \
                    mock.patch.object(live2d.shutil, "which", return_value=None):
                # localizar_navegador vive no modulo de diagnostico
                diag = importlib.import_module("01_sistema.avatar_diagnostico")
                with mock.patch.object(diag.shutil, "which", return_value=None):
                    self.assertEqual(diag.localizar_navegador(), str(exe))

    def test_sem_navegador_erro_exato_sem_aba_comum(self):
        casca = {"tipo": "navegador", "executavel": None, "detalhe": "x"}
        with self.assertRaises(RuntimeError) as ctx:
            live2d._abrir_janela("http://127.0.0.1:8765/palco/index.html",
                                 casca=casca)
        self.assertIn("Chrome/Edge nao encontrado", str(ctx.exception))

    def test_encerrar_palco_antigo_libera_a_porta(self):
        import threading
        with tempfile.TemporaryDirectory() as tmp:
            raiz = montar_raiz(tmp, com_modelo=True, com_sdk=True)
            servidor, _ = live2d.criar_servidor(raiz, porta=0)
            porta = servidor.server_address[1]
            threading.Thread(target=servidor.serve_forever,
                             daemon=True).start()
            self.assertTrue(live2d._palco_ja_aberto(porta))
            self.assertTrue(live2d.encerrar_palco_antigo(porta))
            self.assertFalse(live2d._palco_ja_aberto(porta))

    def test_log_ultimo_erro(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(live2d.ultimo_erro_avatar(tmp), "")
            live2d.registrar_erro_avatar("causa exata", tmp)
            self.assertIn("causa exata", live2d.ultimo_erro_avatar(tmp))


class TestInstaladorTransacional(unittest.TestCase):
    def _zip(self, caminho, arquivos):
        with zipfile.ZipFile(caminho, "w") as zf:
            for nome, conteudo in arquivos.items():
                zf.writestr(nome, conteudo)

    def _raiz_com_antigo(self, tmp):
        raiz = Path(tmp) / "projeto"; downloads = Path(tmp) / "Downloads"
        modelo = raiz / "avatar_modelo/modelo"; modelo.mkdir(parents=True)
        (modelo / "antigo.model3.json").write_text("{}")
        (modelo / "antigo.moc3").write_text("moc antigo")
        (raiz / "avatar_modelo/palco").mkdir(parents=True)
        (raiz / "avatar_modelo/palco/index.html").write_text("x")
        downloads.mkdir()
        return raiz, downloads

    def test_pacote_incompleto_mantem_modelo_antigo_sem_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz, downloads = self._raiz_com_antigo(tmp)
            # Falta a textura referenciada: nada pode trocar.
            self._zip(downloads / "incompleto.zip",
                      {"novo/novo.model3.json": json.dumps(
                           {"FileReferences": {
                               "Moc": "novo.moc3",
                               "Textures": ["texturas/00.png"],
                               "Motions": {"Idle": [
                                   {"File": "idle.motion3.json"}]}}}),
                       "novo/novo.moc3": "moc",
                       "novo/idle.motion3.json": "{}"})
            codigo = live2d.instalar_avatar(raiz, [downloads], abrir=False)
            self.assertEqual(codigo, 1)
            modelo = raiz / "avatar_modelo/modelo"
            self.assertTrue((modelo / "antigo.model3.json").is_file())
            self.assertEqual((modelo / "antigo.moc3").read_text(),
                             "moc antigo")
            self.assertEqual(list((raiz / "avatar_modelo").glob(
                "modelo-backup-*")), [])
            self.assertFalse((raiz / "avatar_modelo/.instalando-avatar").exists())

    def test_referencia_fora_do_pacote_recusada(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz, downloads = self._raiz_com_antigo(tmp)
            self._zip(downloads / "fuga.zip",
                      {"novo/novo.model3.json": json.dumps(
                           {"FileReferences": {"Moc": "../../fora.moc3",
                                               "Textures": ["00.png"]}}),
                       "novo/00.png": "png", "fora.moc3": "moc"})
            self.assertEqual(
                live2d.instalar_avatar(raiz, [downloads], abrir=False), 1)
            self.assertTrue(
                (raiz / "avatar_modelo/modelo/antigo.model3.json").is_file())


class TestPostValidacao(unittest.TestCase):
    def _servidor(self, tmp):
        raiz = montar_raiz(tmp, com_modelo=True, com_sdk=True)
        servidor, ponte = live2d.criar_servidor(raiz)
        import threading
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        return servidor, ponte, servidor.server_address[1]

    def _post_cru(self, porta, corpo, cabecalho):
        import socket
        pedido = ("POST /comando HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                  "Content-Type: application/json\r\n" + cabecalho +
                  "Connection: close\r\n\r\n").encode() + corpo
        with socket.create_connection(("127.0.0.1", porta), timeout=5) as s:
            s.sendall(pedido)
            resposta = s.recv(4096).decode("utf-8", "replace")
        return int(resposta.split()[1])

    def test_post_invalido_nunca_chega_na_ponte(self):
        with tempfile.TemporaryDirectory() as tmp:
            servidor, ponte, porta = self._servidor(tmp)
            try:
                casos = [
                    (b"[1,2]", None), (b"null", None), (b"42", None),
                    (b'{"tipo":"estado","estado":123}', None),
                    (b'{"tipo":"falar","duracao":"x"}', None),
                    (b'{"tipo":"falar","texto":7}', None),
                    (b'{"tipo":"desconhecido"}', None),
                    (b'{"tipo":"estado","estado":"HAPPY"}', ""),  # sem CL
                    (b"{}", "Content-Length: -1\r\n"),
                    (b"{}", "Content-Length: abc\r\n"),
                    (b"{}", "Content-Length: %d\r\n"
                     % (live2d.LIMITE_POST + 1)),
                ]
                for corpo, cabecalho in casos:
                    if cabecalho is None:
                        cabecalho = "Content-Length: %d\r\n" % len(corpo)
                    codigo = self._post_cru(porta, corpo, cabecalho)
                    self.assertIn(codigo, (400, 411, 413), (corpo, codigo))
                self.assertEqual(ponte.foto()["estado"], "IDLE")
                # Valido continua funcionando.
                corpo = b'{"tipo":"estado","estado":"HAPPY"}'
                self.assertEqual(self._post_cru(
                    porta, corpo,
                    "Content-Length: %d\r\n" % len(corpo)), 200)
                self.assertEqual(ponte.foto()["estado"], "HAPPY")
            finally:
                servidor.shutdown(); servidor.server_close()


class TestTauriUrlEfetiva(unittest.TestCase):
    def test_casca_recebe_url_efetiva_como_argumento(self):
        from unittest import mock
        casca = {"tipo": "tauri", "executavel": Path("casca.exe"),
                 "detalhe": "x"}
        with mock.patch.object(live2d.subprocess, "Popen") as popen:
            live2d._abrir_janela(
                "http://127.0.0.1:54321/palco/index.html", casca=casca)
        argumentos = popen.call_args[0][0]
        self.assertEqual(argumentos[1],
                         "http://127.0.0.1:54321/palco/index.html"
                         "?transparente=1")
        main_rs = (Path(__file__).resolve().parent.parent
                   / "avatar_modelo/casca/src-tauri/src/main.rs").read_text()
        self.assertIn("args().nth(1)", main_rs)
        self.assertIn("navigate", main_rs)

    def test_colisao_porta_fixa_usa_porta_livre_na_url(self):
        import socket
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            raiz = montar_raiz(tmp, com_modelo=True, com_sdk=True)
            ocupada = socket.socket()
            ocupada.bind(("127.0.0.1", 0)); ocupada.listen(1)
            porta_ocupada = ocupada.getsockname()[1]
            urls = []
            try:
                with mock.patch.object(live2d, "PORTA_CASCA", porta_ocupada), \
                        mock.patch.object(live2d, "_palco_ja_aberto",
                                          return_value=False):
                    codigo = live2d.abrir_palco(
                        raiz,
                        abrir_janela=lambda url: urls.append(url) or object(),
                        aguardar=False)
            finally:
                ocupada.close()
            self.assertEqual(codigo, 0)
            self.assertNotIn(":%d/" % porta_ocupada, urls[0])


class TestOlhosPalco(unittest.TestCase):
    def test_acordar_restaura_abertura_sem_matar_piscar(self):
        js = (Path(__file__).resolve().parent.parent
              / "avatar_modelo/palco/palco.js").read_text(encoding="utf-8")
        self.assertIn("olhosAplicados !== expr.olhos", js)
        self.assertIn('parametro("ParamEyeLOpen", expr.olhos)', js)
        self.assertIn('parametro("ParamEyeROpen", expr.olhos)', js)


class TestPalcoDefensivo(unittest.TestCase):
    def _js(self):
        return (Path(__file__).resolve().parent.parent
                / "avatar_modelo/palco/palco.js").read_text(encoding="utf-8")

    def test_desenho_basico_antes_dos_recursos_opcionais(self):
        js = self._js()
        self.assertLess(js.index("app.stage.addChild(modelo)"),
                        js.index('recurso("motion Idle"'))
        self.assertIn("modelo.visible = true", js)
        self.assertIn("function recurso(nome, fn)", js)
        self.assertIn("unhandledrejection", js)

    def test_expressao_e_motion_so_se_existirem(self):
        js = self._js()
        self.assertIn("Array.isArray(definicoes)", js)
        self.assertIn("aplicarExpressaoArquivo(estado.expressao)", js)
        self.assertIn("Array.isArray(idle) && idle.length", js)
        self.assertNotIn('modelo.motion("Idle")', js)
        self.assertNotIn("modelo.expression(estado.expressao)", js)

    def test_dimensoes_e_escala_protegidas(self):
        js = self._js()
        self.assertIn("function dimensao(candidatos, reserva)", js)
        self.assertIn("interno.originalWidth", js)
        self.assertIn("isFinite(escala)", js)
        self.assertIn("var vogal = estado.vogais[indice] || [0, 0]", js)
        self.assertIn("Arquivo do modelo faltando", js)
