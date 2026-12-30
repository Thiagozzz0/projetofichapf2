(() => {
  "use strict";

  const TIPOS_VALIDOS = ["masculino", "feminino", "alcunha"];
  const QUANTIDADES_VALIDAS = [1, 3, 5];

  let tipoAtual = "masculino";
  let qtdAtual = 1;
  let carregando = false;

  function el(tag, classe, texto) {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto !== undefined && texto !== null) no.textContent = String(texto);
    return no;
  }

  function copiarTexto(texto) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      return navigator.clipboard.writeText(texto).then(
        () => true,
        () => copiarFallback(texto)
      );
    }
    return Promise.resolve(copiarFallback(texto));
  }

  function copiarFallback(texto) {
    try {
      const area = document.createElement("textarea");
      area.value = texto;
      area.setAttribute("readonly", "readonly");
      area.style.position = "fixed";
      area.style.top = "-1000px";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      const ok = document.execCommand("copy");
      document.body.removeChild(area);
      return Boolean(ok);
    } catch (_) {
      return false;
    }
  }

  function atualizarBotoes() {
    document.querySelectorAll("[data-ind-nome-tipo]").forEach((btn) => {
      const ativo = btn.getAttribute("data-ind-nome-tipo") === tipoAtual;
      btn.setAttribute("aria-pressed", String(ativo));
      btn.classList.toggle("cc-btn-primario", ativo);
      btn.classList.toggle("cc-btn-secundario", !ativo);
    });
    document.querySelectorAll("[data-ind-nome-qtd]").forEach((btn) => {
      const ativo = Number(btn.getAttribute("data-ind-nome-qtd")) === qtdAtual;
      btn.setAttribute("aria-pressed", String(ativo));
      btn.classList.toggle("ativo", ativo);
    });
  }

  function limpar(no) {
    while (no.firstChild) no.removeChild(no.firstChild);
  }

  function renderizarResultados(resultados) {
    const saida = document.getElementById("cc-indice-nomes-saida");
    if (!saida) return;
    limpar(saida);

    const lista = el("div", "cc-indice-nomes-lista");
    resultados.forEach((item) => {
      const card = el("article", "cc-indice-nomes-card");
      const corpo = el("div", "cc-indice-nomes-card-corpo");
      corpo.appendChild(el("div", "cc-indice-nomes-card-titulo", item.titulo || ""));
      if (item.subtitulo) {
        corpo.appendChild(el("div", "cc-nota", item.subtitulo));
      }
      card.appendChild(corpo);

      const btnCopiar = el("button", "cc-btn cc-btn-secundario cc-btn-mini cc-indice-nomes-copiar", "📋 Copiar");
      btnCopiar.type = "button";
      btnCopiar.addEventListener("click", () => {
        copiarTexto(item.titulo || item.texto_copiavel || "").then((ok) => {
          btnCopiar.textContent = ok ? "✓ Copiado!" : "Falhou";
          window.setTimeout(() => {
            btnCopiar.textContent = "📋 Copiar";
          }, 1400);
        });
      });
      card.appendChild(btnCopiar);
      lista.appendChild(card);
    });
    saida.appendChild(lista);

    const rodape = el("div", "cc-indice-nomes-rodape");
    const btnSortear = el("button", "cc-btn cc-btn-primario cc-indice-nomes-sortear", "🎲 Sortear outro");
    btnSortear.type = "button";
    btnSortear.addEventListener("click", () => sortear(tipoAtual));
    rodape.appendChild(btnSortear);
    saida.appendChild(rodape);
  }

  function renderizarErro(mensagem) {
    const saida = document.getElementById("cc-indice-nomes-saida");
    if (!saida) return;
    limpar(saida);
    saida.appendChild(el("p", "cc-indice-nomes-erro", mensagem));
  }

  async function sortear(tipoOpcional) {
    if (carregando) return;
    if (tipoOpcional && TIPOS_VALIDOS.includes(tipoOpcional)) {
      tipoAtual = tipoOpcional;
      atualizarBotoes();
    }

    const saida = document.getElementById("cc-indice-nomes-saida");
    if (saida) {
      limpar(saida);
      saida.appendChild(el("p", "cc-nota", "Sorteando..."));
    }

    carregando = true;
    try {
      const resp = await fetch("/api/cc/mestre/nomes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tipo: tipoAtual, quantidade: qtdAtual }),
      });
      const dados = await resp.json().catch(() => null);
      if (!resp.ok || !dados || !Array.isArray(dados.resultados)) {
        renderizarErro((dados && dados.erro) || "Não foi possível gerar nomes agora.");
        return;
      }
      renderizarResultados(dados.resultados);
    } catch (_) {
      renderizarErro("Erro de conexão ao gerar nomes.");
    } finally {
      carregando = false;
    }
  }

  function abrirIndiceNomes() {
    const modal = document.getElementById("cc-modal-indice-nomes");
    if (!modal) return;
    atualizarBotoes();
    modal.hidden = false;
    modal.classList.remove("oculto");
    document.body.style.overflow = "hidden";
    window.CCApp.navegacao?.empilharCamada("indice_nomes", _fecharIndiceNomesDOM);
    modal.querySelector("[data-ind-nome-tipo='masculino']")?.focus();
  }

  function _fecharIndiceNomesDOM() {
    const modal = document.getElementById("cc-modal-indice-nomes");
    if (!modal) return;
    modal.classList.add("oculto");
    modal.hidden = true;
    const outrosAbertos = [
      "cc-modal-grimorio",
      "cc-modal-indice-magias",
      "cc-modal-indice-classes",
      "cc-modal-indice-racas",
      "cc-modal-indice-equipamentos",
    ].some((id) => {
      const no = document.getElementById(id);
      return Boolean(no && !no.hidden);
    });
    if (!outrosAbertos) {
      document.body.style.overflow = "";
    }
  }

  function fecharIndiceNomes() {
    if (window.CCApp.navegacao) {
      window.CCApp.navegacao.fecharCamada("indice_nomes", _fecharIndiceNomesDOM);
    } else {
      _fecharIndiceNomesDOM();
    }
  }

  function inicializarIndiceNomes() {
    document.getElementById("btn-cc-indice-nomes")?.addEventListener("click", abrirIndiceNomes);
    document.getElementById("btn-cc-indice-nomes-fechar")?.addEventListener("click", fecharIndiceNomes);
    document.getElementById("cc-modal-indice-nomes")?.addEventListener("click", (e) => {
      if (e.target && e.target.id === "cc-modal-indice-nomes") fecharIndiceNomes();
    });

    document.querySelectorAll("[data-ind-nome-tipo]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const tipo = btn.getAttribute("data-ind-nome-tipo");
        if (tipo && TIPOS_VALIDOS.includes(tipo)) {
          sortear(tipo);
        }
      });
    });

    document.querySelectorAll("[data-ind-nome-qtd]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const qtd = Number(btn.getAttribute("data-ind-nome-qtd"));
        if (QUANTIDADES_VALIDAS.includes(qtd)) {
          qtdAtual = qtd;
          atualizarBotoes();
        }
      });
    });

    document.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      const modal = document.getElementById("cc-modal-indice-nomes");
      if (modal && !modal.hidden) fecharIndiceNomes();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", inicializarIndiceNomes);
  } else {
    inicializarIndiceNomes();
  }

  window.CCApp = window.CCApp || {};
  window.CCApp.indiceNomesUI = {
    abrirIndiceNomes,
    fecharIndiceNomes,
    sortear,
  };
})();
