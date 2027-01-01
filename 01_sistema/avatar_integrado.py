"""Liga o avatar Live2D ao programa principal do Zoro.

Com modelo+SDK instalados pelo usuario em ``avatar_modelo/``, o personagem
do programa e o modelo Live2D profissional: o palco abre junto com o Zoro,
o avatar procedural fica escondido e estado/expressao/fala chegam em tempo
real pela ponte. Sem modelo/SDK, desativado na configuracao ou com falha,
``iniciar`` devolve False com aviso em pt-BR e o programa segue com o
procedural de reserva, sem cair. Nao toca na Etapa 2.
"""
import json
import threading
from pathlib import Path

try:
    from .avatar_live2d import (
        PORTA_CASCA, PonteAvatar, _abrir_janela, _agendar_trazer_para_frente,
        _palco_ja_aberto, criar_servidor, detectar, detectar_casca,
        diagnosticar_confirmacao, encerrar_palco_antigo,
        registrar_erro_avatar,
    )
except ImportError:  # execucao direta, sem pacote
    from avatar_live2d import (
        PORTA_CASCA, PonteAvatar, _abrir_janela, _agendar_trazer_para_frente,
        _palco_ja_aberto, criar_servidor, detectar, detectar_casca,
        diagnosticar_confirmacao, encerrar_palco_antigo,
        registrar_erro_avatar,
    )

RAIZ_PADRAO = Path(__file__).resolve().parent.parent


# Emocao do balao (pt-BR) -> estado do personagem que o palco entende.
EMOCAO_PARA_ESTADO = {
    "feliz": "HAPPY", "bravo": "ANGRY", "erro": "ANGRY",
    "pensativo": "THINK", "surpreso": "SURPRISED",
    "determinado": "TRAINING", "ensinando": "TRAINING",
    "pronto": "IDLE", "neutro": "IDLE", "dormindo": "SLEEP",
}


