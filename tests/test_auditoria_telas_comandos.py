"""Regressao da auditoria de telas/botoes/comandos da Etapa 2."""
import importlib
import queue
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
BASE = importlib.import_module("01_sistema.aulas_base")
COMANDOS = importlib.import_module("01_sistema.comandos_locais").ComandosLocais
ATALHOS = importlib.import_module("01_sistema.atalhos_tk").ControladorAtalhosTk
PAINEL = importlib.import_module("01_sistema.painel_tarefas").PainelTarefas
CAIXA = importlib.import_module("01_sistema.dialogos_tk").CaixaEntradaTk
EXERCICIO = importlib.import_module("01_sistema.aulas_exercicio").ExercicioMixin
AULAS = importlib.import_module("01_sistema.aulas").JanelaAulas
EVENTOS = importlib.import_module("01_sistema.eventos_ui").ControladorEventosUI
RESPONDER = importlib.import_module("01_sistema.responder_tarefas").ResponderTarefas
CEREBRO = importlib.import_module("01_sistema.cerebro").Cerebro
COLAB = importlib.import_module("01_sistema.agentes.colaborador.interface")


def _comandos(dados=None):
    dados = dados if dados is not None else {
        "notas": [], "lembretes": [], "flashcards": [],
        "historico": [], "foco_total": 0,
    }
    cmd = COMANDOS(
        abrir_programa=MagicMock(return_value="[emocao: feliz] Abri."),
        pasta=ROOT, arquivo_entrada=ROOT / "robo.py", dados=dados,
        dados_mgr=MagicMock(), lock=threading.Lock(), estado_ui={},
        memoria_conversa=None,
    )
    cmd.webbrowser = MagicMock()
    return cmd, dados


class TestComandosAuditoria(unittest.TestCase):
    def test_ajuda_lista_comandos_locais(self):
        cmd, _ = _comandos()
        resposta = cmd.executar("ajuda")
        for trecho in ("nota:", "minhas notas", "revisar", "foco 25",
                       "sala de estudos"):
            self.assertIn(trecho, resposta)

    def test_argumento_com_dois_pontos_e_acentos(self):
        cmd, _ = _comandos()
        cmd.executar("Pesquisar no YouTube: lição de while")
        url = cmd.webbrowser.open.call_args[0][0]
        self.assertIn("li%C3%A7%C3%A3o+de+while", url)
        self.assertNotIn("%3A", url)

    def test_comandos_sem_argumento_pedem_exemplo(self):
        cmd, _ = _comandos()
        for comando in ("tocar", "pesquisar", "abrir canal", "abrir site",
                        "lembrar", "foco"):
            with self.subTest(comando=comando):
                self.assertIn("Exemplo", cmd.executar(comando))
        cmd.webbrowser.open.assert_not_called()

    def test_abrir_site_invalido_nao_abre(self):
        cmd, _ = _comandos()
        self.assertIn("não parece um site", cmd.executar("abrir site oi"))
        cmd.webbrowser.open.assert_not_called()

    def test_calculadora_e_bloco_sem_abrir(self):
        cmd, _ = _comandos()
        self.assertIsNotNone(cmd.executar("calculadora"))
        self.assertIsNotNone(cmd.executar("bloco de notas"))
        self.assertEqual(cmd.abrir_programa.call_count, 2)

    def test_lembrar_em_horas_nao_vira_minutos(self):
        cmd, dados = _comandos()
        resposta = cmd.executar("lembrar reunião em 2 horas")
        self.assertIn("2 hora(s)", resposta)
        self.assertIn("reunião", dados["lembretes"][0]["texto"])

    def test_foco_de_e_foco_em_hora(self):
        cmd, dados = _comandos()
        self.assertIn("25 min", cmd.executar("foco de 25"))
        self.assertIn("60 min", cmd.executar("foco 1 hora"))
        self.assertEqual([l["minutos"] for l in dados["lembretes"]], [25, 60])

    def test_organizar_exige_pedido_antes_da_confirmacao(self):
        cmd, _ = _comandos()
        self.assertIn("Primeiro peça", cmd.executar("confirmar organizar"))
        self.assertIn("confirmar organizar", cmd.executar("organizar downloads"))

    def test_notas_vazias_ensinam_e_preenchidas_sao_legiveis(self):
        cmd, _ = _comandos()
        self.assertIn("nota: revisar while", cmd.executar("minhas notas"))
        cmd.executar("anotar: estudar listas")
        resposta = cmd.executar("notas")
        self.assertIn("1. estudar listas", resposta)

    def test_flashcard_tem_resposta_e_orientacao(self):
        dados = {"notas": [], "lembretes": [], "historico": [],
                 "flashcards": [{"pergunta": "O que faz o while?",
                                 "resposta": "Repete enquanto for verdade."}]}
        cmd, _ = _comandos(dados)
        self.assertIn("mostrar resposta", cmd.executar("flashcards"))
        self.assertIn("Repete enquanto", cmd.executar("mostrar resposta"))
        self.assertIn("Digite: revisar", cmd.executar("mostrar resposta"))

    def test_flashcard_vazio_ensina_a_criar(self):
        cmd, _ = _comandos()
        self.assertIn("criar flashcards sobre while", cmd.executar("revisar"))

    def test_resumo_do_dia_sem_chaves_nao_quebra(self):
        cmd, _ = _comandos({})
        self.assertIn("Seu dia", cmd.executar("resumo do meu dia"))


