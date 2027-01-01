"""Contrato de ponta a ponta para os 245 exercícios do catálogo da Etapa 2."""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from importlib import import_module

ROOT = Path(__file__).resolve().parents[1]
AV = import_module("01_sistema.aprendizado.avaliador")
REPO = import_module("01_sistema.aprendizado.repositorio")


class TestCatalogoCompletoDeExercicios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        caminho = ROOT / "02_estudo" / "manual_python" / "comandos.json"
        cls.catalogo = json.loads(caminho.read_text(encoding="utf-8"))
        cls.exercicios = [
            (topico_id, exercicio)
            for topico_id, topico in cls.catalogo.items()
            for exercicio in topico.get("exercicios", ())
        ]

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repositorio = REPO.RepositorioAprendizado(
            Path(self.temp.name) / "progresso.json"
        )

    def tearDown(self):
        self.temp.cleanup()

    def avaliar(self, topico_id, exercicio, resposta, sessao, **opcoes):
        return AV.avaliar_tentativa(
            self.repositorio,
            topico_id,
            exercicio,
            resposta,
            sessao,
            date(2027, 1, 1),
            tipo_resposta=exercicio.get("tipo_resposta", "texto"),
            **opcoes,
        )

    def test_catalogo_inteiro_aceita_gabarito_e_recusa_resposta_errada(self):
        for indice, (topico_id, exercicio) in enumerate(self.exercicios):
            with self.subTest(topico=topico_id, exercicio=exercicio["id"]):
                tipo = exercicio.get("tipo_resposta", "texto")
                if tipo == "guiada":
                    resultado = self.avaliar(
                        topico_id, exercicio, "", f"guiada-{indice}",
                        autoavaliacao=True,
                    )
                    self.assertEqual(resultado.status, "guiada")
                    self.assertTrue(resultado.assistida)
                    self.assertFalse(resultado.progresso.evidencias[-1].independente)
                    continue

                gabarito = exercicio.get("resposta_esperada")
                self.assertIsInstance(gabarito, str)
                self.assertTrue(gabarito.strip(), exercicio["id"])

                correta = self.avaliar(
                    topico_id, exercicio, gabarito, f"correta-{indice}"
                )
                self.assertEqual(
                    correta.status, "correta",
                    f"gabarito recusado para {exercicio['id']}: {correta.explicacao}",
                )

                incorreta = self.avaliar(
                    topico_id, exercicio,
                    "__resposta_intencionalmente_incorreta_918273__",
                    f"incorreta-{indice}",
                )
                self.assertNotEqual(
                    incorreta.status, "correta",
                    f"resposta errada aceita para {exercicio['id']}",
                )


if __name__ == "__main__":
    unittest.main()
