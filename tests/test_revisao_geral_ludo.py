"""Revisao geral (parte do Ludo): fiacao do menu, avatar e seguranca."""
import importlib
import re
import unittest
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
CONTROLADOR = importlib.import_module(
    "01_sistema.painel_tarefas_controller"
).ControladorPainelTarefas


def _controlador():
    personagem = MagicMock()
    personagem.direcao = 1
    return CONTROLADOR(
        parent=MagicMock(), personagem=personagem,
        abrir_conversa=MagicMock(), abrir_aulas=MagicMock(),
        fila=MagicMock(), acao_personagem=MagicMock(),
        alternar_pausa=MagicMock(), ocultar_personagem=MagicMock(),
        fechar_programa=MagicMock(), escolher=lambda opcoes: 1,
        falar=MagicMock(), erro_interface=Exception,
    )


class TestFiacaoMenu(unittest.TestCase):
    def test_toda_opcao_do_painel_tem_acao_real(self):
        texto = (ROOT / "01_sistema" / "painel_tarefas.py").read_text(encoding="utf-8")
        opcoes = set(re.findall(r'_botao\(conteudo, "[^"]+", "(\w+)"', texto))
        opcoes |= set(re.findall(r'\("[^"]+", "(\w+)"\)', texto))
        acoes = set(_controlador().criar_acoes()) | {"colaborador"}
        self.assertEqual(opcoes - acoes, set(), "opcao sem acao no menu")
        self.assertEqual(acoes - opcoes, set(), "acao sem opcao no menu")

    def test_cada_acao_executa_sem_erro(self):
        controlador = _controlador()
        for nome, acao in controlador.criar_acoes().items():
            with self.subTest(acao=nome):
                acao()

    def test_painel_nao_duplica_ao_reabrir(self):
        controlador = _controlador()
        painel = MagicMock()
        painel.janela.winfo_exists.return_value = True
        controlador.painel = painel
        self.assertIs(controlador.abrir(), painel)
        painel.janela.lift.assert_called_once()


class TestLimpezaPreAvatar(unittest.TestCase):
    def test_sem_imagens_ou_sprites_do_zoro_no_repo(self):
        self.assertFalse((ROOT / "sprites").exists())
        self.assertFalse((ROOT / "zoro.png").exists())
        self.assertFalse((ROOT / "zoro.jpg").exists())
        self.assertFalse((ROOT / "01_sistema" / "sprites.py").exists())
        self.assertFalse((ROOT / "sprite_utils.py").exists())

    def test_avatar_modelo_preparado_e_ignorado(self):
        self.assertTrue((ROOT / "avatar_modelo" / "README.md").is_file())
        ignorados = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("avatar_modelo/*", ignorados)
        self.assertIn("!avatar_modelo/README.md", ignorados)


class TestSegurancaLocal(unittest.TestCase):
    def test_dados_locais_fora_do_git(self):
        ignorados = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for item in ("chaves_locais.json", ".env", "robo_dados.json",
                     "progresso_aprendizado.json", "memoria.json"):
            self.assertIn(item, ignorados)

    def test_organizador_so_aplica_com_autorizacao_digitada(self):
        texto = (ROOT / "organizador.py").read_text(encoding="utf-8")
        self.assertIn("ORGANIZAR PASTAS DO ZORO", texto)
        self.assertIn("SIMULACAO", texto)


if __name__ == "__main__":
    unittest.main()