class TestAtalhosAuditoria(unittest.TestCase):
    def _ctrl(self):
        janela = MagicMock()
        bindings = {}
        janela.bind_all.side_effect = lambda s, c: bindings.__setitem__(s, c)
        chamadas = []
        encerrar = MagicMock()
        encerrar.is_set.return_value = False
        ctrl = ATALHOS(janela, lambda: chamadas.append("fechar"),
                       lambda: chamadas.append("pausa"),
                       lambda: chamadas.append("vis"), encerrar,
                       MagicMock(), "posix")
        return ctrl, bindings, chamadas

    def test_maiusculas_do_shift_tambem_disparam(self):
        ctrl, bindings, chamadas = self._ctrl()
        ctrl.registrar()
        bindings["<Control-Shift-Q>"](None)
        bindings["<Control-Shift-P>"](None)
        self.assertEqual(chamadas, ["fechar", "pausa"])

    def test_desativar_desliga_atalhos_locais(self):
        ctrl, bindings, chamadas = self._ctrl()
        ctrl.registrar()
        ctrl.desativar()
        bindings["<Control-Shift-Q>"](None)
        self.assertEqual(chamadas, [])


class _MessageboxFake:
    def __init__(self, confirmar=True):
        self.erros = []
        self.confirmar = confirmar

    def showerror(self, titulo, mensagem, parent=None):
        self.erros.append((titulo, mensagem))

    def askyesno(self, titulo, mensagem, parent=None):
        return self.confirmar


def _painel(acoes, messagebox=None, abrir_colaborador=None):
    painel = PAINEL.__new__(PAINEL)
    painel.tk = SimpleNamespace(TclError=Exception)
    painel.messagebox_module = messagebox or _MessageboxFake()
    painel.abrir_colaborador = abrir_colaborador
    painel.parent = MagicMock()
    painel.acoes = acoes
    painel.janela = MagicMock()
    painel.janela.winfo_exists.return_value = True
    painel._agendados = []
    painel.parent.after.side_effect = (
        lambda _ms, cb: painel._agendados.append(cb))
    return painel


