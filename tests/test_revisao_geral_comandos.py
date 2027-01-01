"""Revisao geral (parte do implementador): comandos, atalhos, menu e funcoes."""
import ast
import importlib
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import MagicMock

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
        self.assertIn("confirmar", cmd.executar("limpar historico"))
        self.assertIn("apagado", cmd.executar("confirmar limpar historico"))
        self.assertEqual(dados["historico"], [])
        self.assertIsNone(cmd.executar("nao abrir youtube"))
        self.assertIsNone(cmd.executar("conversa comum sem comando"))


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
        self.assertEqual(set(bindings), {"<Control-Shift-q>", "<Control-Shift-p>"})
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


class TestFuncoesPublicasEtapa2(unittest.TestCase):
    def test_nenhuma_funcao_publica_morta(self):
        arquivos = [
            caminho for caminho in ROOT.rglob("*.py")
            if "__pycache__" not in caminho.parts
        ]
        arvores = {
            caminho: ast.parse(caminho.read_text(encoding="utf-8"))
            for caminho in arquivos
        }
        mortas = []
        for modulo in sorted((ROOT / "01_sistema" / "aprendizado").glob("*.py")):
            arvore = arvores[modulo]
            for no in arvore.body:
                if not isinstance(no, (ast.FunctionDef, ast.ClassDef)) or no.name.startswith("_"):
                    continue
                usos = 0
                for caminho, arvore_externa in arvores.items():
                    if caminho == modulo:
                        continue
                    for referencia in ast.walk(arvore_externa):
                        if (
                            isinstance(referencia, ast.Name)
                            and referencia.id == no.name
                            and isinstance(referencia.ctx, ast.Load)
                        ) or (
                            isinstance(referencia, ast.Attribute)
                            and referencia.attr == no.name
                        ):
                            usos += 1
                if usos == 0:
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
