/* Navegação por histórico (History API) — Castles & Crusades (/cc)
 * Sincroniza abas de criação ("manual" / "procedural"), modais de índices/grimório/ficha
 * e popups de detalhe com o botão/gesto Voltar do celular e do navegador.
 */
(() => {
  "use strict";

  const CCApp = (window.CCApp = window.CCApp || {});

  const temHistory =
    typeof window !== "undefined" &&
    window.history &&
    typeof window.history.pushState === "function" &&
    typeof window.history.replaceState === "function";

  let abaAtual = null;
  let handlerAba = null;
  let camadasAtivas = [];
  let seqAtual = 0;

  function normalizarAba(aba) {
    if (aba === "manual" || aba === "procedural") return aba;
    return null;
  }

  function idsCamadasAtivas() {
    return camadasAtivas.map((c) => c.id);
  }

  function construirEstado(seq, aba, camadas) {
    const base =
      temHistory && window.history.state && typeof window.history.state === "object"
        ? { ...window.history.state }
        : {};
    base.ccNav = true;
    base.seq = seq;
    base.aba = normalizarAba(aba);
    base.camadas = Array.isArray(camadas) ? [...camadas] : [];
    return base;
  }

  function substituirEstadoAtual() {
    if (!temHistory) return;
    try {
      window.history.replaceState(
        construirEstado(seqAtual, abaAtual, idsCamadasAtivas()),
        "",
        window.location.href
      );
    } catch (_) {
      // Ignora erro caso o ambiente bloqueie replaceState.
    }
  }

  function empurrarEstado() {
    if (!temHistory) return;
    seqAtual += 1;
    try {
      window.history.pushState(
        construirEstado(seqAtual, abaAtual, idsCamadasAtivas()),
        ""
      );
    } catch (_) {
      // Ignora erro caso o ambiente bloqueie pushState.
    }
  }

  function definirHandlerAba(fn) {
    handlerAba = typeof fn === "function" ? fn : null;
  }

  function registrarAba(aba) {
    const normalizada = normalizarAba(aba);
    if (normalizada === abaAtual) return;
    abaAtual = normalizada;
    empurrarEstado();
  }

  function empilharCamada(id, fecharDOM) {
    if (!id) return;
    const fechar = typeof fecharDOM === "function" ? fecharDOM : () => {};
    const existente = camadasAtivas.find((c) => c.id === id);
    if (existente) {
      existente.fechar = fechar;
      return;
    }
    camadasAtivas.push({ id, fechar });
    empurrarEstado();
  }

  function fecharCamada(id, fecharDOMFallback) {
    const idx = camadasAtivas.findIndex((c) => c.id === id);
    if (idx === -1) {
      if (typeof fecharDOMFallback === "function") {
        fecharDOMFallback();
      }
      return;
    }

    const passos = camadasAtivas.length - idx;
    const removidas = camadasAtivas.splice(idx, passos);

    for (let i = removidas.length - 1; i >= 0; i -= 1) {
      try {
        removidas[i].fechar?.();
      } catch (_) {
        // Garante fechamento das demais camadas mesmo se um callback falhar.
      }
    }

    seqAtual = Math.max(0, seqAtual - passos);

    if (temHistory) {
      if (passos === 1 && typeof window.history.back === "function") {
        window.history.back();
      } else if (typeof window.history.go === "function") {
        window.history.go(-passos);
      }
    }
  }

  function prefixoComum(ativas, alvo) {
    const limite = Math.min(ativas.length, alvo.length);
    let i = 0;
    while (i < limite && ativas[i].id === alvo[i]) {
      i += 1;
    }
    return i;
  }

  function aoPopState(ev) {
    const st = ev && ev.state;
    if (!st || st.ccNav !== true) {
      while (camadasAtivas.length > 0) {
        const topo = camadasAtivas.pop();
        try {
          topo.fechar?.();
        } catch (_) {
          // Continua fechando camadas restantes.
        }
      }
      return;
    }

    const alvoCamadas = Array.isArray(st.camadas) ? st.camadas : [];
    const alvoAba = normalizarAba(st.aba);
    if (typeof st.seq === "number") {
      seqAtual = st.seq;
    }

    const limitePrefixo = prefixoComum(camadasAtivas, alvoCamadas);
    while (camadasAtivas.length > limitePrefixo) {
      const topo = camadasAtivas.pop();
      try {
        topo.fechar?.();
      } catch (_) {
        // Continua reconciliando camadas restantes.
      }
    }

    if (alvoCamadas.length > camadasAtivas.length) {
      substituirEstadoAtual();
    }

    if (alvoAba !== abaAtual) {
      abaAtual = alvoAba;
      if (handlerAba) {
        handlerAba(alvoAba, { registrarHistorico: false, rolar: false });
      }
    }
  }

  substituirEstadoAtual();
  window.addEventListener("popstate", aoPopState);

  CCApp.navegacao = {
    definirHandlerAba,
    registrarAba,
    empilharCamada,
    fecharCamada,
    obterAbaAtual: () => abaAtual,
    obterCamadasAtivas: () => idsCamadasAtivas(),
  };
})();