class AvatarIntegrado:
    """Liga o palco Live2D ao programa principal, sem bloquear a interface.

    Ao iniciar com modelo+SDK presentes, sobe o servidor da ponte e abre a
    casca/janela do avatar; ``sincronizar`` (chamado a cada frame, com
    deduplicacao) manda estado/expressao/fala. Sem modelo/SDK, desativado
    na configuracao ou com falha, ``iniciar`` devolve False com aviso em
    pt-BR e o programa segue com o avatar procedural de reserva.

    Fechar o Zoro fecha o palco (``fechar``); fechar o palco nao derruba o
    Zoro: ``sincronizar`` percebe o processo encerrado, avisa uma vez e
    devolve False para o renderizador voltar ao procedural. Se ja houver
    um palco aberto na porta fixa (ex.: ``organizador.py avatar``), ele e
    reaproveitado via HTTP em vez de duplicado.
    """

    def __init__(self, raiz=None, config=None, abrir_janela=None,
                 registrar_log=print, detectar_fn=None, casca_fn=None,
                 palco_aberto_fn=None, enviar_comando=None, trazer_frente_fn=None,
                 encerrar_antigo_fn=None):
        self.raiz = Path(raiz) if raiz else RAIZ_PADRAO
        self.config = config if config is not None else {}
        self._abrir_janela = abrir_janela
        self._log = registrar_log
        self._detectar = detectar_fn or detectar
        self._casca_fn = casca_fn or detectar_casca
        self._palco_aberto = palco_aberto_fn or _palco_ja_aberto
        self._enviar_comando = enviar_comando
        self._trazer_frente = trazer_frente_fn or _agendar_trazer_para_frente
        self._encerrar_antigo = encerrar_antigo_fn or encerrar_palco_antigo
        self.ponte = PonteAvatar()
        self.ativo = False
        self.remoto = False
        self.motivo = ""
        self._servidor = None
        self._processo = None
        self._ultimo_estado = None
        self._ultimo_texto = None
        self._avisou_fechamento = False

    def iniciar(self):
        if self.ativo:
            return True
        if not self.config.get("avatar_live2d", False):
            self.motivo = "desativado na configuracao (avatar_live2d)"
            self._log("Avatar Live2D desativado na configuracao; "
                      "personagem procedural em uso.")
            return False
        try:
            diag = self._detectar(self.raiz)
            if not diag.pronto:
                self.motivo = "; ".join(diag.faltando)
                self._log("Avatar Live2D indisponivel: " + self.motivo + ".")
                self._log("Personagem procedural em uso. Para o modelo "
                          "profissional: python organizador.py avatar instalar")
                return False
            if self._palco_aberto():
                # Palco antigo na porta (aba/janela de uma abertura
                # anterior): encerra e assume. Nunca reaproveitar em
                # silencio: era isso que deixava a aba velha vazia na
                # tela e a janela nova sem aparecer.
                if self._encerrar_antigo():
                    self._log("Avatar Live2D: palco antigo encerrado; "
                              "abrindo o novo no canto da tela.")
                else:
                    self._log("Avatar Live2D: palco antigo nao encerrou; "
                              "abrindo janela nova em porta livre.")
            try:
                self._servidor, self.ponte = criar_servidor(
                    self.raiz, self.ponte, diag, porta=PORTA_CASCA)
            except OSError:
                self._servidor, self.ponte = criar_servidor(
                    self.raiz, self.ponte, diag)
            porta = self._servidor.server_address[1]
            url = "http://127.0.0.1:%d/palco/index.html" % porta
            threading.Thread(target=self._servidor.serve_forever,
                             daemon=True).start()
            casca = self._casca_fn(self.raiz)
            if self._abrir_janela is not None:
                self._processo = self._abrir_janela(url)
            elif casca["tipo"] == "pywebview":
                # pywebview bloqueia ate fechar: roda fora da interface.
                threading.Thread(
                    target=_abrir_janela, args=(url,),
                    kwargs={"casca": casca, "raiz": self.raiz},
                    daemon=True).start()
            else:
                self._processo = _abrir_janela(url, casca=casca,
                                                raiz=self.raiz)
            self.ativo = True
            threading.Thread(
                target=diagnosticar_confirmacao,
                args=(self.ponte,),
                kwargs={"registrar": self._log, "raiz": self.raiz},
                daemon=True).start()
            self._log("Personagem: avatar Live2D (" + casca["detalhe"] + ")")
            return True
        except Exception as erro:
            self.motivo = str(erro)
            registrar_erro_avatar("falha ao abrir: " + str(erro), self.raiz)
            self._log("AVISO: Avatar Live2D falhou ao abrir: " + str(erro))
            self._log("Personagem procedural em uso. Erro registrado em "
                      "logs/avatar.log; diagnostico: "
                      "python organizador.py avatar --so-diagnostico")
            self.fechar()
            return False

    def _comando(self, cmd):
        if self.remoto:
            if self._enviar_comando is not None:
                self._enviar_comando(cmd)
                return
            import urllib.request
            pedido = urllib.request.Request(
                "http://127.0.0.1:%d/comando" % PORTA_CASCA,
                data=json.dumps(cmd).encode("utf-8"),
                headers={"Content-Type": "application/json"})
            try:
                urllib.request.urlopen(pedido, timeout=0.5).read()
            except Exception:
                pass  # palco remoto sumiu: proxima sincronizacao percebe
        elif cmd["tipo"] == "estado":
            self.ponte.definir_estado(cmd["estado"])
        elif cmd["tipo"] == "falar":
            self.ponte.falar(cmd.get("duracao"), cmd.get("texto", ""))
        elif cmd["tipo"] == "mostrar":
            self.ponte.mostrar()
        elif cmd["tipo"] == "ocultar":
            self.ponte.ocultar()

    def sincronizar(self, estado, texto="", emocao="", ocupado=False):
        """Manda estado/expressao/fala ao palco; False = palco fora do ar."""
        if not self.ativo:
            return False
        if not self.remoto:
            # Erro tardio depois do modelo carregado: so registra, o
            # avatar continua (nada de voltar ao procedural por aviso).
            aviso = self.ponte.palco_aviso()
            if aviso:
                registrar_erro_avatar("aviso tardio do palco: " + aviso,
                                      self.raiz)
                self._log("AVISO: " + aviso + " Erro registrado em "
                          "logs/avatar.log; avatar Live2D mantido.")
        if not self.remoto and self.ponte.palco_status()[0] == "erro":
            self.ativo = False
            detalhe = self.ponte.palco_status()[1]
            self.motivo = detalhe
            registrar_erro_avatar("palco avisou erro: " + detalhe, self.raiz)
            self._log("AVISO: palco Live2D falhou: " + detalhe)
            self._log("Personagem procedural de volta (nada em silencio); "
                      "erro em logs/avatar.log. O Zoro continua aberto.")
            self.fechar()
            return False
        processo = self._processo
        if processo is not None and hasattr(processo, "poll") \
                and processo.poll() is not None:
            self.ativo = False
            if not self._avisou_fechamento:
                self._avisou_fechamento = True
                self._log("Janela do avatar Live2D fechada; personagem "
                          "procedural de volta. O Zoro continua aberto.")
            self.fechar()
            return False
        estado = str(estado or "IDLE").upper()
        if ocupado:
            estado = "THINK"
        elif estado in ("IDLE", "TALK"):
            estado = EMOCAO_PARA_ESTADO.get(
                str(emocao or "").strip().lower(), estado)
        if estado != self._ultimo_estado:
            self._ultimo_estado = estado
            self._comando({"tipo": "estado", "estado": estado})
        texto = str(texto or "")
        if texto and texto != self._ultimo_texto:
            self._ultimo_texto = texto
            self._comando({"tipo": "falar", "texto": texto})
        return True

    def mostrar(self):
        if self.ativo:
            self._comando({"tipo": "mostrar"})

    def ocultar(self):
        if self.ativo:
            self._comando({"tipo": "ocultar"})

    def fechar(self):
        """Fecha palco e servidor; seguro chamar mais de uma vez."""
        processo, self._processo = self._processo, None
        servidor, self._servidor = self._servidor, None
        era_ativo, self.ativo = self.ativo, False
        if era_ativo and not self.remoto:
            try:
                self.ponte.ocultar()
            except Exception:
                pass
        if processo is not None and hasattr(processo, "poll") \
                and processo.poll() is None:
            try:
                processo.terminate()
            except Exception:
                pass
        if servidor is not None:
            try:
                servidor.shutdown()
                servidor.server_close()
            except Exception:
                pass


