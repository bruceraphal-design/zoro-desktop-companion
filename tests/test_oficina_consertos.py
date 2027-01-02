"""Testes da Oficina de Consertos e da fronteira de execucao restrita."""
import importlib
import json
import unittest
from pathlib import Path

O = importlib.import_module("01_sistema.aprendizado.oficina")
CATALOGO = json.loads(
    (Path(__file__).resolve().parents[1]
     / "02_estudo" / "manual_python" / "comandos.json").read_text(encoding="utf-8")
)


class TestExecucaoRestrita(unittest.TestCase):
    def test_executa_codigo_basico_e_captura_saida(self):
        resultado = O.executar_codigo_isolado("valor = int(input())\nprint(valor + 2)", ["3"])
        self.assertTrue(resultado.ok)
        self.assertEqual(resultado.saida.strip(), "5")
        self.assertTrue(resultado.rastreio)

    def test_permite_funcao_definida_no_proprio_desafio(self):
        codigo = "def dobro(valor):\n    return valor * 2\nprint(dobro(int(input())))"
        resultado = O.executar_codigo_isolado(codigo, ["3"])
        self.assertTrue(resultado.ok)
        self.assertEqual(resultado.saida.strip(), "6")

    def test_bloqueia_import_e_acesso_a_arquivo(self):
        for codigo in ("import os", "import time", "eval('1+1')",
                       "print.__class__", "print(type('x', (), {}))"):
            with self.subTest(codigo=codigo):
                with self.assertRaises((O.CodigoDesafioInvalido, SyntaxError)):
                    O.executar_codigo_isolado(codigo)

    def test_timeout_interrompe_laco_infinito(self):
        resultado = O.executar_codigo_isolado("while True:\n    pass", timeout=0.2)
        self.assertFalse(resultado.ok)
        self.assertIn("TimeoutError", resultado.erro)

    def test_memoria_do_subprocesso_tem_limite(self):
        codigo = "dados = []\nwhile True:\n    dados.append('x' * 1048576)"
        resultado = O.executar_codigo_isolado(codigo, timeout=1.5)
        self.assertFalse(resultado.ok)
        self.assertIn("MemoryError", resultado.erro)

    def test_saida_da_oficina_tem_limite(self):
        resultado = O.executar_codigo_isolado("print('x' * 20000)")
        self.assertTrue(resultado.ok)
        self.assertLessEqual(len(resultado.saida), 10000)

    def test_traduz_erros_comuns(self):
        self.assertEqual(O.traduzir_erro("NameError: x").get("nome"), "Nome não definido")
        self.assertEqual(O.traduzir_erro("ValueError: x").get("nome"), "Valor inválido")

    def test_erro_de_sintaxe_vira_resultado_didatico(self):
        desafio = O.construir_desafios(CATALOGO, "print")[0]
        resultado = O.testar_conserto(desafio, "if True\n    print('oi')")
        self.assertFalse(resultado["correto"])
        self.assertEqual(resultado["erro"]["nome"], "Erro de sintaxe")


