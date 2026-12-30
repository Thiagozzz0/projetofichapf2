(() => {
  "use strict";

  const { estado, escapeHtml } = window.CCApp;

  const CLASSES_CONJURADORAS = [
    { id: "clerigo", nome: "Clérigo" },
    { id: "druida", nome: "Druida" },
    { id: "mago", nome: "Mago" },
    { id: "ilusionista", nome: "Ilusionista" },
  ];

  const NOMES_CLASSES = Object.fromEntries(CLASSES_CONJURADORAS.map((c) => [c.id, c.nome]));

  let catalogoCache = null;
  let carregandoCatalogo = false;
  let resumosPorClasseId = null;
  let classeAtiva = "clerigo";
  let circuloAtivo = "todos";
  let magiaAbertaId = null;

  function _normalizar(txt) {
    return String(txt || "")
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  }

  function _construirMapaResumos() {
    if (resumosPorClasseId) return resumosPorClasseId;
    const listas = estado.opcoes?.listas_magias;
    if (!listas) return {};
    const mapa = {};
    Object.entries(listas).forEach(([cid, circs]) => {
      Object.values(circs || {}).forEach((itens) => {
        (itens || []).forEach((ent) => {
          if (ent?.id && ent?.resumo) {
            mapa[`${cid}:${ent.id}`] = String(ent.resumo).trim();
            if (!mapa[`*:${ent.id}`]) {
              mapa[`*:${ent.id}`] = String(ent.resumo).trim();
            }
          }
        });
      });
    });
    resumosPorClasseId = mapa;
    return mapa;
  }

  function _obterResumoCurto(mag, classeId) {
    const mapa = _construirMapaResumos();
    const oficial = mapa[`${classeId}:${mag.id}`] || mapa[`*:${mag.id}`];
    if (oficial) return oficial;
    const desc = String(mag.descricao || "").replace(/\s+/g, " ").trim();
    if (!desc) return "";
    return desc.length > 145 ? `${desc.slice(0, 142).trimEnd()}...` : desc;
  }

  function _atualizarAbasClasses() {
    const cont = document.getElementById("cc-indice-classes-tabs");
    if (!cont) return;
    cont.querySelectorAll("[data-ind-classe]").forEach((btn) => {
      const cid = btn.getAttribute("data-ind-classe");
      const ativo = cid === classeAtiva;
      btn.classList.toggle("ativo", ativo);
      btn.setAttribute("aria-selected", String(ativo));

      const nomeBase = NOMES_CLASSES[cid] || cid;
      if (Array.isArray(catalogoCache)) {
        const qtd = catalogoCache.filter((m) => m.classes_niveis && m.classes_niveis[cid] !== undefined).length;
        btn.textContent = `${nomeBase} (${qtd})`;
      } else {
        btn.textContent = nomeBase;
      }
    });
  }

  function _atualizarBotoesCirculo() {
    document.querySelectorAll("#cc-indice-circulos [data-ind-circ]").forEach((btn) => {
      btn.classList.toggle("ativo", btn.getAttribute("data-ind-circ") === circuloAtivo);
    });
  }

  function _filtrarMagiasIndice() {
    if (!Array.isArray(catalogoCache)) return [];
    const busca = _normalizar(document.getElementById("cc-indice-busca")?.value || "").trim();

    return catalogoCache
      .filter((mag) => {
        const clsNiveis = mag.classes_niveis || {};
        const circ = clsNiveis[classeAtiva];
        if (circ === undefined || circ === null) return false;
        if (circuloAtivo !== "todos" && Number(circuloAtivo) !== Number(circ)) return false;

        if (busca) {
          const resumo = _obterResumoCurto(mag, classeAtiva);
          const alvo = _normalizar(
            `${mag.nome || ""} ${resumo} ${mag.descricao || ""} ${mag.componentes || ""} ${mag.reverso?.nome || ""}`
          );
          if (!alvo.includes(busca)) return false;
        }
        return true;
      })
      .sort((a, b) => {
        const ca = Number(a.classes_niveis?.[classeAtiva] ?? 99);
        const cb = Number(b.classes_niveis?.[classeAtiva] ?? 99);
        if (ca !== cb) return ca - cb;
        return String(a.nome || "").localeCompare(String(b.nome || ""), "pt-BR");
      });
  }

  function renderizarListaIndice() {
    _atualizarAbasClasses();
    const listaEl = document.getElementById("cc-indice-lista");
    const contagemEl = document.getElementById("cc-indice-resumo-contagem");
    if (!listaEl) return;

    if (carregandoCatalogo || !Array.isArray(catalogoCache)) {
      if (contagemEl) contagemEl.textContent = "Carregando magias do Livro do Jogador...";
      listaEl.innerHTML = `<div class="cc-grimorio-vazio">Carregando magias de ${escapeHtml(NOMES_CLASSES[classeAtiva] || "")}...</div>`;
      return;
    }

    const filtradas = _filtrarMagiasIndice();
    const nomeCls = NOMES_CLASSES[classeAtiva] || classeAtiva;
    if (contagemEl) {
      contagemEl.textContent = `${filtradas.length} ${filtradas.length === 1 ? "magia encontrada" : "magias encontradas"} para ${nomeCls}.`;
    }

    if (!filtradas.length) {
      listaEl.innerHTML = `<div class="cc-grimorio-vazio">Nenhuma magia de ${escapeHtml(nomeCls)} corresponde ao filtro atual.</div>`;
      return;
    }

    let ultimoCirculo = null;
    const blocos = [];

    filtradas.forEach((mag) => {
      const circ = Number(mag.classes_niveis?.[classeAtiva] ?? 0);
      if (circ !== ultimoCirculo) {
        ultimoCirculo = circ;
        const lblCirc = circ === 0 ? "Círculo 0 — Truques / Orações" : `${circ}º Círculo`;
        blocos.push(`<div class="cc-indice-circulo-hdr">${escapeHtml(lblCirc)}</div>`);
      }

      const resumo = _obterResumoCurto(mag, classeAtiva);
      const badgeCirc = circ === 0 ? "0º" : `${circ}º`;
      const revTag = mag.reversivel ? `<span class="cc-indice-tag-rev" title="Possui forma reversa">⇄ Reversível</span>` : "";

      blocos.push(`
        <button type="button" class="cc-indice-item" data-ind-magia-id="${escapeHtml(mag.id)}" role="listitem">
          <div class="cc-indice-item-topo">
            <strong class="cc-indice-item-titulo">${escapeHtml(mag.nome)}${mag.reversivel ? " *" : ""}</strong>
            <span class="cc-indice-item-badges">
              ${revTag}
              <span class="cc-indice-badge-circ">${escapeHtml(badgeCirc)}</span>
            </span>
          </div>
          ${resumo ? `<span class="cc-indice-item-resumo">${escapeHtml(resumo)}</span>` : ""}
        </button>
      `);
    });

    listaEl.innerHTML = blocos.join("");
  }

  function _renderizarTabelaHtml(tab) {
    if (!tab || typeof tab !== "object") return "";
    const titulo = tab.titulo ? `<strong>${escapeHtml(tab.titulo)}${tab.dado ? ` (${escapeHtml(tab.dado)})` : ""}</strong>` : "";
    const linhas = (tab.entradas || [])
      .map(
        (ent) => `
          <tr>
            <td>${escapeHtml(ent.rolagem ?? "")}</td>
            <td>${escapeHtml(ent.efeito ?? "")}</td>
          </tr>
        `
      )
      .join("");
    if (!linhas) return "";
    return `
      <div class="cc-indice-tabela-wrap">
        ${titulo}
        <table class="cc-indice-tabela">
          <thead>
            <tr><th>Rolagem</th><th>Efeito</th></tr>
          </thead>
          <tbody>${linhas}</tbody>
        </table>
      </div>
    `;
  }

  function abrirPopupMagia(magiaId) {
    if (!Array.isArray(catalogoCache)) return;
    const mag = catalogoCache.find((m) => m.id === magiaId);
    const popup = document.getElementById("cc-popup-magia-detalhe");
    const tituloEl = document.getElementById("cc-popup-magia-titulo");
    const corpoEl = document.getElementById("cc-popup-magia-corpo");
    if (!mag || !popup || !corpoEl) return;

    magiaAbertaId = mag.id;
    if (tituloEl) {
      tituloEl.textContent = `${mag.nome}${mag.reversivel ? " *" : ""}`;
    }

    const classesBadges = Object.entries(mag.classes_niveis || {})
      .sort((a, b) => Number(a[1]) - Number(b[1]))
      .map(([cid, nv]) => {
        const clsNome = NOMES_CLASSES[cid] || cid;
        const nvTxt = Number(nv) === 0 ? "0 (Truque)" : `${nv}º Círculo`;
        return `<span class="cc-indice-pill-classe">${escapeHtml(clsNome)}: ${escapeHtml(nvTxt)}</span>`;
      })
      .join("");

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

    const tabelasLista = Array.isArray(mag.tabelas)
      ? mag.tabelas
      : mag.tabela
        ? [mag.tabela]
        : [];
    const tabelasHtml = tabelasLista.map(_renderizarTabelaHtml).join("");

    corpoEl.innerHTML = `
      <div class="cc-indice-popup-meta">
        <div class="cc-indice-popup-pills">${classesBadges}</div>
        ${mag.pagina_livro ? `<span class="cc-nota" style="margin: 0">Livro do Jogador • p. ${escapeHtml(mag.pagina_livro)}</span>` : ""}
      </div>
      ${mag.componentes ? `<p class="cc-grimorio-comp"><strong>Componentes:</strong> ${escapeHtml(mag.componentes)}</p>` : ""}
      <div class="cc-grimorio-texto">${paragrafos || "<p>Sem descrição detalhada.</p>"}</div>
      ${reversoHtml}
      ${tabelasHtml}
    `;

    popup.hidden = false;
    popup.classList.remove("oculto");
    corpoEl.scrollTop = 0;
    window.CCApp.navegacao?.empilharCamada("popup_magia", _fecharPopupMagiaDOM);
    document.getElementById("btn-cc-popup-magia-voltar")?.focus();
  }

  function _fecharPopupMagiaDOM() {
    const popup = document.getElementById("cc-popup-magia-detalhe");
    if (!popup) return;
    popup.classList.add("oculto");
    popup.hidden = true;
    const ultimoId = magiaAbertaId;
    magiaAbertaId = null;
    if (ultimoId) {
      const btn = document.querySelector(`#cc-indice-lista [data-ind-magia-id="${CSS.escape(ultimoId)}"]`);
      btn?.focus();
    }
  }

  function voltarParaIndice() {
    if (window.CCApp.navegacao) {
      window.CCApp.navegacao.fecharCamada("popup_magia", _fecharPopupMagiaDOM);
    } else {
      _fecharPopupMagiaDOM();
    }
  }

  async function garantirCatalogo() {
    if (Array.isArray(catalogoCache) || carregandoCatalogo) return;
    carregandoCatalogo = true;
    renderizarListaIndice();
    try {
      const resp = await fetch("/api/cc/magias");
      const dados = await resp.json();
      catalogoCache = Array.isArray(dados?.magias) ? dados.magias : [];
    } catch (err) {
      console.error("Erro ao carregar índice de magias:", err);
      catalogoCache = [];
    } finally {
      carregandoCatalogo = false;
      renderizarListaIndice();
    }
  }

  async function abrirIndiceMagias() {
    const modal = document.getElementById("cc-modal-indice-magias");
    if (!modal) return;

    const cidAtual = String(estado.classe_id || "").toLowerCase();
    if (NOMES_CLASSES[cidAtual]) {
      classeAtiva = cidAtual;
    }

    _atualizarAbasClasses();
    _atualizarBotoesCirculo();

    modal.hidden = false;
    modal.classList.remove("oculto");
    document.body.style.overflow = "hidden";
    window.CCApp.navegacao?.empilharCamada("indice_magias", _fecharIndiceMagiasDOM);

    await garantirCatalogo();
    renderizarListaIndice();
    document.getElementById("cc-indice-busca")?.focus();
  }

  function _fecharIndiceMagiasDOM() {
    _fecharPopupMagiaDOM();
    const modal = document.getElementById("cc-modal-indice-magias");
    if (!modal) return;
    modal.classList.add("oculto");
    modal.hidden = true;
    const grimorio = document.getElementById("cc-modal-grimorio");
    if (!grimorio || grimorio.hidden) {
      document.body.style.overflow = "";
    }
  }

  function fecharIndiceMagias() {
    if (window.CCApp.navegacao) {
      window.CCApp.navegacao.fecharCamada("indice_magias", _fecharIndiceMagiasDOM);
    } else {
      _fecharIndiceMagiasDOM();
    }
  }

  function inicializarIndiceMagias() {
    document.getElementById("btn-cc-indice-magias")?.addEventListener("click", () => {
      abrirIndiceMagias();
    });
    document.getElementById("btn-cc-fechar-indice-magias")?.addEventListener("click", fecharIndiceMagias);
    document.getElementById("cc-modal-indice-magias")?.addEventListener("click", (e) => {
      if (e.target && e.target.id === "cc-modal-indice-magias") fecharIndiceMagias();
    });

    document.getElementById("btn-cc-popup-magia-voltar")?.addEventListener("click", voltarParaIndice);
    document.getElementById("btn-cc-popup-magia-voltar-rodape")?.addEventListener("click", voltarParaIndice);
    document.getElementById("btn-cc-popup-magia-fechar")?.addEventListener("click", voltarParaIndice);
    document.getElementById("cc-popup-magia-detalhe")?.addEventListener("click", (e) => {
      if (e.target && e.target.id === "cc-popup-magia-detalhe") voltarParaIndice();
    });

    document.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      const popup = document.getElementById("cc-popup-magia-detalhe");
      if (popup && !popup.hidden) {
        e.stopPropagation();
        voltarParaIndice();
        return;
      }
      const modal = document.getElementById("cc-modal-indice-magias");
      if (modal && !modal.hidden) {
        fecharIndiceMagias();
      }
    });

    document.getElementById("cc-indice-classes-tabs")?.addEventListener("click", (e) => {
      const btn = e.target?.closest?.("[data-ind-classe]");
      if (!btn) return;
      classeAtiva = btn.getAttribute("data-ind-classe") || "clerigo";
      const listaEl = document.getElementById("cc-indice-lista");
      if (listaEl) listaEl.scrollTop = 0;
      renderizarListaIndice();
    });

    document.getElementById("cc-indice-circulos")?.addEventListener("click", (e) => {
      const btn = e.target?.closest?.("[data-ind-circ]");
      if (!btn) return;
      circuloAtivo = btn.getAttribute("data-ind-circ") || "todos";
      _atualizarBotoesCirculo();
      const listaEl = document.getElementById("cc-indice-lista");
      if (listaEl) listaEl.scrollTop = 0;
      renderizarListaIndice();
    });

    document.getElementById("cc-indice-busca")?.addEventListener("input", () => {
      renderizarListaIndice();
    });

    document.getElementById("cc-indice-lista")?.addEventListener("click", (e) => {
      const btn = e.target?.closest?.("[data-ind-magia-id]");
      if (!btn) return;
      const id = btn.getAttribute("data-ind-magia-id");
      if (id) abrirPopupMagia(id);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", inicializarIndiceMagias);
  } else {
    inicializarIndiceMagias();
  }

  window.CCApp.indiceMagiasUI = {
    abrirIndiceMagias,
    fecharIndiceMagias,
    abrirPopupMagia,
    voltarParaIndice,
  };
})();
