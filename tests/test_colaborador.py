"""Testes do Agente Colaborador com GitHub CLI simulado; sem rede real."""
import importlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SERVICO = importlib.import_module("01_sistema.agentes.colaborador.servico")


class TestAgenteColaborador(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.temp.name)
        (self.raiz / "src").mkdir()
        (self.raiz / "src" / "exemplo.py").write_text(
            "total = 10\n", encoding="utf-8"
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_rejeita_arquivo_fora_do_projeto(self):
        with tempfile.TemporaryDirectory() as externo:
            fora = Path(externo) / "fora.py"
            fora.write_text("print('fora')", encoding="utf-8")
            with self.assertRaises(SERVICO.ColaboradorError):
                SERVICO.validar_arquivos_contexto([fora], raiz=self.raiz)

    def test_rejeita_arquivo_protegido(self):
        protegido = self.raiz / "chaves_locais.json"
        protegido.write_text("{}", encoding="utf-8")
        with self.assertRaises(SERVICO.ColaboradorError):
            SERVICO.validar_arquivos_contexto(
                ["chaves_locais.json"], raiz=self.raiz
            )

    def test_rejeita_pasta_protegida(self):
        pasta = self.raiz / "backup"
        pasta.mkdir()
        (pasta / "codigo.py").write_text("x = 1", encoding="utf-8")
        with self.assertRaises(SERVICO.ColaboradorError):
            SERVICO.validar_arquivos_contexto(
                ["backup/codigo.py"], raiz=self.raiz
            )

    def test_rejeita_extensao_nao_permitida(self):
        arquivo = self.raiz / "imagem.png"
        arquivo.write_bytes(b"imagem")
        with self.assertRaises(SERVICO.ColaboradorError):
            SERVICO.validar_arquivos_contexto(["imagem.png"], raiz=self.raiz)

    def test_cria_issue_com_caminho_sem_enviar_conteudo(self):
        with patch.object(
            SERVICO, "_executar_gh",
            return_value="https://github.com/bruceraphal-design/zoro-desktop-companion/issues/42",
        ) as executar:
            resultado = SERVICO.criar_tarefa(
                "Revise o modulo.", ["src/exemplo.py"], raiz=self.raiz
            )
        self.assertEqual(resultado["number"], 42)
        argumentos = executar.call_args.args[0]
        self.assertEqual(argumentos[:3], ["issue", "create", "--repo"])
        self.assertIn("src/exemplo.py", resultado["body"])
        self.assertNotIn("total = 10", resultado["body"])

    def test_tarefa_vazia_e_rejeitada(self):
        with self.assertRaises(SERVICO.ColaboradorError):
            SERVICO.criar_tarefa("", raiz=self.raiz)

    def test_bloqueia_segredo_no_texto_da_tarefa(self):
        with self.assertRaises(SERVICO.ColaboradorError):
            SERVICO.criar_tarefa(
                "Use esta chave sk-123456789012345678901234567890",
                raiz=self.raiz,
            )

    def test_lista_filtra_apenas_issues_do_agente(self):
        dados = [
            {"number": 1, "title": "[Zoro Colaboracao] Revisar"},
            {"number": 2, "title": "Issue comum"},
        ]
        with patch.object(SERVICO, "_executar_gh", return_value=json.dumps(dados)):
            resultado = SERVICO.listar_tarefas()
        self.assertEqual([item["number"] for item in resultado], [1])

    def test_relatorio_separa_respostas_pelos_marcadores(self):
        issue = {
            "number": 7,
            "title": "[Zoro Colaboracao] Teste",
            "url": "https://github.com/exemplo/repo/issues/7",
            "body": "Pedido original",
            "comments": [
                {"body": "<!-- ZORO:CHATGPT -->Analise GPT"},
                {"body": "<!-- ZORO:CLAUDE -->Analise Claude"},
                {"body": "<!-- ZORO:REVISAO_CHATGPT -->Revisao GPT"},
                {"body": "Comentario sem marcador"},
            ],
        }
        with patch.object(SERVICO, "_executar_gh", return_value=json.dumps(issue)):
            resultado = SERVICO.carregar_relatorio(7)
        self.assertEqual(resultado["chatgpt"], "Analise GPT")
        self.assertEqual(resultado["claude"], "Analise Claude")
        self.assertEqual(resultado["revisao_chatgpt"], "Revisao GPT")
        self.assertIsNone(resultado["revisao_claude"])
        self.assertEqual(resultado["comentarios_sem_marcador"], 1)

    def test_rejeita_issue_que_nao_e_do_agente(self):
        issue = {"number": 3, "title": "Issue comum", "comments": []}
        with patch.object(SERVICO, "_executar_gh", return_value=json.dumps(issue)):
            with self.assertRaises(SERVICO.ColaboradorError):
                SERVICO.carregar_relatorio(3)

    def test_relatorio_informa_respostas_ausentes(self):
        texto = SERVICO.formatar_relatorio({
            "number": 8,
            "title": "[Zoro Colaboracao] Exemplo",
            "pedido": "Analisar.",
            "chatgpt": "Resposta A",
            "claude": None,
            "revisao_chatgpt": None,
            "revisao_claude": None,
        })
        self.assertIn("Resposta A", texto)
        self.assertIn("Aguardando esta resposta.", texto)


if __name__ == "__main__":
    unittest.main()
