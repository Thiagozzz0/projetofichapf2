(() => {
  "use strict";

  const { NOMES_ATRIBUTOS, escapeHtml } = window.CCApp;

  const GRUPOS_CLASSES = {
    todas: null,
    marcial: new Set(["barbaro", "cavaleiro", "combatente", "lutador", "paladino"]),
    conjurador: new Set(["clerigo", "druida", "ilusionista", "mago"]),
    versatil: new Set(["assassino", "bardo", "explorador", "trapaceiro"]),
  };

  const TRADUCOES_DISPOSICAO = {
    qualquer: "Qualquer",
    qualquer_nao_ordeira: "Qualquer Não Ordeira",
    qualquer_boa: "Qualquer Boa",
    qualquer_neutra: "Qualquer Neutra",
    qualquer_maligna: "Qualquer Maligna",
    leal_boa: "Leal e Boa",
    lei_bem: "Leal e Boa",
  };

  let catalogoClasses = null;
  let carregandoClasses = false;
  let grupoAtivo = "todas";
  let classeAbertaId = null;

  function _normalizar(txt) {
    return String(txt || "")
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  }

  function _nomeAtributo(attrId) {
    if (!attrId) return "—";
    const chave = String(attrId).trim().toLowerCase();
    return NOMES_ATRIBUTOS[chave] || attrId;
  }

  function _formatarDisposicao(disp) {
    if (!disp) return "Qualquer";
    const chave = String(disp).trim().toLowerCase();
    return TRADUCOES_DISPOSICAO[chave] || String(disp).replace(/_/g, " ");
  }

  function _resumoCurto(txt) {
    const limpo = String(txt || "").replace(/\s+/g, " ").trim();
    if (!limpo) return "";
    return limpo.length > 150 ? `${limpo.slice(0, 147).trimEnd()}...` : limpo;
  }

  function _atualizarAbasGrupo() {
    const cont = document.getElementById("cc-indice-classes-filtros");
    if (!cont) return;
    cont.querySelectorAll("[data-ind-cls-grupo]").forEach((btn) => {
      const gid = btn.getAttribute("data-ind-cls-grupo") || "todas";
      const ativo = gid === grupoAtivo;
      btn.classList.toggle("ativo", ativo);
      btn.setAttribute("aria-selected", String(ativo));
    });
  }

  function _filtrarClasses() {
    if (!Array.isArray(catalogoClasses)) return [];
    const busca = _normalizar(document.getElementById("cc-indice-classes-busca")?.value || "").trim();
    const grupoSet = GRUPOS_CLASSES[grupoAtivo] || null;

    return catalogoClasses.filter((cls) => {
      if (grupoSet && !grupoSet.has(cls.id)) return false;
      if (busca) {
        const habsTxt = (cls.habilidades || [])
          .map((h) => `${h.nome || ""} ${h.descricao || ""}`)
          .join(" ");
        const alvo = _normalizar(
          `${cls.nome || ""} ${cls.descricao || ""} ${_nomeAtributo(cls.atributo_principal)} ${habsTxt}`
        );
        if (!alvo.includes(busca)) return false;
      }
      return true;
    });
  }

  function renderizarListaClasses() {
    _atualizarAbasGrupo();
    const listaEl = document.getElementById("cc-indice-classes-lista");
    const contagemEl = document.getElementById("cc-indice-classes-contagem");
    if (!listaEl) return;

    if (carregandoClasses || !Array.isArray(catalogoClasses)) {
      if (contagemEl) contagemEl.textContent = "Carregando classes do Livro do Jogador...";
      listaEl.innerHTML = `<div class="cc-grimorio-vazio">Carregando as 13 classes de Castles &amp; Crusades...</div>`;
      return;
    }

    const filtradas = _filtrarClasses();
    if (contagemEl) {
      contagemEl.textContent = `${filtradas.length} ${filtradas.length === 1 ? "classe encontrada" : "classes encontradas"}.`;
    }

    if (!filtradas.length) {
      listaEl.innerHTML = `<div class="cc-grimorio-vazio">Nenhuma classe corresponde ao filtro atual.</div>`;
      return;
    }

    listaEl.innerHTML = filtradas
      .map((cls) => {
        const attrNome = _nomeAtributo(cls.atributo_principal);
        const dv = cls.dado_vida || "d8";
        const conjTag = cls.conjurador ? `<span class="cc-indice-tag-rev">✦ Conjurador</span>` : "";
        const resumo = _resumoCurto(cls.descricao);
        return `
          <button type="button" class="cc-indice-item" data-ind-cls-id="${escapeHtml(cls.id)}" role="listitem">
            <div class="cc-indice-item-topo">
              <strong class="cc-indice-item-titulo">${escapeHtml(cls.nome)}</strong>
              <span class="cc-indice-item-badges">
                ${conjTag}
                <span class="cc-indice-badge-circ">${escapeHtml(attrNome)} • ${escapeHtml(dv)}</span>
              </span>
            </div>
            ${resumo ? `<span class="cc-indice-item-resumo">${escapeHtml(resumo)}</span>` : ""}
          </button>
        `;
      })
      .join("");
  }

  function _renderizarProficienciaBloco(titulo, obj) {
    if (!obj || typeof obj !== "object") return "";
    const lista = Array.isArray(obj.lista) && obj.lista.length ? obj.lista.join(", ") : "Nenhuma";
    const obs = obj.observacao ? `<p class="cc-nota" style="margin: 4px 0 0">${escapeHtml(obj.observacao)}</p>` : "";
    return `
      <div class="cc-classe-hab-card">
        <strong>${escapeHtml(titulo)}</strong>
        <p style="margin: 4px 0 0">${escapeHtml(lista)}</p>
        ${obs}
      </div>
    `;
  }

  function abrirPopupClasse(classeId) {
    if (!Array.isArray(catalogoClasses)) return;
    const cls = catalogoClasses.find((c) => c.id === classeId);
    const popup = document.getElementById("cc-popup-classe-detalhe");
    const tituloEl = document.getElementById("cc-popup-classe-titulo");
    const corpoEl = document.getElementById("cc-popup-classe-corpo");
    if (!cls || !popup || !corpoEl) return;

    classeAbertaId = cls.id;
    if (tituloEl) {
      tituloEl.textContent = cls.nome;
    }

    const ouro = cls.ouro_inicial;
    const ouroTxt = ouro
      ? `${ouro.rolagem} (${ouro.min_po}–${ouro.max_po} po)`
      : "—";
    const pvApos10 = cls.pv_apos_nivel_10 ? `+${cls.pv_apos_nivel_10} PV/nv.` : "—";
    const conjInfo = cls.conjurador && cls.conjuracao
      ? `${String(cls.conjuracao.tradicao || "arcana").replace(/^\w/, (m) => m.toUpperCase())} (${_nomeAtributo(cls.conjuracao.atributo_conjuracao)})`
      : "Não conjuradora";

    const paragrafos = String(cls.descricao || "")
      .split(/\n\s*\n/)
      .map((p) => p.trim())
      .filter(Boolean)
      .map((p) => `<p>${escapeHtml(p)}</p>`)
      .join("");

    const habsOrdenadas = [...(cls.habilidades || [])].sort(
      (a, b) => Number(a.nivel_aquisicao || 1) - Number(b.nivel_aquisicao || 1)
    );
    const habsHtml = habsOrdenadas.length
      ? habsOrdenadas
          .map((h) => {
            const nv = Number(h.nivel_aquisicao || 1);
            const attrTeste = h.atributo_teste ? ` • Teste: ${_nomeAtributo(h.atributo_teste)}` : "";
            return `
              <div class="cc-classe-hab-card">
                <div class="cc-classe-hab-topo">
                  <strong>${escapeHtml(h.nome)}</strong>
                  <span class="cc-indice-badge-circ">${nv}º Nv.${escapeHtml(attrTeste)}</span>
                </div>
                <p style="margin: 4px 0 0">${escapeHtml(h.descricao || "")}</p>
              </div>
            `;
          })
          .join("")
      : `<p class="cc-nota">Nenhuma habilidade especial cadastrada.</p>`;

    const progLinhas = (cls.progressao || [])
      .map((row) => {
        const habsNv = (row.habilidades || []).map((h) => h.nome).filter(Boolean).join(", ") || "—";
        const ppeTxt = Number(row.ppe || 0).toLocaleString("pt-BR");
        return `
          <tr>
            <td>${escapeHtml(row.nivel)}º</td>
            <td>${escapeHtml(row.pv)}</td>
            <td>+${escapeHtml(row.bpa)}</td>
            <td>${escapeHtml(ppeTxt)}</td>
            <td>${escapeHtml(habsNv)}</td>
          </tr>
        `;
      })
      .join("");

    corpoEl.innerHTML = `
      <div class="cc-classe-resumo-grid">
        <div class="cc-classe-stat-box"><span>Atributo Principal</span><strong>${escapeHtml(_nomeAtributo(cls.atributo_principal))}</strong></div>
        <div class="cc-classe-stat-box"><span>Dado de Vida</span><strong>${escapeHtml(cls.dado_vida)} (${escapeHtml(pvApos10)} pós-10º)</strong></div>
        <div class="cc-classe-stat-box"><span>Disposição</span><strong>${escapeHtml(_formatarDisposicao(cls.disposicao))}</strong></div>
        <div class="cc-classe-stat-box"><span>Ouro Inicial</span><strong>${escapeHtml(ouroTxt)}</strong></div>
        <div class="cc-classe-stat-box"><span>Conjuração</span><strong>${escapeHtml(conjInfo)}</strong></div>
        <div class="cc-classe-stat-box"><span>Livro do Jogador</span><strong>${cls.paginas_livro ? `p. ${escapeHtml(cls.paginas_livro)}` : "—"}</strong></div>
      </div>

      <div class="cc-grimorio-texto" style="margin-top: 10px">${paragrafos || "<p>Sem descrição detalhada.</p>"}</div>

      <h3 class="cc-classe-secao-titulo">Armas &amp; Armaduras Permitidas</h3>
      <div class="cc-classe-hab-lista">
        ${_renderizarProficienciaBloco("Armas", cls.armas)}
        ${_renderizarProficienciaBloco("Armaduras & Escudos", cls.armaduras)}
      </div>

      <h3 class="cc-classe-secao-titulo">Habilidades da Classe (${habsOrdenadas.length})</h3>
      <div class="cc-classe-hab-lista">${habsHtml}</div>

      ${progLinhas ? `
        <details class="cc-classe-prog-details">
          <summary>📊 Tabela de Progressão (1º ao 24º Nível)</summary>
          <div class="cc-indice-tabela-wrap">
            <table class="cc-indice-tabela">
              <thead>
                <tr><th>Nível</th><th>DV/PV</th><th>BpA</th><th>PPE</th><th>Habilidades</th></tr>
              </thead>
              <tbody>${progLinhas}</tbody>
            </table>
          </div>
        </details>
      ` : ""}
    `;

    popup.hidden = false;
    popup.classList.remove("oculto");
    corpoEl.scrollTop = 0;
    window.CCApp.navegacao?.empilharCamada("popup_classe", _fecharPopupClasseDOM);
    document.getElementById("btn-cc-popup-classe-voltar")?.focus();
  }

  function _fecharPopupClasseDOM() {
    const popup = document.getElementById("cc-popup-classe-detalhe");
    if (!popup) return;
    popup.classList.add("oculto");
    popup.hidden = true;
    const ultimoId = classeAbertaId;
    classeAbertaId = null;
    if (ultimoId) {
      const btn = document.querySelector(`#cc-indice-classes-lista [data-ind-cls-id="${CSS.escape(ultimoId)}"]`);
      btn?.focus();
    }
  }

  function voltarParaIndiceClasses() {
    if (window.CCApp.navegacao) {
      window.CCApp.navegacao.fecharCamada("popup_classe", _fecharPopupClasseDOM);
    } else {
      _fecharPopupClasseDOM();
    }
  }

  async function garantirCatalogoClasses() {
    if (Array.isArray(catalogoClasses) || carregandoClasses) return;
    carregandoClasses = true;
    renderizarListaClasses();
    try {
      const resp = await fetch("/api/cc/classes");
      const dados = await resp.json();
      catalogoClasses = Array.isArray(dados?.classes) ? dados.classes : [];
    } catch (err) {
      console.error("Erro ao carregar índice de classes:", err);
      catalogoClasses = [];
    } finally {
      carregandoClasses = false;
      renderizarListaClasses();
    }
  }

  async function abrirIndiceClasses() {
    const modal = document.getElementById("cc-modal-indice-classes");
    if (!modal) return;

    _atualizarAbasGrupo();
    modal.hidden = false;
    modal.classList.remove("oculto");
    document.body.style.overflow = "hidden";
    window.CCApp.navegacao?.empilharCamada("indice_classes", _fecharIndiceClassesDOM);

    await garantirCatalogoClasses();
    renderizarListaClasses();
    document.getElementById("cc-indice-classes-busca")?.focus();
  }

  function _fecharIndiceClassesDOM() {
    _fecharPopupClasseDOM();
    const modal = document.getElementById("cc-modal-indice-classes");
    if (!modal) return;
    modal.classList.add("oculto");
    modal.hidden = true;
    const grimorio = document.getElementById("cc-modal-grimorio");
    const indiceMagias = document.getElementById("cc-modal-indice-magias");
    if ((!grimorio || grimorio.hidden) && (!indiceMagias || indiceMagias.hidden)) {
      document.body.style.overflow = "";
    }
  }

  function fecharIndiceClasses() {
    if (window.CCApp.navegacao) {
      window.CCApp.navegacao.fecharCamada("indice_classes", _fecharIndiceClassesDOM);
    } else {
      _fecharIndiceClassesDOM();
    }
  }

  function inicializarIndiceClasses() {
    document.getElementById("btn-cc-indice-classes")?.addEventListener("click", () => {
      abrirIndiceClasses();
    });
    document.getElementById("btn-cc-fechar-indice-classes")?.addEventListener("click", fecharIndiceClasses);
    document.getElementById("cc-modal-indice-classes")?.addEventListener("click", (e) => {
      if (e.target && e.target.id === "cc-modal-indice-classes") fecharIndiceClasses();
    });

    document.getElementById("btn-cc-popup-classe-voltar")?.addEventListener("click", voltarParaIndiceClasses);
    document.getElementById("btn-cc-popup-classe-voltar-rodape")?.addEventListener("click", voltarParaIndiceClasses);
    document.getElementById("btn-cc-popup-classe-fechar")?.addEventListener("click", voltarParaIndiceClasses);
    document.getElementById("cc-popup-classe-detalhe")?.addEventListener("click", (e) => {
      if (e.target && e.target.id === "cc-popup-classe-detalhe") voltarParaIndiceClasses();
    });

    document.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      const popup = document.getElementById("cc-popup-classe-detalhe");
      if (popup && !popup.hidden) {
        e.stopPropagation();
        voltarParaIndiceClasses();
        return;
      }
      const modal = document.getElementById("cc-modal-indice-classes");
      if (modal && !modal.hidden) {
        fecharIndiceClasses();
      }
    });

    document.getElementById("cc-indice-classes-filtros")?.addEventListener("click", (e) => {
      const btn = e.target?.closest?.("[data-ind-cls-grupo]");
      if (!btn) return;
      grupoAtivo = btn.getAttribute("data-ind-cls-grupo") || "todas";
      const listaEl = document.getElementById("cc-indice-classes-lista");
      if (listaEl) listaEl.scrollTop = 0;
      renderizarListaClasses();
    });

    document.getElementById("cc-indice-classes-busca")?.addEventListener("input", () => {
      renderizarListaClasses();
    });

    document.getElementById("cc-indice-classes-lista")?.addEventListener("click", (e) => {
      const btn = e.target?.closest?.("[data-ind-cls-id]");
      if (!btn) return;
      const id = btn.getAttribute("data-ind-cls-id");
      if (id) abrirPopupClasse(id);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", inicializarIndiceClasses);
  } else {
    inicializarIndiceClasses();
  }

  window.CCApp.indiceClassesUI = {
    abrirIndiceClasses,
    fecharIndiceClasses,
    abrirPopupClasse,
    voltarParaIndiceClasses,
  };
})();
