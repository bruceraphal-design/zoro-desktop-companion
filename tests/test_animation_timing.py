"""Testes do controle de tempo do renderizador."""
import unittest

from animation_timing import (
    calcular_agendamento_frame,
    intervalo_frame,
    limitar_delta_tempo,
)


class TestAnimationTiming(unittest.TestCase):
    def test_fps_respeita_limites_de_10_a_30(self):
        self.assertAlmostEqual(intervalo_frame(10), 0.1)
        self.assertAlmostEqual(intervalo_frame(60), 1 / 30)
        self.assertAlmostEqual(intervalo_frame(1), 0.1)

    def test_delta_nao_corta_o_tempo_de_configuracoes_lentas(self):
        self.assertAlmostEqual(limitar_delta_tempo(0.08, 0.1), 0.08)
        self.assertAlmostEqual(limitar_delta_tempo(0.08, 1 / 30), 0.05)
        self.assertAlmostEqual(limitar_delta_tempo(0.0001, 1 / 30), 0.001)

    def test_agendamento_compensa_o_tempo_de_desenho(self):
        atraso, prazo = calcular_agendamento_frame(10.0, 10.01, 1 / 30, None)
        self.assertEqual(atraso, 23)
        self.assertAlmostEqual(prazo, 10.0 + 1 / 30)

    def test_agendamento_lento_nao_tenta_recuperar_quadros_em_rajada(self):
        atraso, prazo = calcular_agendamento_frame(10.0, 10.05, 1 / 30, None)
        self.assertEqual(atraso, 33)
        self.assertAlmostEqual(prazo, 10.05 + 1 / 30)


if __name__ == "__main__":
    unittest.main()
