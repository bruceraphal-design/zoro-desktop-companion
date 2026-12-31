"""Testes do coordenador de ciclo de vida sem iniciar o aplicativo."""
import threading
import unittest
from importlib import import_module

CicloVidaAplicacao = import_module(
    "01_sistema.ciclo_vida"
).CicloVidaAplicacao


class TestCicloVidaAplicacao(unittest.TestCase):
    def test_sinaliza_antes_da_limpeza_e_executa_por_prioridade(self):
        evento = threading.Event()
        chamadas = []
        ciclo = CicloVidaAplicacao(evento)
        ciclo.registrar_limpeza(lambda: chamadas.append(("baixa", evento.is_set())), prioridade=1)
        ciclo.registrar_limpeza(lambda: chamadas.append(("alta", evento.is_set())), prioridade=10)
        self.assertTrue(ciclo.encerrar())
        self.assertTrue(evento.is_set())
        self.assertEqual(chamadas, [("alta", True), ("baixa", True)])

    def test_encerramento_e_idempotente(self):
        evento = threading.Event()
        chamadas = []
        ciclo = CicloVidaAplicacao(evento)
        ciclo.registrar_limpeza(lambda: chamadas.append("limpeza"))
        self.assertTrue(ciclo.encerrar())
        self.assertFalse(ciclo.encerrar())
        self.assertEqual(chamadas, ["limpeza"])

    def test_falha_em_uma_limpeza_nao_impede_as_demais(self):
        evento = threading.Event()
        chamadas = []
        logs = []
        ciclo = CicloVidaAplicacao(evento, lambda *args: logs.append(args))
        ciclo.registrar_limpeza(lambda: chamadas.append("primeira"), prioridade=10)
        ciclo.registrar_limpeza(
            lambda: (_ for _ in ()).throw(RuntimeError("falha")),
            prioridade=5,
        )
        ciclo.registrar_limpeza(lambda: chamadas.append("ultima"), prioridade=1)
        ciclo.encerrar()
        self.assertEqual(chamadas, ["primeira", "ultima"])
        self.assertEqual(len(logs), 1)
        self.assertIn("Falha durante o encerramento:", logs[0][0])

    def test_limpeza_registrada_depois_do_encerramento_e_executada_na_hora(self):
        evento = threading.Event()
        chamadas = []
        ciclo = CicloVidaAplicacao(evento)
        ciclo.encerrar()
        ciclo.registrar_limpeza(lambda: chamadas.append("tardia"))
        self.assertEqual(chamadas, ["tardia"])

    def test_ativacao_parcial_falha_mas_limpeza_ja_esta_registrada(self):
        evento = threading.Event()
        chamadas = []
        ciclo = CicloVidaAplicacao(evento)

        class RecursoFake:
            def ativar(self):
                chamadas.append("ativar")
                raise RuntimeError("falha durante registro")

            def desativar(self):
                chamadas.append("desativar")

        recurso = RecursoFake()
        with self.assertRaisesRegex(RuntimeError, "falha durante registro"):
            ciclo.registrar_limpeza_antes_de_ativar(
                recurso.desativar,
                recurso.ativar,
                prioridade=110,
            )

        ciclo.encerrar()
        self.assertEqual(chamadas, ["ativar", "desativar"])
        self.assertTrue(evento.is_set())

    def test_rejeita_limpeza_invalida(self):
        ciclo = CicloVidaAplicacao(threading.Event())
        with self.assertRaises(TypeError):
            ciclo.registrar_limpeza(None)


if __name__ == "__main__":
    unittest.main()