class TestPainelAuditoria(unittest.TestCase):
    def test_acao_desconhecida_nao_fecha_painel(self):
        painel = _painel({})
        painel._executar("inexistente")
        painel.janela.destroy.assert_not_called()
        self.assertEqual(len(painel.messagebox_module.erros), 1)

    def test_sair_pede_confirmacao(self):
        painel = _painel({"sair": MagicMock()},
                         messagebox=_MessageboxFake(confirmar=False))
        painel._executar("sair")
        painel.janela.destroy.assert_not_called()
        self.assertEqual(painel._agendados, [])

    def test_erro_da_acao_aparece_para_o_usuario(self):
        def falhar():
            raise RuntimeError("boom")
        painel = _painel({"aulas": falhar})
        painel._executar("aulas")
        painel._agendados[0]()
        self.assertIn("boom", painel.messagebox_module.erros[0][1])

    def test_erro_do_colaborador_aparece_para_o_usuario(self):
        def falhar(_parent):
            raise RuntimeError("sem gh")
        painel = _painel({}, abrir_colaborador=falhar)
        painel._executar("colaborador")
        painel._agendados[0]()
        self.assertIn("sem gh", painel.messagebox_module.erros[0][1])


class _WidgetFake:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.texto = ""
        self.bindings = {}
        self.destruida = False
        self.focada = False

    def pack(self, **_k):
        pass

    def insert(self, _p, texto):
        self.texto = texto

    def delete(self, *_a):
        self.texto = ""

    def configure(self, **kwargs):
        self.kwargs.update(kwargs)

    def focus_set(self):
        self.focada = True

    def bind(self, evento, cb):
        self.bindings[evento] = cb

    def get(self):
        return self.texto

    def winfo_exists(self):
        return not self.destruida

    def lift(self):
        pass

    def deiconify(self):
        pass

    def overrideredirect(self, _v):
        pass

    def attributes(self, *_a):
        pass

    def geometry(self, _v):
        pass

    def protocol(self, *_a):
        pass

    def destroy(self):
        self.destruida = True


class TestCaixaConversaAuditoria(unittest.TestCase):
    def _caixa(self):
        entradas, botoes, janelas, enviados = [], [], [], []

        def entry(_j, **kw):
            e = _WidgetFake(**kw)
            entradas.append(e)
            return e

        def button(_j, **kw):
            b = _WidgetFake(**kw)
            botoes.append(b)
            return b

        tk = SimpleNamespace(
            TclError=Exception, Entry=entry, Button=button,
            Label=lambda _j, **kw: _WidgetFake(**kw))
        caixa = CAIXA(tk, lambda: janelas.append(_WidgetFake()) or janelas[-1],
                      lambda: (800, 600), lambda: (100, 100),
                      lambda: None, lambda: None, enviados.append)
        return caixa, entradas, botoes, janelas, enviados

    def test_enviar_vazio_nao_fecha_nem_finge_envio(self):
        caixa, entradas, botoes, janelas, enviados = self._caixa()
        caixa.abrir()
        entradas[0].bindings["<Return>"]()
        self.assertFalse(janelas[0].destruida)
        self.assertEqual(enviados, [])
        self.assertIn("Fechar", [b.kwargs.get("text") for b in botoes])

    def test_reabrir_foca_a_entrada_existente(self):
        caixa, entradas, _b, janelas, _e = self._caixa()
        caixa.abrir()
        entradas[0].focada = False
        caixa.abrir()
        self.assertEqual(len(janelas), 1)
        self.assertTrue(entradas[0].focada)


class TestColaboradorAuditoria(unittest.TestCase):
    def _janela(self):
        janela = COLAB.JanelaColaborador.__new__(COLAB.JanelaColaborador)
        janela.ocupado = False
        janela.fechada = False
        janela.itens = [{"number": 1}]
        janela.lista = MagicMock()
        janela.janela = MagicMock()
        janela.tarefa = MagicMock()
        janela.arquivos = MagicMock()
        return janela

    def test_duplo_clique_durante_operacao_nao_duplica(self):
        janela = self._janela()
        janela.ocupado = True
        janela.lista.curselection.return_value = (0,)
        with patch.object(COLAB, "messagebox") as mb:
            janela.abrir_selecionada()
        mb.showinfo.assert_not_called()

    def test_selecao_fora_da_lista_nao_quebra(self):
        janela = self._janela()
        janela.lista.curselection.return_value = (9,)
        with patch.object(COLAB, "messagebox") as mb:
            janela.abrir_selecionada()
        mb.showinfo.assert_called_once()

    def test_fila_apos_fechar_nao_toca_widgets(self):
        janela = self._janela()
        janela.fechada = True
        janela.fila = queue.Queue()
        janela.fila.put(("ok", "listar", []))
        janela._verificar_fila()  # nao levanta


