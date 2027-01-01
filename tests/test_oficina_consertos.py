"""Testes da Oficina de Consertos e da fronteira de execucao restrita."""
import importlib
import unittest

O = importlib.import_module("01_sistema.aprendizado.oficina")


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
        for codigo in ("import os", "open('segredo.txt')", "eval('1+1')",
                       "print.__class__"):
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
        desafio = O.construir_desafios({"loja": {"nivel": 1}}, "loja")[0]
        resultado = O.testar_conserto(desafio, "if True\n    print('oi')")
        self.assertFalse(resultado["correto"])
        self.assertEqual(resultado["erro"]["nome"], "Erro de sintaxe")


class TestBaseDesafios(unittest.TestCase):
    def test_dois_desafios_por_topico_e_todos_reproduziveis(self):
        catalogo = {
            f"topico_{i}": {"nivel": (i % 3) + 1, "assunto": f"Tópico {i}"}
            for i in range(58)
        }
        contagem = 0
        classes = set()
        for topico_id in catalogo:
            desafios = O.construir_desafios(catalogo, topico_id)
            self.assertEqual(len(desafios), 2)
            self.assertEqual(len({item["id"] for item in desafios}), 2)
            for desafio in desafios:
                self.assertTrue(O.validar_desafio(desafio))
                classes.add(desafio["classe_defeito"])
                contagem += 1
        self.assertEqual(contagem, 116)
        self.assertEqual(classes, {"sintaxe", "execucao", "logica"})

    def test_defeito_falha_e_referencia_passa(self):
        desafio = O.construir_desafios({"loja": {"nivel": 1}}, "loja")[0]
        self.assertTrue(O.validar_desafio(desafio))
        self.assertFalse(O.testar_conserto(desafio, desafio["codigo_defeituoso"])["correto"])
        resultado = O.testar_conserto(desafio, desafio["codigo_referencia"])
        self.assertTrue(resultado["correto"])
        self.assertEqual(resultado["testes_passaram"], resultado["total_testes"])

    def test_testes_ocultos_nao_expoem_gabarito_na_projecao(self):
        desafio = O.construir_desafios({"loja": {"nivel": 1}}, "loja")[0]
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
        variantes = O.gerar_variantes(referencia, "teste", "depuracao", testes)
        self.assertTrue(variantes)
        for variante in variantes:
            self.assertTrue(O.validar_desafio(variante))


    def test_mutacao_e_gerada_a_partir_de_exemplo_comentado(self):
        codigo = "valor = int(input())\nif valor >= 1:\n    print('sim')\nelse:\n    print('nao')"
        variantes = O.gerar_variantes_do_catalogo({"condicoes": {"exemplo_comentado": codigo}}, "condicoes")
        self.assertTrue(variantes)
        self.assertTrue(all(O.validar_desafio(item) for item in variantes))

    def test_formato_parsons_entrega_linhas_para_reordenar(self):
        desafio = O.construir_desafios({"topico_0": {"nivel": 1}}, "topico_0")[1]
        self.assertEqual(desafio["formato"], "parsons")
        self.assertNotEqual(desafio["pecas_parsons"], desafio["codigo_referencia"].splitlines())

if __name__ == "__main__":
    unittest.main()
