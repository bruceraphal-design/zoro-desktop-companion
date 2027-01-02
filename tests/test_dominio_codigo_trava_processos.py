"""Regressoes do relatorio Claude: dominio exige programar; trava entre processos."""
import importlib, json, multiprocessing as mp, tempfile, unittest
from datetime import date, timedelta
from pathlib import Path
M = importlib.import_module("01_sistema.aprendizado.modelo")
R = importlib.import_module("01_sistema.aprendizado.repositorio")
O = importlib.import_module("01_sistema.aprendizado.oficina")
AV = importlib.import_module("01_sistema.aprendizado.avaliador")

def ev(topico, questao, dia, codigo=False, correta=True):
    return M.EvidenciaAprendizado(topico, questao, "h", correta,
        date(2027,1,1)+timedelta(days=dia), "s", codigo_executado=codigo)

class TestDominioExigeCodigo(unittest.TestCase):
    def test_resposta_curta_repetida_nao_domina(self):
        p = M.ProgressoTopico("while")
        for i in range(6):
            p = M.registrar_evidencia(p, ev("while", f"q{i%3}", i%2))
        self.assertNotEqual(p.estado, M.EstadoTopico.DOMINADO)
    def test_duas_evidencias_codigo_distintas_dominam(self):
        p = M.ProgressoTopico("while")
        seq = [ev("while","c1",0,True), ev("while","c2",0,True),
               ev("while","q1",1), ev("while","q2",1), ev("while","q3",1)]
        for e in seq: p = M.registrar_evidencia(p, e)
        self.assertEqual(p.estado, M.EstadoTopico.DOMINADO)
    def test_mesma_questao_codigo_repetida_nao_basta(self):
        p = M.ProgressoTopico("while")
        seq = [ev("while","c1",0,True), ev("while","c1",1,True),
               ev("while","q1",1), ev("while","q2",1), ev("while","q3",1)]
        for e in seq: p = M.registrar_evidencia(p, e)
        self.assertNotEqual(p.estado, M.EstadoTopico.DOMINADO)
    def test_topico_simulacao_criterio_a_parte(self):
        for topico in ("git_github","venv_pip","tkinter"):
            p = M.ProgressoTopico(topico)
            for i in range(5):
                p = M.registrar_evidencia(p, ev(topico, f"q{i%3}", i%2))
            self.assertEqual(p.estado, M.EstadoTopico.DOMINADO, topico)
    def test_toda_aula_da_trilha_tem_duas_fontes_de_codigo(self):
        catalogo = json.loads(Path("02_estudo/manual_python/comandos.json").read_text(encoding="utf-8"))
        ordem = list(catalogo)
        for i, tid in enumerate(ordem):
            if tid in M.TOPICOS_SEM_CODIGO_EXECUTAVEL: continue
            progressos = {x: M.ProgressoTopico(x, M.EstadoTopico.DOMINADO) for x in ordem[:i]}
            progressos[tid] = M.ProgressoTopico(tid, M.EstadoTopico.PRATICANDO)
            desafios = [d for d in O.construir_desafios(catalogo, tid, progressos=progressos)
                        if d.get("avaliacao_pratica", True)]
            variantes = O.gerar_variantes_do_catalogo(catalogo, tid, progressos=progressos)
            self.assertGreaterEqual(len(desafios)+len(variantes), 2, tid)

def _trabalhador(caminho, topico, n):
    repo = R.RepositorioAprendizado(caminho)
    for i in range(n):
        with repo.travado():
            p = repo.carregar_progresso(topico)
            repo.salvar_progresso(M.registrar_evidencia(p, ev(topico, f"q{i}", 0)))

class TestTravaEntreProcessos(unittest.TestCase):
    def test_dois_processos_nao_perdem_progresso(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = str(Path(tmp)/"progresso.json")
            ps = [mp.Process(target=_trabalhador, args=(caminho,t,40)) for t in ("a","b")]
            for p in ps: p.start()
            for p in ps: p.join(60)
            self.assertTrue(all(p.exitcode==0 for p in ps))
            repo = R.RepositorioAprendizado(caminho)
            self.assertEqual(len(repo.carregar_progresso("a").evidencias), 40)
            self.assertEqual(len(repo.carregar_progresso("b").evidencias), 40)

class TestExercicioCodigoNaoExecuta(unittest.TestCase):
    def test_questao_codigo_nao_marca_codigo_executado(self):
        # O avaliador compara ASTs e nao executa a resposta: nao pode
        # satisfazer o requisito de codigo escrito e executado do dominio.
        with tempfile.TemporaryDirectory() as tmp:
            repo = R.RepositorioAprendizado(str(Path(tmp)/"p.json"))
            questao = {"id":"q_codigo","habilidade":"h","tipo_resposta":"codigo",
                       "resposta_esperada":"print(1)","explicacao":"e"}
            r = AV.avaliar_tentativa(repo, "print", questao, "print(1)", "s", date(2027,1,1))
            self.assertTrue(r.correta)
            self.assertFalse(r.progresso.evidencias[-1].codigo_executado)

if __name__ == "__main__":
    unittest.main()
