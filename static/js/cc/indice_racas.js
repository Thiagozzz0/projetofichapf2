(() => {
  "use strict";

  const { NOMES_ATRIBUTOS, SIGLAS_ATRIBUTOS, escapeHtml } = window.CCApp;

  let catalogoRacas = null;
  let carregandoRacas = false;
  let porteAtivo = "todas";
  let racaAbertaId = null;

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

  function _formatarModificadoresAtributos(mods) {
    const entries = Object.entries(mods || {});
    if (!entries.length) return "Nenhum (+0)";
    return entries
      .map(([aid, val]) => {
        const n = Number(val) || 0;
        const sigla = SIGLAS_ATRIBUTOS[aid] || String(aid).toUpperCase();
        return `${n > 0 ? `+${n}` : n} ${sigla}`;
      })
      .join(", ");
  }

  function _resumoCurto(txt) {
    const limpo = String(txt || "").replace(/\s+/g, " ").trim();
    if (!limpo) return "";
    return limpo.length > 150 ? `${limpo.slice(0, 147).trimEnd()}...` : limpo;
  }

  function _atualizarAbasPorte() {
    const cont = document.getElementById("cc-indice-racas-filtros");
    if (!cont) return;
    cont.querySelectorAll("[data-ind-raca-porte]").forEach((btn) => {
      const pid = btn.getAttribute("data-ind-raca-porte") || "todas";
      const ativo = pid === porteAtivo;
      btn.classList.toggle("ativo", ativo);
      btn.setAttribute("aria-selected", String(ativo));
    });
  }

  function _filtrarRacas() {
    if (!Array.isArray(catalogoRacas)) return [];
    const busca = _normalizar(document.getElementById("cc-indice-racas-busca")?.value || "").trim();

    return catalogoRacas.filter((raca) => {
      const tamNorm = _normalizar(raca.tamanho);
      if (porteAtivo === "medio" && tamNorm !== "medio") return false;
      if (porteAtivo === "pequeno" && tamNorm !== "pequeno") return false;

      if (busca) {
        const tracosTxt = (raca.tracos || [])
          .map((t) => `${t.nome || ""} ${t.descricao || ""}`)
          .join(" ");
        const linTxt = Object.values(raca.linhagens || {})
          .map((l) => `${l.nome || ""} ${(l.tracos || []).map((t) => `${t.nome || ""} ${t.descricao || ""}`).join(" ")}`)
          .join(" ");
        const alvo = _normalizar(
          `${raca.nome || ""} ${raca.descricao || ""} ${(raca.idiomas || []).join(" ")} ${(raca.classes_tipicas || []).join(" ")} ${tracosTxt} ${linTxt}`
        );
        if (!alvo.includes(busca)) return false;
      }
      return true;
    });
  }

  function renderizarListaRacas() {
    _atualizarAbasPorte();
    const listaEl = document.getElementById("cc-indice-racas-lista");
    const contagemEl = document.getElementById("cc-indice-racas-contagem");
    if (!listaEl) return;

    if (carregandoRacas || !Array.isArray(catalogoRacas)) {
      if (contagemEl) contagemEl.textContent = "Carregando raças do Livro do Jogador...";
      listaEl.innerHTML = `<div class="cc-grimorio-vazio">Carregando as 7 raças de Castles &amp; Crusades...</div>`;
      return;
    }

    const filtradas = _filtrarRacas();
    if (contagemEl) {
      contagemEl.textContent = `${filtradas.length} ${filtradas.length === 1 ? "raça encontrada" : "raças encontradas"}.`;
    }

    if (!filtradas.length) {
      listaEl.innerHTML = `<div class="cc-grimorio-vazio">Nenhuma raça corresponde ao filtro atual.</div>`;
      return;
    }

    listaEl.innerHTML = filtradas
      .map((raca) => {
        const modTxt = raca.linhagens
          ? "2 Linhagens"
          : Object.keys(raca.modificadores_atributos || {}).length
            ? _formatarModificadoresAtributos(raca.modificadores_atributos)
            : `${raca.total_atributos_primarios || 3} Primários`;
        const tagTam = `<span class="cc-indice-badge-circ">${escapeHtml(raca.tamanho || "Médio")} • ${escapeHtml(raca.movimento_m ?? 9)}m</span>`;
        const tagMod = `<span class="cc-indice-tag-rev">${escapeHtml(modTxt)}</span>`;
        const resumo = _resumoCurto(raca.descricao);
        return `
          <button type="button" class="cc-indice-item" data-ind-raca-id="${escapeHtml(raca.id)}" role="listitem">
            <div class="cc-indice-item-topo">
              <strong class="cc-indice-item-titulo">${escapeHtml(raca.nome)}</strong>
              <span class="cc-indice-item-badges">
                ${tagMod}
                ${tagTam}
              </span>
            </div>
            ${resumo ? `<span class="cc-indice-item-resumo">${escapeHtml(resumo)}</span>` : ""}
          </button>
        `;
      })
      .join("");
  }

  function _renderizarListaTracos(tracos) {
    if (!Array.isArray(tracos) || !tracos.length) {
      return `<p class="cc-nota">Nenhum traço racial especial.</p>`;
    }
    return tracos
      .map((t) => {
        const attrTeste = t.atributo_teste ? ` • Teste: ${_nomeAtributo(t.atributo_teste)}` : "";
        return `
          <div class="cc-classe-hab-card">
            <div class="cc-classe-hab-topo">
              <strong>${escapeHtml(t.nome)}</strong>
              ${attrTeste ? `<span class="cc-indice-badge-circ">${escapeHtml(attrTeste.replace(/^ • /, ""))}</span>` : ""}
            </div>
            <p style="margin: 4px 0 0">${escapeHtml(t.descricao || "")}</p>
          </div>
        `;
      })
      .join("");
  }

  function abrirPopupRaca(racaId) {
    if (!Array.isArray(catalogoRacas)) return;
    const raca = catalogoRacas.find((r) => r.id === racaId);
    const popup = document.getElementById("cc-popup-raca-detalhe");
    const tituloEl = document.getElementById("cc-popup-raca-titulo");
    const corpoEl = document.getElementById("cc-popup-raca-corpo");
    if (!raca || !popup || !corpoEl) return;

    racaAbertaId = raca.id;
    if (tituloEl) {
      tituloEl.textContent = raca.nome;
    }

    const totalPrim = Number(raca.total_atributos_primarios || 2);
    const livresPrim = Number(raca.primarios_escolha_jogador || 1);
    const primTxt = `${totalPrim} (${livresPrim} livre${livresPrim > 1 ? "s" : ""})`;
    const modTxt = raca.linhagens
      ? "Conforme linhagem (Humana ou Élfica)"
      : _formatarModificadoresAtributos(raca.modificadores_atributos);
    const porteMedidas = [raca.altura, raca.peso].filter(Boolean).join(" • ") || "—";

    const paragrafos = String(raca.descricao || "")
      .split(/\n\s*\n/)
      .map((p) => p.trim())
      .filter(Boolean)
      .map((p) => `<p>${escapeHtml(p)}</p>`)
      .join("");

    const idiomasBase = (raca.idiomas || []).join(", ") || "Comum";
    const idiomasExtras = raca.idiomas_escolha_qtd
      ? ` (+${raca.idiomas_escolha_qtd} adicional à escolha)`
      : "";
    const classesTipicas = (raca.classes_tipicas || []).join(", ") || "Qualquer";

    const linhagensEntries = Object.values(raca.linhagens || {});
    const linhagensHtml = linhagensEntries.length
      ? `
        <h3 class="cc-classe-secao-titulo">Linhagens Disponíveis</h3>
        <div class="cc-classe-hab-lista">
          ${linhagensEntries
            .map((lin) => {
              const linMods = _formatarModificadoresAtributos(lin.modificadores_atributos);
              const linTracos = _renderizarListaTracos(lin.tracos);
              return `
                <div class="cc-classe-hab-card">
                  <div class="cc-classe-hab-topo">
                    <strong>${escapeHtml(lin.nome)}</strong>
                    <span class="cc-indice-badge-circ">${escapeHtml(linMods)}</span>
                  </div>
                  <div class="cc-classe-hab-lista" style="margin-top: 6px">${linTracos}</div>
                </div>
              `;
            })
            .join("")}
        </div>
      `
      : "";

    const inatosHtml = Array.isArray(raca.feiticos_inatos) && raca.feiticos_inatos.length
      ? `
        <h3 class="cc-classe-secao-titulo">Feitiços Inatos (1x/dia cada)</h3>
        <div class="cc-classe-hab-card">
          <p style="margin: 0">${escapeHtml(raca.feiticos_inatos.join(", "))}</p>
        </div>
      `
      : "";

    const idade = raca.idade || null;
    const idadeHtml = idade
      ? `
        <h3 class="cc-classe-secao-titulo">Faixas Etárias</h3>
        <div class="cc-indice-tabela-wrap">
          <table class="cc-indice-tabela">
            <thead>
              <tr><th>Meia-Idade</th><th>Idoso</th><th>Venerável</th><th>Idade Máxima</th></tr>
            </thead>
            <tbody>
              <tr>
                <td>${escapeHtml(idade.meia_idade ?? "—")} anos</td>
                <td>${escapeHtml(idade.idoso ?? "—")} anos</td>
                <td>${escapeHtml(idade.veneravel ?? "—")} anos</td>
                <td>${escapeHtml(idade.veneravel ?? "—")} ${escapeHtml(idade.limite ?? "")} anos</td>
              </tr>
            </tbody>
          </table>
        </div>
      `
      : "";

    corpoEl.innerHTML = `
      <div class="cc-classe-resumo-grid">
        <div class="cc-classe-stat-box"><span>Tamanho</span><strong>${escapeHtml(raca.tamanho || "Médio")}</strong></div>
        <div class="cc-classe-stat-box"><span>Movimento Base</span><strong>${escapeHtml(raca.movimento_m ?? 9)} metros</strong></div>
        <div class="cc-classe-stat-box"><span>Atributos Primários</span><strong>${escapeHtml(primTxt)}</strong></div>
        <div class="cc-classe-stat-box"><span>Modificadores</span><strong>${escapeHtml(modTxt)}</strong></div>
        <div class="cc-classe-stat-box"><span>Altura &amp; Peso</span><strong>${escapeHtml(porteMedidas)}</strong></div>
        <div class="cc-classe-stat-box"><span>Livro do Jogador</span><strong>${raca.paginas_livro ? `p. ${escapeHtml(raca.paginas_livro)}` : "—"}</strong></div>
      </div>

      <div class="cc-grimorio-texto" style="margin-top: 10px">${paragrafos || "<p>Sem descrição detalhada.</p>"}</div>

      <h3 class="cc-classe-secao-titulo">Cultura, Idiomas &amp; Classes Típicas</h3>
      <div class="cc-classe-hab-lista">
        <div class="cc-classe-hab-card">
          <strong>Idiomas</strong>
          <p style="margin: 4px 0 0">${escapeHtml(idiomasBase)}${escapeHtml(idiomasExtras)}</p>
        </div>
        <div class="cc-classe-hab-card">
          <strong>Classes Típicas</strong>
          <p style="margin: 4px 0 0">${escapeHtml(classesTipicas)}</p>
        </div>
      </div>

      <h3 class="cc-classe-secao-titulo">Traços Raciais (${(raca.tracos || []).length})</h3>
      <div class="cc-classe-hab-lista">${_renderizarListaTracos(raca.tracos)}</div>

      ${linhagensHtml}
      ${inatosHtml}
      ${idadeHtml}
    `;

    popup.hidden = false;
    popup.classList.remove("oculto");
    corpoEl.scrollTop = 0;
    window.CCApp.navegacao?.empilharCamada("popup_raca", _fecharPopupRacaDOM);
    document.getElementById("btn-cc-popup-raca-voltar")?.focus();
  }

  function _fecharPopupRacaDOM() {
    const popup = document.getElementById("cc-popup-raca-detalhe");
    if (!popup) return;
    popup.classList.add("oculto");
    popup.hidden = true;
    const ultimoId = racaAbertaId;
    racaAbertaId = null;
    if (ultimoId) {
      const btn = document.querySelector(`#cc-indice-racas-lista [data-ind-raca-id="${CSS.escape(ultimoId)}"]`);
      btn?.focus();
    }
  }

  function voltarParaIndiceRacas() {
    if (window.CCApp.navegacao) {
      window.CCApp.navegacao.fecharCamada("popup_raca", _fecharPopupRacaDOM);
    } else {
      _fecharPopupRacaDOM();
    }
  }

  async function garantirCatalogoRacas() {
    if (Array.isArray(catalogoRacas) || carregandoRacas) return;
    carregandoRacas = true;
    renderizarListaRacas();
    try {
      const resp = await fetch("/api/cc/racas");
      const dados = await resp.json();
      catalogoRacas = Array.isArray(dados?.racas) ? dados.racas : [];
    } catch (err) {
      console.error("Erro ao carregar índice de raças:", err);
      catalogoRacas = [];
    } finally {
      carregandoRacas = false;
      renderizarListaRacas();
    }
  }

  async function abrirIndiceRacas() {
    const modal = document.getElementById("cc-modal-indice-racas");
    if (!modal) return;

    _atualizarAbasPorte();
    modal.hidden = false;
    modal.classList.remove("oculto");
    document.body.style.overflow = "hidden";
    window.CCApp.navegacao?.empilharCamada("indice_racas", _fecharIndiceRacasDOM);

    await garantirCatalogoRacas();
    renderizarListaRacas();
    document.getElementById("cc-indice-racas-busca")?.focus();
  }

  function _fecharIndiceRacasDOM() {
    _fecharPopupRacaDOM();
    const modal = document.getElementById("cc-modal-indice-racas");
    if (!modal) return;
    modal.classList.add("oculto");
    modal.hidden = true;
    const outrosAbertos = [
      "cc-modal-grimorio",
      "cc-modal-indice-magias",
      "cc-modal-indice-classes",
    ].some((id) => {
      const el = document.getElementById(id);
      return Boolean(el && !el.hidden);
    });
    if (!outrosAbertos) {
      document.body.style.overflow = "";
    }
  }

  function fecharIndiceRacas() {
    if (window.CCApp.navegacao) {
      window.CCApp.navegacao.fecharCamada("indice_racas", _fecharIndiceRacasDOM);
    } else {
      _fecharIndiceRacasDOM();
    }
  }

  function inicializarIndiceRacas() {
    document.getElementById("btn-cc-indice-racas")?.addEventListener("click", () => {
      abrirIndiceRacas();
    });
    document.getElementById("btn-cc-fechar-indice-racas")?.addEventListener("click", fecharIndiceRacas);
    document.getElementById("cc-modal-indice-racas")?.addEventListener("click", (e) => {
      if (e.target && e.target.id === "cc-modal-indice-racas") fecharIndiceRacas();
    });

    document.getElementById("btn-cc-popup-raca-voltar")?.addEventListener("click", voltarParaIndiceRacas);
    document.getElementById("btn-cc-popup-raca-voltar-rodape")?.addEventListener("click", voltarParaIndiceRacas);
    document.getElementById("btn-cc-popup-raca-fechar")?.addEventListener("click", voltarParaIndiceRacas);
    document.getElementById("cc-popup-raca-detalhe")?.addEventListener("click", (e) => {
      if (e.target && e.target.id === "cc-popup-raca-detalhe") voltarParaIndiceRacas();
    });

    document.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      const popup = document.getElementById("cc-popup-raca-detalhe");
      if (popup && !popup.hidden) {
        e.stopPropagation();
        voltarParaIndiceRacas();
        return;
      }
      const modal = document.getElementById("cc-modal-indice-racas");
      if (modal && !modal.hidden) {
        fecharIndiceRacas();
      }
    });

    document.getElementById("cc-indice-racas-filtros")?.addEventListener("click", (e) => {
      const btn = e.target?.closest?.("[data-ind-raca-porte]");
      if (!btn) return;
      porteAtivo = btn.getAttribute("data-ind-raca-porte") || "todas";
      const listaEl = document.getElementById("cc-indice-racas-lista");
      if (listaEl) listaEl.scrollTop = 0;
      renderizarListaRacas();
    });

    document.getElementById("cc-indice-racas-busca")?.addEventListener("input", () => {
      renderizarListaRacas();
    });

    document.getElementById("cc-indice-racas-lista")?.addEventListener("click", (e) => {
      const btn = e.target?.closest?.("[data-ind-raca-id]");
      if (!btn) return;
      const id = btn.getAttribute("data-ind-raca-id");
      if (id) abrirPopupRaca(id);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", inicializarIndiceRacas);
  } else {
    inicializarIndiceRacas();
  }

  window.CCApp.indiceRacasUI = {
    abrirIndiceRacas,
    fecharIndiceRacas,
    abrirPopupRaca,
    voltarParaIndiceRacas,
  };
})();
