"""O professor consulta a taxonomia local de erros da oficina."""
import importlib
import unittest

BASE = importlib.import_module("01_sistema.agentes.base")
PROFESSOR = importlib.import_module("01_sistema.agentes.agente2_professor.agente2")



import tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SERVICO = importlib.import_module("01_sistema.aprendizado.servico").ServicoAprendizado

def _configurar_servico_real(modulo_base):
    pasta = tempfile.TemporaryDirectory()
    servico = SERVICO(ROOT / "02_estudo" / "manual_python" / "comandos.json", Path(pasta.name) / "progresso.json")
    original = modulo_base._SERVICO_APRENDIZADO
    modulo_base.configurar_servico_aprendizado(servico)
    return pasta, original

class TestProfessorOficina(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._pasta, cls._original = _configurar_servico_real(BASE)

    @classmethod
    def tearDownClass(cls):
        BASE.configurar_servico_aprendizado(cls._original)
        cls._pasta.cleanup()

    def test_base_localiza_erro_por_nome_tecnico_e_explicacao(self):
        erro = BASE.consultar_erro_python("Como resolver NameError?")
        self.assertIsNotNone(erro)
        self.assertEqual(erro["nome"], "Nome não definido")
        self.assertTrue(erro["primeiro_passo"])

    def test_professor_responde_com_orientacao_de_depuração(self):
        resposta = PROFESSOR.responder("Estou recebendo ValueError no Python")
        self.assertIn("Valor inválido", resposta)
        self.assertIn("Primeiro passo", resposta)


if __name__ == "__main__":
    unittest.main()
