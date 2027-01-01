"""Integracao da Oficina de Consertos com o progresso central."""
import importlib
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

Servico = importlib.import_module("01_sistema.aprendizado.servico").ServicoAprendizado


class TestOficinaNoServico(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.temp.name)
        self.catalogo_path = self.raiz / "comandos.json"
        self.progresso_path = self.raiz / "progresso.json"
        self.catalogo = {
            "loja": {
                "assunto": "Loja", "nivel": 1, "pre_requisitos": [],
                "exercicios": [
                    {"id": f"loja_{i}", "habilidade": "logica",
                     "enunciado": "Pergunta", "resposta_esperada": "sim",
                     "explicacao": "Explicacao", "tipo_resposta": "texto"}
                    for i in range(3)
                ],
            },
            "agenda": {
                "assunto": "Agenda", "nivel": 2, "pre_requisitos": ["loja"],
                "exercicios": [],
            },
        }
        self.catalogo_path.write_text(
            json.dumps(self.catalogo, ensure_ascii=False), encoding="utf-8"
        )
        self.servico = Servico(
            self.catalogo_path, self.progresso_path,
            data_provider=lambda: date(2027, 1, 1),
            session_factory=lambda: "sessao-oficina",
        )

    def tearDown(self):
        self.temp.cleanup()

    def referencia(self, topico_id, desafio_id):
        # A listagem publica nao expoe mais o gabarito (auditoria logica);
        # o teste busca a referencia na construcao interna dos desafios.
        oficina = importlib.import_module("01_sistema.aprendizado.oficina")
        return next(
            item["codigo_referencia"]
            for item in oficina.construir_desafios(self.catalogo, topico_id)
            if item["id"] == desafio_id
        )

    def test_lista_dois_desafios_canonicos_por_topico(self):
        desafios = self.servico.listar_desafios_conserto("loja")
        self.assertEqual(len(desafios), 2)
        self.assertEqual(len({item["id"] for item in desafios}), 2)

    def test_correcao_registra_evidencia_independente(self):
        desafio = self.servico.listar_desafios_conserto("loja")[0]
        resultado = self.servico.avaliar_conserto(
            "loja", desafio["id"], self.referencia("loja", desafio["id"])
        )
        self.assertTrue(resultado["correto"])
        self.assertFalse(resultado["assistida"])
        evidencia = self.servico.carregar_progresso("loja").evidencias[-1]
        self.assertTrue(evidencia.correta)
        self.assertTrue(evidencia.independente)
        self.assertEqual(evidencia.questao_id, desafio["id"])
        self.assertEqual(evidencia.habilidade_id, f"depuracao_loja")

    def test_dica_exige_tentativa_e_torna_proxima_evidencia_assistida(self):
        desafio = self.servico.listar_desafios_conserto("loja")[0]
        with self.assertRaises(PermissionError):
            self.servico.dica_conserto("loja", desafio["id"], 1)
        self.servico.avaliar_conserto(
            "loja", desafio["id"], desafio["codigo_defeituoso"]
        )
        dica = self.servico.dica_conserto("loja", desafio["id"], 1)
        self.assertTrue(dica)
        resultado = self.servico.avaliar_conserto(
            "loja", desafio["id"], self.referencia("loja", desafio["id"])
        )
        self.assertTrue(resultado["correto"])
        self.assertTrue(resultado["assistida"])
        self.assertFalse(resultado["progresso"].evidencias[-1].independente)
        outra_tentativa = self.servico.avaliar_conserto(
            "loja", desafio["id"], self.referencia("loja", desafio["id"])
        )
        self.assertTrue(outra_tentativa["assistida"])
        self.assertFalse(outra_tentativa["progresso"].evidencias[-1].independente)

    def test_topico_bloqueado_nao_aceita_conserto(self):
        desafio = self.servico.listar_desafios_conserto("agenda")[0]
        with self.assertRaises(PermissionError):
            self.servico.avaliar_conserto(
                "agenda", desafio["id"], self.referencia("agenda", desafio["id"])
            )

    def test_desafio_alterado_e_rejeitado(self):
        with self.assertRaises(ValueError):
            self.servico.avaliar_conserto("loja", "id_inventado", "print('ok')")

    def test_catalogo_real_tem_dois_desafios_validos_por_topico(self):
        import importlib
        oficina = importlib.import_module("01_sistema.aprendizado.oficina")
        caminho = Path(__file__).resolve().parents[1] / "02_estudo" / "manual_python" / "comandos.json"
        catalogo = json.loads(caminho.read_text(encoding="utf-8"))
        total = 0
        for topico_id in catalogo:
            desafios = oficina.construir_desafios(catalogo, topico_id)
            self.assertGreaterEqual(len(desafios), 2)
            for desafio in desafios:
                self.assertTrue(oficina.validar_desafio(desafio))
                total += 1
        self.assertGreaterEqual(total, len(catalogo) * 2)

    def test_topico_regex_tem_dois_desafios_de_conserto(self):
        import importlib
        oficina = importlib.import_module("01_sistema.aprendizado.oficina")
        caminho = Path(__file__).resolve().parents[1] / "02_estudo" / "manual_python" / "comandos.json"
        catalogo = json.loads(caminho.read_text(encoding="utf-8"))
        desafios = oficina.construir_desafios(catalogo, "expressoes_regulares")
        self.assertEqual(len(desafios), 2)
        self.assertTrue(all(oficina.validar_desafio(item) for item in desafios))

    def test_taxonomia_python_e_consultavel_sem_rede(self):
        erro = self.servico.explicar_erro_python("ValueError")
        self.assertEqual(erro["nome"], "Valor inválido")
        self.assertIn("primeiro_passo", erro)


if __name__ == "__main__":
    unittest.main()
