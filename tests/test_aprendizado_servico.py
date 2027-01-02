"""Testes de integracao do servico de aprendizagem com dados temporarios."""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from importlib import import_module

S = import_module("01_sistema.aprendizado.servico").ServicoAprendizado
M = import_module("01_sistema.aprendizado.modelo")
R = import_module("01_sistema.aprendizado.repositorio")


class TestServicoAprendizado(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.temp.name)
        self.catalogo_path = self.raiz / "comandos.json"
        self.progresso_path = self.raiz / "progresso_aprendizado.json"
        self.legado_path = self.raiz / "progresso_aulas.json"
        self.data = [date(2027, 1, 1)]
        self.catalogo = {
            "base": {
                "nivel": 1, "pre_requisitos": [],
                "exercicios": [
                    {"id": "base_01", "habilidade": "condicao", "enunciado": "Q1",
                     "resposta_esperada": "a", "explicacao": "E1", "tipo_resposta": "codigo"},
                    {"id": "base_02", "habilidade": "condicao", "enunciado": "Q2",
                     "resposta_esperada": "b", "explicacao": "E2", "tipo_resposta": "codigo"},
                    {"id": "base_03", "habilidade": "laco", "enunciado": "Q3",
                     "resposta_esperada": "c", "explicacao": "E3", "tipo_resposta": "texto"},
                ],
            },
            "seguinte": {
                "nivel": 2, "pre_requisitos": ["base"],
                "exercicios": [],
            },
        }
        self.catalogo_path.write_text(
            json.dumps(self.catalogo, ensure_ascii=False), encoding="utf-8"
        )
        self.legado_path.write_text(
            json.dumps({"aulas": {"base": {"aberta": True, "concluida": False}}}),
            encoding="utf-8",
        )
        self.legado_original = self.legado_path.read_bytes()
        self.servico = self.criar_servico()

    def tearDown(self):
        self.temp.cleanup()

    def criar_servico(self):
        return S(
            self.catalogo_path,
            self.progresso_path,
            legado_aulas_path=self.legado_path,
            data_provider=lambda: self.data[0],
            session_factory=lambda: "sessao-unica",
        )

    def test_migracao_acontece_na_inicializacao_antes_de_salvar_progresso(self):
        progresso = self.servico.carregar_progresso("base")
        self.assertEqual(progresso.estado, M.EstadoTopico.ESTUDANDO)
        documento = self.servico.repositorio.carregar_documento()
        self.assertEqual(documento["legado"]["progresso_aulas"]["aulas"]["base"]["aberta"], True)
        self.assertEqual(progresso.evidencias, ())
        self.assertTrue(self.progresso_path.exists())
        self.assertTrue(self.legado_path.exists())
        self.assertEqual(self.legado_path.read_bytes(), self.legado_original)

    def test_sessao_unica_e_data_injetada_sao_usadas_em_todas_as_tentativas(self):
        questao = self.catalogo["base"]["exercicios"][0]
        self.servico.avaliar("base", questao, "a")
        evidencia = self.servico.carregar_progresso("base").evidencias[-1]
        self.assertEqual(evidencia.sessao_id, "sessao-unica")
        self.assertEqual(evidencia.data, date(2027, 1, 1))
        self.data[0] = date(2027, 1, 2)
        self.servico.avaliar("base", self.catalogo["base"]["exercicios"][1], "b")
        ultima = self.servico.carregar_progresso("base").evidencias[-1]
        self.assertEqual(ultima.sessao_id, "sessao-unica")
        self.assertEqual(ultima.data, date(2027, 1, 2))

    def test_ciclo_leitura_avaliacao_dominio_e_recomendacao(self):
        self.servico.abrir("base")
        self.servico.concluir_leitura("base")
        questoes = self.catalogo["base"]["exercicios"]
        tentativas = (
            (questoes[0], "a", date(2027, 1, 1)),
            (questoes[1], "b", date(2027, 1, 1)),
            (questoes[2], "c", date(2027, 1, 2)),
            (questoes[0], "a", date(2027, 1, 2)),
            (questoes[1], "z = 9", date(2027, 1, 2)),
        )
        for questao, resposta, data in tentativas:
            self.data[0] = data
            self.servico.avaliar("base", questao, resposta)
        # Exercicio codigo do avaliador nao executa: sem Oficina pratica
        # ainda nao ha dominio, mesmo com aproveitamento suficiente.
        progresso = self.servico.carregar_progresso("base")
        self.assertNotEqual(progresso.estado, M.EstadoTopico.DOMINADO)
        # Duas evidencias de codigo executado de verdade (Oficina) fecham
        # o criterio de dominio.
        for i in range(2):
            progresso = M.registrar_evidencia(progresso, M.EvidenciaAprendizado(
                "base", f"oficina_{i}", "condicao", True, date(2027, 1, 2),
                "sessao-unica", codigo_executado=True))
        self.servico.repositorio.salvar_progresso(progresso)
        progresso = self.servico.carregar_progresso("base")
        self.assertEqual(progresso.estado, M.EstadoTopico.DOMINADO)
        self.assertEqual(self.servico.nivel_atual(), 1)
        self.assertEqual(self.servico.topicos_disponiveis(), ("seguinte",))
        self.assertTrue(self.servico.topico_liberado("seguinte"))

    def test_topico_bloqueado_nao_pode_ser_aberto(self):
        with self.assertRaises(PermissionError):
            self.servico.abrir("seguinte")

    def test_topico_bloqueado_nao_aceita_tentativa(self):
        questao = {
            "id": "seguinte_01", "habilidade": "base", "enunciado": "Q",
            "resposta_esperada": "x", "explicacao": "E", "tipo_resposta": "texto",
        }
        self.catalogo["seguinte"]["exercicios"] = [questao]
        self.catalogo_path.write_text(
            json.dumps(self.catalogo, ensure_ascii=False), encoding="utf-8"
        )
        self.servico = self.criar_servico()
        with self.assertRaises(PermissionError):
            self.servico.avaliar("seguinte", questao, "x")

    def test_topico_bloqueado_nao_pode_ser_marcado_como_estudado(self):
        with self.assertRaises(PermissionError):
            self.servico.concluir_leitura("seguinte")

    def test_gabarito_revelado_registra_evidencia_assistida(self):
        questao = self.catalogo["base"]["exercicios"][0]
        resultado = self.servico.avaliar(
            "base", questao, resposta="", resposta_revelada=True
        )
        self.assertEqual(resultado.status, "assistida")
        self.assertFalse(resultado.progresso.evidencias[-1].independente)

    def test_revelacao_persistida_contamina_retentativa_no_mesmo_dia(self):
        questao = self.catalogo["base"]["exercicios"][0]
        revelacao = self.servico.avaliar(
            "base", questao, resposta="", resposta_revelada=True
        )
        self.assertTrue(revelacao.progresso.evidencias[-1].resposta_revelada)
        outra_sessao = self.criar_servico()
        outra_sessao.sessao_id = "sessao-posterior"
        resultado = outra_sessao.avaliar("base", questao, "a")
        self.assertEqual(resultado.status, "assistida")
        self.assertFalse(resultado.progresso.evidencias[-1].independente)


    def test_questao_com_gabarito_alterado_e_rejeitada(self):
        questao = dict(self.catalogo["base"]["exercicios"][0])
        questao["resposta_esperada"] = "resposta_injetada"
        with self.assertRaises(ValueError):
            self.servico.avaliar("base", questao, "resposta_injetada")

    def test_questao_de_outro_topico_e_rejeitada(self):
        questao = self.catalogo["base"]["exercicios"][0]
        self.servico.repositorio.salvar_progresso(
            M.ProgressoTopico("base", estado=M.EstadoTopico.DOMINADO)
        )
        with self.assertRaises(ValueError):
            self.servico.avaliar("seguinte", questao, "a")

    def test_nova_execucao_recebe_novo_identificador_de_sessao(self):
        outra_execucao = S(
            self.catalogo_path,
            self.progresso_path,
            legado_aulas_path=self.legado_path,
            data_provider=lambda: self.data[0],
        )
        self.assertNotEqual(self.servico.sessao_id, outra_execucao.sessao_id)

    def test_data_provider_invalido_e_rejeitado(self):
        with self.assertRaises(TypeError):
            S(
                self.catalogo_path,
                self.raiz / "outro_progresso.json",
                data_provider=lambda: "2027-01-01",
            )

    def test_catalogo_invalido_impede_inicializacao(self):
        self.catalogo["seguinte"]["pre_requisitos"] = ["inexistente"]
        self.catalogo_path.write_text(json.dumps(self.catalogo), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.criar_servico()


if __name__ == "__main__":
    unittest.main()
