"use strict";
/*
 * Palco Live2D do Zoro.
 *
 * Comportamento (o mesmo aprovado no avatar procedural, agora via
 * parametros do modelo rigado): respirar, piscar natural, olhos e cabeca
 * seguindo o mouse, boca mexendo ao falar e expressoes por estado.
 *
 * Ponte com o programa Python, duas vias equivalentes:
 *  - postMessage: {tipo:"estado", estado:"THINK"} / {tipo:"falar", duracao:1.6}
 *                 {tipo:"mostrar"} / {tipo:"ocultar"}
 *  - HTTP local:  GET /estado.json a cada 250 ms (lancador avatar_live2d.py)
 */
(function () {
  var aviso = document.getElementById("aviso");
  // Casca transparente (Tauri/pywebview) pede fundo transparente; no
  // navegador o fundo e o escuro do tema, nunca branco.
  var paramsPalco = new URLSearchParams(window.location.search);
  if (paramsPalco.get("transparente") === "1" || window.__TAURI__) {
    document.body.classList.add("transparente");
  }
  function confirmarPalco(status, detalhe) {
    try {
      fetch("/palco-confirmacao", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tipo: "palco", status: status,
                               detalhe: String(detalhe || "") })
      }).catch(function () { /* sem lancador HTTP */ });
    } catch (e) { /* confirmacao e diagnostico, nao pode quebrar o palco */ }
  }
  function mostrarAviso(texto) {
    aviso.textContent = texto;
    aviso.hidden = false;
  }
  function mostrarErro(texto) {
    mostrarAviso(texto);
    confirmarPalco("erro", texto);
  }
  mostrarAviso("Carregando o avatar Live2D...");
  // Modelo ja carregado: erro tardio (ex.: "Script error" generico) NAO
  // derruba o avatar; vira aviso registrado no log do programa.
  var modeloCarregado = false;
  window.addEventListener("error", function (ev) {
    var detalhe = "Erro no palco do avatar: " + (ev.message || ev.type);
    if (modeloCarregado) {
      confirmarPalco("aviso", detalhe + " (modelo ja carregado; avatar mantido)");
      return;
    }
    mostrarErro(detalhe +
      "\nRode: python organizador.py avatar --so-diagnostico");
  });

  if (typeof Live2DCubismCore === "undefined") {
    mostrarErro(
      "Cubism SDK Core nao encontrado.\n" +
      "Baixe o Cubism SDK for Web aceitando os termos da Live2D e coloque\n" +
      "live2dcubismcore.min.js em avatar_modelo/sdk/ (ver README da pasta)."
    );
    return;
  }
  if (typeof PIXI === "undefined") {
    mostrarErro("PixiJS nao carregou do arquivo local vendor/pixi.min.js.");
    return;
  }
  if (!PIXI.live2d) {
    mostrarErro("pixi-live2d-display nao carregou do arquivo local " +
      "vendor/cubism4.min.js.");
    return;
  }

  var ESTADO_PARA_EXPRESSAO = {
    IDLE: "neutro", WALK: "neutro", RUN: "feliz", JUMP: "surpreso",
    FALL: "surpreso", LAND: "feliz", SLEEP: "dormindo", WAKE: "surpreso",
    THINK: "pensando", HAPPY: "feliz", ANGRY: "erro",
    SURPRISED: "surpreso", TRAINING: "ensinando", ATTACK: "erro",
    BLINK: "neutro", DRAGGING: "surpreso", TALK: "falando"
  };
  // Ajustes de parametro por expressao, usados quando o modelo nao tem
  // arquivo .exp3.json com esse nome. Valores na escala padrao Cubism.
  var EXPRESSOES = {
    neutro:    { boca: 0.25, sobrancelha: 0.0,  olhos: 1.0 },
    feliz:     { boca: 1.0,  sobrancelha: 0.3,  olhos: 0.75 },
    pensando:  { boca: -0.2, sobrancelha: -0.4, olhos: 0.85 },
    ensinando: { boca: 0.55, sobrancelha: 0.2,  olhos: 1.0 },
    erro:      { boca: -0.8, sobrancelha: -0.7, olhos: 0.9 },
    surpreso:  { boca: 0.0,  sobrancelha: 0.8,  olhos: 1.0 },
    dormindo:  { boca: 0.1,  sobrancelha: 0.0,  olhos: 0.0 },
    falando:   { boca: 0.4,  sobrancelha: 0.1,  olhos: 1.0 }
  };

  // Lip-sync por vogal (metodo inspirado no echan, MIT): forma de boca
  // propria por vogal, igual a FORMAS_VOGAL do lancador Python.
  var FORMAS_VOGAL = {
    a: [1.0, 0.6], e: [0.55, 1.0], i: [0.35, 1.0],
    o: [0.8, -0.6], u: [0.45, -1.0]
  };
  function sequenciaVogais(texto) {
    var limpo = String(texto || "").toLowerCase()
      .normalize("NFKD").replace(/[\u0300-\u036f]/g, "");
    var seq = [];
    for (var i = 0; i < limpo.length; i++) {
      if (FORMAS_VOGAL[limpo[i]]) seq.push(FORMAS_VOGAL[limpo[i]]);
    }
    return seq;
  }

  var estado = {
    expressao: "neutro",
    falandoAte: 0, falaInicio: 0, vogais: [],
    visivel: true,
    mouseX: 0, mouseY: 0, mouseDentro: false,
    versao: -1
  };

  function aplicarComando(cmd) {
    if (!cmd || typeof cmd !== "object") return;
    if (cmd.tipo === "estado") {
      var nome = ESTADO_PARA_EXPRESSAO[String(cmd.estado || "").toUpperCase()];
      if (nome) estado.expressao = nome;
      if (String(cmd.estado || "").toUpperCase() === "TALK") {
        estado.falandoAte = performance.now() + 1600;
      }
    } else if (cmd.tipo === "expressao" && EXPRESSOES[cmd.expressao]) {
      estado.expressao = cmd.expressao;
    } else if (cmd.tipo === "falar") {
      estado.vogais = sequenciaVogais(cmd.texto);
      var dur = Number(cmd.duracao) > 0 ? Number(cmd.duracao)
        : Math.max(0.6, estado.vogais.length / 12) || 1.6;
      estado.falaInicio = performance.now();
      estado.falandoAte = estado.falaInicio + dur * 1000;
      if (estado.expressao === "neutro") estado.expressao = "falando";
    } else if (cmd.tipo === "mostrar") {
      estado.visivel = true;
    } else if (cmd.tipo === "ocultar") {
      estado.visivel = false;
    }
  }
  window.addEventListener("message", function (ev) { aplicarComando(ev.data); });

  // Ponte HTTP: o lancador Python expoe o estado atual em /estado.json.
  function sondarPonte() {
    fetch("/estado.json", { cache: "no-store" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (dados) {
        if (dados && dados.versao !== estado.versao) {
          estado.versao = dados.versao;
          aplicarComando({ tipo: "estado", estado: dados.estado });
          if (dados.falar) aplicarComando({ tipo: "falar", duracao: dados.falar, texto: dados.texto });
          estado.visivel = dados.visivel !== false;
        }
      })
      .catch(function () { /* sem lancador HTTP: so postMessage */ });
  }
  setInterval(sondarPonte, 250);

  window.addEventListener("pointermove", function (ev) {
    estado.mouseX = (ev.clientX / window.innerWidth) * 2 - 1;
    estado.mouseY = (ev.clientY / window.innerHeight) * 2 - 1;
    estado.mouseDentro = true;
  });
  document.addEventListener("pointerleave", function () {
    estado.mouseDentro = false;
  });

  function urlDoModelo() {
    var params = new URLSearchParams(window.location.search);
    if (params.get("modelo")) return params.get("modelo");
    return fetch("/config.json", { cache: "no-store" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (cfg) {
        return (cfg && cfg.modelo) || "../modelo/personagem.model3.json";
      })
      .catch(function () { return "../modelo/personagem.model3.json"; });
  }

  var app = new PIXI.Application({
    view: document.getElementById("palco"),
    transparent: true,
    backgroundAlpha: 0,
    resizeTo: window,
    antialias: true
  });

  var urlModeloAtual = "";
  var relogio = setTimeout(function () {
    mostrarErro("O modelo Live2D nao carregou em 15 segundos.\n" +
      "URL tentada: " + urlModeloAtual + "\n" +
      "Confira SDK e modelo completo; rode: " +
      "python organizador.py avatar --so-diagnostico");
  }, 15000);
  Promise.resolve(urlDoModelo()).then(function (url) {
    urlModeloAtual = url;
    // Pre-voo: erro HTTP exato em vez de falha muda da biblioteca.
    return fetch(url, { cache: "no-store" }).then(function (r) {
      if (!r.ok) {
        throw new Error("modelo retornou HTTP " + r.status + " em " + url);
      }
      return r.json();
    }).then(function () { return url; });
  }).then(function (url) {
    return PIXI.live2d.Live2DModel.from(url, { autoInteract: false });
  }).then(function (modelo) {
    clearTimeout(relogio);
    modeloCarregado = true;
    app.stage.addChild(modelo);
    aviso.hidden = true;
    confirmarPalco("carregado", "");

    // Tamanho original do modelo (sem escala): modelo.width muda com a
    // escala aplicada e fazia o encaixe errar a cada resize.
    var larguraOriginal = modelo.internalModel.width || modelo.width;
    var alturaOriginal = modelo.internalModel.height || modelo.height;
    if (modelo.anchor) modelo.anchor.set(0.5, 1);
    function encaixar() {
      var escala = Math.min(
        window.innerWidth / larguraOriginal,
        window.innerHeight / alturaOriginal
      ) * 0.98;
      modelo.scale.set(escala);
      modelo.x = window.innerWidth / 2;
      modelo.y = window.innerHeight;
    }
    encaixar();
    window.addEventListener("resize", encaixar);

    var core = modelo.internalModel.coreModel;
    function parametro(id, valor) {
      try { core.setParameterValueById(id, valor); } catch (e) { /* modelo sem o parametro */ }
    }

    var inicio = performance.now();
    var expressaoAplicada = "";
    var olhosAplicados = null;
    app.ticker.add(function () {
      var agora = performance.now();
      var t = (agora - inicio) / 1000;
      modelo.visible = estado.visivel;
      if (!estado.visivel) return;

      // Respiracao e balanco idle.
      parametro("ParamBreath", 0.5 + 0.5 * Math.sin(t * 1.6));
      parametro("ParamBodyAngleZ", Math.sin(t * 0.7) * 1.5);

      // Olhos e cabeca seguindo o mouse; sem mouse, olhar vagueia (sacadas).
      var alvoX = estado.mouseDentro ? estado.mouseX : Math.sin(t * 0.45) * 0.5;
      var alvoY = estado.mouseDentro ? estado.mouseY : Math.cos(t * 0.33) * 0.3;
      parametro("ParamEyeBallX", alvoX);
      parametro("ParamEyeBallY", -alvoY);
      parametro("ParamAngleX", alvoX * 18);
      parametro("ParamAngleY", -alvoY * 12);
      parametro("ParamAngleZ", alvoX * 4);
      parametro("ParamBodyAngleX", alvoX * 5);

      // Expressao: arquivo .exp3.json do modelo se existir; senao parametros.
      var expr = EXPRESSOES[estado.expressao] || EXPRESSOES.neutro;
      if (estado.expressao !== expressaoAplicada) {
        expressaoAplicada = estado.expressao;
        try { modelo.expression(estado.expressao); } catch (e) { /* sem arquivo */ }
      }
      parametro("ParamMouthForm", expr.boca);
      parametro("ParamBrowLY", expr.sobrancelha);
      parametro("ParamBrowRY", expr.sobrancelha);

      // Piscar e abertura dos olhos: dormindo forca olho fechado todo
      // frame; acordado, restaura a abertura da expressao UMA vez (na
      // troca) e nao mexe mais, pro piscar natural do runtime viver.
      if (expr.olhos === 0) {
        olhosAplicados = 0;
        parametro("ParamEyeLOpen", 0);
        parametro("ParamEyeROpen", 0);
      } else if (olhosAplicados !== expr.olhos) {
        olhosAplicados = expr.olhos;
        parametro("ParamEyeLOpen", expr.olhos);
        parametro("ParamEyeROpen", expr.olhos);
      }

      // Boca ao falar: lip-sync por vogal do texto; sem texto, abertura
      // irregular de silabas como reserva.
      if (agora < estado.falandoAte && estado.vogais.length) {
        var progresso = (agora - estado.falaInicio) /
          Math.max(1, estado.falandoAte - estado.falaInicio);
        var indice = Math.min(estado.vogais.length - 1,
          Math.floor(progresso * estado.vogais.length));
        var vogal = estado.vogais[indice];
        var pulso = 0.75 + 0.25 * Math.sin(t * 23.7);
        parametro("ParamMouthOpenY", Math.min(1, vogal[0] * pulso));
        parametro("ParamMouthForm", vogal[1]);
      } else if (agora < estado.falandoAte) {
        var silaba = Math.abs(Math.sin(t * 11) * 0.7 + Math.sin(t * 23.7) * 0.3);
        parametro("ParamMouthOpenY", Math.min(1, silaba));
      } else {
        parametro("ParamMouthOpenY", 0);
      }
    });

    // Casca Tauri: clique atravessa pixel vazio, vale sobre o personagem
    // (e arrasta a janela). Fora da casca, nada disso roda.
    var tauri = window.__TAURI__;
    if (tauri && tauri.core && tauri.core.invoke) {
      var atravessando = null;
      var ultimoTeste = 0;
      window.addEventListener("pointermove", function (ev) {
        var agoraMs = performance.now();
        if (agoraMs - ultimoTeste < 80) return;
        ultimoTeste = agoraMs;
        try {
          var gl = app.renderer.gl;
          var pixel = new Uint8Array(4);
          var escala = app.renderer.resolution || 1;
          gl.readPixels(ev.clientX * escala,
            gl.drawingBufferHeight - ev.clientY * escala,
            1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
          var vazio = pixel[3] < 16;
          if (vazio !== atravessando) {
            atravessando = vazio;
            tauri.core.invoke("definir_click_through",
              { atravessar: vazio });
          }
        } catch (e) { /* sem leitura de pixel: clique normal */ }
      });
      window.addEventListener("pointerdown", function () {
        if (atravessando === false && tauri.window) {
          try {
            tauri.window.getCurrentWindow().startDragging();
          } catch (e) { /* arrastar e opcional */ }
        }
      });
    }

    // Motion idle do modelo, se ele tiver grupo "Idle".
    try { modelo.motion("Idle"); } catch (e) { /* sem motion idle */ }
  }).catch(function (erro) {
    clearTimeout(relogio);
    mostrarErro(
      "Nao consegui carregar o modelo Live2D.\n" +
      "Confira se avatar_modelo/modelo/ tem um *.model3.json completo\n" +
      "(moc3, texturas, physics) e rode: python organizador.py avatar\n" +
      "URL: " + urlModeloAtual + "\nDetalhe: " + (erro && erro.message ? erro.message : erro)
    );
  });
})();
