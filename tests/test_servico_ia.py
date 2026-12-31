"""Testes isolados do servico de provedores externos de IA."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from importlib import import_module


SERVICO = import_module("01_sistema.servico_ia")
ROOT = Path(__file__).resolve().parents[1]


class ErroHTTPFake(Exception):
    pass


class RespostaFake:
    def __init__(self, dados):
        self.dados = dados

    def raise_for_status(self):
        return None

    def json(self):
        return self.dados


class RequestsFake:
    RequestException = ErroHTTPFake

    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.chamadas = []

    def post(self, url, **kwargs):
        self.chamadas.append((url, kwargs))
        resposta = self.respostas.pop(0)
        if isinstance(resposta, Exception):
            raise resposta
        return resposta


class ConversaFake:
    def __init__(self):
        self.historico_recebido = None

    def montar_mensagens(self, historico, texto):
        self.historico_recebido = historico
        return [{"role": "user", "content": texto}]

    def para_gemini(self, mensagens):
        return {"payload": mensagens}


class TestServicoIA(unittest.TestCase):
    def test_chave_placeholder_nao_e_considerada_valida(self):
        self.assertFalse(SERVICO.chave_valida(""))
        self.assertFalse(SERVICO.chave_valida("COLA_SUA_CHAVE"))
        self.assertTrue(SERVICO.chave_valida("chave-real"))

    def test_sem_chave_nao_importa_cliente_http_nem_faz_rede(self):
        cliente = RequestsFake([])
        controlador = SERVICO.AIController(
            {"GROQ": "COLA_GROQ"},
            requests_module=cliente,
        )

        self.assertIsNone(controlador.perguntar("Oi"))
        self.assertEqual(cliente.chamadas, [])

    def test_groq_usa_historico_e_retorna_resposta_limpa(self):
        cliente = RequestsFake([
            RespostaFake({
                "choices": [{"message": {"content": "  Olá, aluno!  "}}],
            })
        ])
        conversa = ConversaFake()
        historico = [{"u": "Oi", "z": "Olá"}]
        controlador = SERVICO.AIController(
            {"GROQ": "chave-groq"},
            conversa=conversa,
            obter_historico=lambda: historico,
            requests_module=cliente,
        )

        resposta = controlador.perguntar("Vamos estudar?")

        self.assertEqual(resposta, "Olá, aluno!")
        self.assertEqual(conversa.historico_recebido, historico)
        url, argumentos = cliente.chamadas[0]
        self.assertEqual(url, "https://api.groq.com/openai/v1/chat/completions")
        self.assertEqual(argumentos["headers"]["Authorization"], "Bearer chave-groq")
        self.assertEqual(argumentos["timeout"], 25)
        self.assertEqual(
            argumentos["json"]["messages"],
            [{"role": "user", "content": "Vamos estudar?"}],
        )

    def test_falha_groq_tenta_gemini_com_payload_convertido(self):
        cliente = RequestsFake([
            ErroHTTPFake("sem conexao"),
            RespostaFake({
                "candidates": [{
                    "content": {"parts": [{"text": "Resposta Gemini"}]}
                }]
            }),
        ])
        conversa = ConversaFake()
        logs = []
        controlador = SERVICO.AIController(
            {"GROQ": "chave-groq", "GEMINI": "chave-gemini"},
            conversa=conversa,
            requests_module=cliente,
            logger=lambda *args: logs.append(args),
        )

        resposta = controlador.perguntar("Explique while")

        self.assertEqual(resposta, "Resposta Gemini")
        self.assertEqual(len(cliente.chamadas), 2)
        url, argumentos = cliente.chamadas[1]
        self.assertIn("generativelanguage.googleapis.com", url)
        self.assertEqual(argumentos["headers"]["x-goog-api-key"], "chave-gemini")
        self.assertEqual(argumentos["json"], {"payload": [{"role": "user", "content": "Explique while"}]})
        self.assertEqual(logs[0][0], "Erro Groq:")

    def test_falha_nvidia_tenta_cohere(self):
        cliente = RequestsFake([
            ErroHTTPFake("falha Nvidia"),
            RespostaFake({
                "message": {"content": [{"text": "Resposta Cohere"}]}
            }),
        ])
        controlador = SERVICO.AIController(
            {"NVIDIA": "chave-nvidia", "COHERE": "chave-cohere"},
            requests_module=cliente,
            logger=lambda *args: None,
        )

        resposta = controlador.perguntar("Teste")

        self.assertEqual(resposta, "Resposta Cohere")
        self.assertIn("integrate.api.nvidia.com", cliente.chamadas[0][0])
        self.assertEqual(cliente.chamadas[0][1]["timeout"], 30)
        self.assertEqual(cliente.chamadas[1][0], "https://api.cohere.com/v2/chat")
        self.assertEqual(
            cliente.chamadas[1][1]["headers"]["Authorization"],
            "Bearer chave-cohere",
        )

    def test_importacao_nao_carrega_requests_nem_interface(self):
        with tempfile.TemporaryDirectory() as diretorio:
            codigo = (
                "import sys; "
                "from pathlib import Path; "
                "sys.dont_write_bytecode = True; "
                f"sys.path.insert(0, {str(ROOT)!r}); "
                "import importlib; "
                "importlib.import_module('01_sistema.servico_ia'); "
                "assert 'requests' not in sys.modules; "
                "assert 'tkinter' not in sys.modules; "
                "assert list(Path.cwd().iterdir()) == []"
            )
            resultado = subprocess.run(
                [sys.executable, "-c", codigo],
                cwd=diretorio,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(
                resultado.returncode,
                0,
                msg=f"stdout: {resultado.stdout}\\nstderr: {resultado.stderr}",
            )
            self.assertEqual(resultado.stdout, "")
            self.assertEqual(resultado.stderr, "")


if __name__ == "__main__":
    unittest.main()