class _FeedbackFake:
    def __init__(self):
        self.texto = None

    def configure(self, text=None, fg=None):
        self.texto = text


class TestExercicioAuditoria(unittest.TestCase):
    def _obj(self, servico):
        obj = EXERCICIO.__new__(EXERCICIO)
        obj.servico = servico
        obj.catalogo = {"while": {"nivel": 1}}
        obj.estado_zoro = _FeedbackFake()
        obj.janela = MagicMock()
        obj._atualizar_lista_aulas = lambda _c: None
        obj.on_state = lambda _e: None
        return obj

    def test_dica_com_lista_parcial_nao_quebra(self):
        obj = self._obj(MagicMock())
        feedback, estado = _FeedbackFake(), {"nivel": 0}
        obj._mostrar_dica("while", {}, ["única pista"], estado, feedback,
                          {"tentou": True})
        self.assertIn("Dica 1/1", feedback.texto)
        obj._mostrar_dica("while", {}, ["única pista"], estado, feedback,
                          {"tentou": True})
        self.assertIn("todas as pistas", feedback.texto)

    def test_dica_recusada_pelo_servico_vira_feedback(self):
        servico = MagicMock()
        servico.usar_dica.side_effect = PermissionError("tente antes")
        obj = self._obj(servico)
        feedback = _FeedbackFake()
        obj._mostrar_dica("while", {}, ["a", "b", "c"], {"nivel": 0},
                          feedback, {"tentou": True})
        self.assertEqual(feedback.texto, "tente antes")

    def test_contestar_cancelado_da_retorno(self):
        obj = self._obj(MagicMock())
        feedback = _FeedbackFake()
        modulo = importlib.import_module("01_sistema.aulas_exercicio")
        with patch.object(modulo.simpledialog, "askstring", return_value=None):
            obj._contestar_questao("while", {}, feedback)
        self.assertIn("cancelada", feedback.texto)

    def test_ver_resposta_sem_gabarito_nao_quebra(self):
        servico = MagicMock()
        servico.avaliar.return_value = SimpleNamespace(explicacao="É assim.")
        obj = self._obj(servico)
        feedback = _FeedbackFake()
        quadro = MagicMock()
        with patch("tkinter.Label") as label:
            obj._mostrar_resposta("while", {}, quadro, feedback,
                                  {"feita": False})
        self.assertIn("Gabarito revelado", feedback.texto)
        label.assert_called_once()


