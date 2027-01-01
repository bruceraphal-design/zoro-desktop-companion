"""Camada desempenho+entrada: cache, sem reescrita a toa, dicas e guiada."""
import importlib
import json
import os
import re
import tempfile
import unicodedata
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

BASE = importlib.import_module("01_sistema.aulas_base")
REPO = importlib.import_module("01_sistema.aprendizado.repositorio")
SERVICO = importlib.import_module("01_sistema.aprendizado.servico")
EXERCICIO = importlib.import_module("01_sistema.aulas_exercicio")
CATALOGO = Path("02_estudo/manual_python/comandos.json")


def tokens(texto):
    texto = "".join(
        c for c in unicodedata.normalize("NFKD", str(texto).lower())
        if not unicodedata.combining(c)
    )
    return re.findall(r"[a-z0-9]+", texto)


class TestCacheProgresso(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.caminho = Path(self.tmp.name) / "progresso.json"
        self.repo = REPO.RepositorioAprendizado(self.caminho)

    def tearDown(self):
        self.tmp.cleanup()

    def test_segunda_leitura_nao_rele_arquivo(self):
        self.repo.salvar_progresso(
            REPO.ProgressoTopico("print", REPO.EstadoTopico.ESTUDANDO))
        with patch.object(REPO, "ler_json", wraps=REPO.ler_json) as ler:
            self.repo.carregar_progresso("print")
            self.repo.carregar_progressos()
            self.repo.carregar_documento()
        ler.assert_not_called()

    def test_escrita_externa_e_detectada(self):
        self.repo.salvar_progresso(
            REPO.ProgressoTopico("print", REPO.EstadoTopico.ESTUDANDO))
        documento = self.repo.carregar_documento()
        documento["topicos"]["input"] = {
            "estado": "estudado", "evidencias": []}
        self.caminho.write_text(json.dumps(documento), encoding="utf-8")
        self.assertEqual(
            self.repo.carregar_progresso("input").estado,
            REPO.EstadoTopico.ESTUDADO,
        )

    def test_mutar_documento_recebido_nao_envenena_cache(self):
        self.repo.salvar_progresso(
            REPO.ProgressoTopico("print", REPO.EstadoTopico.ESTUDANDO))
        documento = self.repo.carregar_documento()
        documento["topicos"].clear()
        self.assertIn("print", self.repo.carregar_progressos())

    def test_substituicao_externa_mesmo_tamanho_e_mtime_e_detectada(self):
        self.repo.salvar_progresso(
            REPO.ProgressoTopico("print", REPO.EstadoTopico.ESTUDANDO))
        chave_antes = self.caminho.stat()
        original = self.caminho.read_bytes()
        # Mesmo número de bytes e mesmo mtime: apenas trocar o nome do tópico.
        substituto = original.replace(b'"print"', b'"input"', 1)
        self.assertEqual(len(substituto), len(original))
        temporario = self.caminho.with_name("progresso-novo.json")
        temporario.write_bytes(substituto)
        os.utime(
            temporario,
            ns=(chave_antes.st_atime_ns, chave_antes.st_mtime_ns),
        )
        os.replace(temporario, self.caminho)
        self.assertEqual(
            self.repo.carregar_progresso("input").estado,
            REPO.EstadoTopico.ESTUDANDO,
        )
        self.assertNotIn("print", self.repo.carregar_progressos())

    def test_erro_de_permissao_nao_e_tratado_como_arquivo_ausente(self):
        with patch.object(type(self.caminho), "stat", side_effect=PermissionError("sem acesso")):
            with self.assertRaises(PermissionError):
                self.repo.carregar_documento()



class TestSemReescritaAtoa(unittest.TestCase):
    def test_abrir_aula_ja_aberta_nao_reescreve_arquivo(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "progresso.json"
            servico = SERVICO.ServicoAprendizado(CATALOGO, caminho)
            servico.abrir("print")
            antes = caminho.read_bytes()
            with patch.object(
                servico.repositorio, "salvar_progresso",
                wraps=servico.repositorio.salvar_progresso,
            ) as salvar:
                servico.abrir("print")  # exibir de novo / outro exercicio
                servico.concluir_leitura("print")
                servico.concluir_leitura("print")
            # So a conclusao (mudanca real) grava; reabrir/reconcluir nao.
            self.assertEqual(salvar.call_count, 1)
            self.assertNotEqual(caminho.read_bytes(), antes)

    def test_recomendacao_nao_revalida_catalogo(self):
        with tempfile.TemporaryDirectory() as tmp:
            servico = SERVICO.ServicoAprendizado(
                CATALOGO, Path(tmp) / "progresso.json")
            with patch.object(SERVICO, "validar_catalogo") as validar:
                servico.recomendacao()
                servico.resumo()
                servico.topico_liberado("print")
            validar.assert_not_called()


class TestDicasSemVazamento(unittest.TestCase):
    def test_nenhuma_dica_entrega_resposta_nos_247_exercicios(self):
        catalogo = json.loads(CATALOGO.read_text(encoding="utf-8-sig"))
        total = 0
        for topico_id, topico in catalogo.items():
            for exercicio in topico.get("exercicios", []):
                total += 1
                respostas = [exercicio.get("resposta_esperada") or ""]
                respostas.extend(exercicio.get("respostas_aceitas") or [])
                for dica in BASE.gerar_dicas(topico, exercicio):
                    self.assertNotIn("_", dica.split("parte de ")[-1]
                                     if "parte de " in dica else "")
                    dt = tokens(dica)
                    for variante in respostas:
                        esperado = tokens(variante)
                        # Respostas de um único caractere alfabético podem ser
                        # artigos/preposições comuns em português; são cobertas
                        # por testes direcionados para não exigir dicas ilegíveis.
                        if len(esperado) == 1 and len(esperado[0]) == 1:
                            continue
                        if not esperado:
                            continue
                        vazou = any(
                            dt[i:i + len(esperado)] == esperado
                            for i in range(len(dt) - len(esperado) + 1)
                        )
                        self.assertFalse(
                            vazou,
                            f"{topico_id}/{exercicio['id']}: dica entrega "
                            f"variante {variante!r}: {dica}",
                        )
        self.assertEqual(total, 247)

    def test_resposta_de_uma_letra_e_removida_quando_usada_como_codigo(self):
        dicas = BASE.gerar_dicas(
            {"objetivo": "Use f para formatar texto.", "erro_comum": "A letra f."},
            {"resposta_esperada": "f", "habilidade": "f_string"},
        )
        for dica in dicas:
            self.assertNotIn("f", tokens(dica))


class TestGuiadaDoisPassos(unittest.TestCase):
    def test_autoavaliacao_so_apos_comparar_com_gabarito(self):
        tela = object.__new__(EXERCICIO.ExercicioMixin)
        tela.servico = MagicMock()
        tela.servico.catalogo = {}
        tela.conteudo = MagicMock()
        tela._atualizar_lista_aulas = MagicMock()
        botoes = {}

        def fake_button(pai, text="", command=None, **kw):
            botao = MagicMock()
            botao.command = command
            botoes[text] = botao
            return botao

        exercicio = {
            "id": "g1", "tipo_resposta": "guiada",
            "enunciado": "Explique.", "resposta_esperada": "Porque sim.",
            "explicacao": "Detalhe.",
        }
        with patch.object(EXERCICIO.tk, "Frame", MagicMock()), \
                patch.object(EXERCICIO.tk, "Label", MagicMock()), \
                patch.object(EXERCICIO.tk, "Button", side_effect=fake_button):
            tela._exercicio("print", exercicio)
            # Antes de comparar: sem Entendi/Preciso rever.
            self.assertIn("Comparar com a resposta esperada", botoes)
            self.assertNotIn("Entendi", botoes)
            botoes["Comparar com a resposta esperada"].command()
            tela.servico.avaliar.assert_called_once_with(
                "print", exercicio, resposta="", resposta_revelada=True
            )
            self.assertIn("Entendi", botoes)
            self.assertIn("Preciso rever", botoes)


if __name__ == "__main__":
    unittest.main()
