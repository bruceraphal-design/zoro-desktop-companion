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
  function mostrarAviso(texto) {
    aviso.textContent = texto;
    aviso.hidden = false;
  }

  if (typeof Live2DCubismCore === "undefined") {
    mostrarAviso(
      "Cubism SDK Core nao encontrado.\n" +
      "Baixe o Cubism SDK for Web aceitando os termos da Live2D e coloque\n" +
      "live2dcubismcore.min.js em avatar_modelo/sdk/ (ver README da pasta)."
    );
    return;
  }
  if (typeof PIXI === "undefined" || !PIXI.live2d) {
    mostrarAviso(
      "Bibliotecas de renderizacao (PixiJS/pixi-live2d-display) nao carregaram.\n" +
      "Verifique a internet ou coloque os arquivos MIT em palco/vendor/."
    );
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

  var estado = {
    expressao: "neutro",
    falandoAte: 0,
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
      var dur = Number(cmd.duracao) > 0 ? Number(cmd.duracao) : 1.6;
      estado.falandoAte = performance.now() + dur * 1000;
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
          if (dados.falar) aplicarComando({ tipo: "falar", duracao: dados.falar });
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

  Promise.resolve(urlDoModelo()).then(function (url) {
    return PIXI.live2d.Live2DModel.from(url, { autoInteract: false });
  }).then(function (modelo) {
    app.stage.addChild(modelo);

    function encaixar() {
      var escala = Math.min(
        window.innerWidth / modelo.width,
        window.innerHeight / modelo.height
      ) * 0.98;
      modelo.scale.set(escala);
      modelo.x = (window.innerWidth - modelo.width) / 2;
      modelo.y = window.innerHeight - modelo.height;
    }
    encaixar();
    window.addEventListener("resize", encaixar);

    var core = modelo.internalModel.coreModel;
    function parametro(id, valor) {
      try { core.setParameterValueById(id, valor); } catch (e) { /* modelo sem o parametro */ }
    }

    var inicio = performance.now();
    var expressaoAplicada = "";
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

      // Piscar e abertura dos olhos: o runtime ja pisca sozinho; dormindo
      // forca olho fechado por cima do piscar automatico.
      if (expr.olhos === 0) {
        parametro("ParamEyeLOpen", 0);
        parametro("ParamEyeROpen", 0);
      }

      // Boca ao falar: abertura irregular de silabas, como no procedural.
      if (agora < estado.falandoAte) {
        var silaba = Math.abs(Math.sin(t * 11) * 0.7 + Math.sin(t * 23.7) * 0.3);
        parametro("ParamMouthOpenY", Math.min(1, silaba));
      } else {
        parametro("ParamMouthOpenY", 0);
      }
    });

    // Motion idle do modelo, se ele tiver grupo "Idle".
    try { modelo.motion("Idle"); } catch (e) { /* sem motion idle */ }
  }).catch(function (erro) {
    mostrarAviso(
      "Nao consegui carregar o modelo Live2D.\n" +
      "Confira se avatar_modelo/modelo/ tem um *.model3.json completo\n" +
      "(moc3, texturas, physics) e rode: python organizador.py avatar\n" +
      "Detalhe: " + erro
    );
  });
})();
