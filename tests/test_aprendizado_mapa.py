"""Testes da projeção do mapa da trilha."""
import unittest
from datetime import date
from types import SimpleNamespace
from importlib import import_module

M = import_module("01_sistema.aprendizado.modelo")
MAPA = import_module("01_sistema.aprendizado.mapa")


class TestMapaTrilha(unittest.TestCase):
    def test_mostra_estado_e_motivo_de_bloqueio(self):
        catalogo = {
            "base": {"assunto": "Base", "nivel": 1, "pre_requisitos": []},
            "avancado": {"assunto": "Avançado", "nivel": 2, "pre_requisitos": ["base"]},
        }
        recomendacao = SimpleNamespace(proximos_topicos=("base",), topicos_revisao=())
        nos = MAPA.montar_mapa_trilha(catalogo, {}, recomendacao, date(2027, 1, 1))
        self.assertEqual(nos[0]["estado"], "proximo")
        self.assertEqual(nos[1]["estado"], "bloqueado")
        self.assertIn("Base", nos[1]["motivo"])
        self.assertNotIn("base", nos[1]["motivo"])

    def test_exibe_no_futuro_sem_antecipar_conteudo(self):
        nos = MAPA.montar_mapa_trilha(
            {"base": {"nivel": 1, "pre_requisitos": []}}, {},
            SimpleNamespace(proximos_topicos=("base",), topicos_revisao=()),
            date(2027, 1, 1),
        )
        futuros = [item for item in nos if item["estado"] == "futuro"]
        self.assertEqual([item["id"] for item in futuros],
                         ["futuro_html", "futuro_css", "futuro_javascript"])
        self.assertTrue(all(not item["liberado"] for item in futuros))

    def test_topico_dominado_e_revisao_vencida_sao_distintos(self):
        catalogo = {
            "dominado": {"nivel": 1, "pre_requisitos": []},
            "revisar": {"nivel": 1, "pre_requisitos": []},
        }
        progressos = {
            "dominado": M.ProgressoTopico("dominado", estado=M.EstadoTopico.DOMINADO),
            "revisar": M.ProgressoTopico(
                "revisar", estado=M.EstadoTopico.DOMINADO,
                proxima_revisao=date(2026, 12, 31)
            ),
        }
        nos = MAPA.montar_mapa_trilha(
            catalogo, progressos,
            SimpleNamespace(proximos_topicos=(), topicos_revisao=("revisar",)),
            date(2027, 1, 1),
        )
        self.assertEqual(nos[0]["estado"], "dominado")
        self.assertEqual(nos[1]["estado"], "revisao_vencida")


if __name__ == "__main__":
    unittest.main()
