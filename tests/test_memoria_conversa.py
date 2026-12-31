"""Testes dos controles de memoria de conversa."""
import importlib
import unittest

MEMORIA = importlib.import_module("01_sistema.memoria_conversa")


class TestMemoriaConversa(unittest.TestCase):
    def test_confirmacao_tem_validade_limitada(self):
        prazo = MEMORIA.prazo_confirmacao(100, 30)
        self.assertEqual(prazo, 130)
        self.assertTrue(MEMORIA.confirmacao_valida(prazo, 129))
        self.assertFalse(MEMORIA.confirmacao_valida(prazo, 131))

    def test_prazo_invalido_nao_autoriza(self):
        self.assertFalse(MEMORIA.confirmacao_valida(0, 10))
        self.assertFalse(MEMORIA.confirmacao_valida(None, 10))
        self.assertFalse(MEMORIA.confirmacao_valida("invalido", 10))

    def test_conta_apenas_interacoes_validas(self):
        historico = [
            {"u": "Oi", "z": "Ola"},
            {"u": "", "z": "Sem pergunta"},
            {"u": "Sem resposta", "z": " "},
            None,
            "texto",
        ]
        self.assertEqual(MEMORIA.contar_interacoes(historico), 1)

    def test_historico_invalido_retorna_zero(self):
        self.assertEqual(MEMORIA.contar_interacoes(None), 0)
        self.assertEqual(MEMORIA.contar_interacoes({}), 0)


if __name__ == "__main__":
    unittest.main()
