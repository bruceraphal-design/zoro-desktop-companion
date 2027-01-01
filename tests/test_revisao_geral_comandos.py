"""Revisao geral (parte do implementador): comandos, atalhos, menu e funcoes."""
import ast
import importlib
import sys
import tempfile
import threading
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "01_sistema"))
COMANDOS = importlib.import_module("01_sistema.comandos_locais").ComandosLocais
ATALHOS = importlib.import_module("01_sistema.atalhos_tk").ControladorAtalhosTk
GESTOS = importlib.import_module("01_sistema.interacoes_tk").ControladorGestos


def _comandos():
    dados = {"notas": [], "lembretes": [], "flashcards": [], "historico": [], "foco_total": 0}
    mgr = MagicMock()
    cmd = COMANDOS(
        abrir_programa=MagicMock(return_value="[emocao: feliz] Abri."),
        pasta=ROOT, arquivo_entrada=ROOT / "robo.py", dados=dados,
        dados_mgr=mgr, lock=threading.Lock(), estado_ui={}, memoria_conversa=None,
    )
    cmd.webbrowser = MagicMock()
    return cmd, dados


class TestComandosLocais(unittest.TestCase):
    def test_cada_comando_local_responde(self):
        cmd, dados = _comandos()
        casos = [
            "pesquisar no youtube python", "abrir canal python", "tocar lofi",
            "youtube", "spotify", "whatsapp", "abrir bloco de notas",
            "abrir calculadora", "pesquisar no google python", "pesquisar python",
            "abrir site example.com", "google", "nota: estudar while",
            "minhas notas", "resumo da conversa", "limpar historico",
            "cancelar limpeza", "lembrar beber agua em 30", "foco 25",
            "organizar downloads", "resumo do meu dia", "revisar",
        ]
        for caso in casos:
            with self.subTest(comando=caso):
                self.assertIsNotNone(cmd.executar(caso), caso)
        self.assertEqual(len(dados["notas"]), 1)
        self.assertEqual(len(dados["lembretes"]), 2)

    def test_confirmacao_de_limpeza_e_negacao(self):
        cmd, dados = _comandos()
        dados["historico"] = [{"texto": "oi"}]
        dados["notas"] = [{"texto": "revisar while"}]
        dados["flashcards"] = [{"pergunta": "O que while faz?", "resposta": "Repete"}]
        self.assertIn("confirmar", cmd.executar("limpar historico"))
        self.assertIn("apagado", cmd.executar("confirmar limpar historico"))
        self.assertEqual(dados["historico"], [])
        self.assertEqual(dados["notas"], [{"texto": "revisar while"}])
        self.assertEqual(dados["flashcards"], [{"pergunta": "O que while faz?", "resposta": "Repete"}])
        self.assertIsNone(cmd.executar("nao abrir youtube"))
        self.assertIsNone(cmd.executar("conversa comum sem comando"))


