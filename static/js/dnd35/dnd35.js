(() => {
  "use strict";

  const statusEl = document.getElementById("dnd35-status-api");
  const feedbackEl = document.getElementById("dnd35-feedback-modo");

  function atualizarStat(chave, valor) {
    const el = document.querySelector(`[data-stat="${chave}"]`);
    if (el && typeof valor !== "undefined" && valor !== null) {
      el.textContent = String(valor);
    }
  }

  async function carregarStatusCatalogo() {
    try {
      const resp = await fetch("/api/dnd35/status", {
        headers: { Accept: "application/json" },
      });
      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`);
      }
      const dados = await resp.json();

      atualizarStat("racas", dados.racas);
      atualizarStat("classes", dados.classes);
      atualizarStat("pericias", dados.pericias);
      atualizarStat("talentos", dados.talentos);
      atualizarStat("magias", dados.magias);
      atualizarStat("dominios", dados.dominios);
      atualizarStat("metodos_atributos", dados.metodos_atributos);

      const totalCombate =
        Number(dados.armas || 0) +
        Number(dados.armaduras || 0) +
        Number(dados.escudos || 0);
      atualizarStat("itens_combate", totalCombate);

      if (statusEl) {
        const pdfTexto = dados.template_pdf_disponivel
          ? "API Online • Template PDF OK"
          : "API Online";
        statusEl.textContent = pdfTexto;
      }
    } catch {
      if (statusEl) {
        statusEl.textContent = "Falha ao consultar API";
      }
    }
  }

  function registrarBotoesModo() {
    const mensagens = {
      manual:
        "Modo Manual (Nível 1) selecionado na estrutura inicial. Na próxima etapa implementaremos o motor de regras do 1º nível (resolvedor de bônus tipados, atributos, perícias e talentos) e o passo a passo interativo.",
      procedural:
        "Gerador Procedural (Nível 1) selecionado na estrutura inicial. Na próxima etapa o gerador criará fichas prontas do 1º nível reutilizando o mesmo validador do modo Manual.",
    };

    document.querySelectorAll("[data-modo]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const modo = btn.getAttribute("data-modo");
        if (feedbackEl && modo && mensagens[modo]) {
          feedbackEl.textContent = mensagens[modo];
          feedbackEl.hidden = false;
        }
      });
    });
  }

  registrarBotoesModo();
  carregarStatusCatalogo();
})();
