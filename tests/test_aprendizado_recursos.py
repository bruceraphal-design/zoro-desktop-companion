"""Testes da busca offline e das preferências locais de estudo."""
import json
import tempfile
import unittest
from pathlib import Path
from importlib import import_module

R = import_module("01_sistema.aprendizado.recursos")
ROOT = Path(__file__).resolve().parents[1]
CATALOGO = json.loads((ROOT / "02_estudo" / "manual_python" / "comandos.json").read_text(encoding="utf-8"))


class TestBuscaLocal(unittest.TestCase):
    def test_busca_por_topico_aceita_acentos_e_erro_de_digitacao(self):
        resultados = R.buscar_recursos(CATALOGO, "expressoes regulare", escopo="topicos", progressos=set(CATALOGO))
        self.assertTrue(resultados)
        self.assertEqual(resultados[0]["id"], "expressoes_regulares")

    def test_busca_encontra_exercicios_e_erros(self):
        exercicios = R.buscar_recursos(CATALOGO, "telefone", escopo="exercicios", progressos=set(CATALOGO))
        erros = R.buscar_recursos(CATALOGO, "NameEror", escopo="erros")
        self.assertTrue(any(item["topico_id"] == "expressoes_regulares" for item in exercicios))
        self.assertTrue(any(item["id"] == "NameError" for item in erros))

    def test_busca_offline_inclui_desafios_da_oficina(self):
        # Oficina na busca tambem valida requer contra o progresso real.
        self.assertEqual(
            R.buscar_recursos(CATALOGO, "range", escopo="oficina"), ())
        resultados = R.buscar_recursos(
            CATALOGO, "range", escopo="oficina", progressos=set(CATALOGO))
        self.assertTrue(resultados)
        self.assertTrue(all(item["tipo"] == "oficina" for item in resultados))
        self.assertTrue(all(item["topico_id"] in CATALOGO for item in resultados))

    def test_busca_pode_ser_limitada_a_um_assunto(self):
        resultados = R.buscar_recursos(CATALOGO, "while", topico_id="while", progressos=set(CATALOGO))
        self.assertTrue(resultados)
        self.assertTrue(all(item["topico_id"] == "while" for item in resultados))
        with self.assertRaises(ValueError):
            R.buscar_recursos(CATALOGO, "while", topico_id="topico_inexistente")

    def test_busca_nao_expoe_topico_bloqueado(self):
        # Sem progresso, classes_objetos esta bloqueado: nem enunciado vaza.
        self.assertEqual(R.buscar_recursos(CATALOGO, "classe"), ())
        self.assertEqual(
            R.buscar_recursos(CATALOGO, "classe", escopo="exercicios"), ())
        liberado = R.buscar_recursos(
            CATALOGO, "classe", escopo="exercicios", progressos=set(CATALOGO))
        self.assertTrue(any(i["topico_id"] == "classes_objetos" for i in liberado))

    def test_busca_vazia_e_escopo_invalido(self):
        self.assertEqual(R.buscar_recursos(CATALOGO, "   "), ())
        with self.assertRaises(ValueError):
            R.buscar_recursos(CATALOGO, "if", escopo="internet")

    def test_preferencias_com_campos_invalidos_usam_listas_vazias(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "referencias_estudo.json"
            caminho.write_text(json.dumps({
                "schema_version": 1, "favoritos": None,
                "historico": "invalido", "buscas": None,
            }), encoding="utf-8")
            dados = R.carregar_preferencias(caminho)
            self.assertEqual(dados["favoritos"], [])
            self.assertEqual(dados["historico"], [])
            self.assertEqual(dados["buscas"], [])

    def test_favoritos_historico_e_buscas_sao_locais_e_limitados(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "referencias_estudo.json"
            self.assertTrue(R.alternar_favorito(caminho, "topico:if"))
            self.assertFalse(R.alternar_favorito(caminho, "topico:if"))
            recurso = {"id": "if", "tipo": "topico", "topico_id": "if"}
            for indice in range(25):
                R.registrar_acesso(caminho, {**recurso, "id": f"topico_{indice}"}, f"busca {indice}")
            dados = R.carregar_preferencias(caminho)
            self.assertEqual(dados["favoritos"], [])
            self.assertEqual(len(dados["historico"]), 20)
            self.assertEqual(len(dados["buscas"]), 10)
            self.assertEqual(json.loads(caminho.read_text(encoding="utf-8"))["schema_version"], 1)


if __name__ == "__main__":
    unittest.main()
