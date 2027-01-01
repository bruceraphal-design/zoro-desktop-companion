"""Contratos entre interface, serviço central, agentes e catálogo."""
import importlib
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVICO = importlib.import_module("01_sistema.aprendizado.servico").ServicoAprendizado
BASE_AGENTES = importlib.import_module("01_sistema.agentes.base")
AULAS = importlib.import_module("01_sistema.aulas")


class TestContratosEtapa2(unittest.TestCase):
    def test_interface_so_chama_metodos_existentes_na_fachada(self):
        arquivos = (
            "01_sistema/aulas.py",
            "01_sistema/aulas_exercicio.py",
            "01_sistema/aulas_recursos.py",
            "01_sistema/aulas_sessoes.py",
            "01_sistema/aulas_progresso.py",
        )
        chamadas = set()
        for relativo in arquivos:
            texto = (ROOT / relativo).read_text(encoding="utf-8")
            chamadas.update(re.findall(r"self\.servico\.([A-Za-z_]\w*)\s*\(", texto))
        metodos = {
            nome for nome in dir(SERVICO)
            if callable(getattr(SERVICO, nome, None)) and not nome.startswith("__")
        }
        self.assertTrue(chamadas)
        self.assertEqual(sorted(chamadas - metodos), [])

    def test_aplicacao_conecta_servico_central_aos_agentes(self):
        aplicacao = (ROOT / "01_sistema" / "aplicacao.py").read_text(encoding="utf-8")
        professor = (
            ROOT / "01_sistema" / "agentes" / "agente2_professor" / "agente2.py"
        ).read_text(encoding="utf-8")
        memoria = (
            ROOT / "01_sistema" / "agentes" / "agente4_memoria" / "agente4.py"
        ).read_text(encoding="utf-8")
        self.assertIn("ServicoAprendizado(", aplicacao)
        self.assertIn("configurar_servico_aprendizado(SERVICO_APRENDIZADO)", aplicacao)
        self.assertIn("contexto_aprendizado", professor)
        self.assertIn("contexto_aprendizado", memoria)

    def test_contexto_dos_agentes_le_do_servico_configurado(self):
        original = BASE_AGENTES._SERVICO_APRENDIZADO

        class ServicoFalso:
            def resumo(self):
                return {
                    "nivel": 3, "dominados": 4, "total_topicos": 59,
                    "revisoes": ("if_elif_else",),
                    "proximos": ("for",),
                    "dificuldades": (("while", ("contador",)),),
                }

        try:
            BASE_AGENTES.configurar_servico_aprendizado(ServicoFalso())
            contexto = BASE_AGENTES.contexto_aprendizado()
            self.assertIn("Nivel demonstrado: 3", contexto)
            self.assertIn("if_elif_else", contexto)
            self.assertIn("while (contador)", contexto)
        finally:
            BASE_AGENTES.configurar_servico_aprendizado(original)

    def test_agentes_leem_catalogo_e_erros_pelo_servico(self):
        catalogo = {"if_elif_else": {"assunto": "if/elif/else"}}

        class ServicoFalso:
            def __init__(self):
                self.catalogo = catalogo

            def nivel_atual(self):
                return 4

            def topico_liberado(self, topico_id):
                return topico_id == "if_elif_else"

            def buscar_erro_python(self, termo):
                return {"nome": "NameError", "significado": "nome nao definido"}

        original = BASE_AGENTES._SERVICO_APRENDIZADO
        try:
            BASE_AGENTES.configurar_servico_aprendizado(ServicoFalso())
            self.assertEqual(BASE_AGENTES.carregar_comandos(), catalogo)
            self.assertEqual(BASE_AGENTES.nivel_atual(), 4)
            self.assertTrue(BASE_AGENTES.pode_mostrar(catalogo["if_elif_else"]))
            self.assertEqual(
                BASE_AGENTES.consultar_erro_python("NameError")["nome"], "NameError"
            )
        finally:
            BASE_AGENTES.configurar_servico_aprendizado(original)

    def test_sem_servico_agente_nao_le_catalogo_nem_libera_topico(self):
        original = BASE_AGENTES._SERVICO_APRENDIZADO
        try:
            BASE_AGENTES.configurar_servico_aprendizado(None)
            self.assertEqual(BASE_AGENTES.carregar_comandos(), {})
            self.assertEqual(BASE_AGENTES.buscar_comando("if"), (None, None))
            self.assertFalse(BASE_AGENTES.pode_mostrar({"nivel": 5}, nivel=5))
            self.assertIsNone(BASE_AGENTES.consultar_erro_python("NameError"))
        finally:
            BASE_AGENTES.configurar_servico_aprendizado(original)

    def test_servico_central_consulta_taxonomia_de_erros(self):
        with tempfile.TemporaryDirectory() as pasta:
            servico = SERVICO(
                ROOT / "02_estudo" / "manual_python" / "comandos.json",
                Path(pasta) / "progresso.json",
            )
            erro = servico.buscar_erro_python("NameError")
            self.assertEqual(erro["nome"], "Nome não definido")

    def test_catalogo_e_esquema_tem_ids_pre_requisitos_e_tipos_coerentes(self):
        caminho = ROOT / "02_estudo" / "manual_python" / "comandos.json"
        catalogo = json.loads(caminho.read_text(encoding="utf-8"))
        ids = set(catalogo)
        self.assertEqual(len(ids), 59)
        todos_exercicios = set()
        for topico_id, topico in catalogo.items():
            self.assertTrue(topico.get("assunto"), topico_id)
            self.assertIsInstance(topico.get("nivel"), int)
            self.assertTrue(set(topico.get("pre_requisitos", ())).issubset(ids), topico_id)
            exercicios = topico.get("exercicios", [])
            independentes = 0
            for exercicio in exercicios:
                exercicio_id = exercicio["id"]
                self.assertNotIn(exercicio_id, todos_exercicios)
                todos_exercicios.add(exercicio_id)
                self.assertIn(exercicio.get("tipo_exercicio"), {"conceito", "pratica"})
                if exercicio.get("tipo_resposta") in {"texto", "numero", "codigo", "saida"}:
                    independentes += 1
                if exercicio.get("tipo_resposta") == "codigo":
                    self.assertTrue(exercicio.get("stub", "").strip(), exercicio_id)
            self.assertGreaterEqual(independentes, 3, topico_id)
        self.assertEqual(len(todos_exercicios), 245)

    def test_facade_de_aulas_preserva_api_publica(self):
        self.assertTrue(callable(AULAS.JanelaAulas))
        self.assertTrue(callable(AULAS.explicar_linha))
        self.assertTrue(callable(AULAS.simular_saida))
        self.assertTrue(callable(AULAS.exercicio_para))


if __name__ == "__main__":
    unittest.main()