class TestComandosLocaisComplementares(unittest.TestCase):
    def test_ajuda_entradas_invalidas_e_flashcard_sem_pergunta(self):
        cmd, _ = _comandos()
        self.assertIn("Comandos que eu entendo", cmd.executar("ajuda"))
        self.assertIn("Qual canal?", cmd.executar("abrir canal"))
        self.assertIn("não parece um site", cmd.executar("abrir site oi"))
        self.assertIn("Nenhum flashcard aberto", cmd.executar("mostrar resposta"))
        self.assertIn("ainda não tem notas", cmd.executar("minhas notas"))
        cmd.webbrowser.open.assert_not_called()

    def test_flashcard_revela_resposta_e_limpa_estado(self):
        cmd, _ = _comandos()
        cmd.estado_ui["flashcard_atual"] = {
            "pergunta": "O que while faz?", "resposta": "Repete enquanto verdadeiro."
        }
        resultado = cmd.executar("mostrar resposta")
        self.assertIn("Repete enquanto verdadeiro.", resultado)
        self.assertIsNone(cmd.estado_ui["flashcard_atual"])

    def test_resumo_da_conversa_conta_historico_local(self):
        cmd, dados = _comandos()
        dados["historico"] = [{"texto": "um"}, {"texto": "dois"}]
        self.assertIn("2 interações", cmd.executar("resumo da conversa"))

    def test_lembrete_e_foco_aceitam_horas(self):
        cmd, dados = _comandos()
        resposta = cmd.executar("lembrar reunião em 2 horas")
        self.assertIn("2 hora(s)", resposta)
        quando = datetime.fromisoformat(dados["lembretes"][0]["quando"])
        minutos = (quando - datetime.now()).total_seconds() / 60
        self.assertGreater(minutos, 119)
        self.assertLess(minutos, 121)
        self.assertIn("60 min", cmd.executar("foco de 1 hora"))

    def test_backup_copia_codigo_apenas_para_pasta_temporaria(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            origem = raiz / "robo.py"
            origem.write_text("print('teste')", encoding="utf-8")
            cmd, _ = _comandos()
            cmd.PASTA = raiz
            cmd.ARQUIVO_ENTRADA = origem
            resposta = cmd.executar("fazer backup do codigo")
            backups = list((raiz / "backup").glob("robo_backup_*.py"))
            self.assertIn("Backup criado", resposta)
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(encoding="utf-8"), "print('teste')")

    def test_ver_codigo_chama_editor_simulado(self):
        cmd, _ = _comandos()
        with patch.object(importlib.import_module("01_sistema.comandos_locais").subprocess, "Popen") as abrir:
            self.assertIn("Abri o código", cmd.executar("ver codigo"))
        abrir.assert_called_once()

    def test_downloads_abre_pasta_sem_mexer_nos_arquivos(self):
        with tempfile.TemporaryDirectory() as pasta:
            downloads = Path(pasta) / "Downloads"
            downloads.mkdir()
            arquivo = downloads / "preservar.txt"
            arquivo.write_text("nao mover", encoding="utf-8")
            cmd, _ = _comandos()
            with patch.object(Path, "home", return_value=Path(pasta)):
                with patch.object(importlib.import_module("01_sistema.comandos_locais").os, "startfile", create=True) as abrir:
                    self.assertIn("Abri a pasta Downloads", cmd.executar("downloads"))
            abrir.assert_called_once_with(downloads)
            self.assertEqual(arquivo.read_text(encoding="utf-8"), "nao mover")

    def test_confirmar_organizar_sem_pedido_nao_move_arquivos(self):
        with tempfile.TemporaryDirectory() as pasta:
            downloads = Path(pasta) / "Downloads"
            downloads.mkdir()
            arquivo = downloads / "nota.txt"
            arquivo.write_text("preservar", encoding="utf-8")
            cmd, _ = _comandos()
            with patch.object(Path, "home", return_value=Path(pasta)):
                resposta = cmd.executar("confirmar organizar")
            self.assertIn("Primeiro peça", resposta)
            self.assertTrue(arquivo.exists())
            self.assertEqual(list(downloads.iterdir()), [arquivo])


    def test_organizar_downloads_so_move_apos_pedido_e_confirmacao(self):
        with tempfile.TemporaryDirectory() as pasta:
            downloads = Path(pasta) / "Downloads"
            downloads.mkdir()
            pdf = downloads / "aula.pdf"
            desconhecido = downloads / "manter.xyz"
            pdf.write_text("pdf", encoding="utf-8")
            desconhecido.write_text("manter", encoding="utf-8")
            cmd, _ = _comandos()
            with patch.object(Path, "home", return_value=Path(pasta)):
                self.assertIn("confirmar organizar", cmd.executar("organizar downloads"))
                resposta = cmd.executar("confirmar organizar")
            self.assertIn("1 arquivo(s) movido(s)", resposta)
            self.assertTrue((downloads / "PDFs" / "aula.pdf").exists())
            self.assertTrue(desconhecido.exists())
            self.assertFalse(pdf.exists())


