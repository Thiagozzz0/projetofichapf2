/* Área do Mestre (Castle Keeper) — C&C
 * Bloqueio por PIN de 4 dígitos validado exclusivamente no servidor (/api/cc/mestre/pin).
 * Libera a sessão da aba atual via sessionStorage ("cc_mestre_pin_ok").
 * Zero HTML interpretado (apenas textContent, .hidden e fetch).
 */
(() => {
  "use strict";

  const CHAVE_SESSAO = "cc_mestre_pin_ok";
  const URL_VALIDAR_PIN = "/api/cc/mestre/pin";

  function lerSessaoLiberada() {
    try {
      return window.sessionStorage.getItem(CHAVE_SESSAO) === "1";
    } catch (_) {
      return false;
    }
  }

  function marcarSessaoLiberada() {
    try {
      window.sessionStorage.setItem(CHAVE_SESSAO, "1");
    } catch (_) {
      /* sessionStorage indisponível — libera apenas esta visualização. */
    }
  }

  function init() {
    const gate = document.getElementById("ccm-pin-gate");
    const main = document.getElementById("ccm-main");
    const form = document.getElementById("ccm-pin-form");
    const input = document.getElementById("ccm-pin-input");
    const erroEl = document.getElementById("ccm-pin-erro");
    const btnEntrar = document.getElementById("ccm-pin-entrar");
    if (!gate || !main || !form || !input || !erroEl || !btnEntrar) return;

    function liberar() {
      gate.hidden = true;
      main.hidden = false;
      erroEl.textContent = "";
      erroEl.hidden = true;
      input.value = "";
    }

    function mostrarErro(mensagem) {
      erroEl.textContent = mensagem;
      erroEl.hidden = false;
    }

    if (lerSessaoLiberada()) {
      liberar();
      return;
    }

    gate.hidden = false;
    main.hidden = true;
    input.focus();

    input.addEventListener("input", () => {
      const limpo = String(input.value || "").replace(/\D/g, "").slice(0, 4);
      if (input.value !== limpo) input.value = limpo;
      if (!erroEl.hidden) {
        erroEl.textContent = "";
        erroEl.hidden = true;
      }
    });

    form.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      const pin = String(input.value || "").replace(/\D/g, "").slice(0, 4);
      if (pin.length !== 4) {
        mostrarErro("Informe os 4 números do PIN.");
        input.focus();
        return;
      }

      btnEntrar.disabled = true;
      try {
        const resp = await fetch(URL_VALIDAR_PIN, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ pin }),
        });
        let dados = null;
        try {
          dados = await resp.json();
        } catch (_) {
          dados = null;
        }
        if (resp.ok && dados && dados.autorizado === true) {
          marcarSessaoLiberada();
          liberar();
          return;
        }
        mostrarErro((dados && dados.erro) || "PIN incorreto. Tente novamente.");
        input.value = "";
        input.focus();
      } catch (_) {
        mostrarErro("Não foi possível validar o PIN agora. Tente novamente.");
      } finally {
        btnEntrar.disabled = false;
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
