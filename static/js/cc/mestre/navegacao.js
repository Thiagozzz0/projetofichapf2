/* Área do Mestre (Castle Keeper) — C&C
 * Navegação focada por hash (#<id>) com ← Voltar e suporte ao Voltar do celular (Passo 3).
 *
 * Convenções:
 *  - Tela inicial: <section id="ccm-tela-inicio" class="ccm-tela" data-ccm-tela="inicio">
 *  - Telas de ferramenta: <section class="ccm-tela ccm-tela--ferramenta" data-ccm-tela="<id>" hidden>
 *  - Cards ativos são links <a class="ccm-card" href="#<id>" data-ccm-ferramenta="<id>">.
 *  - Botões <button data-ccm-voltar> voltam à grade inicial (usando history.back() quando
 *    a entrada veio da própria grade, preservando o histórico do celular).
 *
 * Hooks opcionais em cada módulo registrado via CCMestre.registrarFerramenta(id, modulo):
 *  - aoAbrir(tela, corpo)   → chamado sempre que a tela #<id> fica visível.
 *  - aoFechar(tela, corpo)  → chamado quando o usuário sai da tela #<id>.
 */
(() => {
  "use strict";

  const CCMestre = window.CCMestre;
  if (!CCMestre || typeof CCMestre.definirModulo !== "function") return;

  const ID_INICIO = "inicio";
  const PADRAO_ID = /^[a-z0-9_]+$/;

  let telaAtual = ID_INICIO;
  let historicoInterno = false;
  let iniciado = false;

  /** Extrai o ID da ferramenta a partir de um hash ("#nomes" → "nomes", "" → null). */
  function lerHash(hashBruto) {
    const bruto = hashBruto !== undefined ? hashBruto : window.location.hash;
    const limpo = String(bruto || "").replace(/^#/, "").trim();
    if (!limpo || limpo === ID_INICIO || !PADRAO_ID.test(limpo)) return null;
    return limpo;
  }

  function obterTelas() {
    return Array.from(document.querySelectorAll(".ccm-tela[data-ccm-tela]"));
  }

  function buscarTela(id) {
    return obterTelas().find((el) => el.dataset.ccmTela === id) || null;
  }

  function chamarHook(id, nome, tela) {
    if (!id || id === ID_INICIO) return;
    const modulo = CCMestre.obterFerramenta(id);
    if (modulo && typeof modulo[nome] === "function") {
      const corpo = tela ? tela.querySelector("[data-ccm-corpo]") : null;
      modulo[nome](tela, corpo);
    }
  }

  function limparHashSemHistorico() {
    if (!window.location.hash) return;
    const urlLimpa = window.location.pathname + window.location.search;
    if (window.history && typeof window.history.replaceState === "function") {
      window.history.replaceState(null, "", urlLimpa);
    } else {
      window.location.hash = "";
    }
  }

  function estaBloqueadoPorPin() {
    const main = document.getElementById("ccm-main");
    return Boolean(main && main.hidden);
  }

  /**
   * Exibe a tela solicitada ("inicio"/null ou o ID de uma ferramenta ativa).
   * Se o ID não tiver <section data-ccm-tela="<id>">, volta com segurança para o início.
   */
  function mostrarTela(id, opcoes = {}) {
    const idAlvo = id && id !== ID_INICIO ? id : null;
    const telaAlvo = idAlvo ? buscarTela(idAlvo) : null;
    const destino = telaAlvo ? idAlvo : ID_INICIO;

    if (idAlvo && !telaAlvo && opcoes.limparSeInvalido !== false) {
      limparHashSemHistorico();
    }

    const anterior = telaAtual;
    if (anterior !== destino) {
      chamarHook(anterior, "aoFechar", buscarTela(anterior));
    }

    obterTelas().forEach((el) => {
      const ativa = el.dataset.ccmTela === destino;
      el.hidden = !ativa;
      el.classList.toggle("ccm-tela--ativa", ativa);
    });

    telaAtual = destino;

    if (window.scrollTo) {
      window.scrollTo(0, 0);
    }

    if (destino !== ID_INICIO && telaAlvo) {
      chamarHook(destino, "aoAbrir", telaAlvo);
      if (!estaBloqueadoPorPin()) {
        const foco = telaAlvo.querySelector("[data-ccm-voltar]") || telaAlvo.querySelector("h2");
        if (foco && typeof foco.focus === "function") {
          foco.focus({ preventScroll: true });
        }
      }
    }

    return destino;
  }

  /** Navega para #<id> (ou para a tela inicial se id for vazio/"inicio"). */
  function irPara(id) {
    const idAlvo = id && id !== ID_INICIO ? id : null;
    if (!idAlvo) {
      voltar();
      return;
    }
    if (!buscarTela(idAlvo)) {
      mostrarTela(null);
      return;
    }
    if (lerHash() === idAlvo) {
      mostrarTela(idAlvo);
      return;
    }
    historicoInterno = true;
    window.location.hash = idAlvo;
  }

  /** Volta à tela inicial usando o histórico do navegador quando a navegação foi interna. */
  function voltar() {
    if (telaAtual === ID_INICIO && !window.location.hash) return;
    if (historicoInterno && window.history && typeof window.history.back === "function") {
      historicoInterno = false;
      window.history.back();
      return;
    }
    historicoInterno = false;
    limparHashSemHistorico();
    mostrarTela(null);
  }

  function aoMudarHash() {
    const id = lerHash();
    if (!id) {
      historicoInterno = false;
    }
    mostrarTela(id);
  }

  function aoClicar(ev) {
    const alvo = ev.target;
    if (!alvo || typeof alvo.closest !== "function") return;

    const botaoVoltar = alvo.closest("[data-ccm-voltar]");
    if (botaoVoltar) {
      ev.preventDefault();
      voltar();
      return;
    }

    const card = alvo.closest("a.ccm-card[data-ccm-ferramenta]");
    if (card) {
      const id = card.dataset.ccmFerramenta;
      if (id && buscarTela(id)) {
        historicoInterno = true;
      }
    }
  }

  function iniciar() {
    if (iniciado) return;
    iniciado = true;
    window.addEventListener("hashchange", aoMudarHash);
    window.addEventListener("ccm:pin-liberado", () => mostrarTela(lerHash()));
    document.addEventListener("click", aoClicar);
    if (!estaBloqueadoPorPin()) {
      mostrarTela(lerHash());
    }
  }

  CCMestre.definirModulo("navegacao", {
    ID_INICIO,
    lerHash,
    mostrarTela,
    irPara,
    voltar,
    obterTelaAtual: () => telaAtual,
    iniciar,
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
