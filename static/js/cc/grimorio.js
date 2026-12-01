(() => {
  "use strict";

  const { estado, escapeHtml } = window.CCApp;

  const NOMES_CLASSES_CONJ = {
    mago: "Mago",
    clerigo: "Clérigo",
    druida: "Druida",
    ilusionista: "Ilusionista",
  };

  let catalogoCache = null;
  let carregandoCatalogo = false;
  let contextoAtual = "etapa5";
  let circuloFiltro = "todos";
  let magiaSelecionadaId = null;
  let avisoLimiteTexto = "";

  function _normalizar(txt) {
    return String(txt || "")
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  }

  function _obterClassesConjuradorasFicha(ficha) {
    const cab = ficha?.cabecalho || {};
    const candidatas = Array.isArray(cab.classes_ids) && cab.classes_ids.length
      ? cab.classes_ids
      : cab.classe_id
        ? [cab.classe_id]
        : [];
    const validas = candidatas.filter((id) => Boolean(NOMES_CLASSES_CONJ[id]));
    if (validas.length) return validas;
    const trad = String(ficha?.magias?.tradicao || "").toLowerCase();
    if (trad === "arcana") return ["mago"];
    if (trad === "divina") return ["clerigo"];
    return [];
  }

  function obterContextoConjuracao() {
    if (contextoAtual === "ficha" && estado.fichaAtual?.magias?.conjurador) {
      const magiasFicha = estado.fichaAtual.magias;
      if (!magiasFicha.preparadas_por_circulo) {
        const initMapa = {};
        Object.entries(magiasFicha.feiticos_por_circulo || {}).forEach(([circ, lista]) => {
          initMapa[circ] = (lista || []).map((f) => f.id).filter(Boolean);
        });
        magiasFicha.preparadas_por_circulo = initMapa;
      }
      return {
        modo: "ficha",
        conjurador: true,
        espacos: magiasFicha.espacos_por_circulo || {},
        mapaPreparadas: magiasFicha.preparadas_por_circulo,
        classesConjuradorasIds: _obterClassesConjuradorasFicha(estado.fichaAtual),
      };
    }

    const classesAtuais = window.CCApp.obterClassesAtuais?.() || [];
    const conjIds = classesAtuais
      .filter((c) => c && c.conjurador && NOMES_CLASSES_CONJ[c.id])
      .map((c) => c.id);
    const espacos = window.CCApp.magiasUI?.calcularEspacosConjuracaoCliente?.() || {};
    return {
      modo: "etapa5",
      conjurador: conjIds.length > 0 && Object.keys(espacos).length > 0,
      espacos,
      mapaPreparadas: estado.feiticos_escolhidos || {},
      classesConjuradorasIds: conjIds,
    };
  }

  function obterEstadoPreparacao() {
    return obterContextoConjuracao().mapaPreparadas;
  }

  function _resolverCirculosParaMagia(mag, ctx, circPreferido = null) {
    if (!ctx.conjurador || !mag?.classes_niveis) return [];
    const encontrados = [];
    ctx.classesConjuradorasIds.forEach((cid) => {
      const cNum = mag.classes_niveis[cid];
      if (cNum !== undefined && cNum !== null) {
        const cStr = String(cNum);
        if (ctx.espacos[cStr] && !encontrados.includes(cStr)) {
          encontrados.push(cStr);
        }
      }
    });
    if (circPreferido !== null && encontrados.includes(String(circPreferido))) {
      return [String(circPreferido), ...encontrados.filter((c) => c !== String(circPreferido))];
    }
    return encontrados.sort((a, b) => Number(a) - Number(b));
  }

  function _estaPreparada(magId, ctx) {
    return Object.entries(ctx.mapaPreparadas || {}).find(([, lista]) =>
      Array.isArray(lista) && lista.includes(magId)
    )?.[0] || null;
  }

  function _aplicarSyncAposAlteracao(ctx) {
    if (ctx.modo === "etapa5") {
      estado.modo_feiticos = "manual";
      const selModo = document.getElementById("cc-modo-feiticos");
      if (selModo) selModo.value = "manual";
      window.CCApp.magiasUI?.renderizarEtapaMagias?.();
    } else if (ctx.modo === "ficha" && estado.fichaAtual) {
      window.CCApp.renderizarFichaCC?.(estado.fichaAtual);
      window.CCApp.conectarBotoesFicha?.();
    }
  }

  function _alternarPreparacaoMagia(mag) {
    const ctx = obterContextoConjuracao();
    avisoLimiteTexto = "";
    if (!ctx.conjurador) return;

    const circPreparado = _estaPreparada(mag.id, ctx);
    if (circPreparado !== null) {
      const lista = ctx.mapaPreparadas[circPreparado] || [];
      ctx.mapaPreparadas[circPreparado] = lista.filter((id) => id !== mag.id);
      _aplicarSyncAposAlteracao(ctx);
      renderizarGrimorio();
      return;
    }

    const circPreferido = circuloFiltro !== "todos" ? circuloFiltro : null;
    const circsCompativeis = _resolverCirculosParaMagia(mag, ctx, circPreferido);
    if (!circsCompativeis.length) return;

    let circAlvo = null;
    for (const c of circsCompativeis) {
      const lim = Number(ctx.espacos[c]?.total || 0);
      const atuais = ctx.mapaPreparadas[c] || [];
      if (atuais.length < lim) {
        circAlvo = c;
        break;
      }
    }

    if (circAlvo === null) {
      const c0 = circsCompativeis[0];
      const lim0 = Number(ctx.espacos[c0]?.total || 0);
      const lbl0 = c0 === "0" ? "Truques (0)" : `${c0}º Círculo`;
      avisoLimiteTexto = `Limite diário atingido em ${lbl0} (${lim0}/${lim0} espaços). Remova um feitiço preparado antes de adicionar outro.`;
      renderizarDetalheGrimorio();
      return;
    }

    if (!Array.isArray(ctx.mapaPreparadas[circAlvo])) {
      ctx.mapaPreparadas[circAlvo] = [];
    }
    ctx.mapaPreparadas[circAlvo].push(mag.id);
    if (ctx.modo === "ficha" && estado.fichaAtual?.magias?.feiticos_por_circulo) {
      const listaFicha = estado.fichaAtual.magias.feiticos_por_circulo[circAlvo] || [];
      if (!listaFicha.some((f) => f.id === mag.id)) {
        listaFicha.push({
          id: mag.id,
          nome: mag.nome,
          reversivel: Boolean(mag.reversivel),
          resumo: "",
          descricao: mag.descricao || "",
          reverso: mag.reverso || null,
          pagina_livro: mag.pagina_livro || null,
          componentes: mag.componentes || "",
        });
        estado.fichaAtual.magias.feiticos_por_circulo[circAlvo] = listaFicha;
      }
    }
    _aplicarSyncAposAlteracao(ctx);
    renderizarGrimorio();
  }

  function renderizarBarraSlots() {
    const barra = document.getElementById("cc-grimorio-slots-barra");
    if (!barra) return;
    const ctx = obterContextoConjuracao();
    const circs = Object.keys(ctx.espacos || {}).sort((a, b) => Number(a) - Number(b));
    if (!ctx.conjurador || !circs.length) {
      barra.classList.add("oculto");
      barra.innerHTML = "";
      return;
    }

    barra.classList.remove("oculto");
    const pills = circs
      .map((c) => {
        const lim = Number(ctx.espacos[c]?.total || 0);
        const usados = (ctx.mapaPreparadas[c] || []).length;
        const lbl = c === "0" ? "Truques" : `${c}º`;
        const clsCheio = usados >= lim ? "cheio" : "";
        return `<span class="cc-grimorio-slot-pill ${clsCheio}">${escapeHtml(lbl)}: <strong>${usados}/${lim}</strong></span>`;
      })
      .join("");

    barra.innerHTML = `
      <div class="cc-grimorio-slots-info">
        <strong>Preparação Diária (${ctx.modo === "ficha" ? "Sessão / Ficha" : "Montador"}):</strong>
        <div class="cc-grimorio-slots-pills">${pills}</div>
      </div>
      <button type="button" id="btn-cc-limpar-preparadas" class="cc-btn cc-btn-secundario cc-btn-mini">🧹 Limpar Preparadas</button>
    `;

    document.getElementById("btn-cc-limpar-preparadas")?.addEventListener("click", () => {
      Object.keys(ctx.mapaPreparadas).forEach((k) => {
        ctx.mapaPreparadas[k] = [];
      });
      avisoLimiteTexto = "";
      _aplicarSyncAposAlteracao(ctx);
      renderizarGrimorio();
    });
  }

  function _filtrarCatalogo() {
    if (!Array.isArray(catalogoCache)) return [];
    const ctx = obterContextoConjuracao();
    const busca = _normalizar(document.getElementById("cc-grimorio-busca")?.value || "").trim();
    const classeFiltro = document.getElementById("cc-grimorio-classe")?.value || "todas";
    const soPreparados = Boolean(document.getElementById("cc-grimorio-so-preparados")?.checked);

    return catalogoCache.filter((mag) => {
      const clsNiveis = mag.classes_niveis || {};

      if (soPreparados && _estaPreparada(mag.id, ctx) === null) {
        return false;
      }

      if (classeFiltro === "minhas") {
        const comp = ctx.classesConjuradorasIds.some((cid) => clsNiveis[cid] !== undefined);
        if (!comp) return false;
      } else if (classeFiltro !== "todas") {
        if (clsNiveis[classeFiltro] === undefined) return false;
      }

      if (circuloFiltro !== "todos") {
        const cNum = Number(circuloFiltro);
        if (classeFiltro === "minhas") {
          const bate = ctx.classesConjuradorasIds.some((cid) => clsNiveis[cid] === cNum);
          if (!bate) return false;
        } else if (classeFiltro !== "todas") {
          if (clsNiveis[classeFiltro] !== cNum) return false;
        } else if (!Object.values(clsNiveis).includes(cNum)) {
          return false;
        }
      }

      if (busca) {
        const alvo = _normalizar(
          `${mag.nome || ""} ${mag.descricao || ""} ${mag.componentes || ""} ${mag.reverso?.nome || ""}`
        );
        if (!alvo.includes(busca)) return false;
      }

      return true;
    });
  }

  function renderizarDetalheGrimorio() {
    const detEl = document.getElementById("cc-grimorio-detalhe");
    if (!detEl) return;

    if (!Array.isArray(catalogoCache)) {
      detEl.innerHTML = `<p class="cc-nota">Carregando feitiços do Tomo...</p>`;
      return;
    }

    const mag = catalogoCache.find((m) => m.id === magiaSelecionadaId);
    if (!mag) {
      detEl.innerHTML = `<p class="cc-nota">Selecione um feitiço na lista ao lado para ler sua descrição completa, componentes e forma reversa.</p>`;
      return;
    }

    const ctx = obterContextoConjuracao();
    const circPrep = _estaPreparada(mag.id, ctx);
    const circsComp = _resolverCirculosParaMagia(mag, ctx, circuloFiltro !== "todos" ? circuloFiltro : null);
    const podePreparar = ctx.conjurador && (circPrep !== null || circsComp.length > 0);

    const classesBadges = Object.entries(mag.classes_niveis || {})
      .map(([cid, nv]) => `${NOMES_CLASSES_CONJ[cid] || cid} ${nv === 0 ? "0 (Truque)" : `${nv}º`}`)
      .join(" • ");

    const paragrafos = String(mag.descricao || "")
      .split(/\n\s*\n/)
      .map((p) => p.trim())
      .filter(Boolean)
      .map((p) => `<p>${escapeHtml(p)}</p>`)
      .join("");

    const reversoHtml = mag.reverso
      ? `
        <div class="cc-grimorio-reverso">
          <strong>Forma Reversa — ${escapeHtml(mag.reverso.nome || "Reverso")}:</strong>
          <p style="margin: 4px 0 0">${escapeHtml(mag.reverso.descricao || "")}</p>
        </div>
      `
      : "";

    let acaoBtnHtml = "";
    if (podePreparar) {
      const btnTexto =
        circPrep !== null
          ? `★ Preparado (${circPrep === "0" ? "Truque" : `${circPrep}º Círc.`}) — Remover`
          : `☆ Preparar no Dia`;
      const btnClasse = circPrep !== null ? "cc-btn-primario" : "cc-btn-secundario";
      acaoBtnHtml = `<button type="button" id="btn-cc-grimorio-preparar" class="cc-btn ${btnClasse} cc-btn-mini">${escapeHtml(btnTexto)}</button>`;
    } else if (ctx.conjurador) {
      acaoBtnHtml = `<span class="cc-nota" style="margin:0">Não disponível nos círculos atuais do personagem.</span>`;
    }

    const avisoHtml = avisoLimiteTexto
      ? `<div class="cc-recipiente-alerta" style="margin-top: 8px">⚠️ ${escapeHtml(avisoLimiteTexto)}</div>`
      : "";

    detEl.innerHTML = `
      <div class="cc-grimorio-detalhe-topo">
        <div>
          <h3>${escapeHtml(mag.nome)}${mag.reversivel ? " *" : ""}</h3>
          <div class="cc-nota" style="margin: 2px 0 0">
            ${escapeHtml(classesBadges)}${mag.pagina_livro ? ` • Livro do Jogador, p. ${mag.pagina_livro}` : ""}
          </div>
        </div>
        <div>${acaoBtnHtml}</div>
      </div>
      ${avisoHtml}
      ${mag.componentes ? `<p class="cc-grimorio-comp"><strong>Componentes:</strong> ${escapeHtml(mag.componentes)}</p>` : ""}
      <div class="cc-grimorio-texto">${paragrafos || "<p>Sem descrição detalhada.</p>"}</div>
      ${reversoHtml}
    `;

    document.getElementById("btn-cc-grimorio-preparar")?.addEventListener("click", () => {
      _alternarPreparacaoMagia(mag);
    });
  }

  function renderizarGrimorio() {
    renderizarBarraSlots();
    const listaEl = document.getElementById("cc-grimorio-lista");
    if (!listaEl) return;

    if (carregandoCatalogo) {
      listaEl.innerHTML = `<div class="cc-grimorio-vazio">Carregando 378 feitiços...</div>`;
      renderizarDetalheGrimorio();
      return;
    }

    const filtrados = _filtrarCatalogo();
    if (!filtrados.length) {
      listaEl.innerHTML = `<div class="cc-grimorio-vazio">Nenhum feitiço encontrado para estes filtros.</div>`;
      renderizarDetalheGrimorio();
      return;
    }

    if (!magiaSelecionadaId || !filtrados.some((m) => m.id === magiaSelecionadaId)) {
      magiaSelecionadaId = filtrados[0].id;
    }

    const ctx = obterContextoConjuracao();
    listaEl.innerHTML = filtrados
      .map((mag) => {
        const ativo = mag.id === magiaSelecionadaId ? "ativo" : "";
        const circPrep = _estaPreparada(mag.id, ctx);
        const estrela = circPrep !== null ? `<span class="cc-grimorio-prep-tag" title="Preparado no dia">★</span> ` : "";
        const resumoNiveis = Object.entries(mag.classes_niveis || {})
          .map(([cid, nv]) => `${(NOMES_CLASSES_CONJ[cid] || cid).slice(0, 3)} ${nv}`)
          .join(" • ");
        return `
          <button type="button" class="cc-grimorio-item ${ativo}" data-grim-id="${escapeHtml(mag.id)}" role="option" aria-selected="${ativo ? "true" : "false"}">
            <span>${estrela}<strong>${escapeHtml(mag.nome)}</strong>${mag.reversivel ? "*" : ""}</span>
            <small>${escapeHtml(resumoNiveis)}</small>
          </button>
        `;
      })
      .join("");

    listaEl.querySelectorAll("[data-grim-id]").forEach((btn) => {
      btn.addEventListener("click", () => {
        magiaSelecionadaId = btn.getAttribute("data-grim-id");
        avisoLimiteTexto = "";
        listaEl.querySelectorAll(".cc-grimorio-item").forEach((el) => {
          const sel = el.getAttribute("data-grim-id") === magiaSelecionadaId;
          el.classList.toggle("ativo", sel);
          el.setAttribute("aria-selected", String(sel));
        });
        renderizarDetalheGrimorio();
      });
    });

    renderizarDetalheGrimorio();
  }

  async function garantirCatalogo() {
    if (Array.isArray(catalogoCache) || carregandoCatalogo) return;
    carregandoCatalogo = true;
    renderizarGrimorio();
    try {
      const resp = await fetch("/api/cc/magias");
      const dados = await resp.json();
      catalogoCache = Array.isArray(dados?.magias) ? dados.magias : [];
    } catch (err) {
      console.error("Erro ao carregar catálogo de magias:", err);
      catalogoCache = [];
    } finally {
      carregandoCatalogo = false;
      renderizarGrimorio();
    }
  }

  function _atualizarBotoesCirculo() {
    document.querySelectorAll("#cc-grimorio-circulos [data-grim-circ]").forEach((btn) => {
      btn.classList.toggle("ativo", btn.getAttribute("data-grim-circ") === circuloFiltro);
    });
  }

  async function abrirGrimorio(opts = {}) {
    const modal = document.getElementById("cc-modal-grimorio");
    if (!modal) return;

    contextoAtual = opts.origem === "ficha" && estado.fichaAtual?.magias?.conjurador ? "ficha" : "etapa5";
    avisoLimiteTexto = "";

    const ctx = obterContextoConjuracao();
    const selClasse = document.getElementById("cc-grimorio-classe");
    const optMinhas = selClasse?.querySelector('option[value="minhas"]');
    if (optMinhas) {
      optMinhas.disabled = !ctx.classesConjuradorasIds.length;
    }

    if (opts.magiaId) {
      magiaSelecionadaId = opts.magiaId;
      if (selClasse) selClasse.value = "todas";
      circuloFiltro = opts.circulo !== undefined && opts.circulo !== null ? String(opts.circulo) : "todos";
    } else if (selClasse && ctx.conjurador && ctx.classesConjuradorasIds.length) {
      selClasse.value = "minhas";
      circuloFiltro = "todos";
    } else if (selClasse) {
      selClasse.value = "todas";
      circuloFiltro = "todos";
    }

    const chkPrep = document.getElementById("cc-grimorio-so-preparados");
    if (chkPrep) {
      chkPrep.checked = false;
      chkPrep.disabled = !ctx.conjurador;
    }
    _atualizarBotoesCirculo();

    modal.hidden = false;
    modal.classList.remove("oculto");
    document.body.style.overflow = "hidden";

    await garantirCatalogo();
    renderizarGrimorio();
    document.getElementById("cc-grimorio-busca")?.focus();
  }

  function fecharGrimorio() {
    const modal = document.getElementById("cc-modal-grimorio");
    if (!modal) return;
    modal.classList.add("oculto");
    modal.hidden = true;
    document.body.style.overflow = "";
  }

  function inicializarEventosGrimorio() {
    document.getElementById("btn-cc-fechar-grimorio")?.addEventListener("click", fecharGrimorio);
    document.getElementById("cc-modal-grimorio")?.addEventListener("click", (e) => {
      if (e.target && e.target.id === "cc-modal-grimorio") fecharGrimorio();
    });
    document.addEventListener("keydown", (e) => {
      const modal = document.getElementById("cc-modal-grimorio");
      if (e.key === "Escape" && modal && !modal.hidden) fecharGrimorio();
    });

    document.getElementById("cc-grimorio-busca")?.addEventListener("input", () => {
      renderizarGrimorio();
    });
    document.getElementById("cc-grimorio-classe")?.addEventListener("change", () => {
      renderizarGrimorio();
    });
    document.getElementById("cc-grimorio-so-preparados")?.addEventListener("change", () => {
      renderizarGrimorio();
    });
    document.querySelectorAll("#cc-grimorio-circulos [data-grim-circ]").forEach((btn) => {
      btn.addEventListener("click", () => {
        circuloFiltro = btn.getAttribute("data-grim-circ") || "todos";
        _atualizarBotoesCirculo();
        renderizarGrimorio();
      });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", inicializarEventosGrimorio);
  } else {
    inicializarEventosGrimorio();
  }

  window.CCApp.grimorioUI = {
    abrirGrimorio,
    fecharGrimorio,
    obterEstadoPreparacao,
  };
})();
