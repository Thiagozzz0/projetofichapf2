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

  function converterPcEmMoedasCliente(totalPc) {
    const neg = totalPc < 0;
    let rest = Math.abs(Math.round(Number(totalPc) || 0));
    const ouro = Math.floor(rest / 100);
    rest %= 100;
    const prata = Math.floor(rest / 10);
    const cobre = rest % 10;
    return { ouro: neg && ouro > 0 ? -ouro : ouro, prata, cobre, negativo: neg, total_pc: Math.round(Number(totalPc) || 0) };
  }

  function fmtMoedasCliente(totalPc) {
    const m = converterPcEmMoedasCliente(totalPc);
    const sinal = m.negativo ? "-" : "";
    const absOuro = Math.abs(m.ouro);
    const partes = [];
    if (absOuro > 0) partes.push(`${absOuro} po`);
    if (m.prata > 0) partes.push(`${m.prata} pp`);
    if (m.cobre > 0) partes.push(`${m.cobre} pc`);
    if (!partes.length) return "0 po";
    return sinal + partes.join(" • ");
  }

  function _avaliarExprOuroCliente(expr, modo) {
    const m = String(expr || "3d6x10").trim().match(/^(\d+)d(\d+)(?:x(\d+))?$/i);
    if (!m) return 100;
    const qtd = parseInt(m[1], 10);
    const faces = parseInt(m[2], 10);
    const mult = parseInt(m[3] || "1", 10);
    if (modo === "maximo") return qtd * faces * mult;
    return Math.round(qtd * ((faces + 1) / 2.0) * mult);
  }

  function obterOuroInicialCliente() {
    if (estado.modo_ouro === "manual") {
      const val = Number(document.getElementById("cc-ouro-manual")?.value || estado.ouro_manual_po || 0);
      const po = Math.max(0, Number.isFinite(val) ? val : 0);
      return { inicialPc: Math.round(po * 100), subtexto: "Valor manual informado" };
    }

    if (estado.modo_ouro === "rolar" && estado.ouro_rolado_po !== null && estado.ouro_rolado_po !== undefined) {
      return {
        inicialPc: Math.round(Number(estado.ouro_rolado_po) * 100),
        subtexto: "Dados rolados na Lojinha",
      };
    }

    const classesAtuais = window.CCApp.obterClassesAtuais?.() || [];
    const listaOuro =
      estado.modo_classe === "multiclasse" && classesAtuais.length > 1
        ? classesAtuais
        : classesAtuais.slice(0, 1);

    if (!listaOuro.length) {
      return { inicialPc: 10000, subtexto: "Prévia padrão (100 po)" };
    }

    const modoCalc = estado.modo_ouro === "maximo" ? "maximo" : "media";
    const somaPo = listaOuro.reduce(
      (acc, c) => acc + _avaliarExprOuroCliente(c.ouro_inicial?.rolagem, modoCalc),
      0
    );
    const finalPo = Math.round((somaPo / listaOuro.length) * 100) / 100;
    const subtexto =
      estado.modo_ouro === "rolar"
        ? "Prévia (média) — clique Rolar Ouro"
        : estado.modo_ouro === "maximo"
          ? "Máximo oficial da classe"
          : "Média oficial da classe";

    return { inicialPc: Math.round(finalPo * 100), subtexto };
  }

  function atualizarResumoEquipamentosAoVivo() {
    const box = document.getElementById("cc-equip-resumo-ao-vivo");
    if (!box || !estado.opcoes) return { gastoPc: 0, saldoPc: 0, inicialPc: 0 };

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

    const gastoPc = selecionados.reduce((acc, it) => acc + Number(it.custo_pc || 0), 0);
    const { inicialPc, subtexto } = obterOuroInicialCliente();
    const saldoPc = inicialPc - gastoPc;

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
    const saldoClasse = saldoPc >= 0 ? "cc-loja-saldo-ok" : "cc-loja-saldo-neg";

    box.innerHTML = `
      <div class="cc-loja-card">
        <small>Ouro Inicial</small>
        <strong>${escapeHtml(fmtMoedasCliente(inicialPc))}</strong>
        <small style="text-transform:none; font-weight:400">${escapeHtml(subtexto)}</small>
      </div>
      <div class="cc-loja-card">
        <small>Gasto na Lojinha</small>
        <strong>${escapeHtml(fmtMoedasCliente(gastoPc))}</strong>
        <small style="text-transform:none; font-weight:400">${selecionados.length} ite${selecionados.length === 1 ? "m" : "ns"}</small>
      </div>
      <div class="cc-loja-card ${saldoClasse}">
        <small>Saldo Restante</small>
        <strong>${escapeHtml(fmtMoedasCliente(saldoPc))}</strong>
        <small style="text-transform:none; font-weight:400">${saldoPc >= 0 ? "Dentro do orçamento" : "Orçamento excedido"}</small>
      </div>
      <div class="cc-loja-card">
        <small>Sobrecarga (${escapeHtml(catCarga)})</small>
        <strong>SB ${sbTotal.toFixed(1)} / CS ${cs}</strong>
        <small style="text-transform:none; font-weight:400">${recs.length ? `${recs.length} recipiente(s)` : "Sem recipiente"}</small>
      </div>
    `;

    const rolInfoEl = document.getElementById("cc-ouro-rolagem-info");
    if (rolInfoEl) {
      const temDet = Boolean(estado.ouro_rolagem_detalhe) && estado.modo_ouro === "rolar";
      rolInfoEl.classList.toggle("oculto", !temDet);
      rolInfoEl.textContent = temDet ? `🎲 ${estado.ouro_rolagem_detalhe}` : "";
    }

    return { gastoPc, saldoPc, inicialPc };
  }

  async function rolarOuroInicialLoja() {
    const btn = document.getElementById("btn-cc-rolar-ouro");
    if (btn) btn.disabled = true;
    try {
      const classeId = estado.classe_id === "aleatorio" ? "combatente" : estado.classe_id;
      const resp = await fetch("/api/cc/rolar-ouro", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          classe_id: classeId,
          modo_classe: estado.modo_classe || "simples",
          classes_secundarias_ids: estado.classes_secundarias_ids || [],
          modo: "rolar",
        }),
      });
      const dados = await resp.json();
      if (!resp.ok) throw new Error(dados.erro || "Falha ao rolar ouro inicial.");

      estado.ouro_rolado_po = dados.inicial_po;
      const dets = dados.detalhes_classes || [];
      if (dets.length > 1) {
        estado.ouro_rolagem_detalhe =
          `Multiclasse: ` +
          dets.map((d) => `${d.classe_nome} (${d.rolagem_oficial}: [${(d.dados || []).join(", ")}] = ${d.inicial_po} po)`).join(" + ") +
          ` ÷ ${dets.length} = ${dados.inicial_po} po`;
      } else {
        const multTxt = dados.multiplicador && dados.multiplicador > 1 ? ` × ${dados.multiplicador}` : "";
        estado.ouro_rolagem_detalhe = `${dados.classe_nome} (${dados.rolagem_oficial}): [${(dados.dados || []).join(", ")}]${multTxt} = ${dados.inicial_po} po`;
      }

      estado.modo_ouro = "rolar";
      const selOuro = document.getElementById("cc-modo-ouro");
      if (selOuro) selOuro.value = "rolar";
      document.getElementById("cc-box-ouro-manual")?.classList.add("oculto");
      renderizarEquipamentosUI();
    } catch (err) {
      console.error(err);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function limparComprasLoja() {
    estado.armadura_id = "";
    estado.escudo_id = "";
    estado.elmo_id = "";
    estado.armas_ids = [];
    estado.itens_ids = [];
    renderizarEquipamentosUI();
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

    const { saldoPc } = atualizarResumoEquipamentosAoVivo();

    // Atualizar abas de categoria da Lojinha
    document.querySelectorAll("#cc-loja-categorias [data-loja-cat]").forEach((btn) => {
      btn.classList.toggle("ativo", btn.getAttribute("data-loja-cat") === (estado.loja_categoria || "todos"));
    });

    // Montar catálogo unificado da Lojinha
    const filtro = (document.getElementById("cc-busca-item")?.value || "").trim().toLowerCase();
    const catalogoEl = document.getElementById("cc-catalogo-itens");
    if (catalogoEl) {
      const marcar = (lista, grupo, slotTipo) =>
        (lista || []).map((it) => ({ ...it, _lojaGrupo: grupo, _slotTipo: slotTipo }));

      const todosItensLoja = [
        ...marcar(eq.equipamento_geral, "geral", "item"),
        ...marcar(eq.armas_corpo_a_corpo, "armas", "arma"),
        ...marcar(eq.armas_projeteis, "armas", "arma"),
        ...marcar(eq.armaduras, "defesa", "armadura"),
        ...marcar(eq.escudos, "defesa", "escudo"),
        ...marcar(eq.elmos, "defesa", "elmo"),
        ...marcar(eq.roupas, "roupas", "item"),
        ...marcar(eq.provisoes_e_alojamento, "provisoes", "item"),
        ...marcar(eq.transporte_e_arreios, "transporte", "item"),
      ];

      const catAtual = estado.loja_categoria || "todos";
      let filtrados = todosItensLoja.filter((it) => {
        if (catAtual !== "todos" && it._lojaGrupo !== catAtual) return false;
        if (filtro && !it.nome.toLowerCase().includes(filtro)) return false;
        if (estado.loja_apenas_saldo && Number(it.custo_pc || 0) > saldoPc) return false;
        return true;
      });
      if (!filtro && catAtual === "todos") {
        filtrados = filtrados.slice(0, 50);
      }

      catalogoEl.innerHTML = filtrados.length
        ? filtrados
            .map((it) => {
              const custoPc = Number(it.custo_pc || 0);
              const acimaSaldo = custoPc > saldoPc;
              const detalheExtra = it.dano ? `${escapeHtml(it.dano)} • ` : it.ca ? `CA ${it.ca} • ` : "";
              const lblAcao =
                it._slotTipo === "armadura" || it._slotTipo === "escudo" || it._slotTipo === "elmo"
                  ? "Equipar"
                  : "Comprar";
              const tagSaldo = acimaSaldo ? ` <span class="cc-loja-acima-saldo">(acima do saldo)</span>` : "";
              return `
                <div class="cc-catalogo-item">
                  <span><strong>${escapeHtml(it.nome)}</strong> — ${detalheExtra}${escapeHtml(it.custo)} (SB ${it.sb ?? 0})${tagSaldo}</span>
                  <button
                    type="button"
                    class="cc-btn cc-btn-secundario cc-btn-mini"
                    data-add-item="${escapeHtml(it.id)}"
                    data-slot-tipo="${escapeHtml(it._slotTipo)}"
                  >+ ${lblAcao}</button>
                </div>
              `;
            })
            .join("")
        : `<div class="cc-catalogo-item"><span>Nenhum item encontrado para este filtro.</span></div>`;

      catalogoEl.querySelectorAll("[data-add-item]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const iid = btn.getAttribute("data-add-item");
          const slotTipo = btn.getAttribute("data-slot-tipo");
          if (!iid) return;
          if (slotTipo === "armadura") estado.armadura_id = iid;
          else if (slotTipo === "escudo") estado.escudo_id = iid;
          else if (slotTipo === "elmo") estado.elmo_id = iid;
          else if (slotTipo === "arma") estado.armas_ids.push(iid);
          else estado.itens_ids.push(iid);
          renderizarEquipamentosUI();
        });
      });
    }

    window.CCApp.atualizarResumosEtapas?.();
  }

  window.CCApp.equipamentosUI = {
    atualizarVisibilidadeModoEquipamentos,
    atualizarResumoEquipamentosAoVivo,
    renderizarEquipamentosUI,
    rolarOuroInicialLoja,
    limparComprasLoja,
  };
})();
