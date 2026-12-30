(() => {
  "use strict";

  const { escapeHtml } = window.CCApp;

  const ROTULOS_CURTOS = {
    armas_corpo_a_corpo: "Armas Corpo a Corpo",
    armas_projeteis: "Projéteis",
    armaduras: "Armaduras",
    escudos: "Escudos",
    elmos: "Elmos",
    equipamento_geral: "Equip. Geral",
    roupas: "Roupas",
    provisoes_e_alojamento: "Provisões",
    transporte_e_arreios: "Transporte",
  };

  let catalogoEquip = null;
  let carregandoEquip = false;
  let categoriaAtiva = "todas";
  let itemAbertoChave = null;

  function _normalizar(txt) {
    return String(txt || "")
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  }

  function _chaveItem(it) {
    return `${it.categoria || ""}:${it.id || ""}`;
  }

  function _propriedadesItem(it) {
    const props = [];
    if (it.duas_maos) props.push("Duas Mãos");
    if (it.arma_de_haste) props.push("Arma de Haste");
    if (it.arremessavel) props.push("Arremessável");
    if (it.municao) props.push("Munição");
    if (it.capacidade) props.push(`Capacidade: ${it.capacidade}`);
    return props;
  }

  function _atualizarAbasCategorias() {
    const cont = document.getElementById("cc-indice-equip-cats");
    if (!cont) return;
    cont.querySelectorAll("[data-ind-equip-cat]").forEach((btn) => {
      const cid = btn.getAttribute("data-ind-equip-cat") || "todas";
      const ativo = cid === categoriaAtiva;
      btn.classList.toggle("ativo", ativo);
      btn.setAttribute("aria-selected", String(ativo));

      const base = cid === "todas" ? "Todas" : (ROTULOS_CURTOS[cid] || cid);
      if (catalogoEquip && Array.isArray(catalogoEquip.itens)) {
        const qtd = cid === "todas"
          ? catalogoEquip.itens.length
          : catalogoEquip.itens.filter((x) => x.categoria === cid).length;
        btn.textContent = `${base} (${qtd})`;
      } else {
        btn.textContent = base;
      }
    });
  }

  function _filtrarItens() {
    const itens = catalogoEquip?.itens;
    if (!Array.isArray(itens)) return [];
    const busca = _normalizar(document.getElementById("cc-indice-equip-busca")?.value || "").trim();

    return itens.filter((it) => {
      if (categoriaAtiva !== "todas" && it.categoria !== categoriaAtiva) return false;
      if (busca) {
        const props = _propriedadesItem(it).join(" ");
        const notas = (it.notas_resolvidas || []).join(" ");
        const alvo = _normalizar(
          `${it.nome || ""} ${it.categoria_nome || ""} ${it.custo || ""} ${it.dano || ""} ${it.alcance || ""} ${it.distancia || ""} ${it.ca_texto || ""} ${props} ${notas}`
        );
        if (!alvo.includes(busca)) return false;
      }
      return true;
    });
  }

  function renderizarListaEquipamentos() {
    _atualizarAbasCategorias();
    const listaEl = document.getElementById("cc-indice-equip-lista");
    const contagemEl = document.getElementById("cc-indice-equip-contagem");
    if (!listaEl) return;

    if (carregandoEquip || !catalogoEquip) {
      if (contagemEl) contagemEl.textContent = "Carregando armas e equipamentos do Livro do Jogador...";
      listaEl.innerHTML = `<div class="cc-grimorio-vazio">Carregando catálogo de equipamentos...</div>`;
      return;
    }

    const filtrados = _filtrarItens();
    if (contagemEl) {
      contagemEl.textContent = `${filtrados.length} ${filtrados.length === 1 ? "item encontrado" : "itens encontrados"}.`;
    }

    if (!filtrados.length) {
      listaEl.innerHTML = `<div class="cc-grimorio-vazio">Nenhum equipamento corresponde ao filtro atual.</div>`;
      return;
    }

    let ultimaCat = null;
    const blocos = [];

    filtrados.forEach((it) => {
      if (categoriaAtiva === "todas" && it.categoria !== ultimaCat) {
        ultimaCat = it.categoria;
        blocos.push(`<div class="cc-indice-circulo-hdr">${escapeHtml(it.categoria_nome || it.categoria)}</div>`);
      }

      const badges = [];
      if (it.dano) badges.push(`<span class="cc-indice-tag-rev">Dano: ${escapeHtml(it.dano)}</span>`);
      if (it.ca_texto) badges.push(`<span class="cc-indice-tag-rev">CA ${escapeHtml(it.ca_texto)}</span>`);
      if (it.custo) badges.push(`<span class="cc-indice-badge-circ">${escapeHtml(it.custo)}</span>`);

      const resumoPartes = [];
      if (it.peso) resumoPartes.push(`Peso: ${it.peso}`);
      if (it.sb_texto !== undefined && it.sb_texto !== null && it.sb_texto !== "") {
        resumoPartes.push(`SB: ${it.sb_texto}`);
      }
      if (it.alcance && it.alcance !== "—") resumoPartes.push(`Alcance: ${it.alcance}`);
      if (it.distancia && it.distancia !== "—") resumoPartes.push(`Distância: ${it.distancia}`);
      const props = _propriedadesItem(it);
      if (props.length) resumoPartes.push(props.join(" • "));

      blocos.push(`
        <button type="button" class="cc-indice-item" data-ind-equip-chave="${escapeHtml(_chaveItem(it))}" role="listitem">
          <div class="cc-indice-item-topo">
            <strong class="cc-indice-item-titulo">${escapeHtml(it.nome)}</strong>
            <span class="cc-indice-item-badges">${badges.join("")}</span>
          </div>
          ${resumoPartes.length ? `<span class="cc-indice-item-resumo">${escapeHtml(resumoPartes.join(" • "))}</span>` : ""}
        </button>
      `);
    });

    listaEl.innerHTML = blocos.join("");
  }

  function abrirPopupEquipamento(chave) {
    const itens = catalogoEquip?.itens;
    if (!Array.isArray(itens)) return;
    const it = itens.find((x) => _chaveItem(x) === chave);
    const popup = document.getElementById("cc-popup-equipamento-detalhe");
    const tituloEl = document.getElementById("cc-popup-equip-titulo");
    const corpoEl = document.getElementById("cc-popup-equip-corpo");
    if (!it || !popup || !corpoEl) return;

    itemAbertoChave = chave;
    if (tituloEl) tituloEl.textContent = it.nome;

    const stats = [
      { label: "Categoria", valor: it.categoria_nome || it.categoria },
      { label: "Preço", valor: it.custo || "—" },
      { label: "Peso", valor: it.peso || "—" },
      { label: "Sobrecarga (SB)", valor: it.sb_texto !== undefined && it.sb_texto !== "" ? it.sb_texto : String(it.sb ?? "—") },
    ];
    if (it.dano) stats.push({ label: "Dano", valor: it.dano });
    if (it.alcance && it.alcance !== "—") stats.push({ label: "Alcance", valor: it.alcance });
    if (it.distancia && it.distancia !== "—") stats.push({ label: "Distância", valor: it.distancia });
    if (it.ca_texto) stats.push({ label: "Bônus de CA", valor: it.ca_texto });
    if (it.capacidade) stats.push({ label: "Capacidade", valor: it.capacidade });

    const statsHtml = stats
      .map(
        (s) => `<div class="cc-classe-stat-box"><span>${escapeHtml(s.label)}</span><strong>${escapeHtml(s.valor)}</strong></div>`
      )
      .join("");

    const props = _propriedadesItem(it);
    const propsHtml = props.length
      ? `
        <h3 class="cc-classe-secao-titulo">Propriedades</h3>
        <div class="cc-indice-popup-pills">
          ${props.map((p) => `<span class="cc-indice-pill-classe">${escapeHtml(p)}</span>`).join("")}
        </div>
      `
      : "";

    const notas = it.notas_resolvidas || [];
    const notasHtml = notas.length
      ? `
        <h3 class="cc-classe-secao-titulo">Notas &amp; Regras Oficiais</h3>
        <div class="cc-classe-hab-lista">
          ${notas.map((n) => `<div class="cc-classe-hab-card"><p style="margin: 0">${escapeHtml(n)}</p></div>`).join("")}
        </div>
      `
      : "";

    corpoEl.innerHTML = `
      <div class="cc-classe-resumo-grid">${statsHtml}</div>
      ${propsHtml}
      ${notasHtml}
    `;

    popup.hidden = false;
    popup.classList.remove("oculto");
    corpoEl.scrollTop = 0;
    window.CCApp.navegacao?.empilharCamada("popup_equipamento", _fecharPopupEquipamentoDOM);
    document.getElementById("btn-cc-popup-equip-voltar")?.focus();
  }

  function _fecharPopupEquipamentoDOM() {
    const popup = document.getElementById("cc-popup-equipamento-detalhe");
    if (!popup) return;
    popup.classList.add("oculto");
    popup.hidden = true;
    const ultima = itemAbertoChave;
    itemAbertoChave = null;
    if (ultima) {
      const btn = document.querySelector(`#cc-indice-equip-lista [data-ind-equip-chave="${CSS.escape(ultima)}"]`);
      btn?.focus();
    }
  }

  function voltarParaIndiceEquipamentos() {
    if (window.CCApp.navegacao) {
      window.CCApp.navegacao.fecharCamada("popup_equipamento", _fecharPopupEquipamentoDOM);
    } else {
      _fecharPopupEquipamentoDOM();
    }
  }

  async function garantirCatalogoEquipamentos() {
    if (catalogoEquip || carregandoEquip) return;
    carregandoEquip = true;
    renderizarListaEquipamentos();
    try {
      const resp = await fetch("/api/cc/equipamentos");
      const dados = await resp.json();
      catalogoEquip = dados && Array.isArray(dados.itens) ? dados : { itens: [] };
    } catch (err) {
      console.error("Erro ao carregar índice de equipamentos:", err);
      catalogoEquip = { itens: [] };
    } finally {
      carregandoEquip = false;
      renderizarListaEquipamentos();
    }
  }

  async function abrirIndiceEquipamentos() {
    const modal = document.getElementById("cc-modal-indice-equipamentos");
    if (!modal) return;

    _atualizarAbasCategorias();
    modal.hidden = false;
    modal.classList.remove("oculto");
    document.body.style.overflow = "hidden";
    window.CCApp.navegacao?.empilharCamada("indice_equipamentos", _fecharIndiceEquipamentosDOM);

    await garantirCatalogoEquipamentos();
    renderizarListaEquipamentos();
    document.getElementById("cc-indice-equip-busca")?.focus();
  }

  function _fecharIndiceEquipamentosDOM() {
    _fecharPopupEquipamentoDOM();
    const modal = document.getElementById("cc-modal-indice-equipamentos");
    if (!modal) return;
    modal.classList.add("oculto");
    modal.hidden = true;
    const outrosAbertos = [
      "cc-modal-grimorio",
      "cc-modal-indice-magias",
      "cc-modal-indice-classes",
      "cc-modal-indice-racas",
    ].some((id) => {
      const el = document.getElementById(id);
      return Boolean(el && !el.hidden);
    });
    if (!outrosAbertos) {
      document.body.style.overflow = "";
    }
  }

  function fecharIndiceEquipamentos() {
    if (window.CCApp.navegacao) {
      window.CCApp.navegacao.fecharCamada("indice_equipamentos", _fecharIndiceEquipamentosDOM);
    } else {
      _fecharIndiceEquipamentosDOM();
    }
  }

  function inicializarDockMobile() {
    const dock = document.getElementById("cc-indices-dock");
    const btnToggle = document.getElementById("btn-cc-indices-toggle-mobile");
    if (!dock || !btnToggle) return;

    const definirAberto = (aberto) => {
      dock.classList.toggle("aberto", aberto);
      btnToggle.setAttribute("aria-expanded", String(aberto));
    };

    btnToggle.addEventListener("click", (e) => {
      e.stopPropagation();
      definirAberto(!dock.classList.contains("aberto"));
    });

    document.getElementById("cc-indices-dock-itens")?.addEventListener("click", () => {
      definirAberto(false);
    });

    document.addEventListener("click", (e) => {
      if (dock.classList.contains("aberto") && !dock.contains(e.target)) {
        definirAberto(false);
      }
    });

    const SELETOR_OBSTACULOS =
      ".cc-acoes-gerar, .cc-proc-acoes, .cc-ficha-acoes, .cc-ficha-topo-acoes, .cc-modo-tab, .cc-etapa-header, button, a.cc-btn, input, select, textarea";
    let ultimoOffset = 0;
    let rafAjuste = 0;

    function ajustarPosicaoDockMobile() {
      rafAjuste = 0;
      if (window.innerWidth >= 1320) {
        if (ultimoOffset !== 0) {
          ultimoOffset = 0;
          dock.style.setProperty("--cc-dock-offset", "0px");
        }
        return;
      }

      const btnRect = btnToggle.getBoundingClientRect();
      if (btnRect.width === 0 || btnRect.height === 0) return;

      const margem = 10;
      const baseBottom = window.innerHeight - 14;
      const baseTop = baseBottom - btnRect.height;
      const baseLeft = btnRect.left;
      const baseRight = btnRect.right;
      const maxOffset = Math.max(0, Math.round(window.innerHeight * 0.42));

      const candidatos = document.querySelectorAll(SELETOR_OBSTACULOS);
      const rects = [];
      for (let i = 0; i < candidatos.length; i += 1) {
        const el = candidatos[i];
        if (dock.contains(el) || el.closest(".cc-modal-backdrop")) continue;
        if (el.hidden || el.getAttribute("aria-hidden") === "true") continue;
        const rect = el.getBoundingClientRect();
        if (rect.width <= 0 || rect.height <= 0) continue;
        if (rect.bottom <= 0 || rect.top >= window.innerHeight) continue;
        if (rect.right <= baseLeft - margem || rect.left >= baseRight + margem) continue;
        rects.push(rect);
      }

      let offset = 0;
      for (let passada = 0; passada < 2; passada += 1) {
        const dockTop = baseTop - offset;
        const dockBottom = baseBottom - offset;
        let novoOffset = offset;
        for (let i = 0; i < rects.length; i += 1) {
          const rect = rects[i];
          if (dockTop - margem < rect.bottom && dockBottom + margem > rect.top) {
            const necessario = baseBottom - (rect.top - margem);
            if (necessario > novoOffset) {
              novoOffset = Math.min(maxOffset, Math.ceil(necessario));
            }
          }
        }
        if (novoOffset === offset) break;
        offset = novoOffset;
      }

      if (offset !== ultimoOffset) {
        ultimoOffset = offset;
        dock.style.setProperty("--cc-dock-offset", `${offset}px`);
      }
    }

    function agendarAjusteDock() {
      if (rafAjuste) return;
      rafAjuste = window.requestAnimationFrame(ajustarPosicaoDockMobile);
    }

    window.addEventListener("scroll", agendarAjusteDock, { passive: true });
    window.addEventListener("resize", agendarAjusteDock, { passive: true });
    window.addEventListener("orientationchange", agendarAjusteDock, { passive: true });
    document.addEventListener("click", agendarAjusteDock, { passive: true });

    if (typeof MutationObserver === "function" && document.body) {
      const obs = new MutationObserver((mutacoes) => {
        const relevante = mutacoes.some((m) => !dock.contains(m.target));
        if (relevante) agendarAjusteDock();
      });
      obs.observe(document.body, {
        childList: true,
        subtree: true,
        attributes: true,
        attributeFilter: ["class", "hidden", "style"],
      });
    }

    agendarAjusteDock();
  }

  function inicializarIndiceEquipamentos() {
    inicializarDockMobile();

    document.getElementById("btn-cc-indice-equipamentos")?.addEventListener("click", () => {
      abrirIndiceEquipamentos();
    });
    document.getElementById("btn-cc-fechar-indice-equipamentos")?.addEventListener("click", fecharIndiceEquipamentos);
    document.getElementById("cc-modal-indice-equipamentos")?.addEventListener("click", (e) => {
      if (e.target && e.target.id === "cc-modal-indice-equipamentos") fecharIndiceEquipamentos();
    });

    document.getElementById("btn-cc-popup-equip-voltar")?.addEventListener("click", voltarParaIndiceEquipamentos);
    document.getElementById("btn-cc-popup-equip-voltar-rodape")?.addEventListener("click", voltarParaIndiceEquipamentos);
    document.getElementById("btn-cc-popup-equip-fechar")?.addEventListener("click", voltarParaIndiceEquipamentos);
    document.getElementById("cc-popup-equipamento-detalhe")?.addEventListener("click", (e) => {
      if (e.target && e.target.id === "cc-popup-equipamento-detalhe") voltarParaIndiceEquipamentos();
    });

    document.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      const popup = document.getElementById("cc-popup-equipamento-detalhe");
      if (popup && !popup.hidden) {
        e.stopPropagation();
        voltarParaIndiceEquipamentos();
        return;
      }
      const modal = document.getElementById("cc-modal-indice-equipamentos");
      if (modal && !modal.hidden) {
        fecharIndiceEquipamentos();
      }
    });

    document.getElementById("cc-indice-equip-cats")?.addEventListener("click", (e) => {
      const btn = e.target?.closest?.("[data-ind-equip-cat]");
      if (!btn) return;
      categoriaAtiva = btn.getAttribute("data-ind-equip-cat") || "todas";
      const listaEl = document.getElementById("cc-indice-equip-lista");
      if (listaEl) listaEl.scrollTop = 0;
      renderizarListaEquipamentos();
    });

    document.getElementById("cc-indice-equip-busca")?.addEventListener("input", () => {
      renderizarListaEquipamentos();
    });

    document.getElementById("cc-indice-equip-lista")?.addEventListener("click", (e) => {
      const btn = e.target?.closest?.("[data-ind-equip-chave]");
      if (!btn) return;
      const chave = btn.getAttribute("data-ind-equip-chave");
      if (chave) abrirPopupEquipamento(chave);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", inicializarIndiceEquipamentos);
  } else {
    inicializarIndiceEquipamentos();
  }

  window.CCApp.indiceEquipamentosUI = {
    abrirIndiceEquipamentos,
    fecharIndiceEquipamentos,
    abrirPopupEquipamento,
    voltarParaIndiceEquipamentos,
  };
})();
