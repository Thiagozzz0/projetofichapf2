/* Área do Mestre (Castle Keeper) — C&C
 * Ferramenta: Reação, Moral e Oráculo (#oraculo)
 *   - Reação de NPC (2d6 + Modificador de Carisma)
 *   - Teste de Moral (2d6 vs Moral 2–12)
 *   - Oráculo Sim/Não (1d20 com 5 probabilidades)
 *   - Complicação Rápida & Cena Completa (ambiente + clima + NPC + reação + detalhe)
 *
 * - Constrói todo o DOM via createElement + textContent (zero HTML interpretado).
 * - Mobile-first: alvos de toque >= 44px, inputs/selects 16px, sem overflow horizontal.
 */
(() => {
  "use strict";

  const CCMestre = window.CCMestre;
  if (!CCMestre || typeof CCMestre.registrarFerramenta !== "function") return;

  const ID = "oraculo";
  const URL_CATALOGO = "/api/cc/mestre/oraculo/catalogo";

  const MODOS_UI = [
    { id: "reacao", rotulo: "Reação (2d6)" },
    { id: "moral", rotulo: "Moral (2d6)" },
    { id: "sim_nao", rotulo: "Oráculo (Sim/Não)" },
    { id: "cena", rotulo: "Cena & Complicação" },
  ];

  const PERFIS_MORAL_PADRAO = [
    { id: "covarde", rotulo: "Covarde", valor: 6 },
    { id: "comum", rotulo: "Comum", valor: 7 },
    { id: "treinado", rotulo: "Treinado", valor: 8 },
    { id: "veterano", rotulo: "Veterano", valor: 9 },
    { id: "fanatico", rotulo: "Fanático", valor: 10 },
    { id: "destemido", rotulo: "Destemido", valor: 12 },
  ];

  const PROBABILIDADES_PADRAO = [
    { id: "muito_improvavel", rotulo: "Muito improvável" },
    { id: "improvavel", rotulo: "Improvável" },
    { id: "equilibrado", rotulo: "Equilibrado (50/50)" },
    { id: "provavel", rotulo: "Provável" },
    { id: "muito_provavel", rotulo: "Muito provável" },
  ];

  const BIOMAS_PADRAO = [
    { id: "aleatorio", rotulo: "Qualquer Bioma (Aleatório)" },
    { id: "oceano_costa", rotulo: "Oceano / Costa" },
    { id: "geleira_tundra", rotulo: "Geleira / Tundra" },
    { id: "pantano", rotulo: "Pântano" },
    { id: "floresta", rotulo: "Floresta" },
    { id: "planicie", rotulo: "Planície" },
    { id: "deserto", rotulo: "Deserto" },
    { id: "colina", rotulo: "Colina" },
    { id: "montanha", rotulo: "Montanha" },
  ];

  const ESTADO_PADRAO = {
    modo_ui: "reacao",
    modificador: 0,
    valor_moral: 7,
    probabilidade: "equilibrado",
    bioma: "aleatorio",
  };

  let montado = false;
  let estado = { ...ESTADO_PADRAO };
  let abaAtiva = "arbitrar";
  let catalogo = null;
  let carregandoCatalogo = false;

  let botoesAba = [];
  let painelArbitrar = null;
  let painelTabelas = null;

  let botoesModoUi = [];
  let subpaineis = {};
  let valMod = null;
  let valMoral = null;
  let botoesPerfilMoral = [];
  let inputPergunta = null;
  let botoesProb = [];
  let selectBioma = null;
  let containerSaida = null;
  let containerTabelas = null;

  function el(tag, classe, texto) {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto !== undefined && texto !== null) no.textContent = String(texto);
    return no;
  }

  function limpar(no) {
    while (no && no.firstChild) no.removeChild(no.firstChild);
  }

  function fmtMod(n) {
    return n > 0 ? "+" + String(n) : String(n);
  }

  function clamp(n, min, max) {
    return Math.min(max, Math.max(min, n));
  }

  function lerEstadoSalvo() {
    if (CCMestre.armazenamento && typeof CCMestre.armazenamento.lerEstado === "function") {
      const salvo = CCMestre.armazenamento.lerEstado(ID, null);
      if (salvo && typeof salvo === "object") {
        const modoUi = MODOS_UI.some((m) => m.id === salvo.modo_ui)
          ? salvo.modo_ui
          : ESTADO_PADRAO.modo_ui;
        const modBruto = parseInt(salvo.modificador, 10);
        const mod = Number.isNaN(modBruto) ? 0 : clamp(modBruto, -5, 5);
        const moralBruta = parseInt(salvo.valor_moral, 10);
        const moral = Number.isNaN(moralBruta) ? 7 : clamp(moralBruta, 2, 12);
        const prob = PROBABILIDADES_PADRAO.some((p) => p.id === salvo.probabilidade)
          ? salvo.probabilidade
          : ESTADO_PADRAO.probabilidade;
        const bioma = BIOMAS_PADRAO.some((b) => b.id === salvo.bioma)
          ? salvo.bioma
          : ESTADO_PADRAO.bioma;
        return {
          modo_ui: modoUi,
          modificador: mod,
          valor_moral: moral,
          probabilidade: prob,
          bioma,
        };
      }
    }
    return { ...ESTADO_PADRAO };
  }

  function salvarEstado() {
    if (CCMestre.armazenamento && typeof CCMestre.armazenamento.gravarEstado === "function") {
      CCMestre.armazenamento.gravarEstado(ID, { ...estado });
    }
  }

  function atualizarChips(botoes, valorAtivo) {
    botoes.forEach((item) => {
      const ativo = item.valor === valorAtivo;
      item.botao.setAttribute("aria-pressed", ativo ? "true" : "false");
      item.botao.classList.toggle("ccm-chip--ativo", ativo);
    });
  }

  function atualizarSteppers() {
    if (valMod) valMod.textContent = fmtMod(estado.modificador);
    if (valMoral) valMoral.textContent = String(estado.valor_moral);
    atualizarChips(botoesPerfilMoral, estado.valor_moral);
  }

  function alternarModoUi(modo) {
    estado.modo_ui = MODOS_UI.some((m) => m.id === modo) ? modo : "reacao";
    atualizarChips(botoesModoUi, estado.modo_ui);
    Object.keys(subpaineis).forEach((chave) => {
      if (subpaineis[chave]) subpaineis[chave].hidden = chave !== estado.modo_ui;
    });
    salvarEstado();
  }

  function alternarAba(aba) {
    abaAtiva = aba === "tabelas" ? "tabelas" : "arbitrar";
    botoesAba.forEach((item) => {
      const ativa = item.id === abaAtiva;
      item.botao.setAttribute("aria-selected", ativa ? "true" : "false");
      item.botao.classList.toggle("ccm-tab--ativa", ativa);
    });
    if (painelArbitrar) painelArbitrar.hidden = abaAtiva !== "arbitrar";
    if (painelTabelas) painelTabelas.hidden = abaAtiva !== "tabelas";

    if (abaAtiva === "tabelas" && !catalogo && !carregandoCatalogo) {
      carregarCatalogo();
    }
  }

  function executar(parametros) {
    if (!containerSaida || !CCMestre.resultado) return Promise.resolve([]);
    salvarEstado();
    return CCMestre.resultado.executar(containerSaida, ID, parametros);
  }

  function rolarReacao() {
    return executar({ modo: "reacao", modificador: estado.modificador });
  }

  function rolarMoral() {
    return executar({ modo: "moral", valor_moral: estado.valor_moral });
  }

  function rolarOraculo() {
    const pergunta = inputPergunta ? inputPergunta.value.trim().slice(0, 140) : "";
    return executar({
      modo: "sim_nao",
      probabilidade: estado.probabilidade,
      pergunta,
    });
  }

  function sortearCena() {
    return executar({ modo: "cena_completa", bioma: estado.bioma });
  }

  function sortearComplicacao() {
    return executar({ modo: "complicacao" });
  }

  function criarStepper(rotulo, ariaMenos, ariaMais, aoAjustar) {
    const grupo = el("div", "ccm-campo");
    grupo.appendChild(el("span", "ccm-campo-rotulo", rotulo));
    const wrap = el("div", "ccm-stepper");

    const btnMenos = el("button", "ccm-btn ccm-stepper-btn", "−");
    btnMenos.type = "button";
    btnMenos.setAttribute("aria-label", ariaMenos);
    btnMenos.addEventListener("click", () => aoAjustar(-1));

    const val = el("span", "ccm-stepper-val", "0");
    val.setAttribute("aria-live", "polite");

    const btnMais = el("button", "ccm-btn ccm-stepper-btn", "+");
    btnMais.type = "button";
    btnMais.setAttribute("aria-label", ariaMais);
    btnMais.addEventListener("click", () => aoAjustar(1));

    wrap.appendChild(btnMenos);
    wrap.appendChild(val);
    wrap.appendChild(btnMais);
    grupo.appendChild(wrap);
    return { grupo, val };
  }

  function criarBotaoPrimario(texto, id, aoClicar) {
    const btn = el("button", "ccm-btn ccm-btn--primario ccm-btn--gerar", texto);
    btn.type = "button";
    btn.id = id;
    btn.addEventListener("click", aoClicar);
    return btn;
  }

  function renderizarTabelas() {
    if (!containerTabelas || !catalogo) return;
    limpar(containerTabelas);

    /* 1. Tabela de Reação (2d6) */
    const secReacao = el("section", "ccm-oraculo-ref");
    secReacao.appendChild(el("h3", "ccm-coluna-titulo", "Reação Inicial de NPC (2d6 + Mod. CAR)"));
    const listaReacao = el("div", "ccm-tabela-lista");
    (catalogo.reacao_2d6 || []).forEach((faixa) => {
      const item = el("div", "ccm-tabela-item");
      item.appendChild(el("span", "ccm-faixa-badge", faixa.faixa || ""));
      const corpo = el("div", "ccm-tabela-texto");
      corpo.appendChild(el("div", "ccm-item-npc-nome", faixa.rotulo || ""));
      if (faixa.orientacao) {
        corpo.appendChild(el("div", "ccm-consulta-detalhe", faixa.orientacao));
      }
      item.appendChild(corpo);
      listaReacao.appendChild(item);
    });
    secReacao.appendChild(listaReacao);
    containerTabelas.appendChild(secReacao);

    /* 2. Moral (2d6) */
    const moral = catalogo.moral || {};
    const secMoral = el("section", "ccm-oraculo-ref");
    secMoral.appendChild(el("h3", "ccm-coluna-titulo", "Moral (2d6) — Perfis e Gatilhos"));
    if (moral.regra) {
      secMoral.appendChild(el("p", "ccm-consulta-nota", moral.regra));
    }
    const listaPerfis = el("div", "ccm-tabela-lista");
    (moral.perfis || []).forEach((perfil) => {
      const item = el("div", "ccm-tabela-item");
      item.appendChild(el("span", "ccm-faixa-badge", "Moral " + String(perfil.valor)));
      const corpo = el("div", "ccm-tabela-texto");
      corpo.appendChild(el("div", "ccm-item-npc-nome", perfil.rotulo || ""));
      if (perfil.exemplos) {
        corpo.appendChild(el("div", "ccm-consulta-detalhe", perfil.exemplos));
      }
      item.appendChild(corpo);
      listaPerfis.appendChild(item);
    });
    secMoral.appendChild(listaPerfis);

    if (Array.isArray(moral.gatilhos) && moral.gatilhos.length) {
      const boxGatilhos = el("div", "ccm-consulta-detalhe ccm-oraculo-lista-box");
      boxGatilhos.appendChild(el("strong", "", "Quando testar Moral:"));
      const ul = el("ul", "ccm-oraculo-ul");
      moral.gatilhos.forEach((g) => ul.appendChild(el("li", "", g)));
      boxGatilhos.appendChild(ul);
      secMoral.appendChild(boxGatilhos);
    }
    containerTabelas.appendChild(secMoral);

    /* 3. Oráculo Sim/Não (1d20) */
    const orac = catalogo.oraculo_sim_nao || {};
    const desfechos = orac.desfechos || {};
    const secOrac = el("section", "ccm-oraculo-ref");
    secOrac.appendChild(el("h3", "ccm-coluna-titulo", "Oráculo Sim/Não (1d20)"));
    const listaProbs = el("div", "ccm-tabela-lista");
    (orac.probabilidades || []).forEach((prob) => {
      const item = el("div", "ccm-tabela-item");
      item.appendChild(el("span", "ccm-faixa-badge", prob.alvo_sim || ""));
      const corpo = el("div", "ccm-tabela-texto");
      corpo.appendChild(el("div", "ccm-item-npc-nome", prob.rotulo || ""));
      const resumo = (prob.faixas || [])
        .map((f) => {
          const faixaTxt = f.min === f.max ? String(f.min) : f.min + "–" + f.max;
          const info = desfechos[f.desfecho];
          return faixaTxt + ": " + (info ? info.rotulo : f.desfecho);
        })
        .join(" | ");
      corpo.appendChild(el("div", "ccm-consulta-detalhe", resumo));
      item.appendChild(corpo);
      listaProbs.appendChild(item);
    });
    secOrac.appendChild(listaProbs);

    const notaAcervo =
      "Acervo rápido ativo: " +
      String(catalogo.total_complicacoes || 0) +
      " complicações e " +
      String(catalogo.total_detalhes_curiosos || 0) +
      " detalhes curiosos para Cena Completa.";
    secOrac.appendChild(el("p", "ccm-consulta-meta", notaAcervo));
    containerTabelas.appendChild(secOrac);
  }

  function carregarCatalogo() {
    if (!containerTabelas) return Promise.resolve();
    carregandoCatalogo = true;
    limpar(containerTabelas);
    containerTabelas.appendChild(
      el("p", "ccm-resultado-carregando", "Carregando tabelas de referência...")
    );

    return fetch(URL_CATALOGO, { headers: { Accept: "application/json" } })
      .then((resp) => {
        if (!resp.ok) throw new Error("Falha ao carregar tabelas (" + resp.status + ").");
        return resp.json();
      })
      .then((dados) => {
        catalogo = dados;
        renderizarTabelas();
      })
      .catch((erro) => {
        limpar(containerTabelas);
        const msg = erro && erro.message ? erro.message : "Erro ao carregar tabelas.";
        containerTabelas.appendChild(el("p", "ccm-resultado-erro", msg));
      })
      .finally(() => {
        carregandoCatalogo = false;
      });
  }

  function montar(corpo) {
    estado = lerEstadoSalvo();
    limpar(corpo);

    /* Barra de abas principais */
    const tabs = el("div", "ccm-tabs");
    tabs.setAttribute("role", "tablist");
    tabs.setAttribute("aria-label", "Seções de Reação, Moral e Oráculo");

    [
      { id: "arbitrar", rotulo: "Arbitrar & Sortear" },
      { id: "tabelas", rotulo: "Tabelas de Referência" },
    ].forEach((def) => {
      const btn = el("button", "ccm-tab", def.rotulo);
      btn.type = "button";
      btn.setAttribute("role", "tab");
      btn.setAttribute("aria-selected", def.id === abaAtiva ? "true" : "false");
      btn.classList.toggle("ccm-tab--ativa", def.id === abaAtiva);
      btn.addEventListener("click", () => alternarAba(def.id));
      botoesAba.push({ id: def.id, botao: btn });
      tabs.appendChild(btn);
    });
    corpo.appendChild(tabs);

    /* ===== ABA 1: ARBITRAR & SORTEAR ===== */
    painelArbitrar = el("div", "ccm-painel-aba");
    painelArbitrar.setAttribute("role", "tabpanel");

    const form = el("div", "ccm-form");

    /* Seletor de modo */
    const grupoModo = el("div", "ccm-campo");
    grupoModo.appendChild(el("span", "ccm-campo-rotulo", "Ferramenta"));
    const chipsModo = el("div", "ccm-chips");
    chipsModo.setAttribute("role", "group");
    chipsModo.setAttribute("aria-label", "Selecionar ferramenta");

    MODOS_UI.forEach((m) => {
      const btn = el("button", "ccm-btn ccm-chip", m.rotulo);
      btn.type = "button";
      btn.addEventListener("click", () => alternarModoUi(m.id));
      botoesModoUi.push({ valor: m.id, botao: btn });
      chipsModo.appendChild(btn);
    });
    grupoModo.appendChild(chipsModo);
    form.appendChild(grupoModo);

    /* Subpainel: Reação (2d6) */
    const spReacao = el("div", "ccm-oraculo-subpainel");
    const stepMod = criarStepper(
      "Modificador de Carisma (−5 a +5)",
      "Diminuir modificador de Carisma",
      "Aumentar modificador de Carisma",
      (delta) => {
        estado.modificador = clamp(estado.modificador + delta, -5, 5);
        atualizarSteppers();
        salvarEstado();
      }
    );
    valMod = stepMod.val;
    spReacao.appendChild(stepMod.grupo);
    spReacao.appendChild(
      criarBotaoPrimario("🎲 Rolar Reação (2d6)", "ccm-oraculo-btn-reacao", rolarReacao)
    );
    subpaineis.reacao = spReacao;
    form.appendChild(spReacao);

    /* Subpainel: Moral (2d6) */
    const spMoral = el("div", "ccm-oraculo-subpainel");
    const grupoPerfis = el("div", "ccm-campo");
    grupoPerfis.appendChild(el("span", "ccm-campo-rotulo", "Perfil Rápido"));
    const chipsPerfis = el("div", "ccm-chips");
    chipsPerfis.setAttribute("role", "group");
    chipsPerfis.setAttribute("aria-label", "Perfis de Moral");
    PERFIS_MORAL_PADRAO.forEach((p) => {
      const btn = el("button", "ccm-btn ccm-chip", p.rotulo + " (" + p.valor + ")");
      btn.type = "button";
      btn.addEventListener("click", () => {
        estado.valor_moral = p.valor;
        atualizarSteppers();
        salvarEstado();
      });
      botoesPerfilMoral.push({ valor: p.valor, botao: btn });
      chipsPerfis.appendChild(btn);
    });
    grupoPerfis.appendChild(chipsPerfis);
    spMoral.appendChild(grupoPerfis);

    const stepMoral = criarStepper(
      "Valor de Moral (2 a 12)",
      "Diminuir valor de Moral",
      "Aumentar valor de Moral",
      (delta) => {
        estado.valor_moral = clamp(estado.valor_moral + delta, 2, 12);
        atualizarSteppers();
        salvarEstado();
      }
    );
    valMoral = stepMoral.val;
    spMoral.appendChild(stepMoral.grupo);
    spMoral.appendChild(
      criarBotaoPrimario("🎲 Testar Moral (2d6)", "ccm-oraculo-btn-moral", rolarMoral)
    );
    subpaineis.moral = spMoral;
    form.appendChild(spMoral);

    /* Subpainel: Oráculo Sim/Não (1d20) */
    const spSimNao = el("div", "ccm-oraculo-subpainel");
    const grupoPerg = el("div", "ccm-campo");
    const lblPerg = el("label", "ccm-campo-rotulo", "Pergunta (opcional)");
    lblPerg.setAttribute("for", "ccm-oraculo-pergunta");
    inputPergunta = el("input", "ccm-busca-input");
    inputPergunta.id = "ccm-oraculo-pergunta";
    inputPergunta.type = "text";
    inputPergunta.maxLength = 140;
    inputPergunta.placeholder = "Ex.: A porta está trancada?";
    grupoPerg.appendChild(lblPerg);
    grupoPerg.appendChild(inputPerg);
    spSimNao.appendChild(grupoPerg);

    const grupoProb = el("div", "ccm-campo");
    grupoProb.appendChild(el("span", "ccm-campo-rotulo", "Probabilidade"));
    const chipsProb = el("div", "ccm-chips");
    chipsProb.setAttribute("role", "group");
    chipsProb.setAttribute("aria-label", "Probabilidade do Oráculo");
    PROBABILIDADES_PADRAO.forEach((p) => {
      const btn = el("button", "ccm-btn ccm-chip", p.rotulo);
      btn.type = "button";
      btn.addEventListener("click", () => {
        estado.probabilidade = p.id;
        atualizarChips(botoesProb, estado.probabilidade);
        salvarEstado();
      });
      botoesProb.push({ valor: p.id, botao: btn });
      chipsProb.appendChild(btn);
    });
    grupoProb.appendChild(chipsProb);
    spSimNao.appendChild(grupoProb);
    spSimNao.appendChild(
      criarBotaoPrimario("🎲 Consultar Oráculo (1d20)", "ccm-oraculo-btn-sim-nao", rolarOraculo)
    );
    subpaineis.sim_nao = spSimNao;
    form.appendChild(spSimNao);

    /* Subpainel: Cena Completa & Complicação */
    const spCena = el("div", "ccm-oraculo-subpainel");
    const grupoBioma = el("div", "ccm-campo");
    const lblBioma = el("label", "ccm-campo-rotulo", "Bioma da Cena Completa");
    lblBioma.setAttribute("for", "ccm-oraculo-bioma");
    selectBioma = el("select", "ccm-select");
    selectBioma.id = "ccm-oraculo-bioma";
    BIOMAS_PADRAO.forEach((b) => {
      const opt = el("option", "", b.rotulo);
      opt.value = b.id;
      selectBioma.appendChild(opt);
    });
    selectBioma.value = estado.bioma;
    selectBioma.addEventListener("change", () => {
      estado.bioma = selectBioma.value;
      salvarEstado();
    });
    grupoBioma.appendChild(lblBioma);
    grupoBioma.appendChild(selectBioma);
    spCena.appendChild(grupoBioma);

    const acoesCena = el("div", "ccm-oraculo-acoes-duplas");
    acoesCena.appendChild(
      criarBotaoPrimario("🎲 Sortear Cena Completa", "ccm-oraculo-btn-cena", sortearCena)
    );
    const btnComp = el("button", "ccm-btn ccm-btn--gerar", "⚡ Sortear Complicação Rápida");
    btnComp.type = "button";
    btnComp.id = "ccm-oraculo-btn-complicacao";
    btnComp.addEventListener("click", sortearComplicacao);
    acoesCena.appendChild(btnComp);
    spCena.appendChild(acoesCena);
    subpaineis.cena = spCena;
    form.appendChild(spCena);

    painelArbitrar.appendChild(form);

    containerSaida = el("div", "ccm-ferramenta-saida");
    containerSaida.setAttribute("aria-live", "polite");
    painelArbitrar.appendChild(containerSaida);

    corpo.appendChild(painelArbitrar);

    /* ===== ABA 2: TABELAS DE REFERÊNCIA ===== */
    painelTabelas = el("div", "ccm-painel-aba");
    painelTabelas.setAttribute("role", "tabpanel");
    painelTabelas.hidden = true;
    containerTabelas = el("div", "ccm-consulta-conteudo");
    painelTabelas.appendChild(containerTabelas);
    corpo.appendChild(painelTabelas);

    /* Estado inicial da UI */
    atualizarSteppers();
    atualizarChips(botoesProb, estado.probabilidade);
    alternarModoUi(estado.modo_ui);
    alternarAba(abaAtiva);
  }

  CCMestre.registrarFerramenta(ID, {
    aoAbrir({ corpo }) {
      if (!corpo) return;
      if (!montado) {
        montar(corpo);
        montado = true;
      }
    },
  });
})();
