"""Testes de integração do ponto de entrada e do ciclo de vida."""
import importlib
import unittest

aplicacao = importlib.import_module("01_sistema.aplicacao")


class TestCicloDeVidaAplicacao(unittest.TestCase):
    def test_main_limpa_recursos_quando_inicializacao_falha(self):
        chamadas = []
        executar_original = aplicacao._executar

        def inicializacao_parcial(ciclo, encerrar):
            ciclo.registrar_limpeza(lambda: chamadas.append("limpeza"))
            raise RuntimeError("falha de inicializacao")

        aplicacao._executar = inicializacao_parcial
        try:
            with self.assertRaisesRegex(RuntimeError, "falha de inicializacao"):
                aplicacao.main()
        finally:
            aplicacao._executar = executar_original

        self.assertEqual(chamadas, ["limpeza"])


if __name__ == "__main__":
    unittest.main()
