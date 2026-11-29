(() => {
  "use strict";

  const { estado, escapeHtml, atributosUI } = window.CCApp;

  function atualizarVisibilidadeModoEquipamentos() {
    const isManual = estado.modo_equipamentos === "manual";
    document.getElementById("cc-equip-manual-painel")?.classList.toggle("oculto", !isManual);
    const notaEl = document.getElementById("cc-equip-auto-nota");
    if (notaEl) {
      notaEl.classList.toggle("oculto", isManual);
      notaEl.textContent =
        estado.modo_equipamentos === "aleatorio"
          ? "Armadura, escudo, armas e itens permitidos pela classe serão sorteados aleatoriamente dentro do ouro inicial."
          : "Armadura, escudo, armas e kit de aventura serão selecionados automaticamente dentro do ouro inicial da classe.";
    }
  }

  function atualizarResumoEquipamentosAoVivo() {
    const box = document.getElementById("cc-equip-resumo-ao-vivo");
    if (!box || !estado.opcoes) return;

    const eq = estado.opcoes.equipamentos;
    const mapa = {};
    Object.values(eq).forEach((lista) => {
      (lista || []).forEach((it) => {
        mapa[it.id] = it;
      });
    });

    const eqEquipados = [
      estado.armadura_id,
      estado.escudo_id,
      estado.elmo_id,
      ...estado.armas_ids,
    ]
      .filter(Boolean)
      .map((id) => mapa[id])
      .filter(Boolean);
    const eqOutros = estado.itens_ids.filter(Boolean).map((id) => mapa[id]).filter(Boolean);
    const selecionados = [...eqEquipados, ...eqOutros];

    const custoPo = selecionados.reduce((acc, it) => acc + Number(it.custo_pc || 0), 0) / 100.0;
    const parseCap = (c) =>
      c !== null && c !== undefined && /^\d+$/.test(String(c).trim()) ? parseInt(String(c).trim(), 10) : null;
    const recs = [];
    const avulsos = [];
    let sbRecs = 0;
    eqOutros.forEach((it, idx) => {
      const cap = parseCap(it.capacidade);
      const sb = Number(it.sb || 0);
      if (cap && cap > 0) {
        recs.push({ idx, cap, livres: cap });
        sbRecs += sb;
      } else {
        avulsos.push({ idx, sb });
      }
    });
    recs.sort((a, b) => b.cap - a.cap || a.idx - b.idx);
    avulsos.sort((a, b) => b.sb - a.sb || a.idx - b.idx);
    let sbAvulsosFora = 0;
    avulsos.forEach(({ sb }) => {
      if (sb <= 0) return;
      const rec = recs.find((r) => r.livres > 0 && sb < r.cap);
      if (rec) rec.livres -= 1;
      else sbAvulsosFora += sb;
    });
    const sbTotal = eqEquipados.reduce((acc, it) => acc + Number(it.sb || 0), 0) + sbRecs + sbAvulsosFora;

    const modsRaciais = atributosUI.obterAjustesRaciaisAtuais();
    const forFinal = (Number(estado.valoresBase.forca) || 10) + Number(modsRaciais.forca || 0);
    const obrs = window.CCApp.obterAtributosPrincipaisObrigatorios?.() || [window.CCApp.obterClasseAtual?.()?.atributo_principal];
    const prims = new Set([...obrs, ...estado.primariosEscolhidos].filter(Boolean));
    const bonusCS = prims.has("forca") && prims.has("constituicao") ? 6 : prims.has("forca") || prims.has("constituicao") ? 3 : 0;
    const cs = Math.max(1, forFinal + bonusCS);
    const catCarga = sbTotal <= cs ? "Descarregado" : sbTotal <= cs * 3 ? "Carregado" : "Sobrecarregado";

    box.innerHTML = `<strong>Resumo Atual:</strong> Custo total: <strong>${custoPo.toFixed(2)} po</strong> | Sobrecarga: <strong>SB ${sbTotal.toFixed(1)} / CS ${cs} (${catCarga})</strong>`;
  }

  function renderizarEquipamentosUI() {
    const eq = estado.opcoes?.equipamentos;
    if (!eq) return;

    const popSelect = (selId, lista, atual, placeholder) => {
      const sel = document.getElementById(selId);
      if (!sel) return;
      sel.innerHTML =
        `<option value="">${escapeHtml(placeholder)}</option>` +
        (lista || [])
          .map(
            (it) =>
              `<option value="${escapeHtml(it.id)}" ${it.id === atual ? "selected" : ""}>${escapeHtml(it.nome)} (${escapeHtml(it.custo)}${it.ca ? `, CA ${it.ca}` : ""}, SB ${it.sb})</option>`
          )
          .join("");
    };

    popSelect("cc-armadura", eq.armaduras, estado.armadura_id, "Nenhuma armadura (CA base 10)");
    popSelect("cc-escudo", eq.escudos, estado.escudo_id, "Nenhum escudo");
    popSelect("cc-elmo", eq.elmos, estado.elmo_id, "Nenhum elmo");

    const todasArmas = [...(eq.armas_corpo_a_corpo || []), ...(eq.armas_projeteis || [])];
    const selArma = document.getElementById("cc-select-arma");
    if (selArma) {
      selArma.innerHTML = todasArmas
        .map(
          (a) =>
            `<option value="${escapeHtml(a.id)}">${escapeHtml(a.nome)} (${escapeHtml(a.dano)}, ${escapeHtml(a.custo)}, SB ${a.sb})</option>`
        )
        .join("");
    }

    const renderChips = (containerId, ids, arrTarget) => {
      const el = document.getElementById(containerId);
      if (!el) return;
      const mapa = {};
      Object.values(eq).forEach((l) => (l || []).forEach((it) => (mapa[it.id] = it)));
      el.innerHTML = ids
        .map((id, idx) => {
          const it = mapa[id];
          if (!it) return "";
          return `<span class="cc-chip">${escapeHtml(it.nome)} (${escapeHtml(it.custo)}) <button type="button" data-rem-idx="${idx}" aria-label="Remover">×</button></span>`;
        })
        .join("");
      el.querySelectorAll("[data-rem-idx]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const idx = parseInt(btn.getAttribute("data-rem-idx"), 10);
          arrTarget.splice(idx, 1);
          renderizarEquipamentosUI();
        });
      });
    };

    renderChips("cc-armas-chips", estado.armas_ids, estado.armas_ids);
    renderChips("cc-itens-chips", estado.itens_ids, estado.itens_ids);

    // Catálogo filtrável de outros equipamentos
    const filtro = (document.getElementById("cc-busca-item")?.value || "").trim().toLowerCase();
    const catalogoEl = document.getElementById("cc-catalogo-itens");
    if (catalogoEl) {
      const outros = [
        ...(eq.equipamento_geral || []),
        ...(eq.roupas || []),
        ...(eq.provisoes_e_alojamento || []),
        ...(eq.transporte_e_arreios || []),
      ];
      const filtrados = filtro
        ? outros.filter((it) => it.nome.toLowerCase().includes(filtro))
        : outros.slice(0, 40);

      catalogoEl.innerHTML = filtrados
        .map(
          (it) => `
          <div class="cc-catalogo-item">
            <span><strong>${escapeHtml(it.nome)}</strong> — ${escapeHtml(it.custo)} (SB ${it.sb})</span>
            <button type="button" class="cc-btn cc-btn-secundario cc-btn-mini" data-add-item="${escapeHtml(it.id)}">+ Adicionar</button>
          </div>
        `
        )
        .join("");

      catalogoEl.querySelectorAll("[data-add-item]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const iid = btn.getAttribute("data-add-item");
          if (iid) {
            estado.itens_ids.push(iid);
            renderizarEquipamentosUI();
          }
        });
      });
    }

    atualizarResumoEquipamentosAoVivo();
    window.CCApp.atualizarResumosEtapas?.();
  }

  window.CCApp.equipamentosUI = {
    atualizarVisibilidadeModoEquipamentos,
    atualizarResumoEquipamentosAoVivo,
    renderizarEquipamentosUI,
  };
})();
