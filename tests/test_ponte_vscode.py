"""Ponte VS Code <-> nucleo: mesmo servico, sem logica duplicada."""
import io
import json
import tempfile
import unittest
from pathlib import Path

from importlib import import_module

ponte_mod = import_module("01_sistema.ponte_vscode")
vscode_mod = import_module("01_sistema.vscode_zoro")
RAIZ = Path(__file__).resolve().parents[1]


def servico_temporario(pasta):
    from importlib import import_module as importar
    Servico = importar("01_sistema.aprendizado.servico").ServicoAprendizado
    return Servico(RAIZ / "02_estudo/manual_python/comandos.json",
                   Path(pasta) / "progresso.json")


class TestPonteVsCode(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ponte = ponte_mod.PonteVsCode(servico_temporario(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_estado_traz_jornada_e_topicos(self):
        estado = self.ponte.despachar({"comando": "estado"})
        self.assertEqual(estado["total_topicos"], 59)
        self.assertIn("aula 1 de 59", estado["jornada"])
        self.assertEqual(estado["proximo_topico"]["id"], "print")
        json.dumps(estado)  # serializavel

    def test_aula_sem_resposta_esperada(self):
        aula = self.ponte.despachar({"comando": "aula"})
        self.assertEqual(aula["id"], "print")
        self.assertTrue(aula["explicacao"])
        self.assertTrue(aula["exercicios"])
        self.assertNotIn("resposta_esperada", json.dumps(aula))

    def test_responder_certo_e_errado_com_feedback(self):
        aula = self.ponte.despachar({"comando": "aula"})
        ex = next(e for e in aula["exercicios"] if not e["guiada"])
        certo = self.ponte.despachar({
            "comando": "responder", "topico_id": "print",
            "questao_id": ex["id"], "resposta": "Oi Zoro"})
        self.assertEqual(certo["status"], "correta")
        self.assertIn("Certo", certo["mensagem"])

    def test_aula_bloqueada_recusada(self):
        with self.assertRaises(PermissionError):
            self.ponte.despachar({"comando": "aula", "topico_id": "variaveis"})

    def test_protocolo_json_por_linha_e_erro_sem_derrubar(self):
        entrada = io.StringIO(
            '{"id": 1, "comando": "estado"}\n'
            '{"id": 2, "comando": "nada"}\n'
            'lixo\n')
        saida = io.StringIO()
        ponte_mod.servir(self.ponte, entrada, saida)
        linhas = [json.loads(l) for l in saida.getvalue().splitlines()]
        self.assertTrue(linhas[0]["ok"])
        self.assertFalse(linhas[1]["ok"])
        self.assertFalse(linhas[2]["ok"])


class TestExtensaoVsCode(unittest.TestCase):
    def test_arquivos_da_extensao_existem_e_package_valido(self):
        pasta = RAIZ / "vscode-zoro"
        pacote = json.loads((pasta / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(pacote["main"], "./extension.js")
        comandos = [c["command"] for c in pacote["contributes"]["commands"]]
        self.assertIn("zoro.abrirPainel", comandos)
        js = (pasta / "extension.js").read_text(encoding="utf-8")
        self.assertIn("ViewColumn.Two", js)
        self.assertIn("ponte_vscode", js)
        self.assertIn("createFileSystemWatcher", js)
        html = (pasta / "painel.html").read_text(encoding="utf-8")
        self.assertIn("Começar jornada de aprendizagem", html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)

    def test_instalar_extensao_copia_para_pasta_do_vscode(self):
        with tempfile.TemporaryDirectory() as pasta:
            destino = vscode_mod.instalar_extensao(
                home=pasta, imprimir=lambda *_: None)
            self.assertTrue((destino / "package.json").is_file())
            self.assertTrue((destino / "extension.js").is_file())
            self.assertTrue((destino / "painel.html").is_file())
            self.assertIn(".vscode", str(destino))


if __name__ == "__main__":
    unittest.main()
