/* Área do Mestre (Castle Keeper) — C&C
 * Bloqueio por PIN de 4 dígitos validado e persistido exclusivamente na sessão do servidor Flask.
 * O estado inicial vem do atributo `hidden` renderizado pelo servidor em #ccm-main / #ccm-pin-gate.
 * Reabre automaticamente o bloqueio ao receber `ccm:pin-expirado` (HTTP 401) ou ao clicar em 🔒 Trancar.
 * Zero HTML interpretado (apenas textContent, .hidden, fetch e eventos customizados).
 */
(() => {
  "use strict";

  const URL_VALIDAR_PIN = "/api/cc/mestre/pin";
  const URL_SAIR_PIN = "/api/cc/mestre/pin/sair";

  function disparar(nome) {
    if (typeof window.dispatchEvent !== "function") return;
    try {
      window.dispatchEvent(new CustomEvent(nome));
    } catch (_) {
      /* fallback silencioso em ambientes antigos sem CustomEvent */
    }
  }

  function init() {
    const gate = document.getElementById("ccm-pin-gate");
    const main = document.getElementById("ccm-main");
    const form = document.getElementById("ccm-pin-form");
    const input = document.getElementById("ccm-pin-input");
    const erroEl = document.getElementById("ccm-pin-erro");
    const btnEntrar = document.getElementById("ccm-pin-entrar");
    const btnTrancar = document.getElementById("ccm-btn-trancar");
    if (!gate || !main || !form || !input || !erroEl || !btnEntrar) return;

    function mostrarErro(mensagem) {
      erroEl.textContent = mensagem;
      erroEl.hidden = false;
    }

    function limparErro() {
      erroEl.textContent = "";
      erroEl.hidden = true;
    }

    function liberar() {
      gate.hidden = true;
      main.hidden = false;
      if (btnTrancar) btnTrancar.hidden = false;
      limparErro();
      input.value = "";
      disparar("ccm:pin-liberado");
    }

    function bloquear(mensagem) {
      gate.hidden = false;
      main.hidden = true;
      if (btnTrancar) btnTrancar.hidden = true;
      input.value = "";
      if (mensagem) {
        mostrarErro(mensagem);
      } else {
        limparErro();
      }
      if (typeof input.focus === "function") {
        input.focus();
      }
    }

    /* Listeners sempre ativos (mesmo quando a página já abre autorizada pelo servidor). */
    window.addEventListener("ccm:pin-expirado", () => {
      bloquear("Sessão expirada. Informe o PIN novamente.");
    });

    if (btnTrancar) {
      btnTrancar.addEventListener("click", async () => {
        btnTrancar.disabled = true;
        try {
          await fetch(URL_SAIR_PIN, { method: "POST" });
        } catch (_) {
          /* mesmo sem rede, tranca a interface localmente */
        } finally {
          btnTrancar.disabled = false;
        }
        bloquear("Escudo trancado. Informe o PIN para voltar.");
      });
    }

    input.addEventListener("input", () => {
      const limpo = String(input.value || "").replace(/\D/g, "").slice(0, 4);
      if (input.value !== limpo) input.value = limpo;
      if (!erroEl.hidden) limparErro();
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

    /* Estado inicial autorizado definido pelo servidor (sessão Flask). */
    if (!main.hidden) {
      gate.hidden = true;
      if (btnTrancar) btnTrancar.hidden = false;
      return;
    }

    bloquear("");
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
