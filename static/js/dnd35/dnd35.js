(() => {
  "use strict";

  const ORDEM_ATRIBUTOS = [
    ["forca", "FOR", "Força"],
    ["destreza", "DES", "Destreza"],
    ["constituicao", "CON", "Constituição"],
    ["inteligencia", "INT", "Inteligência"],
    ["sabedoria", "SAB", "Sabedoria"],
    ["carisma", "CAR", "Carisma"],
  ];

  const CUSTOS_POINT_BUY = {
    8: 0, 9: 1, 10: 2, 11: 3, 12: 4, 13: 5, 14: 6, 15: 8, 16: 10, 17: 13, 18: 16,
  };

  const state = {
    opcoes: null,
    etapaAtual: 1,
    fichaAtual: null,
    ultimosValoresRolados: null,
    catalogoMagiasClasse: {},
    buscaMagias: "",
    manual: {
      nome: "",
      jogador: "",
      raca_id: "humano",
      classe_id: "guerreiro",
      tendencia: "LB",
      deus: "",
      metodo_atributos: "valores_de_elite",
      orcamento_pontos: 28,
      atributos_base: {
        forca: 15,
        destreza: 14,
        constituicao: 13,
        inteligencia: 12,
        sabedoria: 10,
        carisma: 8,
      },
      graduacoes_pericias: {},
      talentos_escolhidos: [],
      talento_bonus_classe: "",
      talentos_especializacoes: {},
      armadura_id: "",
      escudo_id: "",
      armas_ids: [],
      modo_ouro: "media",
      dominios_ids: ["da_cura", "do_bem"],
      magias_escolhidas: { "0": [], "1": [] },
      magias_preview: null,
    },
  };

  const els = {
    statusApi: document.getElementById("dnd35-status-api"),
    feedback: document.getElementById("dnd35-feedback-modo"),
    painelProc: document.getElementById("dnd35-painel-procedural"),
    painelMan: document.getElementById("dnd35-painel-manual"),
    fichaContainer: document.getElementById("dnd35-ficha-container"),
  };

  function esc(val) {
    return String(val ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function mostrarFeedback(msg, isErro = false) {
    if (!els.feedback) return;
    els.feedback.textContent = msg;
    els.feedback.style.borderColor = isErro ? "#a52822" : "var(--dnd35-gold)";
    els.feedback.hidden = false;
  }

  function atualizarStat(chave, valor) {
    const el = document.querySelector(`[data-stat="${chave}"]`);
    if (el && typeof valor !== "undefined" && valor !== null) {
      el.textContent = String(valor);
    }
  }

  async function postJson(url, body) {
    const resp = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(body),
    });
    const data = await resp.json();
    if (!resp.ok) {
      throw new Error(data.erro || `Erro HTTP ${resp.status}`);
    }
    return data;
  }

  function fmtMod(v) {
    const n = Number(v || 0);
    return n > 0 ? `+${n}` : String(n);
  }

  function modAtr(val) {
    return Math.floor((Number(val || 10) - 10) / 2);
  }

  function getRaca(id) {
    return state.opcoes?.racas.find((r) => r.id === id);
  }

  function getClasse(id) {
    return state.opcoes?.classes.find((c) => c.id === id);
  }

  function normTexto(val) {
    return String(val || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .trim()
      .toLowerCase();
  }

  function obterPericiasDeClasseSet(classeId) {
    const cls = getClasse(classeId);
    const ids = new Set(cls?.pericias_de_classe_ids || []);
    if (ids.has("conhecimento_todos")) {
      ids.delete("conhecimento_todos");
      (state.opcoes?.pericias || []).forEach((p) => {
        if (String(p.id || "").startsWith("conhecimento_")) ids.add(p.id);
      });
    }
    return ids;
  }

  function proficienciasTalentosInferidosFront(cls) {
    const inf = new Set();
    const profs = cls?.proficiencias || {};
    (profs.armaduras || []).forEach((item) => {
      const txt = normTexto(item);
      if (txt.includes("leve")) inf.add("usar_armadura_leve");
      if (txt.includes("media")) {
        inf.add("usar_armadura_leve");
        inf.add("usar_armadura_media");
      }
      if (txt.includes("pesada")) inf.add("usar_armadura_pesada");
    });
    const escudos = (profs.escudos || []).map(normTexto).filter(Boolean);
    if (escudos.length) {
      inf.add("usar_escudo");
      if (escudos.some((x) => x.includes("incluindo escudos de corpo"))) {
        inf.add("usar_escudo_de_corpo");
      }
    }
    (profs.armas || []).forEach((item) => {
      const txt = normTexto(item);
      if (txt.includes("todas as armas simples")) inf.add("usar_armas_simples");
      if (txt.includes("todas as armas comuns")) inf.add("usar_arma_comum");
    });
    return inf;
  }

  function avaliarPreRequisitosTalentoFront(talento, possuidosSet) {
    const cls = getClasse(state.manual.classe_id);
    const cid = String(cls?.id || "");
    const est = atributosFinaisEstimados();
    const bba = Number(cls?.bba_nivel_1 ?? (cls?.bba_tipo === "alto" ? 1 : 0));
    const nivConj = Number(cls?.nivel_conjurador_nivel_1 ?? 0);
    const possuidosPrereq = new Set([...possuidosSet, ...proficienciasTalentosInferidosFront(cls)]);
    const habs = new Set();
    if (cid === "clerigo") habs.add("expulsar");

    const pr = talento?.pre_requisitos || {};
    const motivos = [];

    Object.entries(pr.atributos_min || {}).forEach(([atr, min]) => {
      const val = Number(est[atr]?.total || 0);
      if (val < Number(min)) motivos.push(`Requer ${atr.slice(0, 3).toUpperCase()} ≥ ${min} (atual ${val})`);
    });

    if (pr.bba_min !== null && typeof pr.bba_min !== "undefined" && bba < Number(pr.bba_min)) {
      motivos.push(`Requer BBA ≥ +${pr.bba_min} (atual +${bba})`);
    }
    if (
      pr.nivel_personagem_min !== null &&
      typeof pr.nivel_personagem_min !== "undefined" &&
      1 < Number(pr.nivel_personagem_min)
    ) {
      motivos.push(`Requer nível ≥ ${pr.nivel_personagem_min}`);
    }
    Object.entries(pr.nivel_classe_min || {}).forEach(([clsReq, nivMin]) => {
      const nivAtual = cid === String(clsReq).toLowerCase() ? 1 : 0;
      if (nivAtual < Number(nivMin)) motivos.push(`Requer ${clsReq} nv. ≥ ${nivMin}`);
    });
    if (
      pr.nivel_conjurador_min !== null &&
      typeof pr.nivel_conjurador_min !== "undefined" &&
      nivConj < Number(pr.nivel_conjurador_min)
    ) {
      motivos.push(`Requer conjurador nv. ≥ ${pr.nivel_conjurador_min} (atual ${nivConj})`);
    }
    Object.entries(pr.pericias_req || {}).forEach(([pid, gradMin]) => {
      const gradAtual = Number(state.manual.graduacoes_pericias[pid] || 0);
      if (gradAtual < Number(gradMin)) motivos.push(`Requer ${pid} ${gradMin} grad.`);
    });
    (pr.talentos_req || []).forEach((tidReq) => {
      const chave = String(tidReq).toLowerCase();
      if (!possuidosPrereq.has(chave)) motivos.push(`Requer talento '${chave}'`);
    });
    (pr.outros_req || []).forEach((outro) => {
      const txt = String(outro || "").trim();
      if (txt === "Habilidade Forma Selvagem") motivos.push("Requer Forma Selvagem");
      else if (txt === "Habilidade de expulsar ou fascinar criaturas" && !habs.has("expulsar")) {
        motivos.push("Requer Expulsar/Fascinar");
      } else if (
        (txt === "Foco em Magia (Conjuração)" || txt === "Foco em Magia na escola escolhida") &&
        !possuidosPrereq.has("foco_em_magia")
      ) {
        motivos.push("Requer Foco em Magia");
      }
    });

    return { elegivel: motivos.length === 0, motivos };
  }

  function atributosFinaisEstimados() {
    const raca = getRaca(state.manual.raca_id);
    const ajustes = raca?.ajustes_atributos || {};
    const out = {};
    ORDEM_ATRIBUTOS.forEach(([id]) => {
      let tot = Number(state.manual.atributos_base[id] || 10) + Number(ajustes[id] || 0);
      if (id === "inteligencia" && Number(ajustes[id] || 0) < 0 && tot < 3) tot = 3;
      if (tot < 1) tot = 1;
      out[id] = { total: tot, modificador: modAtr(tot), ajuste: Number(ajustes[id] || 0) };
    });
    return out;
  }

  function pontosPericiaTotaisEstimados() {
    const cls = getClasse(state.manual.classe_id);
    const raca = getRaca(state.manual.raca_id);
    if (!cls) return 4;
    const est = atributosFinaisEstimados();
    const porNv = Math.max(1, Number(cls.pericias_por_nivel || 2) + est.inteligencia.modificador);
    return porNv * 4 + Number(raca?.pontos_pericia_extras_nivel_1 || 0);
  }

  function aplicarPerfilPadraoClasse(classeId, sobrescreverEquip = true) {
    const perfil = state.opcoes?.perfis_classe?.[classeId];
    if (!perfil) return;
    const cls = getClasse(classeId);
    const permitidas = cls?.tendencia?.permitidas || [];
    if (permitidas.length && !permitidas.includes(state.manual.tendencia)) {
      state.manual.tendencia = perfil.tendencia_padrao || permitidas[0];
    }
    if (sobrescreverEquip) {
      state.manual.armadura_id = perfil.armadura || "";
      state.manual.escudo_id = perfil.escudo || "";
      state.manual.armas_ids = Array.isArray(perfil.armas) ? [...perfil.armas] : [];
    }
  }

  async function carregarStatusECatalogo() {
    try {
      const [statusResp, opcoesResp] = await Promise.all([
        fetch("/api/dnd35/status", { headers: { Accept: "application/json" } }),
        fetch("/api/dnd35/opcoes", { headers: { Accept: "application/json" } }),
      ]);
      if (statusResp.ok) {
        const dados = await statusResp.json();
        atualizarStat("racas", dados.racas);
        atualizarStat("classes", dados.classes);
        atualizarStat("pericias", dados.pericias);
        atualizarStat("talentos", dados.talentos);
        atualizarStat("magias", dados.magias);
        atualizarStat("dominios", dados.dominios);
        atualizarStat("metodos_atributos", dados.metodos_atributos);
        atualizarStat(
          "itens_combate",
          Number(dados.armas || 0) + Number(dados.armaduras || 0) + Number(dados.escudos || 0)
        );
        if (els.statusApi) {
          els.statusApi.textContent = dados.template_pdf_disponivel
            ? "API Online • Template PDF OK"
            : "API Online";
        }
      }
      if (opcoesResp.ok) {
        state.opcoes = await opcoesResp.json();
        inicializarSelects();
      }
    } catch {
      if (els.statusApi) els.statusApi.textContent = "Falha ao consultar API";
    }
  }

  function preencherSelect(id, itens, { vazioLabel = null, valueKey = "id", labelFn = (x) => x.nome } = {}) {
    const sel = document.getElementById(id);
    if (!sel) return;
    sel.innerHTML = "";
    if (vazioLabel !== null) {
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = vazioLabel;
      sel.appendChild(opt);
    }
    itens.forEach((item) => {
      const opt = document.createElement("option");
      opt.value = String(item[valueKey]);
      opt.textContent = labelFn(item);
      sel.appendChild(opt);
    });
  }

  function inicializarSelects() {
    const op = state.opcoes;
    if (!op) return;

    // Procedural
    preencherSelect("proc-raca", op.racas, { vazioLabel: "Aleatória" });
    preencherSelect("proc-classe", op.classes, { vazioLabel: "Aleatória" });
    preencherSelect("proc-metodo", op.metodos_atributos);

    // Manual
    preencherSelect("man-raca", op.racas);
    preencherSelect("man-classe", op.classes);
    preencherSelect("man-metodo", [
      { id: "manual", nome: "Manual (Livre)" },
      ...op.metodos_atributos,
    ]);
    preencherSelect("man-deus", op.deuses, {
      vazioLabel: "Nenhum / Filosofia",
      valueKey: "nome",
      labelFn: (d) => `${d.nome} (${d.tendencia_sigla})`,
    });
    preencherSelect("man-armadura", op.armaduras, {
      vazioLabel: "Nenhuma (Sem armadura)",
      labelFn: (a) => `${a.nome} (CA +${a.bonus_ca}, Pen. ${a.penalidade_armadura}, Falha ${a.falha_magia_arcana_pct}%)`,
    });
    preencherSelect("man-escudo", op.escudos, {
      vazioLabel: "Nenhum (Sem escudo)",
      labelFn: (e) => `${e.nome} (CA +${e.bonus_ca}, Pen. ${e.penalidade_armadura}, Falha ${e.falha_magia_arcana_pct}%)`,
    });
    preencherSelect("man-dominio-1", op.dominios, {
      labelFn: (d) => `${d.nome} (${d.magia_nivel_1?.nome || "—"})`,
    });
    preencherSelect("man-dominio-2", op.dominios, {
      labelFn: (d) => `${d.nome} (${d.magia_nivel_1?.nome || "—"})`,
    });

    aplicarPerfilPadraoClasse(state.manual.classe_id, true);
    sincronizarFormularioManual();
  }

  function atualizarTendenciasPermitidas() {
    const op = state.opcoes;
    const cls = getClasse(state.manual.classe_id);
    if (!op || !cls) return;
    const permitidas = new Set(cls.tendencia?.permitidas || []);
    const lista = op.tendencias.filter((t) => permitidas.size === 0 || permitidas.has(t.sigla));
    preencherSelect("man-tendencia", lista, {
      valueKey: "sigla",
      labelFn: (t) => `${t.sigla} — ${t.nome}`,
    });
    if (!lista.some((t) => t.sigla === state.manual.tendencia) && lista.length) {
      state.manual.tendencia = lista[0].sigla;
    }
    const sel = document.getElementById("man-tendencia");
    if (sel) sel.value = state.manual.tendencia;
  }

  function atualizarInfoRacaEClasse() {
    const r = getRaca(state.manual.raca_id);
    const c = getClasse(state.manual.classe_id);
    const boxR = document.getElementById("man-info-raca");
    const boxC = document.getElementById("man-info-classe");

    if (boxR && r) {
      const aj = Object.entries(r.ajustes_atributos || {})
        .map(([k, v]) => `${k.slice(0, 3).toUpperCase()} ${fmtMod(v)}`)
        .join(", ");
      boxR.innerHTML = `
        <strong>${esc(r.nome)}</strong> (${esc(r.tamanho)}, ${esc(r.deslocamento_m)} m)<br>
        Ajustes: ${esc(aj || "Nenhum")} • Visão: ${esc(r.visao || "Normal")}<br>
        Extras: ${r.talento_adicional_nivel_1 ? "+1 Talento no 1º nv." : "Padrão"}${r.pontos_pericia_extras_nivel_1 ? ` • +${esc(r.pontos_pericia_extras_nivel_1)} pts perícia` : ""}
      `;
    }

    if (boxC && c) {
      const bbaTxt = c.bba_tipo === "alto" ? "+1" : "+0";
      boxC.innerHTML = `
        <strong>${esc(c.nome)}</strong> (DV ${esc(c.dado_vida)}, BBA ${esc(bbaTxt)})<br>
        Resistências boas: ${esc((c.resistencias_boas || []).join(", ") || "—")}<br>
        Perícias: (${esc(c.pericias_por_nivel)} + INT) × 4 • Tendência: ${esc(c.tendencia?.regra || "Qualquer")}
      `;
    }
  }

  function renderEditorAtributos() {
    const grid = document.getElementById("man-atributos-grid");
    const statusEl = document.getElementById("man-atr-status");
    const orcWrap = document.getElementById("man-orcamento-wrap");
    if (!grid) return;

    const isPb = state.manual.metodo_atributos.includes("compra_por_pontos");
    if (orcWrap) {
      orcWrap.hidden = state.manual.metodo_atributos !== "compra_por_pontos_opcional";
    }
    const orcamento =
      state.manual.metodo_atributos === "compra_por_pontos_padrao"
        ? 25
        : Number(state.manual.orcamento_pontos || 28);

    const finais = atributosFinaisEstimados();
    let gastoPb = 0;
    let invalidoPb = false;

    grid.innerHTML = ORDEM_ATRIBUTOS.map(([id, sigla, nome]) => {
      const base = Number(state.manual.atributos_base[id] || 10);
      const fin = finais[id];
      if (isPb) {
        if (base < 8 || base > 18 || typeof CUSTOS_POINT_BUY[base] === "undefined") {
          invalidoPb = true;
        } else {
          gastoPb += CUSTOS_POINT_BUY[base];
        }
      }
      const ajTxt = fin.ajuste ? ` (Raça ${fmtMod(fin.ajuste)})` : "";
      return `
        <div class="dnd35-atr-card">
          <div class="dnd35-atr-card-topo">
            <span class="dnd35-atr-sigla">${esc(sigla)} — ${esc(nome)}</span>
            <span class="dnd35-atr-mod">${esc(fmtMod(fin.modificador))}</span>
          </div>
          <div class="dnd35-atr-input-row">
            <input type="number" min="3" max="20" data-atr-input="${esc(id)}" value="${esc(base)}" aria-label="Base de ${esc(nome)}">
            <span class="dnd35-hint" style="margin:0;">Final: <strong>${esc(fin.total)}</strong>${esc(ajTxt)}</span>
          </div>
        </div>`;
    }).join("");

    grid.querySelectorAll("[data-atr-input]").forEach((inp) => {
      inp.addEventListener("change", () => {
        const key = inp.getAttribute("data-atr-input");
        const val = Math.max(3, Math.min(20, Number(inp.value || 10)));
        state.manual.atributos_base[key] = val;
        renderEditorAtributos();
        renderEditorPericias();
        renderEditorTalentos();
        atualizarPreviewMagias();
      });
    });

    if (statusEl) {
      if (isPb) {
        statusEl.textContent = invalidoPb
          ? `Compra por Pontos: mantenha os atributos base entre 8 e 18 (Orçamento: ${orcamento} pts).`
          : `Compra por Pontos: ${gastoPb} / ${orcamento} pontos gastos (restam ${orcamento - gastoPb}).`;
      } else if (state.ultimosValoresRolados) {
        statusEl.textContent = `Valores gerados: [${state.ultimosValoresRolados.join(", ")}]. Use "Sugerir p/ Classe" ou ajuste manualmente.`;
      } else {
        statusEl.textContent = "Ajuste os valores base ou clique em Rolar / Sugerir para distribuir conforme a classe.";
      }
    }
  }

  function calcularPontosGastosPericias() {
    const deClasse = obterPericiasDeClasseSet(state.manual.classe_id);
    let gasto = 0;
    Object.entries(state.manual.graduacoes_pericias).forEach(([pid, grad]) => {
      const g = Number(grad || 0);
      if (g <= 0) return;
      const isCls = deClasse.has(pid) || (pid === "falar_idioma" && state.manual.classe_id === "bardo");
      gasto += isCls ? g : g * 2;
    });
    return gasto;
  }

  function renderEditorPericias() {
    const tbody = document.getElementById("man-pericias-tbody");
    const saldoEl = document.getElementById("man-pericias-saldo");
    if (!tbody || !state.opcoes) return;

    const deClasse = obterPericiasDeClasseSet(state.manual.classe_id);
    const est = atributosFinaisEstimados();
    const totalPts = pontosPericiaTotaisEstimados();
    const gastos = calcularPontosGastosPericias();

    if (saldoEl) {
      saldoEl.textContent = `Pontos: ${gastos} / ${totalPts} (Restam ${totalPts - gastos})`;
      saldoEl.style.color = gastos > totalPts ? "#a52822" : "var(--dnd35-accent)";
    }

    const busca = (document.getElementById("man-pericias-busca")?.value || "").trim().toLowerCase();
    const lista = state.opcoes.pericias.filter((p) => {
      if (!busca) return true;
      return (
        String(p.nome || "").toLowerCase().includes(busca) ||
        String(p.atributo_chave || "").toLowerCase().includes(busca)
      );
    });

    tbody.innerHTML = lista
      .map((p) => {
        const isCls = deClasse.has(p.id);
        const semAtributo = p.id === "falar_idioma" || !p.atributo_chave;
        const maxGrad =
          p.id === "falar_idioma"
            ? isCls
              ? totalPts
              : Math.max(0, Math.floor(totalPts / 2))
            : isCls
              ? 4
              : semAtributo
                ? Math.max(0, Math.floor(totalPts / 2))
                : 2;
        const step = isCls || semAtributo ? 1 : 0.5;
        const grad = Number(state.manual.graduacoes_pericias[p.id] || 0);

        let atrCelula = "—";
        let totEst = grad > 0 ? `${Math.trunc(grad)} idioma(s)` : "—";
        if (!semAtributo) {
          const modA = est[p.atributo_chave]?.modificador || 0;
          atrCelula = `${String(p.atributo_chave).slice(0, 3).toUpperCase()} (${fmtMod(modA)})`;
          totEst = p.somente_treinado && Math.trunc(grad) <= 0 ? "N/T" : fmtMod(Math.trunc(grad) + modA);
        }

        const tagTexto = isCls ? "Classe (1:1)" : semAtributo ? "Idioma (2:1)" : "Cruz. (2:1)";
        return `<tr>
          <td><strong>${esc(p.nome)}</strong>${p.somente_treinado ? " <small>(Trein.)</small>" : ""}</td>
          <td><span class="dnd35-tag-classe ${isCls ? "dnd35-tag-classe--sim" : "dnd35-tag-classe--nao"}">${esc(tagTexto)}</span></td>
          <td>${esc(atrCelula)}</td>
          <td>
            <input type="number" class="dnd35-grad-input" min="0" max="${esc(maxGrad)}" step="${esc(step)}" data-per-grad="${esc(p.id)}" value="${esc(grad)}" aria-label="Graduações em ${esc(p.nome)}">
          </td>
          <td><strong>${esc(totEst)}</strong></td>
        </tr>`;
      })
      .join("");

    tbody.querySelectorAll("[data-per-grad]").forEach((inp) => {
      inp.addEventListener("change", () => {
        const pid = inp.getAttribute("data-per-grad");
        const val = Math.max(0, Math.min(Number(inp.max), Number(inp.value || 0)));
        if (val > 0) {
          state.manual.graduacoes_pericias[pid] = val;
        } else {
          delete state.manual.graduacoes_pericias[pid];
        }
        renderEditorPericias();
        renderEditorTalentos();
      });
    });
  }

  function renderEspecializacoesTalentos(contagemTotal) {
    const wrap = document.getElementById("man-talentos-esp-wrap");
    if (!wrap || !state.opcoes) return;

    const specs = [
      {
        tid: "foco_em_pericia",
        titulo: "Foco em Perícia (+3)",
        itens: state.opcoes.pericias.filter((p) => p.id !== "falar_idioma"),
      },
      {
        tid: "foco_em_arma",
        titulo: "Foco em Arma (+1 ataque)",
        itens: state.opcoes.armas,
      },
    ];

    const blocos = [];
    specs.forEach(({ tid, titulo, itens }) => {
      const qtd = contagemTotal.get(tid) || 0;
      if (qtd <= 0) {
        delete state.manual.talentos_especializacoes[tid];
        return;
      }
      const atuais = Array.isArray(state.manual.talentos_especializacoes[tid])
        ? [...state.manual.talentos_especializacoes[tid]]
        : [];
      const padrao = itens[0]?.id || "";
      while (atuais.length < qtd) atuais.push(padrao);
      state.manual.talentos_especializacoes[tid] = atuais.slice(0, qtd);

      for (let i = 0; i < qtd; i += 1) {
        const selId = `man-esp-${tid}-${i}`;
        const label = qtd > 1 ? `${titulo} #${i + 1}` : titulo;
        const optsHtml = itens
          .map(
            (item) =>
              `<option value="${esc(item.id)}" ${item.id === state.manual.talentos_especializacoes[tid][i] ? "selected" : ""}>${esc(item.nome)}</option>`
          )
          .join("");
        blocos.push(`
          <label class="dnd35-campo" for="${esc(selId)}">
            <span>${esc(label)}</span>
            <select id="${esc(selId)}" data-esp-tid="${esc(tid)}" data-esp-idx="${esc(i)}">${optsHtml}</select>
          </label>
        `);
      }
    });

    if (!blocos.length) {
      wrap.hidden = true;
      wrap.innerHTML = "";
      return;
    }

    wrap.hidden = false;
    wrap.innerHTML = `<div class="dnd35-form-grid">${blocos.join("")}</div>`;
    wrap.querySelectorAll("[data-esp-tid]").forEach((sel) => {
      sel.addEventListener("change", () => {
        const tid = sel.getAttribute("data-esp-tid");
        const idx = Number(sel.getAttribute("data-esp-idx"));
        if (!Array.isArray(state.manual.talentos_especializacoes[tid])) {
          state.manual.talentos_especializacoes[tid] = [];
        }
        state.manual.talentos_especializacoes[tid][idx] = sel.value;
      });
    });
  }

  function renderEditorTalentos() {
    const listaEl = document.getElementById("man-talentos-lista");
    const slotsEl = document.getElementById("man-talentos-slots");
    const bonusWrap = document.getElementById("man-talento-bonus-wrap");
    const bonusSel = document.getElementById("man-talento-bonus");
    const bonusLbl = document.getElementById("man-talento-bonus-label");
    if (!listaEl || !state.opcoes) return;

    const raca = getRaca(state.manual.raca_id);
    const cid = state.manual.classe_id;
    const maxGerais = 1 + (raca?.talento_adicional_nivel_1 ? 1 : 0);
    const automaticos =
      cid === "mago"
        ? ["escrever_pergaminho"]
        : cid === "ranger"
          ? ["rastrear"]
          : cid === "monge"
            ? ["ataque_desarmado_aprimorado"]
            : [];

    if (slotsEl) {
      const extras = [];
      if (raca?.talento_adicional_nivel_1) extras.push("+1 Humano");
      if (cid === "guerreiro") extras.push("+1 Guerreiro");
      if (cid === "monge") extras.push("+1 Monge + At. Desarmado Aprim.");
      if (cid === "mago") extras.push("Escrever Pergaminho");
      if (cid === "ranger") extras.push("Rastrear");
      slotsEl.textContent = `Gerais: ${state.manual.talentos_escolhidos.length} / ${maxGerais}${extras.length ? ` (${extras.join(", ")})` : ""}`;
    }

    if (bonusWrap && bonusSel) {
      if (cid === "guerreiro") {
        bonusWrap.hidden = false;
        if (bonusLbl) bonusLbl.textContent = "Talento Adicional de Guerreiro (1º nível)";
        const opts = state.opcoes.talentos.filter((t) => t.talento_adicional_guerreiro);
        const possBonus = new Set([...automaticos, ...state.manual.talentos_escolhidos]);
        bonusSel.innerHTML = "";
        const optVazio = document.createElement("option");
        optVazio.value = "";
        optVazio.textContent = "Selecione um talento adicional...";
        bonusSel.appendChild(optVazio);

        let bonusAtualElegivel = false;
        opts.forEach((t) => {
          const av = avaliarPreRequisitosTalentoFront(t, possBonus);
          const opt = document.createElement("option");
          opt.value = t.id;
          opt.textContent = av.elegivel ? t.nome : `${t.nome} (${av.motivos[0]})`;
          opt.disabled = !av.elegivel;
          if (t.id === state.manual.talento_bonus_classe && av.elegivel) bonusAtualElegivel = true;
          bonusSel.appendChild(opt);
        });
        if (state.manual.talento_bonus_classe && !bonusAtualElegivel) {
          state.manual.talento_bonus_classe = "";
        }
        bonusSel.value = state.manual.talento_bonus_classe || "";
      } else if (cid === "monge") {
        bonusWrap.hidden = false;
        if (bonusLbl) bonusLbl.textContent = "Talento Adicional de Monge (1º nível)";
        const opts = state.opcoes.talentos.filter((t) => ["agarrar_aprimorado", "ataque_atordoante"].includes(t.id));
        preencherSelect("man-talento-bonus", opts);
        if (!["agarrar_aprimorado", "ataque_atordoante"].includes(state.manual.talento_bonus_classe)) {
          state.manual.talento_bonus_classe = "agarrar_aprimorado";
        }
        bonusSel.value = state.manual.talento_bonus_classe;
      } else {
        bonusWrap.hidden = true;
        state.manual.talento_bonus_classe = "";
      }
    }

    const possuidosBase = new Set([
      ...automaticos,
      ...(state.manual.talento_bonus_classe ? [state.manual.talento_bonus_classe] : []),
    ]);
    const contagemGerais = new Map();
    state.manual.talentos_escolhidos.forEach((tid) => {
      contagemGerais.set(tid, (contagemGerais.get(tid) || 0) + 1);
    });

    const busca = (document.getElementById("man-talentos-busca")?.value || "").trim().toLowerCase();
    const avaliados = state.opcoes.talentos
      .filter((t) => {
        if (!busca) return true;
        return t.nome.toLowerCase().includes(busca) || String(t.resumo || "").toLowerCase().includes(busca);
      })
      .map((t) => {
        const qtdAtual = contagemGerais.get(t.id) || 0;
        const jaTemFixo = possuidosBase.has(t.id);
        const possuidosParaTalento = new Set([
          ...possuidosBase,
          ...state.manual.talentos_escolhidos.filter((x) => x !== t.id),
        ]);
        const av = avaliarPreRequisitosTalentoFront(t, possuidosParaTalento);
        const selecionado = qtdAtual > 0;
        return { t, qtdAtual, jaTemFixo, av, selecionado };
      })
      .sort((a, b) => {
        const scoreA = (a.selecionado ? 2 : 0) + (a.av.elegivel ? 1 : 0);
        const scoreB = (b.selecionado ? 2 : 0) + (b.av.elegivel ? 1 : 0);
        if (scoreB !== scoreA) return scoreB - scoreA;
        return a.t.nome.localeCompare(b.t.nome, "pt-BR");
      });

    listaEl.innerHTML = avaliados
      .map(({ t, qtdAtual, jaTemFixo, av, selecionado }) => {
        const semSlot = state.manual.talentos_escolhidos.length >= maxGerais;
        const motivoTxt = av.elegivel ? "" : `<span class="dnd35-tal-motivo">${esc(av.motivos.join(" • "))}</span>`;
        if (t.multiplas_escolhas) {
          const podeMais = !semSlot && av.elegivel;
          const podeMenos = qtdAtual > 0;
          return `
            <div class="dnd35-check-item ${!av.elegivel ? "is-ineligible" : ""}">
              <div class="dnd35-tal-stepper">
                <button type="button" class="dnd35-tal-step-btn" data-tal-step="-1" data-tal-id="${esc(t.id)}" ${podeMenos ? "" : "disabled"} aria-label="Remover ${esc(t.nome)}">−</button>
                <span class="dnd35-tal-step-qtd">${esc(qtdAtual)}</span>
                <button type="button" class="dnd35-tal-step-btn" data-tal-step="1" data-tal-id="${esc(t.id)}" ${podeMais ? "" : "disabled"} aria-label="Adicionar ${esc(t.nome)}">+</button>
              </div>
              <span>
                <span class="dnd35-check-nome">${esc(t.nome)} <small>(repetível)</small></span>
                <span class="dnd35-check-desc">${esc(t.resumo || "")}</span>
                ${motivoTxt}
              </span>
            </div>`;
        }
        const bloqueadoRepetido = jaTemFixo && !selecionado;
        const disabled = !selecionado && (semSlot || !av.elegivel || bloqueadoRepetido);
        return `
          <label class="dnd35-check-item ${disabled ? "is-disabled" : ""} ${!av.elegivel ? "is-ineligible" : ""}">
            <input type="checkbox" data-tal-id="${esc(t.id)}" ${selecionado ? "checked" : ""} ${disabled ? "disabled" : ""}>
            <span>
              <span class="dnd35-check-nome">${esc(t.nome)}${jaTemFixo ? " <small>(Já concedido)</small>" : ""}</span>
              <span class="dnd35-check-desc">${esc(t.resumo || "")}</span>
              ${motivoTxt}
            </span>
          </label>`;
      })
      .join("");

    listaEl.querySelectorAll('input[type="checkbox"][data-tal-id]').forEach((chk) => {
      chk.addEventListener("change", () => {
        const tid = chk.getAttribute("data-tal-id");
        if (chk.checked) {
          if (state.manual.talentos_escolhidos.length < maxGerais) {
            state.manual.talentos_escolhidos.push(tid);
          }
        } else {
          state.manual.talentos_escolhidos = state.manual.talentos_escolhidos.filter((x) => x !== tid);
        }
        renderEditorTalentos();
      });
    });

    listaEl.querySelectorAll("[data-tal-step]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const tid = btn.getAttribute("data-tal-id");
        const delta = Number(btn.getAttribute("data-tal-step"));
        if (delta > 0) {
          if (state.manual.talentos_escolhidos.length < maxGerais) {
            state.manual.talentos_escolhidos.push(tid);
          }
        } else {
          const idx = state.manual.talentos_escolhidos.lastIndexOf(tid);
          if (idx >= 0) state.manual.talentos_escolhidos.splice(idx, 1);
        }
        renderEditorTalentos();
      });
    });

    const contagemTotal = new Map(contagemGerais);
    if (state.manual.talento_bonus_classe) {
      const tb = state.manual.talento_bonus_classe;
      contagemTotal.set(tb, (contagemTotal.get(tb) || 0) + 1);
    }
    renderEspecializacoesTalentos(contagemTotal);
  }

  function renderEditorEquipEMagias() {
    if (!state.opcoes) return;
    const armSel = document.getElementById("man-armadura");
    const escSel = document.getElementById("man-escudo");
    const ouroSel = document.getElementById("man-modo-ouro");
    if (armSel) armSel.value = state.manual.armadura_id || "";
    if (escSel) escSel.value = state.manual.escudo_id || "";
    if (ouroSel) ouroSel.value = state.manual.modo_ouro || "media";

    const armasEl = document.getElementById("man-armas-lista");
    const busca = (document.getElementById("man-armas-busca")?.value || "").trim().toLowerCase();
    const selArmas = new Set(state.manual.armas_ids);
    if (armasEl) {
      const filtradas = state.opcoes.armas.filter((a) => !busca || a.nome.toLowerCase().includes(busca));
      armasEl.innerHTML = filtradas
        .map((a) => {
          const checked = selArmas.has(a.id);
          return `
            <label class="dnd35-check-item">
              <input type="checkbox" data-arma-id="${esc(a.id)}" ${checked ? "checked" : ""}>
              <span>
                <span class="dnd35-check-nome">${esc(a.nome)}</span>
                <span class="dnd35-check-desc">Dano ${esc(a.dano_m)} (${esc(a.decisivo)}) • ${esc(a.proficiencia)}</span>
              </span>
            </label>`;
        })
        .join("");

      armasEl.querySelectorAll("[data-arma-id]").forEach((chk) => {
        chk.addEventListener("change", () => {
          const aid = chk.getAttribute("data-arma-id");
          if (chk.checked) {
            if (!state.manual.armas_ids.includes(aid)) state.manual.armas_ids.push(aid);
          } else {
            state.manual.armas_ids = state.manual.armas_ids.filter((x) => x !== aid);
          }
        });
      });
    }

    const cls = getClasse(state.manual.classe_id);
    const magBox = document.getElementById("man-magias-box");
    const domWrap = document.getElementById("man-dominios-wrap");
    if (magBox && cls) {
      const conj = cls.conjuracao;
      if (conj && Number(conj.nivel_inicio || 1) <= 1) {
        magBox.hidden = false;
        if (domWrap) domWrap.hidden = cls.id !== "clerigo";
        const d1 = document.getElementById("man-dominio-1");
        const d2 = document.getElementById("man-dominio-2");
        if (d1) d1.value = state.manual.dominios_ids[0] || "da_cura";
        if (d2) d2.value = state.manual.dominios_ids[1] || "do_bem";
        atualizarPreviewMagias();
      } else {
        magBox.hidden = true;
      }
    }
  }

  async function carregarCatalogoMagiasClasse(classeId) {
    if (state.catalogoMagiasClasse[classeId]) {
      return state.catalogoMagiasClasse[classeId];
    }
    const [r0, r1] = await Promise.all([
      fetch(`/api/dnd35/magias?classe=${encodeURIComponent(classeId)}&circulo=0`, { headers: { Accept: "application/json" } }),
      fetch(`/api/dnd35/magias?classe=${encodeURIComponent(classeId)}&circulo=1`, { headers: { Accept: "application/json" } }),
    ]);
    const d0 = r0.ok ? await r0.json() : { magias: [] };
    const d1 = r1.ok ? await r1.json() : { magias: [] };
    const mapa = { "0": d0.magias || [], "1": d1.magias || [] };
    state.catalogoMagiasClasse[classeId] = mapa;
    return mapa;
  }

  function renderSelecaoMagias(prevEl, sug, catalogo) {
    const cid = state.manual.classe_id;
    const estilo = String(sug.estilo || "");
    const conhecMax = sug.magias_conhecidas_max;
    const espacos = sug.espacos_por_circulo || {};
    const busca = state.buscaMagias.trim().toLowerCase();

    const blocosHtml = Object.keys(espacos)
      .sort((a, b) => Number(a) - Number(b))
      .map((cStr) => {
        const esp = espacos[cStr];
        if (esp.bloqueado_por_atributo) {
          state.manual.magias_escolhidas[cStr] = [];
          return `<div class="dnd35-magia-circulo-box">
            <div class="dnd35-magia-circulo-cab">
              <strong>${esc(cStr)}º Círculo</strong>
              <span class="dnd35-hint" style="margin:0;">Bloqueado (requer atributo ≥ ${esc(esp.atributo_minimo)})</span>
            </div>
          </div>`;
        }

        if (cid === "mago" && cStr === "0") {
          const totalTruques = (catalogo["0"] || []).length;
          return `<div class="dnd35-magia-circulo-box">
            <div class="dnd35-magia-circulo-cab">
              <strong>0º Círculo (Truques) — ${esc(esp.espacos_total)} espaço(s)/dia • CD ${esc(esp.cd)}</strong>
              <span class="dnd35-hint" style="margin:0;">Todos os ${esc(totalTruques)} truques já constam no grimório inicial</span>
            </div>
          </div>`;
        }

        const limite = conhecMax
          ? Number(conhecMax[cStr] || 0)
          : Number(esp.espacos_base || 0) + Number(esp.espacos_bonus || 0);
        const selecionadas = (state.manual.magias_escolhidas[cStr] || []).slice(0, limite);
        state.manual.magias_escolhidas[cStr] = selecionadas;
        const setSel = new Set(selecionadas);
        const contagemMag = new Map();
        selecionadas.forEach((idMag) => {
          contagemMag.set(idMag, (contagemMag.get(idMag) || 0) + 1);
        });
        const permiteRepetir = !conhecMax;

        const rotuloModo = estilo === "preparada_grimorio"
          ? "Grimório inicial"
          : conhecMax
            ? "Conhecidas"
            : "Preparadas";

        const lista = (catalogo[cStr] || []).filter((m) => {
          if (!busca) return true;
          return (
            String(m.nome || "").toLowerCase().includes(busca) ||
            String(m.resumo || "").toLowerCase().includes(busca)
          );
        });

        const checksHtml = lista
          .map((m) => {
            const mid = String(m.magia_id || m.id || "");
            if (permiteRepetir) {
              const qtdMag = contagemMag.get(mid) || 0;
              const podeMais = selecionadas.length < limite;
              const podeMenos = qtdMag > 0;
              return `
                <div class="dnd35-check-item">
                  <div class="dnd35-tal-stepper">
                    <button type="button" class="dnd35-tal-step-btn" data-magia-step="-1" data-magia-circ="${esc(cStr)}" data-magia-id="${esc(mid)}" ${podeMenos ? "" : "disabled"} aria-label="Remover ${esc(m.nome)}">−</button>
                    <span class="dnd35-tal-step-qtd">${esc(qtdMag)}</span>
                    <button type="button" class="dnd35-tal-step-btn" data-magia-step="1" data-magia-circ="${esc(cStr)}" data-magia-id="${esc(mid)}" ${podeMais ? "" : "disabled"} aria-label="Preparar ${esc(m.nome)}">+</button>
                  </div>
                  <span>
                    <span class="dnd35-check-nome">${esc(m.nome)}</span>
                    <span class="dnd35-check-desc">${esc(m.resumo || "")}</span>
                  </span>
                </div>`;
            }
            const checked = setSel.has(mid);
            const disabled = !checked && selecionadas.length >= limite;
            return `
              <label class="dnd35-check-item ${disabled ? "is-disabled" : ""}">
                <input type="checkbox" data-magia-circ="${esc(cStr)}" data-magia-id="${esc(mid)}" ${checked ? "checked" : ""} ${disabled ? "disabled" : ""}>
                <span>
                  <span class="dnd35-check-nome">${esc(m.nome)}</span>
                  <span class="dnd35-check-desc">${esc(m.resumo || "")}</span>
                </span>
              </label>`;
          })
          .join("");

        return `<div class="dnd35-magia-circulo-box">
          <div class="dnd35-magia-circulo-cab">
            <strong>${esc(cStr)}º Círculo (${esc(esp.espacos_total)} espaço(s)/dia • CD ${esc(esp.cd)})</strong>
            <span class="dnd35-saldo-pill" style="min-height:34px; padding:4px 10px;">${esc(rotuloModo)}: ${esc(selecionadas.length)} / ${esc(limite)}</span>
          </div>
          <div class="dnd35-check-grid dnd35-check-grid--compact">${checksHtml}</div>
        </div>`;
      })
      .join("");

    prevEl.innerHTML = `
      <div class="dnd35-subpainel-cab">
        <span class="dnd35-hint" style="margin:0;">Opcional: marque suas magias ou deixe vazio / clique em Sugerir Magias.</span>
        <input type="search" id="man-magias-busca" value="${esc(state.buscaMagias)}" placeholder="Filtrar magias...">
      </div>
      ${blocosHtml}
    `;

    const buscaInp = prevEl.querySelector("#man-magias-busca");
    if (buscaInp) {
      buscaInp.addEventListener("input", (e) => {
        state.buscaMagias = e.target.value;
        const pos = e.target.selectionStart;
        renderSelecaoMagias(prevEl, sug, catalogo);
        const reInp = prevEl.querySelector("#man-magias-busca");
        if (reInp) {
          reInp.focus();
          if (pos !== null) reInp.setSelectionRange(pos, pos);
        }
      });
    }

    prevEl.querySelectorAll('input[type="checkbox"][data-magia-id]').forEach((chk) => {
      chk.addEventListener("change", () => {
        const cStr = chk.getAttribute("data-magia-circ");
        const mid = chk.getAttribute("data-magia-id");
        const listaSel = state.manual.magias_escolhidas[cStr] || [];
        if (chk.checked) {
          if (!listaSel.includes(mid)) listaSel.push(mid);
          state.manual.magias_escolhidas[cStr] = listaSel;
        } else {
          state.manual.magias_escolhidas[cStr] = listaSel.filter((x) => x !== mid);
        }
        renderSelecaoMagias(prevEl, sug, catalogo);
      });
    });

    prevEl.querySelectorAll("[data-magia-step]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cStr = btn.getAttribute("data-magia-circ");
        const mid = btn.getAttribute("data-magia-id");
        const delta = Number(btn.getAttribute("data-magia-step"));
        const listaSel = state.manual.magias_escolhidas[cStr] || [];
        if (delta > 0) {
          listaSel.push(mid);
        } else {
          const idx = listaSel.lastIndexOf(mid);
          if (idx >= 0) listaSel.splice(idx, 1);
        }
        state.manual.magias_escolhidas[cStr] = listaSel;
        renderSelecaoMagias(prevEl, sug, catalogo);
      });
    });
  }

  async function atualizarPreviewMagias(aplicarSugestao = false) {
    const prevEl = document.getElementById("man-magias-preview");
    const cls = getClasse(state.manual.classe_id);
    if (!prevEl || !cls?.conjuracao || Number(cls.conjuracao.nivel_inicio || 1) > 1) return;
    try {
      const [sug, catalogo] = await Promise.all([
        postJson("/api/dnd35/sugerir-etapa", {
          etapa: "magias",
          classe_id: state.manual.classe_id,
          raca_id: state.manual.raca_id,
          atributos_base: state.manual.atributos_base,
          dominios_ids: state.manual.classe_id === "clerigo" ? state.manual.dominios_ids : null,
          armadura_id: state.manual.armadura_id || null,
          escudo_id: state.manual.escudo_id || null,
        }),
        carregarCatalogoMagiasClasse(state.manual.classe_id),
      ]);
      state.manual.magias_preview = sug;
      if (!sug.conjura) {
        prevEl.innerHTML = `<p class="dnd35-hint">${esc(sug.motivo)}</p>`;
        return;
      }
      if (aplicarSugestao) {
        const novas = { "0": [], "1": [] };
        Object.keys(sug.espacos_por_circulo || {}).forEach((cStr) => {
          const esp = sug.espacos_por_circulo[cStr];
          if (esp.bloqueado_por_atributo) return;
          const listaSug = sug.magias_conhecidas_max
            ? sug.conhecidas_sugeridas?.[cStr] || []
            : sug.preparadas_sugeridas?.[cStr] || [];
          novas[cStr] = listaSug.map((m) => String(m.magia_id || m.id || "")).filter(Boolean);
        });
        state.manual.magias_escolhidas = novas;
      }
      renderSelecaoMagias(prevEl, sug, catalogo);
    } catch (err) {
      prevEl.innerHTML = `<p class="dnd35-hint">${esc(err.message)}</p>`;
    }
  }

  function sincronizarFormularioManual() {
    const setVal = (id, v) => {
      const el = document.getElementById(id);
      if (el) el.value = v ?? "";
    };
    setVal("man-nome", state.manual.nome);
    setVal("man-jogador", state.manual.jogador);
    setVal("man-raca", state.manual.raca_id);
    setVal("man-classe", state.manual.classe_id);
    setVal("man-deus", state.manual.deus);
    setVal("man-metodo", state.manual.metodo_atributos);
    setVal("man-orcamento", String(state.manual.orcamento_pontos));

    atualizarTendenciasPermitidas();
    atualizarInfoRacaEClasse();
    renderEditorAtributos();
    renderEditorPericias();
    renderEditorTalentos();
    renderEditorEquipEMagias();
  }

  function irParaEtapa(num) {
    const etapa = Math.max(1, Math.min(5, Number(num)));
    state.etapaAtual = etapa;
    document.querySelectorAll("[data-etapa]").forEach((btn) => {
      btn.classList.toggle("is-active", Number(btn.getAttribute("data-etapa")) === etapa);
    });
    document.querySelectorAll("[data-etapa-painel]").forEach((painel) => {
      painel.hidden = Number(painel.getAttribute("data-etapa-painel")) !== etapa;
    });
    const ant = document.getElementById("btn-man-anterior");
    const prox = document.getElementById("btn-man-proximo");
    if (ant) ant.disabled = etapa === 1;
    if (prox) prox.disabled = etapa === 5;
    if (etapa === 4) renderEditorTalentos();
    if (etapa === 5) atualizarPreviewMagias();
  }

  function abrirModo(modo) {
    if (els.painelMan) els.painelMan.hidden = modo !== "manual";
    if (els.painelProc) els.painelProc.hidden = modo !== "procedural";
    if (modo === "manual") {
      irParaEtapa(state.etapaAtual);
      sincronizarFormularioManual();
      els.painelMan?.scrollIntoView({ behavior: "smooth", block: "start" });
    } else if (modo === "procedural") {
      els.painelProc?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  function exibirFicha(ficha) {
    state.fichaAtual = ficha;
    window.Dnd35RenderFicha.renderizarFichaDnd35(els.fichaContainer, ficha, state.opcoes, {
      onStatus: (m) => mostrarFeedback(m, false),
      onErro: (m) => mostrarFeedback(m, true),
      onEditar: (f) => {
        const cab = f.cabecalho;
        state.manual.nome = cab.nome || "";
        state.manual.jogador = cab.jogador || "";
        state.manual.raca_id = cab.raca_id;
        state.manual.classe_id = cab.classe_id;
        state.manual.tendencia = cab.tendencia;
        state.manual.deus = cab.deus || "";
        state.manual.metodo_atributos = cab.metodo_atributos || "manual";
        if (cab.orcamento_pontos) state.manual.orcamento_pontos = Number(cab.orcamento_pontos);
        Object.entries(f.atributos.atributos).forEach(([k, v]) => {
          state.manual.atributos_base[k] = Number(v.base ?? v.total);
        });
        state.manual.graduacoes_pericias = {};
        Object.entries(f.pericias.pericias).forEach(([pid, p]) => {
          if (Number(p.graduacao || 0) > 0) state.manual.graduacoes_pericias[pid] = Number(p.graduacao);
        });
        state.manual.talentos_escolhidos = [...(f.talentos.talentos_escolhidos || [])];
        state.manual.talento_bonus_classe = f.talentos.talento_bonus_classe || "";
        state.manual.talentos_especializacoes = Object.fromEntries(
          Object.entries(f.talentos.talentos_especializacoes || {}).map(([k, v]) => [
            k,
            Array.isArray(v) ? [...v] : [v],
          ])
        );
        const eq = f.combate.equipamento_carga;
        state.manual.armadura_id = eq.armadura?.id || "";
        state.manual.escudo_id = eq.escudo?.id || "";
        state.manual.armas_ids = (eq.armas || []).map((a) => a.id);
        if (f.magia?.dominios?.length === 2) {
          state.manual.dominios_ids = f.magia.dominios.map((d) => d.id);
        }
        state.manual.magias_escolhidas = { "0": [], "1": [] };
        if (f.magia?.conjura) {
          ["0", "1"].forEach((cStr) => {
            const lista = f.magia.magias_conhecidas_max
              ? f.magia.conhecidas_sugeridas?.[cStr] || []
              : f.magia.preparadas_sugeridas?.[cStr] || [];
            state.manual.magias_escolhidas[cStr] = lista
              .map((m) => String(m.magia_id || m.id || ""))
              .filter(Boolean);
          });
        }
        abrirModo("manual");
        irParaEtapa(1);
      },
      onNova: () => {
        if (els.fichaContainer) els.fichaContainer.hidden = true;
        mostrarFeedback("Escolha Criar Ficha (Manual) ou Gerar Procedural para começar uma nova ficha.");
      },
    });
  }

  function registrarEventos() {
    document.getElementById("btn-dnd35-modo-manual")?.addEventListener("click", () => abrirModo("manual"));
    document.getElementById("btn-dnd35-modo-procedural")?.addEventListener("click", () => abrirModo("procedural"));

    document.querySelectorAll("[data-etapa]").forEach((btn) => {
      btn.addEventListener("click", () => irParaEtapa(btn.getAttribute("data-etapa")));
    });
    document.getElementById("btn-man-anterior")?.addEventListener("click", () => irParaEtapa(state.etapaAtual - 1));
    document.getElementById("btn-man-proximo")?.addEventListener("click", () => irParaEtapa(state.etapaAtual + 1));

    // Procedural
    document.getElementById("proc-metodo")?.addEventListener("change", (ev) => {
      const wrap = document.getElementById("proc-orcamento-wrap");
      if (wrap) wrap.hidden = ev.target.value !== "compra_por_pontos_opcional";
    });

    document.getElementById("btn-proc-gerar")?.addEventListener("click", async () => {
      const btn = document.getElementById("btn-proc-gerar");
      const metodo = document.getElementById("proc-metodo")?.value || "padrao_4d6_descarta_menor";
      const payload = {
        raca_id: document.getElementById("proc-raca")?.value || null,
        classe_id: document.getElementById("proc-classe")?.value || null,
        metodo_atributos: metodo,
        orcamento_pontos:
          metodo === "compra_por_pontos_opcional"
            ? Number(document.getElementById("proc-orcamento")?.value || 28)
            : null,
        nome: document.getElementById("proc-nome")?.value?.trim() || null,
        seed: document.getElementById("proc-seed")?.value?.trim() || null,
      };
      btn.disabled = true;
      try {
        const ficha = await postJson("/api/dnd35/procedural", payload);
        mostrarFeedback(`Ficha procedural de ${ficha.cabecalho.nome} (${ficha.cabecalho.classe_nome} Nv. 1) gerada!`);
        exibirFicha(ficha);
      } catch (err) {
        mostrarFeedback(err.message, true);
      } finally {
        btn.disabled = false;
      }
    });

    // Manual Etapa 1
    document.getElementById("man-nome")?.addEventListener("input", (e) => { state.manual.nome = e.target.value; });
    document.getElementById("man-jogador")?.addEventListener("input", (e) => { state.manual.jogador = e.target.value; });
    document.getElementById("man-tendencia")?.addEventListener("change", (e) => { state.manual.tendencia = e.target.value; });
    document.getElementById("man-deus")?.addEventListener("change", (e) => { state.manual.deus = e.target.value; });
    document.getElementById("man-raca")?.addEventListener("change", (e) => {
      state.manual.raca_id = e.target.value;
      const novaRaca = getRaca(state.manual.raca_id);
      const maxGerais = 1 + (novaRaca?.talento_adicional_nivel_1 ? 1 : 0);
      if (state.manual.talentos_escolhidos.length > maxGerais) {
        state.manual.talentos_escolhidos = state.manual.talentos_escolhidos.slice(0, maxGerais);
      }
      atualizarInfoRacaEClasse();
      renderEditorAtributos();
      renderEditorPericias();
      renderEditorTalentos();
      atualizarPreviewMagias();
    });
    document.getElementById("man-classe")?.addEventListener("change", (e) => {
      state.manual.classe_id = e.target.value;
      state.manual.graduacoes_pericias = {};
      state.manual.talentos_escolhidos = [];
      state.manual.talento_bonus_classe = "";
      state.manual.talentos_especializacoes = {};
      state.manual.magias_escolhidas = { "0": [], "1": [] };
      state.buscaMagias = "";
      aplicarPerfilPadraoClasse(state.manual.classe_id, true);
      atualizarTendenciasPermitidas();
      atualizarInfoRacaEClasse();
      renderEditorPericias();
      renderEditorTalentos();
      renderEditorEquipEMagias();
    });

    // Manual Etapa 2
    document.getElementById("man-metodo")?.addEventListener("change", (e) => {
      state.manual.metodo_atributos = e.target.value;
      renderEditorAtributos();
    });
    document.getElementById("man-orcamento")?.addEventListener("change", (e) => {
      state.manual.orcamento_pontos = Number(e.target.value || 28);
      renderEditorAtributos();
    });

    document.getElementById("btn-man-rolar-atr")?.addEventListener("click", async () => {
      const metodo = state.manual.metodo_atributos === "manual" ? "padrao_4d6_descarta_menor" : state.manual.metodo_atributos;
      try {
        const res = await postJson("/api/dnd35/rolar-atributos", {
          metodo,
          orcamento_pontos: metodo === "compra_por_pontos_opcional" ? state.manual.orcamento_pontos : null,
        });
        if (res.atributos_em_ordem) {
          state.manual.atributos_base = { ...res.atributos_em_ordem };
          state.ultimosValoresRolados = null;
        } else if (Array.isArray(res.valores)) {
          state.ultimosValoresRolados = res.valores;
          const sug = await postJson("/api/dnd35/sugerir-atributos", {
            classe_id: state.manual.classe_id,
            metodo,
            valores: res.valores,
          });
          state.manual.atributos_base = sug.atributos;
        } else if (res.categoria === "compra_pontos") {
          const sug = await postJson("/api/dnd35/sugerir-atributos", {
            classe_id: state.manual.classe_id,
            metodo,
            pontos_disponiveis: res.pontos_disponiveis,
          });
          state.manual.atributos_base = sug.atributos;
          state.ultimosValoresRolados = null;
        }
        renderEditorAtributos();
        renderEditorPericias();
        renderEditorTalentos();
        atualizarPreviewMagias();
        mostrarFeedback("Atributos gerados e distribuídos com base no método selecionado.");
      } catch (err) {
        mostrarFeedback(err.message, true);
      }
    });

    document.getElementById("btn-man-sugerir-atr")?.addEventListener("click", async () => {
      try {
        const metodo = state.manual.metodo_atributos;
        const valores = state.ultimosValoresRolados || Object.values(state.manual.atributos_base);
        const body = metodo.includes("compra_por_pontos")
          ? {
              classe_id: state.manual.classe_id,
              metodo,
              pontos_disponiveis: metodo === "compra_por_pontos_padrao" ? 25 : state.manual.orcamento_pontos,
            }
          : { classe_id: state.manual.classe_id, metodo, valores };
        const sug = await postJson("/api/dnd35/sugerir-atributos", body);
        state.manual.atributos_base = sug.atributos;
        renderEditorAtributos();
        renderEditorPericias();
        renderEditorTalentos();
        atualizarPreviewMagias();
      } catch (err) {
        mostrarFeedback(err.message, true);
      }
    });

    // Manual Etapa 3
    document.getElementById("man-pericias-busca")?.addEventListener("input", () => renderEditorPericias());
    document.getElementById("btn-man-sugerir-pericias")?.addEventListener("click", async () => {
      try {
        const sug = await postJson("/api/dnd35/sugerir-etapa", {
          etapa: "pericias",
          classe_id: state.manual.classe_id,
          raca_id: state.manual.raca_id,
          atributos_base: state.manual.atributos_base,
        });
        state.manual.graduacoes_pericias = { ...(sug.graduacoes || {}) };
        renderEditorPericias();
        renderEditorTalentos();
        mostrarFeedback("Perícias sugeridas automaticamente para a classe.");
      } catch (err) {
        mostrarFeedback(err.message, true);
      }
    });

    // Manual Etapa 4
    document.getElementById("man-talentos-busca")?.addEventListener("input", () => renderEditorTalentos());
    document.getElementById("man-talento-bonus")?.addEventListener("change", (e) => {
      state.manual.talento_bonus_classe = e.target.value;
      renderEditorTalentos();
    });
    document.getElementById("btn-man-sugerir-talentos")?.addEventListener("click", async () => {
      try {
        const sug = await postJson("/api/dnd35/sugerir-etapa", {
          etapa: "talentos",
          classe_id: state.manual.classe_id,
          raca_id: state.manual.raca_id,
          atributos_base: state.manual.atributos_base,
          graduacoes_pericias: state.manual.graduacoes_pericias,
        });
        state.manual.talentos_escolhidos = [...(sug.talentos_escolhidos || [])];
        state.manual.talento_bonus_classe = sug.talento_bonus_classe || "";
        renderEditorTalentos();
        mostrarFeedback("Talentos elegíveis sugeridos para o 1º nível.");
      } catch (err) {
        mostrarFeedback(err.message, true);
      }
    });

    // Manual Etapa 5
    document.getElementById("man-armadura")?.addEventListener("change", (e) => { state.manual.armadura_id = e.target.value; });
    document.getElementById("man-escudo")?.addEventListener("change", (e) => { state.manual.escudo_id = e.target.value; });
    document.getElementById("man-modo-ouro")?.addEventListener("change", (e) => { state.manual.modo_ouro = e.target.value; });
    document.getElementById("man-armas-busca")?.addEventListener("input", () => renderEditorEquipEMagias());
    document.getElementById("man-dominio-1")?.addEventListener("change", (e) => {
      state.manual.dominios_ids[0] = e.target.value;
      atualizarPreviewMagias();
    });
    document.getElementById("man-dominio-2")?.addEventListener("change", (e) => {
      state.manual.dominios_ids[1] = e.target.value;
      atualizarPreviewMagias();
    });
    document.getElementById("btn-man-sugerir-equip")?.addEventListener("click", async () => {
      try {
        const sug = await postJson("/api/dnd35/sugerir-etapa", {
          etapa: "equipamentos",
          classe_id: state.manual.classe_id,
        });
        state.manual.armadura_id = sug.armadura_id || "";
        state.manual.escudo_id = sug.escudo_id || "";
        state.manual.armas_ids = [...(sug.armas_ids || [])];
        renderEditorEquipEMagias();
        mostrarFeedback("Equipamento padrão sugerido para a classe.");
      } catch (err) {
        mostrarFeedback(err.message, true);
      }
    });
    document.getElementById("btn-man-sugerir-magias")?.addEventListener("click", () => {
      atualizarPreviewMagias(true).then(() => mostrarFeedback("Magias sugeridas automaticamente para a classe."));
    });

    // Montar Ficha Manual
    const montarManual = async () => {
      const magSel = state.manual.magias_escolhidas || { "0": [], "1": [] };
      const temMagiasManuais = (magSel["0"] && magSel["0"].length > 0) || (magSel["1"] && magSel["1"].length > 0);
      let magiasPayload = undefined;
      if (temMagiasManuais) {
        magiasPayload = {
          "0": [...(magSel["0"] || [])],
          "1": [...(magSel["1"] || [])],
        };
        if (state.manual.classe_id === "mago" && magiasPayload["0"].length === 0) {
          const catMago = state.catalogoMagiasClasse["mago"];
          if (catMago?.["0"]?.length) {
            magiasPayload["0"] = catMago["0"].map((m) => String(m.magia_id || m.id || "")).filter(Boolean);
          }
        }
      }

      const payload = {
        nome: state.manual.nome || undefined,
        jogador: state.manual.jogador || "",
        raca_id: state.manual.raca_id,
        classe_id: state.manual.classe_id,
        tendencia: state.manual.tendencia,
        deus: state.manual.deus || "",
        metodo_atributos: state.manual.metodo_atributos,
        orcamento_pontos:
          state.manual.metodo_atributos === "compra_por_pontos_padrao"
            ? 25
            : state.manual.metodo_atributos === "compra_por_pontos_opcional"
              ? state.manual.orcamento_pontos
              : undefined,
        atributos_base: state.manual.atributos_base,
        graduacoes_pericias: Object.keys(state.manual.graduacoes_pericias).length
          ? state.manual.graduacoes_pericias
          : undefined,
        talentos_escolhidos: state.manual.talentos_escolhidos.length
          ? state.manual.talentos_escolhidos
          : undefined,
        talento_bonus_classe: state.manual.talento_bonus_classe || undefined,
        talentos_especializacoes: Object.keys(state.manual.talentos_especializacoes || {}).length
          ? state.manual.talentos_especializacoes
          : undefined,
        armadura_id: state.manual.armadura_id || null,
        escudo_id: state.manual.escudo_id || null,
        armas_ids: state.manual.armas_ids,
        modo_ouro: state.manual.modo_ouro,
        dominios_ids: state.manual.classe_id === "clerigo" ? state.manual.dominios_ids : undefined,
        magias_escolhidas: magiasPayload,
      };
      // Se usuário não escolheu talentos ainda, remove a chave para o motor sugerir no híbrido
      if (!state.manual.talentos_escolhidos.length && !state.manual.talento_bonus_classe) {
        delete payload.talentos_escolhidos;
        delete payload.talento_bonus_classe;
      }
      try {
        const ficha = await postJson("/api/dnd35/gerar", payload);
        mostrarFeedback(`Ficha de ${ficha.cabecalho.nome} montada e validada com sucesso!`);
        exibirFicha(ficha);
      } catch (err) {
        mostrarFeedback(err.message, true);
      }
    };

    document.getElementById("btn-man-finalizar")?.addEventListener("click", montarManual);
    document.getElementById("btn-man-montar-topo")?.addEventListener("click", montarManual);
  }

  registrarEventos();
  carregarStatusECatalogo();
})();
