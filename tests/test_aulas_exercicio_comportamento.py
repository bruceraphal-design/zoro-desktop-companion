"""Comportamento dos controles de exercício da sala de aprendizagem."""
import importlib
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

MIXIN = importlib.import_module("01_sistema.aulas_exercicio").ExercicioMixin
MODULO = importlib.import_module("01_sistema.aulas_exercicio")


class Harness(MIXIN):
    def __init__(self, resultado=None):
        self.servico = MagicMock()
        self.servico.avaliar.return_value = resultado or SimpleNamespace(
            status="incorreta", correta=False, explicacao="Confira a condição."
        )
        self.estado_zoro = MagicMock()
        self.on_state = MagicMock()
        self.catalogo = {"if_elif_else": {"nivel": 1}}
        self.janela = MagicMock()
        self._atualizar_lista_aulas = MagicMock()


class TestFeedbackDosExercicios(unittest.TestCase):
    def test_cada_status_produz_feedback_e_estado_coerentes(self):
        casos = (
            ("correta", "ACERTOU", "happy", "Certo"),
            ("quase", "QUASE", "training", "Quase"),
            ("assistida", "TREINANDO", "training", "assistida"),
            ("incorreta", "TREINANDO", "training", "Ainda não"),
            ("guiada", "REFLEXÃO", "think", "reflexão"),
        )
        for indice, (status, estado, animacao, trecho) in enumerate(casos):
            with self.subTest(status=status):
                resultado = SimpleNamespace(
                    status=status, correta=status in {"correta", "guiada"},
                    explicacao="Explicação de teste.",
                )
                tela = Harness(resultado)
                entrada = MagicMock()
                entrada.get.return_value = "minha resposta"

                tela._corrigir_exercicio(
                    "if_elif_else",
                    {"id": f"questao_{indice}", "tipo_resposta": "texto"},
                    entrada,
                    MagicMock(),
                )

                tela.servico.avaliar.assert_called_once()
                tela.estado_zoro.configure.assert_called_once()
                self.assertEqual(tela.estado_zoro.configure.call_args.kwargs["text"], estado)
                tela.on_state.assert_called_once_with(animacao)
                tela._atualizar_lista_aulas.assert_called_once_with("if_elif_else")

    def test_codigo_e_lido_com_intervalo_correto_do_widget_text(self):
        tela = Harness()
        entrada = MagicMock()
        entrada.get.return_value = "total = preco + taxa"

        tela._corrigir_exercicio(
            "if_elif_else",
            {"id": "codigo_01", "tipo_resposta": "codigo"},
            entrada,
            MagicMock(),
        )

        entrada.get.assert_called_once_with("1.0", "end-1c")
        self.assertEqual(tela.servico.avaliar.call_args.kwargs["resposta"], "total = preco + taxa")

    def test_dica_exige_tentativa_e_para_na_terceira(self):
        tela = Harness()
        feedback = MagicMock()
        estado = {"nivel": 0}
        controle = {"tentou": False}
        dicas = ["Pista um", "Pista dois", "Pista três"]

        tela._mostrar_dica("if_elif_else", {"id": "q1"}, dicas, estado, feedback, controle)
        tela.servico.usar_dica.assert_not_called()
        self.assertIn("tentativa primeiro", feedback.configure.call_args.kwargs["text"])

        controle["tentou"] = True
        for nivel in range(1, 4):
            tela._mostrar_dica("if_elif_else", {"id": "q1"}, dicas, estado, feedback, controle)
            self.assertEqual(estado["nivel"], nivel)
            self.assertEqual(tela.servico.usar_dica.call_args.args[-1], nivel)

        total = tela.servico.usar_dica.call_count
        tela._mostrar_dica("if_elif_else", {"id": "q1"}, dicas, estado, feedback, controle)
        self.assertEqual(tela.servico.usar_dica.call_count, total)
        self.assertIn("todas as pistas", feedback.configure.call_args.kwargs["text"])

    def test_gabarito_e_revelado_uma_unica_vez_e_marca_tentativa_assistida(self):
        tela = Harness(SimpleNamespace(explicacao="Explicação do gabarito."))
        quadro = MagicMock()
        feedback = MagicMock()
        revelacao = {"feita": False}
        exercicio = {"id": "q1", "resposta_esperada": "resposta certa"}

        with patch.object(MODULO.tk, "Label") as label:
            tela._mostrar_resposta("if_elif_else", exercicio, quadro, feedback, revelacao)
            tela._mostrar_resposta("if_elif_else", exercicio, quadro, feedback, revelacao)

        tela.servico.avaliar.assert_called_once_with(
            "if_elif_else", exercicio, resposta="", resposta_revelada=True
        )
        label.assert_called_once()
        self.assertTrue(revelacao["feita"])
        self.assertIn("já está logo acima", feedback.configure.call_args.kwargs["text"])
        tela._atualizar_lista_aulas.assert_called_once_with("if_elif_else")

    def test_contestacao_vazia_nao_registra_e_contestacao_valida_registra(self):
        tela = Harness()
        feedback = MagicMock()
        exercicio = {"id": "q1"}

        with patch.object(MODULO.simpledialog, "askstring", return_value="   "):
            tela._contestar_questao("if_elif_else", exercicio, feedback)
        tela.servico.registrar_contestacao.assert_not_called()

        with patch.object(MODULO.simpledialog, "askstring", return_value="Enunciado ambíguo"):
            tela._contestar_questao("if_elif_else", exercicio, feedback)
        tela.servico.registrar_contestacao.assert_called_once_with(
            "if_elif_else", exercicio, "Enunciado ambíguo"
        )
        self.assertIn("registrada localmente", feedback.configure.call_args.kwargs["text"])


if __name__ == "__main__":
    unittest.main()
