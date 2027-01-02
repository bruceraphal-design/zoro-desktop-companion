"""Regressões do relatório do Raphael testando a Etapa 2 no PC."""
import importlib
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

BASE = importlib.import_module("01_sistema.aulas_base")
EX = importlib.import_module("01_sistema.aulas_exercicio")
CATALOGO = json.loads(Path("02_estudo/manual_python/comandos.json").read_text(encoding="utf-8"))


class Harness(EX.ExercicioMixin):
    def __init__(self, resultado=None):
        self.servico = MagicMock()
        self.servico.avaliar.return_value = resultado or SimpleNamespace(
            status="quase", correta=False, explicacao="Confira."
        )
        self.estado_zoro = MagicMock(); self.on_state = MagicMock()
        self.catalogo = {"print": {"nivel": 1}}; self.janela = MagicMock()
        self._atualizar_lista_aulas = MagicMock()


class TestRelatorioRaphael(unittest.TestCase):
    def test_quase_nao_e_chamado_de_ajuda(self):
        msg = BASE.mensagem_feedback("quase", "saida", "Explicação.")
        self.assertNotIn("ajuda", msg.lower())
        msg2 = BASE.mensagem_feedback("assistida", "saida", "Explicação.")
        self.assertNotIn("com ajuda", msg2.lower())

    def test_feedback_mostra_codigo_da_questao(self):
        tela = Harness(); feedback = MagicMock(); entrada = MagicMock()
        entrada.get.return_value = "oi zoro"
        tela._corrigir_exercicio("print", {"id": "print_01", "tipo_resposta": "saida",
            "enunciado": "O que print('Oi', 'Zoro') exibe?"}, entrada, feedback)
        self.assertIn("print('Oi', 'Zoro')", feedback.configure.call_args.kwargs["text"])

    def test_feedback_nao_rotula_enunciado_como_codigo(self):
        # variaveis_01: enunciado fora do formato "O que ... exibe?" nao
        # pode aparecer rotulado como codigo da questao.
        msg = BASE.mensagem_feedback(
            "errada", "saida", "Explicação.",
            "Depois de nome = 'Ana' e depois nome = 'Bia', "
            "o que print(nome) mostra?")
        self.assertNotIn("Código da questão", msg)
        msg2 = BASE.mensagem_feedback(
            "errada", "saida", "Explicação.", "O que print('Oi') exibe?")
        self.assertIn("Código da questão: print('Oi')", msg2)

    def test_conferir_duas_vezes_funciona(self):
        tela = Harness(); feedback = MagicMock(); entrada = MagicMock()
        controle = {"tentou": False}
        for resposta in ("oi zoro", "Oi Zoro"):
            entrada.get.return_value = resposta
            tela._corrigir_exercicio("print", {"id": "print_01", "tipo_resposta": "saida"},
                                     entrada, feedback, controle_dica=controle)
        self.assertEqual(tela.servico.avaliar.call_count, 2)
        self.assertTrue(controle["tentou"])

    def test_ver_resposta_exige_tentativa(self):
        tela = Harness(SimpleNamespace(explicacao="Exp.")); feedback = MagicMock()
        revelacao = {"feita": False}; controle = {"tentou": False}
        tela._mostrar_resposta("print", {"id": "q", "resposta_esperada": "Oi"},
                               MagicMock(), feedback, revelacao, controle)
        tela.servico.avaliar.assert_not_called()
        self.assertFalse(revelacao["feita"])
        self.assertIn("tentativa primeiro", feedback.configure.call_args.kwargs["text"])

    def test_aula_print_sem_float_e_explicacao_curta_com_simbolos(self):
        p = CATALOGO["print"]
        texto = json.dumps(p, ensure_ascii=False)
        self.assertNotIn("42.5", texto)
        self.assertLess(len(p["explicacao"]), 420)
        for simbolo in ("'", '"', "(", ")"):
            self.assertIn(simbolo, p["explicacao"])
        self.assertIn("print", p["titulo"].lower())
        self.assertIn("primeira aula", p["objetivo"].lower())

    def test_jornada_em_linguagem_clara(self):
        self.assertEqual(BASE.texto_jornada(1, 59, "praticando", 1),
                         "Você está na aula 1 de 59 · praticando · 1 aula concluída")


if __name__ == "__main__":
    unittest.main()