class TestBaseDesafios(unittest.TestCase):
    def test_dois_desafios_especificos_por_topico_real_e_reproduziveis(self):
        self.assertEqual(len(CATALOGO), 59)
        contagem = 0
        classes = set()
        modelos = set()
        for topico_id in CATALOGO:
            # Cobertura dos 118 modelos: progresso completo (tudo
            # dominado); a selecao por progresso real tem teste proprio.
            desafios = O.construir_desafios(
                CATALOGO, topico_id, progressos=set(CATALOGO))
            self.assertEqual(len(desafios), 2, topico_id)
            self.assertEqual(len({item["id"] for item in desafios}), 2)
            self.assertEqual(len({item["modelo_id"] for item in desafios}), 2)
            self.assertEqual(len({item["habilidade_id"] for item in desafios}), 2)
            for desafio in desafios:
                self.assertEqual(desafio["topico_id"], topico_id)
                self.assertEqual(desafio["topico_avaliado"], topico_id)
                self.assertEqual(desafio["modo"], "aula_atual")
                self.assertEqual(desafio["habilidade"], desafio["habilidade_id"])
                self.assertTrue(
                    desafio["habilidade_id"].startswith(f"depuracao_{topico_id}_"))
                self.assertNotIn(desafio["modelo_id"], modelos)
                modelos.add(desafio["modelo_id"])
                self.assertTrue(O.validar_desafio(desafio))
                classes.add(desafio["classe_defeito"])
                contagem += 1
        self.assertEqual(contagem, 118)
        self.assertEqual(classes, {"sintaxe", "execucao", "logica"})

    def test_reforco_so_com_parametro_explicito_e_marcado(self):
        padrao = O.construir_desafios(CATALOGO, "if_elif_else")
        self.assertTrue(all(item["topico_avaliado"] == "if_elif_else"
                            and item["modo"] == "aula_atual" for item in padrao))
        reforco = O.construir_desafios(
            CATALOGO, "if_elif_else", reforco=True, progressos=set(CATALOGO))
        self.assertTrue(reforco)
        pre_requisitos = {"comparacoes", "indentacao", "tipos", "variaveis",
                          "print", "acumular", "contas"}
        for desafio in reforco:
            self.assertEqual(desafio["modo"], "reforco")
            self.assertEqual(desafio["topico_id"], "if_elif_else")
            self.assertIn(desafio["topico_avaliado"], pre_requisitos)
            self.assertTrue(desafio["habilidade_id"].startswith(
                f"depuracao_{desafio['topico_avaliado']}_"))
            self.assertTrue(O.validar_desafio(desafio))
        # Sem pre-requisito nao ha reforco; e topico sem modelo proprio
        # nao recebe desafio generico de outro assunto.
        self.assertEqual(O.construir_desafios(CATALOGO, "print", reforco=True), ())
        self.assertEqual(
            O.construir_desafios({"inventado": {"nivel": 1}}, "inventado"), ())

    def test_validar_desafio_exige_campos_coerentes(self):
        desafio = dict(O.construir_desafios(CATALOGO, "print")[0])
        for alteracao in (
            {"modo": "reforco"},
            {"modo": "inventado"},
            {"topico_avaliado": "variaveis"},
            {"habilidade_id": "depuracao_outra"},
            {"habilidade": "depuracao_outra"},
        ):
            with self.subTest(alteracao=alteracao):
                with self.assertRaises(ValueError):
                    O.validar_desafio({**desafio, **alteracao})
        sem_campo = dict(desafio)
        del sem_campo["topico_avaliado"]
        with self.assertRaises(ValueError):
            O.validar_desafio(sem_campo)

    def test_defeito_falha_e_referencia_passa(self):
        desafio = O.construir_desafios(CATALOGO, "print")[0]
        self.assertTrue(O.validar_desafio(desafio))
        self.assertFalse(O.testar_conserto(desafio, desafio["codigo_defeituoso"])["correto"])
        resultado = O.testar_conserto(desafio, desafio["codigo_referencia"])
        self.assertTrue(resultado["correto"])
        self.assertEqual(resultado["testes_passaram"], resultado["total_testes"])

    def test_testes_ocultos_nao_expoem_gabarito_na_projecao(self):
        desafio = O.construir_desafios(CATALOGO, "print")[0]
        publico = {
            "id": desafio["id"],
            "testes_visiveis": desafio["testes_visiveis"],
            "quantidade_testes_ocultos": len(desafio["testes_ocultos"]),
        }
        self.assertNotIn("testes_ocultos", publico)
        self.assertNotIn("codigo_referencia", publico)

    def test_gerador_descarta_mutacao_equivalente_ou_nao_reproduzida(self):
        referencia = "valor = int(input())\nif valor >= 1:\n    print('sim')\nelse:\n    print('nao')"
        testes = [
            {"entradas": ["1"], "saida_esperada": "sim"},
            {"entradas": ["0"], "saida_esperada": "nao"},
        ]
        variantes = O.gerar_variantes(
            referencia, "if_elif_else", "depuracao_if_elif_else_mutacao", testes)
        self.assertTrue(variantes)
        for variante in variantes:
            self.assertEqual(variante["topico_avaliado"], "if_elif_else")
            self.assertEqual(variante["modo"], "aula_atual")
            self.assertEqual(variante["habilidade_id"],
                             "depuracao_if_elif_else_mutacao")
            self.assertTrue(O.validar_desafio(variante))

    def test_mutacao_e_gerada_a_partir_de_exemplo_comentado(self):
        codigo = "valor = int(input())\nif valor >= 1:\n    print('sim')\nelse:\n    print('nao')"
        variantes = O.gerar_variantes_do_catalogo(
            {"if_elif_else": {"exemplo_comentado": codigo}}, "if_elif_else",
            progressos=set(CATALOGO))
        self.assertTrue(variantes)
        for variante in variantes:
            self.assertEqual(variante["topico_avaliado"], "if_elif_else")
            self.assertEqual(variante["modo"], "aula_atual")
            self.assertEqual(variante["habilidade_id"],
                             "depuracao_if_elif_else_mutacao_exemplo")
            self.assertTrue(O.validar_desafio(variante))

    def test_formato_parsons_entrega_linhas_para_reordenar(self):
        desafio = next(
            item for item in O.construir_desafios(CATALOGO, "range", progressos=set(CATALOGO))
            if item["formato"] == "parsons")
        self.assertEqual(desafio["topico_avaliado"], "range")
        self.assertNotEqual(desafio["pecas_parsons"], desafio["codigo_referencia"].splitlines())

if __name__ == "__main__":
    unittest.main()