class TestSalaAuditoria(unittest.TestCase):
    def test_selecionar_aula_fora_da_lista_abre_a_pedida(self):
        janela = AULAS.__new__(AULAS)
        janela.aulas = [("print", {})]
        janela.catalogo = {"print": {}, "while": {}}
        janela.indice = 0
        exibidas = []
        janela.exibir_aula = lambda: exibidas.append(janela.indice)
        janela._atualizar_lista_aulas = (
            lambda topico: janela.aulas.append((topico, {})))
        self.assertTrue(janela.selecionar("while"))
        self.assertEqual(exibidas, [1])
        self.assertFalse(janela.selecionar("inexistente"))

    def test_rotulos_e_rolagem(self):
        self.assertEqual(BASE.rotulo_categoria("pratica"), "Prática")
        self.assertEqual(
            BASE.rotulo_item_salvo({"while": {"titulo": "While"}},
                                   "topico", "while"), "Aula: While")
        self.assertEqual(BASE.unidades_rolagem(
            SimpleNamespace(delta=120, num=None)), -1)
        self.assertEqual(BASE.unidades_rolagem(
            SimpleNamespace(delta=-30, num=None)), 1)
        self.assertEqual(BASE.unidades_rolagem(
            SimpleNamespace(delta=0, num=5)), 1)

    def test_telas_sem_empilhar_sem_bind_all_e_sem_barra_n_literal(self):
        fontes = {}
        for nome in ("aulas_montagem", "aulas_sessoes", "aulas_recursos",
                     "aulas_progresso", "aulas_exercicio", "aulas"):
            fontes[nome] = (ROOT / "01_sistema" / f"{nome}.py").read_text(
                encoding="utf-8")
        self.assertNotIn('bind_all("<MouseWheel>"', fontes["aulas_montagem"])
        for chave in ("diagnostico", "sessao_mista", "oficina",
                      "catalogo_erros"):
            self.assertIn(f'_janela_filha_existente("{chave}")',
                          fontes["aulas_sessoes"])
        for chave in ("busca", "mapa"):
            self.assertIn(f'_janela_filha_existente("{chave}")',
                          fontes["aulas_recursos"])
        self.assertIn('_fechar_janela_filha("referencia")',
                      fontes["aulas_recursos"])
        self.assertIn('_janela_filha_existente("progresso")',
                      fontes["aulas_progresso"])
        for nome, fonte in fontes.items():
            self.assertNotIn("\\\\n", fonte.replace('replace("\\\\n"', ""),
                             f"\\n literal na tela em {nome}")


class TestTextoParaTelas(unittest.TestCase):
    def test_responder_abre_sala_e_menu_por_texto(self):
        eventos = []
        responder = RESPONDER(
            carregar_json=lambda *_a: {}, salvar_json_atomico=lambda *_a: None,
            manual_arq=ROOT / "x.json", observador_arq=ROOT / "y.json",
            memoria_arq=ROOT / "z.json", servicos_agentes=None,
            enviar_ui=lambda **kw: eventos.append(kw))
        self.assertIn("sala de estudos",
                      responder.responder_python("abrir sala de estudos"))
        self.assertIn("central de tarefas",
                      responder.responder_python("abrir menu"))
        self.assertEqual(eventos[0].get("aulas"), True)
        self.assertEqual(eventos[1].get("painel"), True)

    def test_eventos_abrem_sala_sem_topico_e_painel(self):
        fila = queue.Queue()
        fila.put({"aulas": True})
        fila.put({"painel": True})
        abertas, paineis = [], []
        controlador = EVENTOS(
            fila, {}, SimpleNamespace(ultima_interacao=0, no_chao=True,
                                     arrastando=False, estado="IDLE",
                                     ir=lambda *a, **k: None),
            SimpleNamespace(is_set=lambda: False, set=lambda: None),
            lambda _ms, _cb: None, lambda: 1.0,
            abertas.append, lambda _c: None, set(),
            abrir_painel=lambda: paineis.append(True))
        controlador.atualizar()
        self.assertEqual(abertas, [None])
        self.assertEqual(paineis, [True])

    def test_criar_flashcards_sem_tema_e_sem_resultado(self):
        enviados = []
        dados = {"historico": [], "flashcards": []}
        cerebro = CEREBRO(
            fila=queue.Queue(), encerrar=threading.Event(),
            enviar_ui=lambda **kw: enviados.append(kw),
            comando_local=lambda _t: None,
            responder_agentes=lambda _t: None,
            responder_python=lambda _t: None,
            perguntar_ia=lambda _t: "",
            dados=dados, dados_mgr=MagicMock(), lock=threading.Lock(),
            conversa=None)
        cerebro.executar_tarefa("criar flashcards")
        self.assertIn("sobre o que", enviados[-1]["texto"])
        cerebro.executar_tarefa("criar flashcards sobre while")
        self.assertIn("Não consegui criar", enviados[-1]["texto"])
        self.assertEqual(dados["flashcards"], [])


if __name__ == "__main__":
    unittest.main()
