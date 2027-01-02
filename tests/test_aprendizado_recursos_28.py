"""Testes de equidade do avaliador e recursos do serviço 2.8."""
import json
import tempfile
import unittest
from datetime import date
from importlib import import_module
from pathlib import Path

A = import_module("01_sistema.aprendizado.avaliador")
M = import_module("01_sistema.aprendizado.modelo")
R = import_module("01_sistema.aprendizado.repositorio")
S = import_module("01_sistema.aprendizado.servico").ServicoAprendizado


class RepositorioFalso:
    def __init__(self):
        self.progresso = M.ProgressoTopico("base")

    def carregar_progresso(self, topico_id):
        return self.progresso

    def salvar_progresso(self, progresso):
        self.progresso = progresso


class TestEquidadeAvaliador(unittest.TestCase):
    def setUp(self):
        self.repositorio = RepositorioFalso()
        self.questao = {
            "id": "q1", "habilidade": "variavel",
            "resposta_esperada": "preco_total",
            "explicacao": "Use o nome completo da variável.",
            "tipo_resposta": "texto",
        }

    def avaliar(self, resposta, tipo=None, esperada=None):
        questao = dict(self.questao)
        if tipo:
            questao["tipo_resposta"] = tipo
        if esperada:
            questao["resposta_esperada"] = esperada
        return A.avaliar_tentativa(
            self.repositorio, "base", questao, resposta, "sessao",
            date(2027, 1, 1), tipo_resposta=questao["tipo_resposta"]
        )

    def test_resposta_proxima_e_quase_mas_nao_e_acerto(self):
        resultado = self.avaliar("preco_totl")
        self.assertEqual(resultado.status, "quase")
        self.assertFalse(resultado.correta)
        self.assertTrue(self.repositorio.progresso.evidencias[-1].quase)
        self.assertFalse(self.repositorio.progresso.evidencias[-1].independente)

    def test_quase_numerico_nao_muda_gabarito(self):
        resultado = self.avaliar("10.04", tipo="numero", esperada="10")
        self.assertEqual(resultado.status, "quase")
        self.assertFalse(resultado.correta)

    def test_resposta_distante_permanece_incorreta(self):
        resultado = self.avaliar("banana")
        self.assertEqual(resultado.status, "incorreta")

    def test_codigo_equivalente_por_ast_continua_correto(self):
        resultado = self.avaliar(
            "total=preco*quantidade", tipo="codigo",
            esperada="total = preco * quantidade"
        )
        self.assertEqual(resultado.status, "correta")


class TestServicoRecursosNovos(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.temp.name)
        self.catalogo = {
            "base": {
                "nivel": 1, "pre_requisitos": [],
                "exercicios": [
                    {"id": f"q{i}", "habilidade": "base",
                     "enunciado": f"Questão {i}", "resposta_esperada": str(i),
                     "explicacao": "Explicação.", "tipo_resposta": "texto"}
                    for i in range(1, 5)
                ],
            },
            "bloqueado": {
                "nivel": 2, "pre_requisitos": ["base"],
                "exercicios": [
                    {"id": f"b{i}", "habilidade": "avancado",
                     "enunciado": f"Bloqueado {i}", "resposta_esperada": str(i),
                     "explicacao": "Explicação.", "tipo_resposta": "texto"}
                    for i in range(1, 5)
                ],
            },
        }
        self.catalogo_path = self.raiz / "comandos.json"
        self.catalogo_path.write_text(json.dumps(self.catalogo), encoding="utf-8")
        self.servico = S(
            self.catalogo_path, self.raiz / "progresso.json",
            data_provider=lambda: date(2027, 1, 1),
            session_factory=lambda: "s1",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_diagnostico_libera_tentativa_sem_liberar_aula(self):
        questao = self.servico.diagnosticar("bloqueado")[0]
        resultado = self.servico.avaliar(
            "bloqueado", questao, "1", diagnostico=True
        )
        self.assertTrue(resultado.correta)
        self.assertFalse(self.servico.topico_liberado("bloqueado"))

    def test_dica_registra_evidencia_assistida(self):
        questao = self.servico.catalogo["base"]["exercicios"][0]
        self.servico.avaliar("base", questao, "resposta errada")
        self.servico.usar_dica("base", questao, 1)
        evidencia = self.servico.carregar_progresso("base").evidencias[-1]
        self.assertTrue(evidencia.dica_forte)
        self.assertFalse(evidencia.independente)

    def test_dica_exige_tentativa_independente_previa(self):
        questao = self.servico.catalogo["base"]["exercicios"][0]
        with self.assertRaises(PermissionError):
            self.servico.usar_dica("base", questao, 1)

    def test_resposta_apos_dica_permanece_assistida_na_sessao(self):
        questao = self.servico.catalogo["base"]["exercicios"][0]
        self.servico.avaliar("base", questao, "resposta errada")
        self.servico.usar_dica("base", questao, 1)
        resultado = self.servico.avaliar("base", questao, "1")
        self.assertEqual(resultado.status, "assistida")
        self.assertFalse(resultado.progresso.evidencias[-1].independente)

    def test_contestacao_e_salva_sem_alterar_gabarito(self):
        questao = self.servico.catalogo["base"]["exercicios"][0]
        self.servico.registrar_contestacao("base", questao, "Enunciado ambíguo.")
        documento = self.servico.repositorio.carregar_documento()
        self.assertEqual(len(documento["contestacoes"]), 1)
        self.assertEqual(documento["contestacoes"][0]["estado"], "pendente")
        self.assertEqual(questao["resposta_esperada"], "1")

    def test_transferencia_e_persistida(self):
        questao = self.servico.catalogo["base"]["exercicios"][0]
        self.servico.avaliar("base", questao, "1", transferencia=True)
        evidencia = self.servico.carregar_progresso("base").evidencias[-1]
        self.assertTrue(evidencia.transferencia)
        recarregado = R.registro_para_progresso(
            "base", R.progresso_para_registro(
                self.servico.carregar_progresso("base")
            )
        )
        self.assertTrue(recarregado.evidencias[-1].transferencia)

    def test_documento_antigo_sem_novos_campos_continua_legivel(self):
        registro = {
            "estado": "estudado", "inicio_ciclo_dominio": 0,
            "evidencias": [{
                "topico_id": "base", "questao_id": "q1",
                "habilidade_id": "base", "correta": True,
                "data": "2027-01-01", "sessao_id": "antiga"
            }]
        }
        progresso = R.registro_para_progresso("base", registro)
        self.assertEqual(progresso.estabilidade_dias, 1.0)
        self.assertEqual(progresso.dificuldade_revisao, 0.3)
        self.assertFalse(progresso.evidencias[0].transferencia)
        self.assertFalse(progresso.evidencias[0].quase)


if __name__ == "__main__":
    unittest.main()
