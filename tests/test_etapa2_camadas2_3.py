"""Camadas 2 e 3 da reforma da Etapa 2: jornada simples e telas objetivas."""
import importlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = importlib.import_module("01_sistema.aulas_base")


class TestCamada2Jornada(unittest.TestCase):
    def test_texto_jornada_uma_linha_simples(self):
        texto = BASE.texto_jornada(1, 59, "praticando", 0)
        self.assertEqual(texto, "Você está na aula 1 de 59 · praticando · 0 aulas concluídas")
        self.assertNotIn("|", texto)

    def test_titulo_topico_nunca_id_interno(self):
        catalogo = {"if_elif_else": {"titulo": "Decisões com if, elif e else"}}
        self.assertEqual(BASE.titulo_topico(catalogo, "if_elif_else"),
                         "Decisões com if, elif e else")
        self.assertNotIn("_", BASE.titulo_topico({}, "while_true_break"))

    def test_feedback_certo_quase_errado_com_forma_correta(self):
        self.assertIn("Certo", BASE.mensagem_feedback("correta", "saida", "Boa."))
        quase = BASE.mensagem_feedback("quase", "saida")
        self.assertIn("Quase", quase)
        self.assertIn("Oi Zoro", quase)
        errado = BASE.mensagem_feedback("errada", "saida")
        self.assertIn("Ainda não", errado)
        self.assertIn("sem aspas", errado)
        self.assertIn("linha por linha", BASE.mensagem_feedback("errada", "codigo"))


class TestCamada3Telas(unittest.TestCase):
    def _texto(self, relativo):
        return (ROOT / relativo).read_text(encoding="utf-8")

    def test_lateral_sem_empilhamento_e_estado_em_portugues(self):
        montagem = self._texto("01_sistema/aulas_montagem.py")
        self.assertIn("PENSANDO", montagem)
        self.assertNotIn('text="THINK"', montagem)
        self.assertNotIn("Aula separada do balão", montagem)
        self.assertIn("Treino misto", montagem)

    def test_titulos_de_janela_sem_id_interno(self):
        for relativo in ("01_sistema/aulas_recursos.py", "01_sistema/aulas_sessoes.py"):
            texto = self._texto(relativo)
            self.assertNotIn("title(f\"Zoro | Referência rápida: {topico_id}\")", texto)
            self.assertNotIn("title(f\"Zoro | Diagnóstico: {topico_id}\")", texto)

    def test_progresso_com_titulos_claros(self):
        progresso = self._texto("01_sistema/aulas_progresso.py")
        for titulo in ("Onde você está", "Sua próxima aula", "Todas as aulas"):
            self.assertIn(titulo, progresso)


if __name__ == "__main__":
    unittest.main()
