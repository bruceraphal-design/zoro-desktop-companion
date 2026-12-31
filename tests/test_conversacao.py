"""Testes do contexto e da conversao de mensagens do Zoro."""
import importlib
import unittest

CONVERSA = importlib.import_module("01_sistema.conversacao")


class TestConversacao(unittest.TestCase):
    def test_separa_papeis_do_historico(self):
        mensagens = CONVERSA.montar_mensagens(
            [{"u": "Oi", "z": "Fala."}], "Vamos estudar."
        )
        self.assertEqual(
            [item["role"] for item in mensagens],
            ["system", "user", "assistant", "user"],
        )
        self.assertEqual(mensagens[-1]["content"], "Vamos estudar.")

    def test_ignora_turnos_invalidos(self):
        mensagens = CONVERSA.montar_mensagens(
            [None, "texto", {"u": "", "z": "Resposta"}, {"u": "Pergunta", "z": "Resposta"}],
            "Atual",
        )
        self.assertEqual(len(mensagens), 4)

    def test_limita_quantidade_de_turnos_e_tamanho(self):
        historico = [{"u": "x" * 2000, "z": "y" * 2000} for _ in range(8)]
        mensagens = CONVERSA.montar_mensagens(historico, "z" * 2000, limite_turnos=2, limite_caracteres=100)
        self.assertEqual(len(mensagens), 6)
        self.assertTrue(all(len(item["content"]) <= 1000 for item in mensagens[1:]))

    def test_limite_de_caracteres_zero_nao_envia_historico_inteiro(self):
        mensagens = CONVERSA.montar_mensagens([], "texto", limite_caracteres=0)
        self.assertEqual(mensagens[-1]["content"], "texto")

    def test_mensagem_atual_nao_e_truncada_pelo_limite_do_historico(self):
        mensagens = CONVERSA.montar_mensagens([], "pergunta completa", limite_caracteres=4)
        self.assertEqual(mensagens[-1]["content"], "pergunta completa")

    def test_converte_assistente_para_model_no_gemini(self):
        payload = CONVERSA.para_gemini([
            {"role": "system", "content": "Regras"},
            {"role": "user", "content": "Oi"},
            {"role": "assistant", "content": "Ola"},
        ])
        self.assertEqual(payload["systemInstruction"]["parts"][0]["text"], "Regras")
        self.assertEqual(
            [item["role"] for item in payload["contents"]],
            ["user", "model"],
        )

    def test_separa_emocao_conhecida(self):
        emocao, texto = CONVERSA.separar_emocao("[emocao: surpreso] O que aconteceu?")
        self.assertEqual(emocao, "surpreso")
        self.assertEqual(texto, "O que aconteceu?")

    def test_emocao_desconhecida_usa_padrao(self):
        emocao, texto = CONVERSA.separar_emocao("[emocao: hacker] Resposta")
        self.assertEqual(emocao, "determinado")
        self.assertEqual(texto, "Resposta")

    def test_resposta_sem_etiqueta_permanece_utilizavel(self):
        emocao, texto = CONVERSA.separar_emocao("Resposta sem etiqueta")
        self.assertEqual(emocao, "determinado")
        self.assertEqual(texto, "Resposta sem etiqueta")

    def test_remove_etiquetas_repetidas(self):
        emocao, texto = CONVERSA.separar_emocao("[emocao: feliz] Oi [emocao: bravo]")
        self.assertEqual(emocao, "feliz")
        self.assertEqual(texto, "Oi")


if __name__ == "__main__":
    unittest.main()
