"""Testes da validacao compartilhada de chaves de provedores."""
import importlib
import unittest


chave_valida = importlib.import_module("01_sistema.validacao").chave_valida


class TestValidacaoChave(unittest.TestCase):
    def test_aceita_chave_preenchida(self):
        self.assertTrue(chave_valida("sk-chave-real"))

    def test_rejeita_chave_vazia_ou_placeholder(self):
        self.assertFalse(chave_valida(""))
        self.assertFalse(chave_valida(None))
        self.assertFalse(chave_valida("COLA_SUA_CHAVE_AQUI"))


if __name__ == "__main__":
    unittest.main()
