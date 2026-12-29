/* Área do Mestre (Castle Keeper) — C&C
 * Utilitários DOM compartilhados entre todas as ferramentas (sem HTML interpretado).
 *
 * Carregar logo após app.js em templates/cc_mestre.html:
 *   const { el, limpar, atualizarChips, normalizarBusca } = CCMestre.ui;
 */
(() => {
  "use strict";

  const CCMestre = window.CCMestre;
  if (!CCMestre || typeof CCMestre.definirModulo !== "function") return;

  function el(tag, classe, texto) {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto !== undefined && texto !== null) no.textContent = String(texto);
    return no;
  }

  function limpar(no) {
    while (no && no.firstChild) no.removeChild(no.firstChild);
  }

  function atualizarChips(botoes, valorAtivo) {
    botoes.forEach((item) => {
      const ativo = item.valor === valorAtivo;
      item.botao.setAttribute("aria-pressed", ativo ? "true" : "false");
      item.botao.classList.toggle("ccm-chip--ativo", ativo);
    });
  }

  function normalizarBusca(texto) {
    return String(texto || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .trim();
  }

  function fmtMod(n) {
    return n > 0 ? "+" + String(n) : String(n);
  }

  CCMestre.definirModulo("ui", {
    el,
    limpar,
    atualizarChips,
    normalizarBusca,
    fmtMod,
  });
})();
