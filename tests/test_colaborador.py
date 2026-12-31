"""Testes do Agente Colaborador sem chamadas reais de API."""
import importlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SERVICO = importlib.import_module("01_sistema.agentes.colaborador.servico")


class TestAgenteColaborador(unittest.TestCase):
    def setUp(self):
        self.config = {
            "openai_model": "teste-openai",
            "anthropic_model": "teste-claude",
            "max_output_tokens": 300,
            "timeout_seconds": 10,
            "cross_review": True,
        }
        self.temp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.temp.name)
        self.pasta_historico = self.raiz / "historico"

    def tearDown(self):
        self.temp.cleanup()

    def test_rejeita_arquivo_fora_do_projeto(self):
        with tempfile.TemporaryDirectory() as pasta_externa:
            fora = Path(pasta_externa) / "fora.py"
            fora.write_text("print('nao enviar')", encoding="utf-8")
            with self.assertRaises(SERVICO.ColaboradorError):
                SERVICO.carregar_arquivos_contexto([fora], raiz=self.raiz)

    def test_rejeita_arquivo_com_nome_protegido(self):
        protegido = self.raiz / "chaves_locais.json"
        protegido.write_text("{}", encoding="utf-8")
        with self.assertRaises(SERVICO.ColaboradorError):
            SERVICO.carregar_arquivos_contexto(["chaves_locais.json"], raiz=self.raiz)

    def test_bloqueia_conteudo_com_padrao_de_chave(self):
        arquivo = self.raiz / "exemplo.py"
        arquivo.write_text('token = "sk-123456789012345678901234567890"', encoding="utf-8")
        with self.assertRaises(SERVICO.ColaboradorError):
            SERVICO.carregar_arquivos_contexto(["exemplo.py"], raiz=self.raiz)

    def test_duas_analises_e_duas_revisoes(self):
        codigo = self.raiz / "exemplo.py"
        codigo.write_text("total = 10\n", encoding="utf-8")
        with patch.object(SERVICO, "_chamar_openai", side_effect=["analise GPT", "revisao GPT"]) as gpt, \
             patch.object(SERVICO, "_chamar_claude", side_effect=["analise Claude", "revisao Claude"]) as claude:
            resultado = SERVICO.executar_colaboracao(
                "Revise este exemplo.", ["exemplo.py"], self.config,
                raiz=self.raiz, pasta_historico=self.pasta_historico,
            )
        self.assertEqual(gpt.call_count, 2)
        self.assertEqual(claude.call_count, 2)
        self.assertEqual(resultado["openai"], "analise GPT")
        self.assertEqual(resultado["claude"], "analise Claude")
        self.assertEqual(resultado["revisao_openai"], "revisao GPT")
        self.assertEqual(resultado["revisao_claude"], "revisao Claude")
        historico = self.pasta_historico / "historico.json"
        self.assertTrue(historico.is_file())

    def test_revisao_pode_ser_desativada(self):
        config = dict(self.config, cross_review=False)
        with patch.object(SERVICO, "_chamar_openai", return_value="GPT") as gpt, \
             patch.object(SERVICO, "_chamar_claude", return_value="Claude") as claude:
            resultado = SERVICO.executar_colaboracao(
                "Analise.", configuracao=config,
                raiz=self.raiz, pasta_historico=self.pasta_historico,
            )
        self.assertEqual(gpt.call_count, 1)
        self.assertEqual(claude.call_count, 1)
        self.assertNotIn("revisao_openai", resultado)

    def test_tarefa_vazia_e_rejeitada(self):
        with self.assertRaises(SERVICO.ColaboradorError):
            SERVICO.executar_colaboracao("", configuracao=self.config, raiz=self.raiz)

    def test_bloqueia_segredo_no_texto_da_tarefa(self):
        with self.assertRaises(SERVICO.ColaboradorError):
            SERVICO.executar_colaboracao(
                'Use esta chave sk-123456789012345678901234567890',
                configuracao=self.config, raiz=self.raiz,
            )

    def test_relatorio_mostra_ambas_as_analises(self):
        texto = SERVICO.formatar_relatorio({
            "id": "teste",
            "criado_em": "agora",
            "arquivos": [],
            "openai": "Ponto A",
            "claude": "Ponto B",
            "erros": {},
        })
        self.assertIn("Ponto A", texto)
        self.assertIn("Ponto B", texto)


if __name__ == "__main__":
    unittest.main()
