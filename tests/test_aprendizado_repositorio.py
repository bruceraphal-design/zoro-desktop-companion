"""Testes do repositorio e da migracao do progresso de aprendizagem."""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from importlib import import_module

REPO = import_module("01_sistema.aprendizado.repositorio")
MODELO = import_module("01_sistema.aprendizado.modelo")


class TestRepositorioAprendizado(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.temp.name)
        self.destino = self.raiz / "progresso_aprendizado.json"

    def tearDown(self):
        self.temp.cleanup()

    def escrever_json(self, nome, dados):
        caminho = self.raiz / nome
        caminho.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        return caminho

    def test_repositorio_ausente_entrega_documento_vazio_sem_criar_arquivo(self):
        repositorio = REPO.RepositorioAprendizado(self.destino)
        documento = repositorio.carregar_documento()
        self.assertEqual(documento["schema_version"], 1)
        self.assertEqual(documento["topicos"], {})
        self.assertFalse(self.destino.exists())

    def test_salvar_e_carregar_progresso_preserva_historico_e_tipos(self):
        repositorio = REPO.RepositorioAprendizado(self.destino)
        evidencia = MODELO.EvidenciaAprendizado(
            topico_id="while",
            questao_id="while_01",
            habilidade_id="condicao",
            correta=True,
            data=date(2027, 1, 2),
            sessao_id="execucao_01",
        )
        progresso = MODELO.ProgressoTopico(
            topico_id="while",
            estado=MODELO.EstadoTopico.PRATICANDO,
            evidencias=(evidencia,),
        )
        repositorio.salvar_progresso(progresso)
        carregado = repositorio.carregar_progresso("while")
        self.assertEqual(carregado, progresso)
        self.assertEqual(
            json.loads(self.destino.read_text(encoding="utf-8"))["schema_version"], 1
        )

    def test_salvar_outro_topico_preserva_registros_existentes(self):
        repositorio = REPO.RepositorioAprendizado(self.destino)
        primeiro = MODELO.ProgressoTopico("if")
        segundo = MODELO.ProgressoTopico("while")
        repositorio.salvar_progresso(primeiro)
        repositorio.salvar_progresso(segundo)
        documento = repositorio.carregar_documento()
        self.assertEqual(set(documento["topicos"]), {"if", "while"})

    def test_migracao_mapeia_estados_e_preserva_dados_legados_sem_alterar_fontes(self):
        legado_aulas = {
            "ultima_aula": "while",
            "aulas": {
                "if": {"aberta": True, "concluida": False, "tentativas": 3, "acertos": 2},
                "while": {"aberta": True, "concluida": True, "tentativas": 7, "acertos": 6},
                "for": {"aberta": False, "concluida": False, "tentativas": 0, "acertos": 0},
            },
        }
        legado_memoria = {"nivel": 3}
        legado_observador = {"while": {"vezes": 4, "onde_travou": "condicao"}}
        aulas = self.escrever_json("progresso_aulas.json", legado_aulas)
        memoria = self.escrever_json("memoria.json", legado_memoria)
        observador = self.escrever_json("observador.json", legado_observador)
        originais = [p.read_bytes() for p in (aulas, memoria, observador)]

        documento = REPO.migrar_dados_legados(
            self.destino, aulas, memoria, observador,
            data_migracao="2027-01-03T12:00:00",
        )

        self.assertEqual(documento["topicos"]["if"]["estado"], "estudando")
        self.assertEqual(documento["topicos"]["while"]["estado"], "estudado")
        self.assertEqual(documento["topicos"]["for"]["estado"], "nao_iniciado")
        self.assertNotEqual(documento["topicos"]["while"]["estado"], "dominado")
        self.assertEqual(documento["legado"]["progresso_aulas"], legado_aulas)
        self.assertEqual(documento["legado"]["memoria"], legado_memoria)
        self.assertEqual(documento["legado"]["observador"], legado_observador)
        self.assertEqual(documento["migracao"]["data"], "2027-01-03T12:00:00")
        self.assertEqual([p.read_bytes() for p in (aulas, memoria, observador)], originais)

    def test_migracao_e_idempotente_e_nao_sobrescreve_destino_valido(self):
        aulas = self.escrever_json(
            "progresso_aulas.json",
            {"aulas": {"if": {"aberta": True, "concluida": False}}},
        )
        primeira = REPO.migrar_dados_legados(
            self.destino, aulas, data_migracao="2027-01-03"
        )
        aulas.write_text(
            json.dumps({"aulas": {"while": {"concluida": True}}}),
            encoding="utf-8",
        )
        segunda = REPO.migrar_dados_legados(
            self.destino, aulas, data_migracao="2027-02-03"
        )
        self.assertEqual(segunda, primeira)
        self.assertEqual(set(segunda["topicos"]), {"if"})

    def test_migracao_com_legado_corrompido_aborta_sem_alterar_origem_ou_destino(self):
        aulas = self.raiz / "progresso_aulas.json"
        aulas.write_text("{invalido", encoding="utf-8")
        original = aulas.read_bytes()
        with self.assertRaises(REPO.DadosAprendizadoInvalidos):
            REPO.migrar_dados_legados(self.destino, aulas)
        self.assertFalse(self.destino.exists())
        self.assertEqual(aulas.read_bytes(), original)

    def test_destino_corrompido_nunca_e_substituido_por_legado(self):
        self.destino.write_text("{invalido", encoding="utf-8")
        original = self.destino.read_bytes()
        aulas = self.escrever_json(
            "progresso_aulas.json", {"aulas": {"if": {"concluida": True}}}
        )
        with self.assertRaises(REPO.DadosAprendizadoInvalidos):
            REPO.migrar_dados_legados(self.destino, aulas)
        self.assertEqual(self.destino.read_bytes(), original)

    def test_arquivo_legado_com_formato_json_incorreto_aborta_migracao(self):
        aulas = self.raiz / "progresso_aulas.json"
        aulas.write_text("[1, 2]", encoding="utf-8")
        with self.assertRaises(REPO.DadosAprendizadoInvalidos):
            REPO.migrar_dados_legados(self.destino, aulas)
        self.assertFalse(self.destino.exists())

    def test_origens_lidas_registram_apenas_nome_sem_caminho_pessoal(self):
        aulas = self.escrever_json(
            "progresso_aulas.json",
            {"aulas": {"if": {"aberta": True}}},
        )
        documento = REPO.migrar_dados_legados(
            self.destino, aulas, data_migracao="2027-01-03"
        )
        origem = documento["migracao"]["origens"]["progresso_aulas"]["arquivo"]
        self.assertEqual(origem, "progresso_aulas.json")
        self.assertNotIn(str(self.raiz), origem)

    def test_fontes_ausentes_sao_registradas_sem_criar_arquivos(self):
        documento = REPO.migrar_dados_legados(
            self.destino,
            self.raiz / "ausente_aulas.json",
            self.raiz / "ausente_memoria.json",
            self.raiz / "ausente_observador.json",
            data_migracao="2027-01-03",
        )
        estados = documento["migracao"]["origens"]
        self.assertTrue(all(item["estado"] == "ausente" for item in estados.values()))
        self.assertEqual(documento["topicos"], {})
        self.assertFalse((self.raiz / "ausente_aulas.json").exists())

    def test_documento_com_versao_ou_estrutura_invalida_e_rejeitado(self):
        with self.assertRaises(REPO.DadosAprendizadoInvalidos):
            REPO.validar_documento({"schema_version": True, "topicos": {}, "legado": {}})
        with self.assertRaises(REPO.DadosAprendizadoInvalidos):
            REPO.validar_documento({"schema_version": 1, "topicos": [], "legado": {}})


    def test_migracao_nao_interpreta_texto_false_como_booleano_verdadeiro(self):
        aulas = self.escrever_json(
            "progresso_aulas.json",
            {"aulas": {"if": {"aberta": "false", "concluida": "false"}}},
        )
        documento = REPO.migrar_dados_legados(
            self.destino, aulas, data_migracao="2027-01-03"
        )
        self.assertEqual(documento["topicos"]["if"]["estado"], "nao_iniciado")

    def test_documento_com_evidencia_invalida_e_rejeitado(self):
        documento = REPO.documento_vazio()
        documento["topicos"]["if"] = {
            "estado": "praticando",
            "inicio_ciclo_dominio": 0,
            "evidencias": [{"correta": "sim"}],
        }
        with self.assertRaises(REPO.DadosAprendizadoInvalidos):
            REPO.validar_documento(documento)


if __name__ == "__main__":
    unittest.main()
