"""Revisao geral (parte do Ludo): fiacao do menu e seguranca."""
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
    return CONTROLADOR(
        parent=MagicMock(),
        abrir_conversa=MagicMock(), abrir_aulas=MagicMock(),
        fila=MagicMock(), alternar_pausa=MagicMock(),
        ocultar=MagicMock(), fechar_programa=MagicMock(),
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

    def test_sem_avatar_ou_boneco_no_programa(self):
        # Decisao do Raphael (2027-01-01): Zoro permanece sem avatar; qualquer recurso visual futuro exige nova aprovacao.
        for caminho in ("avatar_modelo", "01_sistema/avatar_vivo.py",
                        "01_sistema/avatar_live2d.py",
                        "01_sistema/personagem.py",
                        "01_sistema/renderizador_tk.py"):
            self.assertFalse((ROOT / caminho).exists(), caminho)
        ignorados = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("avatar_modelo/", ignorados)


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