class TestAtalhosEMenuDireito(unittest.TestCase):
    def test_atalhos_registrados_executam(self):
        janela = MagicMock()
        bindings = {}
        janela.bind_all.side_effect = lambda seq, cb: bindings.__setitem__(seq, cb)
        chamadas = []
        encerrar = MagicMock(); encerrar.is_set.return_value = False
        ctrl = ATALHOS(janela, lambda: chamadas.append("fechar"),
                       lambda: chamadas.append("pausa"),
                       lambda: chamadas.append("visibilidade"),
                       encerrar, MagicMock(), "posix")
        ctrl.registrar()
        self.assertEqual(set(bindings), {"<Control-Shift-q>", "<Control-Shift-Q>", "<Control-Shift-p>", "<Control-Shift-P>"})
        bindings["<Control-Shift-q>"](None); bindings["<Control-Shift-p>"](None)
        self.assertEqual(chamadas, ["fechar", "pausa"])

    def test_botao_direito_e_clique_duplo_abrem_menu(self):
        abrir = MagicMock()
        gestos = GESTOS(MagicMock(), lambda: 1920, 200, MagicMock(), abrir, lambda: 10.0)
        interface = MagicMock()
        gestos.registrar(interface)
        args = interface.registrar_eventos_canvas.call_args[0]
        args[3](MagicMock())  # callback do botao direito
        abrir.assert_called_once()


def _tem_referencia_ast(arvores, nome):
    """Procura usos reais; comentários e docstrings não contam como chamadores."""
    for arvore in arvores.values():
        for referencia in ast.walk(arvore):
            if (
                isinstance(referencia, ast.Name)
                and referencia.id == nome
                and isinstance(referencia.ctx, ast.Load)
            ):
                return True
            if isinstance(referencia, ast.Attribute) and referencia.attr == nome:
                return True
    return False


class TestFuncoesPublicasEtapa2(unittest.TestCase):
    def test_comentario_nao_finge_ser_chamador(self):
        arvores = {
            "definicao": ast.parse("def funcao_publica():\n    return 1"),
            "comentario": ast.parse("# funcao_publica aparece só neste comentário"),
        }
        self.assertFalse(_tem_referencia_ast(arvores, "funcao_publica"))

    def test_referencia_real_e_reconhecida(self):
        arvores = {
            "definicao": ast.parse("def funcao_publica():\n    return 1"),
            "chamador": ast.parse("funcao_publica()"),
        }
        self.assertTrue(_tem_referencia_ast(arvores, "funcao_publica"))

    def test_nenhuma_funcao_publica_morta(self):
        arvores = {}
        for caminho in ROOT.rglob("*.py"):
            if "__pycache__" in caminho.parts:
                continue
            try:
                arvores[caminho] = ast.parse(
                    caminho.read_text(encoding="utf-8", errors="ignore")
                )
            except SyntaxError as erro:
                self.fail(f"Python inválido em {caminho}: {erro}")
        mortas = []
        for modulo in sorted((ROOT / "01_sistema" / "aprendizado").glob("*.py")):
            arvore = arvores[modulo]
            for no in arvore.body:
                if isinstance(no, (ast.FunctionDef, ast.ClassDef)) and not no.name.startswith("_"):
                    if not _tem_referencia_ast(arvores, no.name):
                        mortas.append(f"{modulo.name}:{no.name}")
        self.assertEqual(mortas, [], "funcao publica sem chamador nem teste")


if __name__ == "__main__":
    unittest.main()


class TestInicializacaoRuntime(unittest.TestCase):
    def test_constantes_do_runtime_existem(self):
        constantes = importlib.import_module("01_sistema.aplicacao_constantes")
        for nome in ("ALTURA_JANELA", "ALTURA_PERSONAGEM", "LARGURA_JANELA", "LARGURA_PERSONAGEM"):
            self.assertIsInstance(getattr(constantes, nome), int, nome)


class TestSaidaComAspas(unittest.TestCase):
    def test_saida_aceita_aspas_e_espacos(self):
        avaliador = importlib.import_module("01_sistema.aprendizado.avaliador")
        self.assertTrue(avaliador._resposta_correta("saida", '"oi zoro "', "oi zoro", None))
        self.assertFalse(avaliador._resposta_correta("saida", "oi zoro", "Oi Zoro", None))
