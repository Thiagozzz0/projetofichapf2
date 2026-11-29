(() => {
  "use strict";

  const {
    ORDEM_ATRIBUTOS,
    NOMES_ATRIBUTOS,
    SIGLAS_ATRIBUTOS,
    escapeHtml,
    estado,
    atributosUI,
    equipamentosUI,
    magiasUI,
    exportacaoUI,
    renderizarFichaCC,
  } = window.CCApp;

  const {
    atualizarVisibilidadeModoEquipamentos,
    atualizarResumoEquipamentosAoVivo,
    renderizarEquipamentosUI,
  } = equipamentosUI;
  const { renderizarEtapaMagias } = magiasUI;
  const { exportarFormato } = exportacaoUI;

  function setupAcordeao() {
    if (window.matchMedia && window.matchMedia("(max-width: 640px)").matches) {
      ["cc-corpo-raca-classe", "cc-corpo-primarios"].forEach((id) => {
        document.getElementById(id)?.classList.add("oculto");
        const hdr = document.querySelector(`[data-cc-toggle="${id}"]`);
        if (hdr) hdr.setAttribute("aria-expanded", "false");
      });
    }
    document.querySelectorAll("[data-cc-toggle]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const alvoId = btn.getAttribute("data-cc-toggle");
        const corpo = document.getElementById(alvoId);
        if (!corpo) return;
        const aberto = !corpo.classList.contains("oculto");
        corpo.classList.toggle("oculto", aberto);
        btn.setAttribute("aria-expanded", String(!aberto));
      });
    });
  }

  function obterClasseAtual() {
    return (estado.opcoes?.classes || []).find((c) => c.id === estado.classe_id) || null;
  }

  function obterRacaAtual() {
    return (estado.opcoes?.racas || []).find((r) => r.id === estado.raca_id) || null;
  }

  window.CCApp.obterClasseAtual = obterClasseAtual;
  window.CCApp.obterRacaAtual = obterRacaAtual;

  function atualizarResumosEtapas() {
    const raca = obterRacaAtual();
    const cls = obterClasseAtual();
    const resRC = document.getElementById("resumo-cc-raca-classe");
    if (resRC) {
      const rTxt = estado.raca_id === "aleatorio" ? "Raça Aleatória" : (raca ? raca.nome : "Raça");
      const cTxt = estado.classe_id === "aleatorio" ? "Classe Aleatória" : (cls ? cls.nome : "Classe");
      const nTxt =
        estado.nivel === "aleatorio"
          ? "Nv. 1–12"
          : estado.nivel === "aleatorio_24"
            ? "Nv. 1–24"
            : `Nv. ${estado.nivel}`;
      resRC.textContent = `${rTxt} • ${cTxt} ${nTxt}`;
    }

    const resPrim = document.getElementById("resumo-cc-primarios");
    if (resPrim) {
      if (!raca || !cls) {
        resPrim.textContent = "Automático (sorteio)";
      } else {
        const total = raca.total_atributos_primarios || 2;
        resPrim.textContent = `${total} Primários (${SIGLAS_ATRIBUTOS[cls.atributo_principal]} + livres)`;
      }
    }

    const resEq = document.getElementById("resumo-cc-equipamentos");
    if (resEq) {
      if (estado.modo_equipamentos === "procedural") {
        resEq.textContent = "Procedural (kit classe)";
      } else if (estado.modo_equipamentos === "aleatorio") {
        resEq.textContent = "Aleatório (dentro do ouro)";
      } else {
        const qtd =
          (estado.armadura_id ? 1 : 0) +
          (estado.escudo_id ? 1 : 0) +
          (estado.elmo_id ? 1 : 0) +
          estado.armas_ids.length +
          estado.itens_ids.length;
        resEq.textContent = `${qtd} ite${qtd === 1 ? "m" : "ns"} manual`;
      }
    }

    const resMag = document.getElementById("resumo-cc-magias");
    if (resMag) {
      if (estado.classe_id === "aleatorio") {
        resMag.textContent = estado.modo_feiticos === "aleatorio" ? "Aleatório (se conjurador)" : "Procedural (se conjurador)";
      } else if (!cls || !cls.conjurador) {
        resMag.textContent = "Não conjurador";
      } else {
        resMag.textContent =
          estado.modo_feiticos === "aleatorio"
            ? "Aleatório"
            : estado.modo_feiticos === "manual"
              ? "Manual"
              : "Procedural";
      }
    }
  }

  window.CCApp.atualizarResumosEtapas = atualizarResumosEtapas;

  function renderizarControlesMeioElfo() {
    const box = document.getElementById("cc-box-meio-elfo");
    const boxSec = document.getElementById("cc-box-meio-elfo-secundario");
    const selSec = document.getElementById("cc-meio-elfo-secundario");
    if (!box) return;

    const isME = estado.raca_id === "meio_elfo";
    box.classList.toggle("oculto", !isME);
    if (!isME) return;

    const linHumana = estado.linhagem_meio_elfo === "humana";
    if (boxSec) boxSec.classList.toggle("oculto", !linHumana);

    if (linHumana && selSec) {
      const cls = obterClasseAtual();
      const prims = new Set([cls?.atributo_principal, ...estado.primariosEscolhidos].filter(Boolean));
      const secs = ORDEM_ATRIBUTOS.filter((a) => !prims.has(a));
      if (!secs.includes(estado.atributo_secundario_meio_elfo)) {
        estado.atributo_secundario_meio_elfo = secs[0] || "";
      }
      selSec.innerHTML = secs
        .map((a) => `<option value="${a}" ${a === estado.atributo_secundario_meio_elfo ? "selected" : ""}>${escapeHtml(NOMES_ATRIBUTOS[a])}</option>`)
        .join("");
    }
  }

  function renderizarPrimariosSIEGE() {
    const container = document.getElementById("cc-primarios-container");
    const info = document.getElementById("cc-primarios-info");
    if (!container || !estado.opcoes) return;

    const raca = obterRacaAtual();
    const cls = obterClasseAtual();
    if (!raca || !cls) {
      if (info) {
        info.textContent = "Como a Raça ou Classe está em Aleatório, os Atributos Primários serão escolhidos automaticamente ao gerar a ficha.";
      }
      container.innerHTML = "";
      return;
    }

    const obrigatorio = cls.atributo_principal;
    const qtdLivres = Number(raca.primarios_escolha_jogador || 1);

    // Mantém apenas escolhidos válidos que não sejam o obrigatório
    estado.primariosEscolhidos = estado.primariosEscolhidos
      .filter((a) => a !== obrigatorio && ORDEM_ATRIBUTOS.includes(a))
      .slice(0, qtdLivres);

    if (info) {
      info.innerHTML = `Atributo fixo da classe (${escapeHtml(cls.nome)}): <strong>${escapeHtml(NOMES_ATRIBUTOS[obrigatorio])}</strong>. Como <strong>${escapeHtml(raca.nome)}</strong>, escolha mais <strong>${qtdLivres}</strong> atributo(s) primário(s) livre(s).`;
    }

    container.innerHTML = ORDEM_ATRIBUTOS.map((attr) => {
      const isObr = attr === obrigatorio;
      const checked = isObr || estado.primariosEscolhidos.includes(attr);
      return `
        <label class="cc-check-pill">
          <input
            type="checkbox"
            value="${attr}"
            data-primario-check="${attr}"
            ${checked ? "checked" : ""}
            ${isObr ? "disabled" : ""}
          >
          <span>${SIGLAS_ATRIBUTOS[attr]} — ${escapeHtml(NOMES_ATRIBUTOS[attr])}${isObr ? " (Classe)" : ""}</span>
        </label>
      `;
    }).join("");

    container.querySelectorAll("[data-primario-check]").forEach((chk) => {
      chk.addEventListener("change", () => {
        const selecionados = Array.from(container.querySelectorAll("[data-primario-check]:not(:disabled):checked")).map(
          (el) => el.value
        );
        if (selecionados.length > qtdLivres) {
          chk.checked = false;
          return;
        }
        estado.primariosEscolhidos = selecionados;
        atributosUI.renderizarGridAtributos(window.CCApp._onAtributosAlterados);
        renderizarControlesMeioElfo();
        atualizarResumoEquipamentosAoVivo();
        atualizarResumosEtapas();
      });
    });
  }

  function montarPayloadGeracao() {
    const parseListaTxt = (id) =>
      (document.getElementById(id)?.value || "")
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);

    const ouroManualEl = document.getElementById("cc-ouro-manual");
    const ouroManualVal =
      estado.modo_ouro === "manual" && ouroManualEl && ouroManualEl.value !== ""
        ? Number(ouroManualEl.value)
        : null;

    return {
      nome: document.getElementById("cc-nome")?.value || "Herói de C&C",
      titulos: document.getElementById("cc-titulos")?.value || "",
      jogador: document.getElementById("cc-jogador")?.value || "",
      raca_id: estado.raca_id,
      linhagem_meio_elfo: estado.raca_id === "meio_elfo" ? estado.linhagem_meio_elfo : null,
      atributo_secundario_meio_elfo:
        estado.raca_id === "meio_elfo" && estado.linhagem_meio_elfo === "humana"
          ? estado.atributo_secundario_meio_elfo
          : null,
      classe_id: estado.classe_id,
      nivel: estado.nivel,
      disposicao_id: estado.disposicao_id,
      metodo_geracao: estado.metodo_geracao,
      regra_pv: estado.regra_pv,
      atributos_base: { ...estado.valoresBase },
      primarios_escolhidos: [...estado.primariosEscolhidos],
      armadura_id: estado.modo_equipamentos === "manual" ? (estado.armadura_id || null) : null,
      escudo_id: estado.modo_equipamentos === "manual" ? (estado.escudo_id || null) : null,
      elmo_id: estado.modo_equipamentos === "manual" ? (estado.elmo_id || null) : null,
      armas_ids: estado.modo_equipamentos === "manual" ? [...estado.armas_ids] : [],
      itens_ids: estado.modo_equipamentos === "manual" ? [...estado.itens_ids] : [],
      modo_equipamentos: estado.modo_equipamentos,
      modo_ouro: estado.modo_ouro === "manual" ? "media" : estado.modo_ouro,
      ouro_manual_po: ouroManualVal,
      modo_feiticos: estado.modo_feiticos,
      auto_completar_feiticos: estado.modo_feiticos === "procedural",
      feiticos_escolhidos: estado.modo_feiticos === "manual" ? estado.feiticos_escolhidos : {},
      itens_magicos: parseListaTxt("cc-itens-magicos"),
      pocoes: parseListaTxt("cc-pocoes"),
      anotacoes: document.getElementById("cc-anotacoes")?.value || "",
    };
  }

  async function iniciar() {
    setupAcordeao();

    window.CCApp._onAtributosAlterados = () => {
      renderizarEtapaMagias();
      atualizarResumoEquipamentosAoVivo();
    };

    const resp = await fetch("/api/cc/opcoes");
    const opcoes = await resp.json();
    estado.opcoes = opcoes;

    function popularSelectNiveis(selId, valorInicial = "1") {
      const sel = document.getElementById(selId);
      if (!sel) return;
      let opts = "";
      for (let nv = 1; nv <= 24; nv += 1) {
        opts += `<option value="${nv}">${nv}º Nível</option>`;
      }
      opts += `<option value="aleatorio">Aleatório (Níveis 1 a 12)</option>`;
      opts += `<option value="aleatorio_24">Aleatório (Níveis 1 a 24)</option>`;
      sel.innerHTML = opts;
      sel.value = String(valorInicial);
    }

    // Popular selects principais (com opções Aleatório iguais ao PF2e)
    const selRaca = document.getElementById("cc-raca");
    if (selRaca) {
      selRaca.innerHTML =
        `<option value="aleatorio">Aleatória (sortear raça)</option>` +
        opcoes.racas
          .map((r) => `<option value="${escapeHtml(r.id)}">${escapeHtml(r.nome)} (${r.total_atributos_primarios} Primários, Mov. ${r.movimento_m}m)</option>`)
          .join("");
      selRaca.value = estado.raca_id;
    }

    const selClasse = document.getElementById("cc-classe");
    if (selClasse) {
      selClasse.innerHTML =
        `<option value="aleatorio">Aleatória (sortear classe)</option>` +
        opcoes.classes
          .map((c) => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.nome)} (${SIGLAS_ATRIBUTOS[c.atributo_principal]}, ${c.dado_vida})</option>`)
          .join("");
      selClasse.value = estado.classe_id;
    }

    popularSelectNiveis("cc-nivel", "1");
    popularSelectNiveis("cc-proc-nivel", "1");

    const selDisp = document.getElementById("cc-disposicao");
    if (selDisp) {
      selDisp.innerHTML =
        `<option value="aleatorio">Aleatória (compatível com a classe)</option>` +
        opcoes.disposicoes
          .map((d) => `<option value="${escapeHtml(d.id)}">${escapeHtml(d.nome)}</option>`)
          .join("");
      selDisp.value = estado.disposicao_id;
    }

    function atualizarDescricaoHP(regraId) {
      const descEl = document.getElementById("cc-regra-pv-desc");
      if (!descEl) return;
      if (regraId === "aleatorio") {
        descEl.textContent = "Sorteia aleatoriamente uma das regras de Pontos de Vida disponíveis no momento da geração.";
        return;
      }
      const encontrada = (opcoes.regras_pv || []).find((p) => p.id === regraId);
      if (encontrada?.descricao) descEl.textContent = encontrada.descricao;
    }

    const htmlOpcoesPV =
      `<option value="aleatorio">Aleatória (sortear estilo de HP)</option>` +
      opcoes.regras_pv
        .map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.nome)}</option>`)
        .join("");

    const selPV = document.getElementById("cc-regra-pv");
    if (selPV) {
      selPV.innerHTML = htmlOpcoesPV;
      selPV.value = estado.regra_pv;
      atualizarDescricaoHP(estado.regra_pv);
    }

    // Painel Geração Rápida Procedural
    const selProcMetodo = document.getElementById("cc-proc-metodo");
    if (selProcMetodo) {
      selProcMetodo.innerHTML =
        `<option value="aleatorio">Aleatório (sortear estilo de dados)</option>` +
        (opcoes.metodos_atributos || [])
          .map((m) => `<option value="${escapeHtml(m.id)}">${escapeHtml(m.nome)}</option>`)
          .join("");
      selProcMetodo.value = estado.metodo_geracao;
      selProcMetodo.addEventListener("change", () => {
        if (selProcMetodo.value !== "aleatorio") {
          estado.metodo_geracao = selProcMetodo.value;
          atributosUI.rolarOuInicializarAtributos();
        }
      });
    }

    const selProcPV = document.getElementById("cc-proc-regra-pv");
    if (selProcPV) {
      selProcPV.innerHTML = htmlOpcoesPV;
      selProcPV.value = estado.regra_pv;
      selProcPV.addEventListener("change", () => {
        estado.regra_pv = selProcPV.value;
        if (selPV) selPV.value = estado.regra_pv;
        atualizarDescricaoHP(estado.regra_pv);
      });
    }

    const selProcPapel = document.getElementById("cc-proc-papel");
    if (selProcPapel) {
      selProcPapel.innerHTML = (opcoes.papeis_procedurais || [])
        .map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.nome)}</option>`)
        .join("");
    }

    const selProcClasse = document.getElementById("cc-proc-classe");
    if (selProcClasse) {
      selProcClasse.innerHTML =
        `<option value="">Aleatória (conforme papel/dados)</option>` +
        opcoes.classes
          .map((c) => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.nome)}</option>`)
          .join("");
    }

    const selProcRaca = document.getElementById("cc-proc-raca");
    if (selProcRaca) {
      selProcRaca.innerHTML =
        `<option value="">Aleatória</option>` +
        opcoes.racas
          .map((r) => `<option value="${escapeHtml(r.id)}">${escapeHtml(r.nome)}</option>`)
          .join("");
    }

    function alternarAbaCriacao(aba) {
      const modo = aba === "procedural" ? "procedural" : "manual";
      const formManual = document.getElementById("form-cc-gerador");
      const painelProc = document.getElementById("cc-painel-procedural");
      document.querySelectorAll("[data-cc-aba]").forEach((btn) => {
        const ativo = btn.getAttribute("data-cc-aba") === modo;
        btn.classList.toggle("ativo", ativo);
        btn.setAttribute("aria-selected", String(ativo));
      });
      if (formManual) formManual.classList.toggle("oculto", modo !== "manual");
      if (painelProc) painelProc.classList.toggle("oculto", modo !== "procedural");
      if (modo === "procedural") {
        if (selProcPV) selProcPV.value = estado.regra_pv;
        if (selProcMetodo && selProcMetodo.value !== "aleatorio") {
          selProcMetodo.value = estado.metodo_geracao;
        }
      }
    }

    document.querySelectorAll("[data-cc-aba]").forEach((btn) => {
      btn.addEventListener("click", () => {
        alternarAbaCriacao(btn.getAttribute("data-cc-aba"));
      });
    });

    function conectarBotoesFicha() {
      document.getElementById("btn-cc-editar-passo")?.addEventListener("click", () => {
        alternarAbaCriacao("manual");
        document.querySelector(".cc-painel-montador")?.scrollIntoView({ behavior: "smooth", block: "start" });
      });
      document.getElementById("btn-cc-export-pdf")?.addEventListener("click", () => exportarFormato("pdf"));
      document.getElementById("btn-cc-export-docx")?.addEventListener("click", () => exportarFormato("docx"));
      document.getElementById("btn-cc-export-txt")?.addEventListener("click", () => exportarFormato("txt-pdf"));
      document.getElementById("btn-cc-imprimir")?.addEventListener("click", () => window.print());
    }

    function sincronizarEstadoComPayloadProcedural(ficha) {
      const mp = ficha.meta_procedural || {};
      const pl = mp.payload_gerado || {};
      estado.metodo_geracao = pl.metodo_geracao || estado.metodo_geracao;
      estado.valoresBase = { ...(pl.atributos_base || estado.valoresBase) };
      estado.rolagens = mp.rolagens || [];
      estado.raca_id = pl.raca_id || estado.raca_id;
      estado.linhagem_meio_elfo = pl.linhagem_meio_elfo || "elfica";
      estado.atributo_secundario_meio_elfo = pl.atributo_secundario_meio_elfo || "";
      estado.classe_id = pl.classe_id || estado.classe_id;
      estado.nivel = Number(pl.nivel || 1);
      estado.disposicao_id = pl.disposicao_id || "neutro";
      estado.regra_pv = pl.regra_pv || estado.regra_pv;
      estado.primariosEscolhidos = [...(pl.primarios_escolhidos || [])];
      estado.armadura_id = pl.armadura_id || "";
      estado.escudo_id = pl.escudo_id || "";
      estado.elmo_id = pl.elmo_id || "";
      estado.armas_ids = [...(pl.armas_ids || [])];
      estado.itens_ids = [...(pl.itens_ids || [])];
      estado.modo_ouro = pl.modo_ouro || "manual";
      estado.ouro_manual_po = pl.ouro_manual_po ?? null;
      estado.modo_equipamentos = pl.modo_equipamentos || "procedural";
      estado.modo_feiticos = pl.modo_feiticos || "procedural";
      estado.auto_completar_feiticos = estado.modo_feiticos === "procedural";
      estado.feiticos_escolhidos = { ...(pl.feiticos_escolhidos || {}) };

      const setVal = (id, v) => {
        const el = document.getElementById(id);
        if (el) el.value = v ?? "";
      };
      setVal("cc-nome", pl.nome);
      setVal("cc-titulos", pl.titulos);
      setVal("cc-raca", estado.raca_id);
      setVal("cc-classe", estado.classe_id);
      setVal("cc-nivel", estado.nivel);
      setVal("cc-disposicao", estado.disposicao_id);
      setVal("cc-regra-pv", estado.regra_pv);
      setVal("cc-proc-regra-pv", estado.regra_pv);
      atualizarDescricaoHP(estado.regra_pv);
      setVal("cc-meio-elfo-linhagem", estado.linhagem_meio_elfo);
      setVal("cc-proc-metodo", estado.metodo_geracao);

      setVal("cc-modo-ouro", estado.modo_ouro);
      document.getElementById("cc-box-ouro-manual")?.classList.toggle("oculto", estado.modo_ouro !== "manual");
      if (estado.ouro_manual_po !== null) setVal("cc-ouro-manual", estado.ouro_manual_po);

      setVal("cc-modo-equipamentos", estado.modo_equipamentos);
      atualizarVisibilidadeModoEquipamentos();
      setVal("cc-modo-feiticos", estado.modo_feiticos);

      atributosUI.renderizarMetodosAtributos();
      atributosUI.renderizarGridAtributos(window.CCApp._onAtributosAlterados);
      renderizarPrimariosSIEGE();
      renderizarControlesMeioElfo();
      renderizarEquipamentosUI();
      renderizarEtapaMagias();
      atualizarResumosEtapas();
    }

    async function executarProcedural(tudoAleatorio = false) {
      const erroBox = document.getElementById("cc-erro-geracao");
      if (erroBox) {
        erroBox.classList.add("oculto");
        erroBox.textContent = "";
      }
      try {
        const seedTxt = document.getElementById("cc-proc-seed")?.value?.trim();
        const nvProcRaw = document.getElementById("cc-proc-nivel")?.value || "1";
        const body = tudoAleatorio
          ? {
              metodo_geracao: "aleatorio",
              papel: "qualquer",
              classe_id: "aleatorio",
              raca_id: "aleatorio",
              nivel: nvProcRaw.startsWith("aleatorio") ? nvProcRaw : "aleatorio",
              disposicao_id: "aleatorio",
              regra_pv: "aleatorio",
              modo_equipamentos: "aleatorio",
              modo_feiticos: "aleatorio",
              seed: seedTxt ? Number(seedTxt) : null,
            }
          : {
              metodo_geracao: document.getElementById("cc-proc-metodo")?.value || estado.metodo_geracao,
              papel: document.getElementById("cc-proc-papel")?.value || "qualquer",
              classe_id: document.getElementById("cc-proc-classe")?.value || null,
              raca_id: document.getElementById("cc-proc-raca")?.value || null,
              nivel: nvProcRaw.startsWith("aleatorio") ? nvProcRaw : (parseInt(nvProcRaw, 10) || 1),
              regra_pv: document.getElementById("cc-proc-regra-pv")?.value || estado.regra_pv,
              modo_equipamentos: estado.modo_equipamentos === "manual" ? "procedural" : estado.modo_equipamentos,
              modo_feiticos: estado.modo_feiticos === "manual" ? "procedural" : estado.modo_feiticos,
              seed: seedTxt ? Number(seedTxt) : null,
            };
        const r = await fetch("/api/cc/procedural", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
        const ficha = await r.json();
        if (!r.ok) throw new Error(ficha.erro || "Erro ao gerar personagem procedural.");

        estado.fichaAtual = ficha;
        sincronizarEstadoComPayloadProcedural(ficha);
        renderizarFichaCC(ficha);
        conectarBotoesFicha();
        document.getElementById("cc-ficha-pronta")?.scrollIntoView({ behavior: "smooth", block: "start" });
      } catch (err) {
        if (erroBox) {
          erroBox.textContent = err.message || String(err);
          erroBox.classList.remove("oculto");
        }
      }
    }

    document.getElementById("btn-cc-procedural")?.addEventListener("click", () => executarProcedural(false));
    document.getElementById("btn-cc-aleatorio-total")?.addEventListener("click", () => executarProcedural(true));
    document.getElementById("btn-cc-gerar-aleatorio")?.addEventListener("click", () => executarProcedural(true));

    // Eventos dos controles
    selRaca?.addEventListener("change", () => {
      estado.raca_id = selRaca.value;
      renderizarPrimariosSIEGE();
      renderizarControlesMeioElfo();
      atributosUI.renderizarGridAtributos(window.CCApp._onAtributosAlterados);
      renderizarEtapaMagias();
      atualizarResumoEquipamentosAoVivo();
      atualizarResumosEtapas();
    });

    document.getElementById("cc-meio-elfo-linhagem")?.addEventListener("change", (e) => {
      estado.linhagem_meio_elfo = e.target.value;
      renderizarControlesMeioElfo();
      atributosUI.renderizarGridAtributos(window.CCApp._onAtributosAlterados);
      renderizarEtapaMagias();
    });

    document.getElementById("cc-meio-elfo-secundario")?.addEventListener("change", (e) => {
      estado.atributo_secundario_meio_elfo = e.target.value;
    });

    selClasse?.addEventListener("change", () => {
      estado.classe_id = selClasse.value;
      estado.feiticos_escolhidos = {};
      renderizarPrimariosSIEGE();
      renderizarControlesMeioElfo();
      atributosUI.renderizarGridAtributos(window.CCApp._onAtributosAlterados);
      renderizarEtapaMagias();
      atualizarResumoEquipamentosAoVivo();
      atualizarResumosEtapas();
    });

    document.getElementById("cc-nivel")?.addEventListener("change", (e) => {
      const val = e.target.value;
      if (val === "aleatorio" || val === "aleatorio_24") {
        estado.nivel = val;
      } else {
        let nv = parseInt(val, 10) || 1;
        nv = Math.max(1, Math.min(24, nv));
        e.target.value = String(nv);
        estado.nivel = nv;
      }
      renderizarEtapaMagias();
      atualizarResumosEtapas();
    });

    selDisp?.addEventListener("change", () => {
      estado.disposicao_id = selDisp.value;
    });

    selPV?.addEventListener("change", () => {
      estado.regra_pv = selPV.value;
      if (selProcPV) selProcPV.value = estado.regra_pv;
      atualizarDescricaoHP(estado.regra_pv);
    });

    document.getElementById("btn-cc-rolar-atributos")?.addEventListener("click", () => {
      atributosUI.rolarOuInicializarAtributos();
    });

    document.getElementById("btn-cc-otimizar-classe")?.addEventListener("click", () => {
      atributosUI.otimizarValoresParaClasseAtual();
    });

    document.getElementById("cc-armadura")?.addEventListener("change", (e) => {
      estado.armadura_id = e.target.value;
      atualizarResumoEquipamentosAoVivo();
      atualizarResumosEtapas();
    });
    document.getElementById("cc-escudo")?.addEventListener("change", (e) => {
      estado.escudo_id = e.target.value;
      atualizarResumoEquipamentosAoVivo();
      atualizarResumosEtapas();
    });
    document.getElementById("cc-elmo")?.addEventListener("change", (e) => {
      estado.elmo_id = e.target.value;
      atualizarResumoEquipamentosAoVivo();
      atualizarResumosEtapas();
    });

    document.getElementById("btn-cc-add-arma")?.addEventListener("click", () => {
      const sel = document.getElementById("cc-select-arma");
      if (sel && sel.value) {
        estado.armas_ids.push(sel.value);
        renderizarEquipamentosUI();
      }
    });

    document.getElementById("cc-busca-item")?.addEventListener("input", () => {
      renderizarEquipamentosUI();
    });

    document.getElementById("cc-modo-ouro")?.addEventListener("change", (e) => {
      estado.modo_ouro = e.target.value;
      document.getElementById("cc-box-ouro-manual")?.classList.toggle("oculto", estado.modo_ouro !== "manual");
    });

    document.getElementById("cc-modo-equipamentos")?.addEventListener("change", (e) => {
      estado.modo_equipamentos = e.target.value;
      atualizarVisibilidadeModoEquipamentos();
      atualizarResumosEtapas();
    });

    document.getElementById("cc-modo-feiticos")?.addEventListener("change", (e) => {
      estado.modo_feiticos = e.target.value;
      estado.auto_completar_feiticos = estado.modo_feiticos === "procedural";
      renderizarEtapaMagias();
    });

    // Submissão do formulário
    document.getElementById("form-cc-gerador")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const erroBox = document.getElementById("cc-erro-geracao");
      if (erroBox) {
        erroBox.classList.add("oculto");
        erroBox.textContent = "";
      }

      try {
        const payload = montarPayloadGeracao();
        const r = await fetch("/api/cc/gerar", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const dados = await r.json();
        if (!r.ok) {
          throw new Error(dados.erro || "Erro ao gerar a ficha.");
        }
        estado.fichaAtual = dados;
        renderizarFichaCC(dados);

        // Conectar botões de exportação e impressão recém-renderizados
        conectarBotoesFicha();

        document.getElementById("cc-ficha-pronta")?.scrollIntoView({ behavior: "smooth", block: "start" });
      } catch (err) {
        if (erroBox) {
          erroBox.textContent = err.message || String(err);
          erroBox.classList.remove("oculto");
        }
      }
    });

    // Renderizações iniciais
    atributosUI.renderizarMetodosAtributos();
    renderizarPrimariosSIEGE();
    renderizarControlesMeioElfo();
    atualizarVisibilidadeModoEquipamentos();
    renderizarEquipamentosUI();
    renderizarEtapaMagias();
    atualizarResumosEtapas();
    await atributosUI.rolarOuInicializarAtributos();
  }

  document.addEventListener("DOMContentLoaded", iniciar);
})();
