"""Testes da agenda adaptativa inspirada em estabilidade e dificuldade."""
import unittest
from datetime import date
from importlib import import_module

M = import_module("01_sistema.aprendizado.modelo")


class TestRevisaoAdaptativa(unittest.TestCase):
    def evidencia(self, correta, dia, revisao=True):
        return M.EvidenciaAprendizado(
            "topico", f"q{dia}", "habilidade", correta,
            date(2027, 1, dia), f"s{dia}", revisao=revisao
        )

    def test_acerto_no_prazo_preserva_intervalos_base(self):
        progresso = M.ProgressoTopico(
            "topico", estado=M.EstadoTopico.DOMINADO,
            proxima_revisao=date(2027, 1, 3),
            indice_intervalo_revisao=0,
            estabilidade_dias=1.0,
        )
        novo = M.registrar_evidencia(progresso, self.evidencia(True, 3))
        self.assertEqual(novo.proxima_revisao, date(2027, 1, 6))
        self.assertEqual(novo.estabilidade_dias, 3.0)

    def test_acerto_com_atraso_alonga_intervalo(self):
        progresso = M.ProgressoTopico(
            "topico", estado=M.EstadoTopico.DOMINADO,
            proxima_revisao=date(2027, 1, 3),
            indice_intervalo_revisao=0,
            estabilidade_dias=1.0,
        )
        no_prazo = M.registrar_evidencia(progresso, self.evidencia(True, 3))
        atrasado = M.registrar_evidencia(progresso, self.evidencia(True, 17))
        self.assertGreater(
            (atrasado.proxima_revisao - date(2027, 1, 17)).days,
            (no_prazo.proxima_revisao - date(2027, 1, 3)).days,
        )

    def test_intervalo_tem_teto_de_sessenta_dias(self):
        progresso = M.ProgressoTopico(
            "topico", estado=M.EstadoTopico.DOMINADO,
            proxima_revisao=date(2027, 1, 1),
            indice_intervalo_revisao=3,
            estabilidade_dias=60.0,
        )
        novo = M.registrar_evidencia(progresso, self.evidencia(True, 30))
        self.assertLessEqual((novo.proxima_revisao - date(2027, 1, 30)).days, 60)

    def test_erro_encurta_estabilidade_sem_punicao_permanente(self):
        progresso = M.ProgressoTopico(
            "topico", estado=M.EstadoTopico.DOMINADO,
            proxima_revisao=date(2027, 1, 3),
            estabilidade_dias=20.0, dificuldade_revisao=0.4,
        )
        erro = M.registrar_evidencia(progresso, self.evidencia(False, 3))
        self.assertEqual(erro.estado, M.EstadoTopico.PRATICANDO)
        self.assertEqual(erro.estabilidade_dias, 10.0)
        self.assertGreater(erro.dificuldade_revisao, 0.4)

    def test_acerto_de_pratica_reduz_dificuldade_gradualmente(self):
        progresso = M.ProgressoTopico(
            "topico", estado=M.EstadoTopico.PRATICANDO,
            dificuldade_revisao=0.7,
        )
        novo = M.registrar_evidencia(
            progresso,
            M.EvidenciaAprendizado(
                "topico", "q1", "habilidade", True,
                date(2027, 1, 1), "s1"
            )
        )
        self.assertLess(novo.dificuldade_revisao, 0.7)
        self.assertGreater(novo.dificuldade_revisao, 0.3)


if __name__ == "__main__":
    unittest.main()
