"""Testes da integracao de movimento independente do FPS."""
import unittest

from physics_math import integrar_gravidade, integrar_velocidade_alvo


class TestPhysicsMath(unittest.TestCase):
    def test_gravidade_e_consistente_em_passos_divididos(self):
        uma_etapa = integrar_gravidade(0.0, -620.0, 1450.0, 0.1)
        posicao, velocidade = 0.0, -620.0
        for _ in range(5):
            posicao, velocidade = integrar_gravidade(
                posicao, velocidade, 1450.0, 0.02
            )

        self.assertAlmostEqual(uma_etapa[0], posicao, places=9)
        self.assertAlmostEqual(uma_etapa[1], velocidade, places=9)

    def test_aceleracao_horizontal_e_consistente_em_passos_divididos(self):
        deslocamento, velocidade = integrar_velocidade_alvo(
            0.0, 190.0, 8.0, 0.1
        )
        deslocamento_total = 0.0
        velocidade_dividida = 0.0
        for _ in range(5):
            passo, velocidade_dividida = integrar_velocidade_alvo(
                velocidade_dividida, 190.0, 8.0, 0.02
            )
            deslocamento_total += passo

        self.assertAlmostEqual(deslocamento, deslocamento_total, places=9)
        self.assertAlmostEqual(velocidade, velocidade_dividida, places=9)

    def test_pulo_atinge_pico_e_retorna_ao_chao_sem_erro_de_integracao(self):
        posicao, velocidade = 0.0, -620.0
        tempo = 0.0
        while tempo < 0.86:
            passo = min(0.01, 0.86 - tempo)
            posicao, velocidade = integrar_gravidade(
                posicao, velocidade, 1450.0, passo
            )
            tempo += passo

        self.assertGreater(posicao, -133.0)
        self.assertLess(posicao, 1.0)
        self.assertGreater(velocidade, 0.0)

    def test_troca_de_direcao_horizontal_e_gradual(self):
        _, velocidade = integrar_velocidade_alvo(-190.0, 190.0, 8.0, 0.02)
        self.assertLess(velocidade, 0.0)
        _, velocidade = integrar_velocidade_alvo(velocidade, 190.0, 8.0, 0.02)
        self.assertGreater(velocidade, -190.0)
        self.assertLess(velocidade, 190.0)

    def test_dt_negativo_nao_retrocede_o_tempo(self):
        self.assertEqual(integrar_gravidade(5.0, 2.0, 10.0, -1.0), (5.0, 2.0))
        self.assertEqual(integrar_velocidade_alvo(5.0, 10.0, 8.0, -1.0), (0.0, 5.0))


if __name__ == "__main__":
    unittest.main()
