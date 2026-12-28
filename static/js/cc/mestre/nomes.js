/* Área do Mestre (Castle Keeper) — C&C
 * Ferramenta: Gerador de Nomes (#nomes) — Passo 5 (1º gerador real ponta a ponta).
 *
 * Molde de referência para os próximos geradores:
 *  - Constrói os controles via DOM (zero HTML interpretado).
 *  - Persiste filtros em CCMestre.armazenamento (`cc_mestre_v1`).
 *  - Chama CCMestre.resultado.executar(saida, "nomes", params), herdando
 *    Copiar, Sortear outro e Salvar do renderizador único.
 */
(() => {
  "use strict";

  const CCMestre = window.CCMestre;
  if (!CCMestre || typeof CCMestre.registrarFerramenta !== "function") return;

  const ID = "nomes";

  const OPCOES_PADRAO = {
    racas: [
      { id: "aleatoria", rotulo: "Qualquer raça" },
      { id: "humano", rotulo: "Humano" },
      { id: "anao", rotulo: "Anão" },
      { id: "elfo", rotulo: "Elfo" },
      { id: "gnomo", rotulo: "Gnomo" },
      { id: "halfling", rotulo: "Halfling" },
      { id: "meio_elfo", rotulo: "Meio-Elfo" },
      { id: "meio_orc", rotulo: "Meio-Orc" },
    ],
    generos: [
      { id: "aleatorio", rotulo: "Qualquer" },
      { id: "masculino", rotulo: "Masculino" },
      { id: "feminino", rotulo: "Feminino" },
    ],
    quantidades: [1, 3, 5],
  };

  const ESTADO_PADRAO = {
    raca: "aleatoria",
    genero: "aleatorio",
    incluir_alcunha: false,
    quantidade: 1,
  };

  let montado = false;
  let estado = { ...ESTADO_PADRAO };
  let selectRaca = null;
  let checkAlcunha = null;
  let botoesGenero = [];
  let botoesQtd = [];
  let containerSaida = null;

  function el(tag, classe, texto) {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto !== undefined && texto !== null) no.textContent = String(texto);
    return no;
  }

  function lerEstadoSalvo() {
    if (CCMestre.armazenamento && typeof CCMestre.armazenamento.lerEstado === "function") {
      const salvo = CCMestre.armazenamento.lerEstado(ID, null);
      if (salvo && typeof salvo === "object") {
        return {
          raca: typeof salvo.raca === "string" ? salvo.raca : ESTADO_PADRAO.raca,
          genero: typeof salvo.genero === "string" ? salvo.genero : ESTADO_PADRAO.genero,
          incluir_alcunha: Boolean(salvo.incluir_alcunha),
          quantidade: [1, 3, 5].includes(Number(salvo.quantidade)) ? Number(salvo.quantidade) : 1,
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

  function lerParametros() {
    if (selectRaca) estado.raca = selectRaca.value || "aleatoria";
    if (checkAlcunha) estado.incluir_alcunha = Boolean(checkAlcunha.checked);
    return {
      raca: estado.raca,
      genero: estado.genero,
      incluir_alcunha: Boolean(estado.incluir_alcunha),
      quantidade: estado.quantidade,
    };
  }

  function atualizarChips(botoes, valorAtivo) {
    botoes.forEach((item) => {
      const ativo = item.valor === valorAtivo;
      item.botao.setAttribute("aria-pressed", ativo ? "true" : "false");
      item.botao.classList.toggle("ccm-chip--ativo", ativo);
    });
  }

  function preencherRacas(listaRacas) {
    if (!selectRaca || !Array.isArray(listaRacas) || !listaRacas.length) return;
    const valorAtual = estado.raca;
    while (selectRaca.firstChild) selectRaca.removeChild(selectRaca.firstChild);
    listaRacas.forEach((r) => {
      const opt = el("option", null, r.rotulo);
      opt.value = r.id;
      selectRaca.appendChild(opt);
    });
    const existe = listaRacas.some((r) => r.id === valorAtual);
    selectRaca.value = existe ? valorAtual : "aleatoria";
    estado.raca = selectRaca.value;
  }

  async function sincronizarOpcoes() {
    try {
      const resp = await fetch("/api/cc/mestre/nomes/opcoes");
      if (!resp.ok) return;
      const dados = await resp.json();
      if (dados && Array.isArray(dados.racas)) {
        preencherRacas(dados.racas);
      }
    } catch (_) {
      /* mantém opções padrão caso a consulta falhe */
    }
  }

  function gerar() {
    if (!containerSaida || !CCMestre.resultado) return Promise.resolve([]);
    const params = lerParametros();
    salvarEstado();
    return CCMestre.resultado.executar(containerSaida, ID, params);
  }

  function montar(corpo) {
    if (!corpo || montado) return;
    montado = true;
    estado = lerEstadoSalvo();

    const form = el("form", "ccm-form");
    form.setAttribute("aria-label", "Filtros do Gerador de Nomes");
    form.addEventListener("submit", (ev) => {
      ev.preventDefault();
      gerar();
    });

    // Raça
    const campoRaca = el("div", "ccm-campo");
    const labelRaca = el("label", "ccm-campo-rotulo", "Raça");
    labelRaca.setAttribute("for", "ccm-nomes-raca");
    selectRaca = el("select", "ccm-select");
    selectRaca.id = "ccm-nomes-raca";
    preencherRacas(OPCOES_PADRAO.racas);
    selectRaca.addEventListener("change", () => {
      estado.raca = selectRaca.value || "aleatoria";
      salvarEstado();
    });
    campoRaca.appendChild(labelRaca);
    campoRaca.appendChild(selectRaca);
    form.appendChild(campoRaca);

    // Gênero (chips)
    const campoGenero = el("div", "ccm-campo");
    campoGenero.appendChild(el("span", "ccm-campo-rotulo", "Gênero"));
    const grupoGenero = el("div", "ccm-chips");
    grupoGenero.setAttribute("role", "group");
    grupoGenero.setAttribute("aria-label", "Gênero");
    botoesGenero = OPCOES_PADRAO.generos.map((g) => {
      const b = el("button", "ccm-chip", g.rotulo);
      b.type = "button";
      b.addEventListener("click", () => {
        estado.genero = g.id;
        atualizarChips(botoesGenero, estado.genero);
        salvarEstado();
      });
      grupoGenero.appendChild(b);
      return { valor: g.id, botao: b };
    });
    atualizarChips(botoesGenero, estado.genero);
    campoGenero.appendChild(grupoGenero);
    form.appendChild(campoGenero);

    // Quantidade (chips)
    const campoQtd = el("div", "ccm-campo");
    campoQtd.appendChild(el("span", "ccm-campo-rotulo", "Quantidade"));
    const grupoQtd = el("div", "ccm-chips");
    grupoQtd.setAttribute("role", "group");
    grupoQtd.setAttribute("aria-label", "Quantidade");
    botoesQtd = OPCOES_PADRAO.quantidades.map((qtd) => {
      const b = el("button", "ccm-chip", String(qtd));
      b.type = "button";
      b.addEventListener("click", () => {
        estado.quantidade = qtd;
        atualizarChips(botoesQtd, estado.quantidade);
        salvarEstado();
      });
      grupoQtd.appendChild(b);
      return { valor: qtd, botao: b };
    });
    atualizarChips(botoesQtd, estado.quantidade);
    campoQtd.appendChild(grupoQtd);
    form.appendChild(campoQtd);

    // Alcunha (checkbox mobile-first)
    const labelAlcunha = el("label", "ccm-check");
    checkAlcunha = el("input", "ccm-check-input");
    checkAlcunha.type = "checkbox";
    checkAlcunha.id = "ccm-nomes-alcunha";
    checkAlcunha.checked = Boolean(estado.incluir_alcunha);
    checkAlcunha.addEventListener("change", () => {
      estado.incluir_alcunha = Boolean(checkAlcunha.checked);
      salvarEstado();
    });
    labelAlcunha.appendChild(checkAlcunha);
    labelAlcunha.appendChild(el("span", null, "Incluir alcunha (ex.: o Bravo, Mão-de-Ferro)"));
    form.appendChild(labelAlcunha);

    const btnGerar = el("button", "ccm-btn ccm-btn--primario ccm-btn--gerar", "🎲 Gerar nomes");
    btnGerar.type = "submit";
    form.appendChild(btnGerar);

    containerSaida = el("div", "ccm-ferramenta-saida");
    containerSaida.setAttribute("aria-live", "polite");

    corpo.appendChild(form);
    corpo.appendChild(containerSaida);

    sincronizarOpcoes();
  }

  CCMestre.registrarFerramenta(ID, {
    aoAbrir(_tela, corpo) {
      montar(corpo);
    },
    gerar,
  });
})();
