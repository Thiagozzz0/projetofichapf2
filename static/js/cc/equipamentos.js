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

  let _cacheRegrasRecipientesRef = null;
  let _cacheRegrasRecipientes = {
    corpoCinto: new Set(),
    prioridadeMochila: new Set(),
    recipientesLiquido: new Set(),
  };

  function _obterRegrasRecipientesCliente() {
    const src = estado.opcoes?.recipientes_regras || null;
    if (src !== _cacheRegrasRecipientesRef) {
      _cacheRegrasRecipientesRef = src;
      _cacheRegrasRecipientes = {
        corpoCinto: new Set(src?.ids_corpo_cinto || []),
        prioridadeMochila: new Set(src?.ids_prioridade_mochila || []),
        recipientesLiquido: new Set(src?.ids_recipientes_liquido || []),
      };
    }
    return _cacheRegrasRecipientes;
  }

  function _ehItemCorpoCintoCliente(it) {
    const cat = it?.categoria;
    const regras = _obterRegrasRecipientesCliente();
    return cat === "roupas" || cat === "transporte_e_arreios" || regras.corpoCinto.has(String(it?.id || ""));
  }

  function _ehPrioridadeMochilaCliente(it) {
    const regras = _obterRegrasRecipientesCliente();
    return it?.categoria === "provisoes_e_alojamento" || regras.prioridadeMochila.has(String(it?.id || ""));
  }

  function _ehRecipienteEquipamentoCliente(it) {
    const regras = _obterRegrasRecipientesCliente();
    if (regras.recipientesLiquido.has(String(it?.id || ""))) return false;
    return _parseCapacidadeNumericaCliente(it?.capacidade) !== null;
  }

  function _parseCapacidadeNumericaCliente(cap) {
    if (cap === null || cap === undefined || typeof cap === "boolean") return null;
    const txt = String(cap).trim();
    if (!/^\d+$/.test(txt)) return null;
    const val = parseInt(txt, 10);
    return val > 0 ? val : null;
  }

  function calcularGestaoRecipientesCliente(eqEquipados, eqOutros) {
    let sbEquipados = eqEquipados.reduce((acc, it) => acc + Number(it.sb || 0), 0);
    const sbBruta = Math.round((sbEquipados + eqOutros.reduce((acc, it) => acc + Number(it.sb || 0), 0)) * 10) / 10;

    const recs = [];
    const avulsos = [];
    let sbRecs = 0;
    let qtdBg = 0;
    let qtdBp = 0;
    let qtdMiudosFora = 0;

    eqOutros.forEach((it, idx) => {
      if (it.id === "bolsa_de_cinto_grande") qtdBg += 1;
      else if (it.id === "bolsa_de_cinto_pequena") qtdBp += 1;

      const sb = Number(it.sb || 0);
      if (_ehItemCorpoCintoCliente(it)) {
        sbEquipados += sb;
        if (sb <= 0) {
          const sbTexto = String(it.sb_texto || "").trim();
          if (sbTexto === "*" || (sb === 0 && sbTexto !== "—")) {
            qtdMiudosFora += 1;
          }
        }
        return;
      }

      const cap = _ehRecipienteEquipamentoCliente(it) ? _parseCapacidadeNumericaCliente(it.capacidade) : null;
      if (cap !== null) {
        recs.push({
          idx,
          id: it.id,
          nome: it.nome,
          sb,
          capacidade: cap,
          livres: cap,
          usados: 0,
          sbMitigada: 0,
          itensGuardados: [],
        });
        sbRecs += sb;
      } else {
        avulsos.push({ idx, it, sb });
      }
    });

    recs.sort((a, b) => b.capacidade - a.capacidade || a.idx - b.idx);
    avulsos.sort((a, b) => {
      const pa = _ehPrioridadeMochilaCliente(a.it) ? 0 : 1;
      const pb = _ehPrioridadeMochilaCliente(b.it) ? 0 : 1;
      return pa - pb || b.sb - a.sb || a.idx - b.idx;
    });

    const mapaGuardados = {};
    const avulsosFora = [];
    let sbAvulsosFora = 0;

    avulsos.forEach(({ idx, it, sb }) => {
      if (sb <= 0) {
        if (recs.length) {
          mapaGuardados[idx] = recs[0].nome;
        } else {
          const sbTexto = String(it.sb_texto || "").trim();
          if (sbTexto === "*" || (sb === 0 && sbTexto !== "—")) {
            qtdMiudosFora += 1;
          }
        }
        return;
      }

      const rec = recs.find((r) => r.livres > 0 && sb < r.capacidade);
      if (rec) {
        rec.livres -= 1;
        rec.usados += 1;
        rec.sbMitigada = Math.round((rec.sbMitigada + sb) * 100) / 100;
        rec.itensGuardados.push({ id: it.id, nome: it.nome, sb });
        mapaGuardados[idx] = rec.nome;
      } else {
        sbAvulsosFora += sb;
        let motivo = "Recipientes cheios";
        if (!recs.length) motivo = "Sem recipiente";
        else if (!recs.some((r) => sb < r.capacidade)) motivo = "SB >= capacidade dos recipientes";
        avulsosFora.push({ id: it.id, nome: it.nome, sb, motivo });
      }
    });

    const sbItensMiudos = qtdMiudosFora > 10 ? Math.floor(qtdMiudosFora / 10) : 0;
    const alertas = [];
    if (sbItensMiudos > 0) {
      alertas.push(
        `Regra de itens miúdos (*): ${qtdMiudosFora} itens sem SB apreciável fora de recipientes adicionam +${sbItensMiudos} SB (1 SB a cada 10 unidades acima de 10).`
      );
    }
    if (qtdBg > 2 || qtdBp > 1) {
      alertas.push(
        `Limite de cinto excedido: personagem humano pode levar no cinto no máximo 2 bolsas grandes e 1 bolsa pequena (atual: ${qtdBg} grande(s), ${qtdBp} pequena(s)).`
      );
    }

    const sbTotal = Math.round((sbEquipados + sbRecs + sbAvulsosFora + sbItensMiudos) * 10) / 10;
    const sbMitigada = Math.max(0, Math.round((sbBruta - (sbEquipados + sbRecs + sbAvulsosFora)) * 10) / 10);
    const recipientesPorIdx = {};
    const recipientesOrdenados = [...recs].sort((a, b) => a.idx - b.idx);
    recipientesOrdenados.forEach((r) => {
      recipientesPorIdx[r.idx] = r;
    });

    return {
      sbTotal,
      sbBruta,
      sbMitigada,
      sbEquipados,
      sbRecipientes: sbRecs,
      sbAvulsosFora,
      sbItensMiudos,
      qtdMiudosFora,
      recipientes: recipientesOrdenados,
      recipientesPorIdx,
      avulsosFora,
      mapaGuardados,
      alertas,
    };
  }

  function atualizarResumoEquipamentosAoVivo() {
    const box = document.getElementById("cc-equip-resumo-ao-vivo");
    const painelRec = document.getElementById("cc-gestao-recipientes-painel");
    if (!box || !estado.opcoes) return { gastoPc: 0, saldoPc: 0, inicialPc: 0, gestao: null };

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

    const gestao = calcularGestaoRecipientesCliente(eqEquipados, eqOutros);
    const { sbTotal, recipientes: recs } = gestao;

    const modsRaciais = atributosUI.obterAjustesRaciaisAtuais();
    const bonusEpicos = atributosUI.obterBonusEpicosAtributosCliente?.() || {};
    const forFinal =
      (Number(estado.valoresBase.forca) || 10) +
      Number(modsRaciais.forca || 0) +
      Number(bonusEpicos.forca || 0);
    const obrs = window.CCApp.obterAtributosPrincipaisObrigatorios?.() || [window.CCApp.obterClasseAtual?.()?.atributo_principal];
    const prims = new Set([...obrs, ...estado.primariosEscolhidos].filter(Boolean));
    const bonusCS = prims.has("forca") && prims.has("constituicao") ? 6 : prims.has("forca") || prims.has("constituicao") ? 3 : 0;
    const cs = Math.max(1, forFinal + bonusCS);

    const racaAtual = window.CCApp.obterRacaAtual?.();
    const movBaseM = Number(racaAtual?.movimento_m || 9);
    const classesAtuais = window.CCApp.obterClassesAtuais?.() || [];
    const classesIds = classesAtuais.map((c) => c.id);
    const modoCls = estado.modo_classe || "simples";
    const ehMeiaCls = modoCls === "classe_e_meia" || modoCls === "classe_e_meia_tardia";
    const nvCls = parseInt(estado.nivel, 10) || 1;
    const lutadorMovAtivo =
      classesIds.includes("lutador") &&
      !(ehMeiaCls && classesIds.length >= 2 && classesIds[1] === "lutador") &&
      !estado.armadura_id &&
      !estado.escudo_id;
    const movLutadorM = nvCls >= 10 ? 15 : nvCls >= 6 ? 13.5 : nvCls >= 3 ? 12 : 10.5;
    const movBaseEfetivoM = lutadorMovAtivo ? movLutadorM : movBaseM;

    let catCarga = "Descarregado";
    let classeCarga = "cc-carga-ok";
    let movAjustadoM = movBaseEfetivoM;
    let efeitoCarga = "Sem penalidades de carga.";
    if (sbTotal > cs * 3) {
      catCarga = "Sobrecarregado";
      classeCarga = "cc-carga-perigo";
      movAjustadoM = 1.5;
      efeitoCarga = "Movimento reduzido para 1,5 m, falha automática em testes de Destreza e perde bônus positivo de DES na CA.";
    } else if (sbTotal > cs) {
      catCarga = "Carregado";
      classeCarga = "cc-carga-alerta";
      movAjustadoM = lutadorMovAtivo ? (movBaseM >= 9 ? 9 : Math.max(1.5, movBaseM - 3)) : Math.max(1.5, movBaseM - 3);
      efeitoCarga = "-3 m no Movimento (mín. 1,5 m) e +2 no ND de testes baseados em Destreza.";
    }

    const saldoClasse = saldoPc >= 0 ? "cc-loja-saldo-ok" : "cc-loja-saldo-neg";
    const subCarga = recs.length
      ? `${recs.length} recip. • -${gestao.sbMitigada.toFixed(1)} SB mitigada`
      : "Sem recipiente";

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
      <div class="cc-loja-card ${classeCarga}">
        <small>Sobrecarga (${escapeHtml(catCarga)})</small>
        <strong>SB ${sbTotal.toFixed(1)} / CS ${cs}</strong>
        <small style="text-transform:none; font-weight:400">${escapeHtml(subCarga)}</small>
      </div>
    `;

    if (painelRec) {
      const limiteMaxBarra = Math.max(1, cs * 3);
      const pctBarra = Math.min(100, Math.round((sbTotal / limiteMaxBarra) * 1000) / 10);
      const fmtMov = (m) => `${String(m).replace(".", ",")} m`;
      const tagRapido = lutadorMovAtivo && catCarga === "Descarregado" ? " <small>(Movimento Rápido)</small>" : "";
      const movTxt =
        movAjustadoM < movBaseEfetivoM
          ? `Movimento: ${fmtMov(movBaseEfetivoM)} → <strong>${fmtMov(movAjustadoM)}</strong>`
          : `Movimento: <strong>${fmtMov(movAjustadoM)}</strong>${tagRapido}`;

      const formatarListaAgrupada = (lista) => {
        const grupos = [];
        const porId = {};
        (lista || []).forEach((g) => {
          const chave = g.id || g.nome;
          if (!porId[chave]) {
            porId[chave] = { nome: g.nome, qtd: 0, sbTotal: 0, motivo: g.motivo };
            grupos.push(porId[chave]);
          }
          porId[chave].qtd += 1;
          porId[chave].sbTotal = Math.round((porId[chave].sbTotal + Number(g.sb || 0)) * 10) / 10;
        });
        return grupos;
      };

      const recsHtml = recs.length
        ? `<div class="cc-recipientes-grid">${recs
            .map((r) => {
              const dentroGrupos = formatarListaAgrupada(r.itensGuardados);
              const dentro = dentroGrupos.length
                ? dentroGrupos
                    .map((g) => `${escapeHtml(g.nome)}${g.qtd > 1 ? `: ${g.qtd}` : ""} (SB ${g.sbTotal})`)
                    .join(", ")
                : `Vazio — acomoda itens com SB &lt; ${r.capacidade}`;
              return `
                <div class="cc-recipiente-card">
                  <div class="cc-recipiente-card-topo">
                    <strong>${escapeHtml(r.nome)}</strong>
                    <span>Slots ${r.usados}/${r.capacidade} • SB ${r.sb}</span>
                  </div>
                  <div class="cc-nota" style="margin: 3px 0 0">
                    ${r.sbMitigada > 0 ? `<strong>-${r.sbMitigada.toFixed(1)} SB mitigada</strong> • ` : ""}${dentro}
                  </div>
                </div>
              `;
            })
            .join("")}</div>`
        : `<p class="cc-nota" style="margin: 6px 0 0">Nenhum recipiente adquirido. Itens avulsos somam sua SB integralmente até você comprar uma Mochila, Saco ou Bolsa de Cinto.</p>`;

      const foraGrupos = formatarListaAgrupada(gestao.avulsosFora);
      const foraHtml = foraGrupos.length
        ? `<p class="cc-nota" style="margin: 6px 0 0"><strong>Fora de recipientes:</strong> ${foraGrupos
            .map(
              (f) =>
                `${escapeHtml(f.nome)}${f.qtd > 1 ? `: ${f.qtd}` : ""} (SB ${f.sbTotal} — ${escapeHtml(f.motivo)})`
            )
            .join(" • ")}</p>`
        : "";

      const alertasHtml = gestao.alertas.length
        ? `<div class="cc-recipiente-alertas">${gestao.alertas
            .map((al) => `<div class="cc-recipiente-alerta">⚠️ ${escapeHtml(al)}</div>`)
            .join("")}</div>`
        : "";

      painelRec.innerHTML = `
        <div class="cc-recipientes-topo">
          <div>
            <strong>🎒 Gestão de Recipientes &amp; Capacidade (SB / CS)</strong>
            <span class="cc-carga-badge ${classeCarga}">${escapeHtml(catCarga)}</span>
          </div>
          <div class="cc-nota" style="margin: 0">
            ${movTxt}${gestao.sbMitigada > 0 ? ` • <strong>-${gestao.sbMitigada.toFixed(1)} SB</strong> mitigada (bruta ${gestao.sbBruta.toFixed(1)})` : ""}
          </div>
        </div>
        <div class="cc-sb-barra-wrap" aria-label="Medidor de Sobrecarga">
          <div class="cc-sb-barra-fill ${classeCarga}" style="width: ${pctBarra}%"></div>
          <span class="cc-sb-barra-marcador" style="left: 33.33%" title="Limite Descarregado (1× CS = ${cs})"></span>
        </div>
        <div class="cc-sb-legenda">
          <span>0 • Descarregado até ${cs} SB</span>
          <span>Carregado até ${cs * 3} SB</span>
          <span>Sobrecarregado &gt; ${cs * 3} SB</span>
        </div>
        <p class="cc-nota ${classeCarga === "cc-carga-ok" ? "" : "cc-recipiente-efeito-alerta"}" style="margin: 6px 0 0">
          <strong>Impacto:</strong> ${escapeHtml(efeitoCarga)}
        </p>
        ${alertasHtml}
        ${recsHtml}
        ${foraHtml}
        <div class="cc-recipiente-rapidos">
          <span class="cc-nota" style="margin: 0">Adicionar recipiente rápido:</span>
          <button type="button" class="cc-btn cc-btn-secundario cc-btn-mini" data-add-recipiente="mochila">+ Mochila (2 po, Cap. 8)</button>
          <button type="button" class="cc-btn cc-btn-secundario cc-btn-mini" data-add-recipiente="saco_grande">+ Saco Grande (2 pp, Cap. 10)</button>
          <button type="button" class="cc-btn cc-btn-secundario cc-btn-mini" data-add-recipiente="bolsa_de_cinto_grande">+ Bolsa Cinto Grande (1 po, Cap. 2)</button>
        </div>
      `;

      painelRec.querySelectorAll("[data-add-recipiente]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const rid = btn.getAttribute("data-add-recipiente");
          if (rid && mapa[rid]) {
            estado.itens_ids.push(rid);
            renderizarEquipamentosUI();
          }
        });
      });
    }

    const rolInfoEl = document.getElementById("cc-ouro-rolagem-info");
    if (rolInfoEl) {
      const temDet = Boolean(estado.ouro_rolagem_detalhe) && estado.modo_ouro === "rolar";
      rolInfoEl.classList.toggle("oculto", !temDet);
      rolInfoEl.textContent = temDet ? `🎲 ${estado.ouro_rolagem_detalhe}` : "";
    }

    atualizarAvisosInteracaoLoja(mapa);
    return { gastoPc, saldoPc, inicialPc, gestao };
  }

  function atualizarAvisosInteracaoLoja(mapaItens) {
    const avisoEl = document.getElementById("cc-loja-avisos-interacao");
    if (!avisoEl) return;

    const classesAtuais = window.CCApp.obterClassesAtuais?.() || [];
    const armObj = estado.armadura_id ? mapaItens[estado.armadura_id] : null;
    const escObj = estado.escudo_id ? mapaItens[estado.escudo_id] : null;
    if (!classesAtuais.length || (!armObj && !escObj)) {
      avisoEl.classList.add("oculto");
      avisoEl.innerHTML = "";
      return;
    }

    const idsClasses = classesAtuais.map((c) => c.id);
    const msgs = [];
    const temArcano = idsClasses.includes("mago") || idsClasses.includes("ilusionista");

    if (idsClasses.includes("lutador")) {
      msgs.push(
        "Lutador com armadura ou escudo: perde a CA corporal progressiva, Movimento Rápido e ataques desarmados de Combate Corpo a Corpo."
      );
    }
    if (temArcano) {
      if (armObj && Number(armObj.ca || 0) > 0) {
        msgs.push(
          `Mago/Ilusionista usando armadura (${armObj.nome}): pode conjurar em Multiclasse/Classe-e-Meia, mas os alvos ganham +${armObj.ca} na Jogada de Proteção.`
        );
      }
      if (escObj) {
        msgs.push(
          `Mago/Ilusionista usando escudo (${escObj.nome}): o uso de escudo impede a conjuração de feitiços arcanos.`
        );
      }
    }

    const druidaCls = classesAtuais.find((c) => c.id === "druida");
    if (druidaCls) {
      const pDr = druidaCls.proficiencias_ids || {};
      const armInvalida = armObj && !(pDr.armaduras || []).includes(armObj.id);
      const escInvalido = escObj && !(pDr.escudos || []).includes(escObj.id);
      if (armInvalida || escInvalido) {
        msgs.push(
          "Druida usando armadura/escudo metálico ou não natural: habilidades e conjuração druídica ficam suspensas enquanto equipado."
        );
      }
    }

    const furtCls = classesAtuais.find((c) => c.id === "trapaceiro" || c.id === "assassino");
    if (furtCls) {
      const pFu = furtCls.proficiencias_ids || {};
      const armPesada = armObj && !(pFu.armaduras || []).includes(armObj.id);
      const escPesado = escObj && !(pFu.escudos || []).includes(escObj.id);
      if (armPesada || escPesado) {
        msgs.push(
          `${furtCls.nome} usando armadura/escudo acima do limite furtivo: penalidade de -1 por ponto de CA acima de 12 nas habilidades furtivas.`
        );
      }
    }

    const expCls = classesAtuais.find((c) => c.id === "explorador");
    if (expCls && armObj) {
      const pEx = expCls.proficiencias_ids || {};
      if (!(pEx.armaduras || []).includes(armObj.id)) {
        msgs.push(
          `Explorador usando armadura não permitida (${armObj.nome}): perde Combate Devastador e sofre penalidades em Camuflagem e Mover-se em Silêncio.`
        );
      }
    }

    if (msgs.length) {
      avisoEl.innerHTML = `<strong>Atenção (Interação de Classes):</strong><ul class="cc-lista-limpa">${msgs
        .map((m) => `<li>${escapeHtml(m)}</li>`)
        .join("")}</ul>`;
      avisoEl.classList.remove("oculto");
    } else {
      avisoEl.classList.add("oculto");
      avisoEl.innerHTML = "";
    }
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

  function obterProficienciasPermitidasCliente() {
    if (estado.classe_id === "aleatorio") return null;
    const classesAtuais = window.CCApp.obterClassesAtuais?.() || [];
    if (!classesAtuais.length) return null;

    const armaduras = new Set();
    const escudos = new Set();
    const elmos = new Set();
    const armas = new Set();
    let possuiProf = false;

    classesAtuais.forEach((cls, idx) => {
      const p = cls?.proficiencias_ids;
      if (!p) return;
      possuiProf = true;
      (p.armaduras || []).forEach((id) => armaduras.add(id));
      (p.elmos || []).forEach((id) => elmos.add(id));
      (p.armas || []).forEach((id) => armas.add(id));
      // Classe-e-Meia (padrão ou tardia): escudos apenas se permitidos pela classe principal (idx === 0)
      if ((estado.modo_classe !== "classe_e_meia" && estado.modo_classe !== "classe_e_meia_tardia") || idx === 0) {
        (p.escudos || []).forEach((id) => escudos.add(id));
      }
    });

    return possuiProf ? { armaduras, escudos, elmos, armas, classesAtuais } : null;
  }

  function sanitizarEquipamentosPorProficiencia(prof) {
    if (!prof) return;
    if (estado.armadura_id && !prof.armaduras.has(estado.armadura_id)) {
      estado.armadura_id = "";
    }
    if (estado.escudo_id && !prof.escudos.has(estado.escudo_id)) {
      estado.escudo_id = "";
    }
    if (estado.elmo_id && !prof.elmos.has(estado.elmo_id)) {
      estado.elmo_id = "";
    }
    if (Array.isArray(estado.armas_ids) && estado.armas_ids.length) {
      estado.armas_ids = estado.armas_ids.filter((aid) => prof.armas.has(aid));
    }
  }

  function renderizarEquipamentosUI() {
    const eq = estado.opcoes?.equipamentos;
    if (!eq) return;

    const prof = obterProficienciasPermitidasCliente();
    sanitizarEquipamentosPorProficiencia(prof);

    const armadurasPermitidas = prof
      ? (eq.armaduras || []).filter((it) => prof.armaduras.has(it.id))
      : (eq.armaduras || []);
    const escudosPermitidos = prof
      ? (eq.escudos || []).filter((it) => prof.escudos.has(it.id))
      : (eq.escudos || []);
    const elmosPermitidos = prof
      ? (eq.elmos || []).filter((it) => prof.elmos.has(it.id))
      : (eq.elmos || []);

    const popSelect = (selId, lista, atual, placeholder, placeholderVazio) => {
      const sel = document.getElementById(selId);
      if (!sel) return;
      const vazia = !lista || !lista.length;
      sel.disabled = vazia;
      const ph = vazia ? placeholderVazio : placeholder;
      sel.innerHTML =
        `<option value="">${escapeHtml(ph)}</option>` +
        (lista || [])
          .map(
            (it) =>
              `<option value="${escapeHtml(it.id)}" ${it.id === atual ? "selected" : ""}>${escapeHtml(it.nome)} (${escapeHtml(it.custo)}${it.ca ? `, CA ${it.ca}` : ""}, SB ${it.sb})</option>`
          )
          .join("");
    };

    popSelect("cc-armadura", armadurasPermitidas, estado.armadura_id, "Nenhuma armadura (CA base 10)", "Nenhuma permitida pela classe");
    popSelect("cc-escudo", escudosPermitidos, estado.escudo_id, "Nenhum escudo", "Nenhum permitido pela classe");
    popSelect("cc-elmo", elmosPermitidos, estado.elmo_id, "Nenhum elmo", "Nenhum permitido pela classe");

    const todasArmas = [...(eq.armas_corpo_a_corpo || []), ...(eq.armas_projeteis || [])];
    const armasPermitidas = prof ? todasArmas.filter((a) => prof.armas.has(a.id)) : todasArmas;
    const selArma = document.getElementById("cc-select-arma");
    if (selArma) {
      selArma.disabled = !armasPermitidas.length;
      selArma.innerHTML = armasPermitidas
        .map(
          (a) =>
            `<option value="${escapeHtml(a.id)}">${escapeHtml(a.nome)} (${escapeHtml(a.dano)}, ${escapeHtml(a.custo)}, SB ${a.sb})</option>`
        )
        .join("");
    }

    const profInfoEl = document.getElementById("cc-loja-prof-info");
    if (profInfoEl) {
      if (prof) {
        const nomeCls = prof.classesAtuais.map((c) => c.nome).join(" / ");
        profInfoEl.classList.remove("oculto");
        profInfoEl.textContent = `🛡️ Catálogo filtrado pelas proficiências de ${nomeCls}: ${armadurasPermitidas.length} armadura(s), ${escudosPermitidos.length} escudo(s), ${elmosPermitidos.length} elmo(s) e ${armasPermitidas.length} arma(s) disponíveis.`;
      } else {
        profInfoEl.classList.add("oculto");
        profInfoEl.textContent = "";
      }
    }

    const { saldoPc, gestao } = atualizarResumoEquipamentosAoVivo() || { saldoPc: 0, gestao: null };

    const renderChips = (containerId, ids, arrTarget, ehOutros = false) => {
      const el = document.getElementById(containerId);
      if (!el) return;
      const mapa = {};
      Object.values(eq).forEach((l) => (l || []).forEach((it) => (mapa[it.id] = it)));
      let outrosIdx = 0;
      const grupos = [];
      const gruposPorId = {};
      ids.forEach((id) => {
        const it = mapa[id];
        if (!it) return;
        if (!gruposPorId[id]) {
          gruposPorId[id] = { id, it, qtd: 0, recs: [], guardados: [] };
          grupos.push(gruposPorId[id]);
        }
        const grp = gruposPorId[id];
        grp.qtd += 1;
        if (ehOutros && gestao) {
          const rec = gestao.recipientesPorIdx?.[outrosIdx];
          const guardadoEm = gestao.mapaGuardados?.[outrosIdx];
          if (rec) grp.recs.push(rec);
          else if (guardadoEm) grp.guardados.push(guardadoEm);
          outrosIdx += 1;
        }
      });

      const gruposOrdenados = ehOutros
        ? [
            ...grupos.filter((g) => g.guardados.length === 0),
            ...grupos.filter((g) => g.guardados.length > 0),
          ]
        : grupos;

      el.innerHTML = gruposOrdenados
        .map((grp) => {
          const { id, it, qtd, recs: grpRecs, guardados } = grp;
          let badgeExtra = "";
          const naMochilaChip = ehOutros && guardados.length > 0;
          if (ehOutros && gestao) {
            if (grpRecs.length === 1) {
              const rec = grpRecs[0];
              badgeExtra = ` <span class="cc-chip-badge">Cap. ${rec.usados}/${rec.capacidade}</span>`;
            } else if (grpRecs.length > 1) {
              const usadosTot = grpRecs.reduce((acc, r) => acc + r.usados, 0);
              const capTot = grpRecs.reduce((acc, r) => acc + r.capacidade, 0);
              badgeExtra = ` <span class="cc-chip-badge">Cap. ${usadosTot}/${capTot}</span>`;
            } else if (guardados.length) {
              const unicos = [...new Set(guardados)];
              const locStr =
                guardados.length === qtd
                  ? unicos.join(", ")
                  : `${unicos.join(", ")} (${guardados.length}/${qtd})`;
              badgeExtra = ` <span class="cc-chip-badge">[em ${escapeHtml(locStr)}]</span>`;
            } else if (Number(it.sb || 0) > 0) {
              const sbTot = Math.round(Number(it.sb || 0) * qtd * 10) / 10;
              badgeExtra = ` <span class="cc-chip-badge">SB ${sbTot}</span>`;
            }
          }
          const custoTotPc = Number(it.custo_pc || 0) * qtd;
          const custoTxt = qtd > 1 ? fmtMoedasCliente(custoTotPc) : it.custo;
          const iconeMochila = naMochilaChip
            ? `<img class="cc-ico-mochila-img" src="/static/img/icone-mochila-cc.png" alt="Na mochila"> `
            : "";
          const nomeQtd = qtd > 1 ? `${escapeHtml(it.nome)}: <strong>${qtd}</strong>` : escapeHtml(it.nome);
          return `<span class="cc-chip">
            <span>${iconeMochila}${nomeQtd} (${escapeHtml(custoTxt)})${badgeExtra}</span>
            <button type="button" class="cc-chip-qtd-btn" data-qtd-delta="-1" data-item-id="${escapeHtml(id)}" title="Remover 1 unidade" aria-label="Remover 1 ${escapeHtml(it.nome)}">−</button>
            <button type="button" class="cc-chip-qtd-btn" data-qtd-delta="1" data-item-id="${escapeHtml(id)}" title="Adicionar 1 unidade" aria-label="Adicionar 1 ${escapeHtml(it.nome)}">+</button>
            <button type="button" data-rem-id="${escapeHtml(id)}" title="Remover tudo" aria-label="Remover ${escapeHtml(it.nome)}">×</button>
          </span>`;
        })
        .join("");

      el.querySelectorAll("[data-qtd-delta]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const iid = btn.getAttribute("data-item-id");
          const delta = parseInt(btn.getAttribute("data-qtd-delta") || "0", 10);
          if (!iid || !delta) return;
          if (delta > 0) {
            arrTarget.push(iid);
          } else {
            const pos = arrTarget.lastIndexOf(iid);
            if (pos >= 0) arrTarget.splice(pos, 1);
          }
          renderizarEquipamentosUI();
        });
      });

      el.querySelectorAll("[data-rem-id]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const iid = btn.getAttribute("data-rem-id");
          if (!iid) return;
          for (let i = arrTarget.length - 1; i >= 0; i -= 1) {
            if (arrTarget[i] === iid) arrTarget.splice(i, 1);
          }
          renderizarEquipamentosUI();
        });
      });
    };

    renderChips("cc-armas-chips", estado.armas_ids, estado.armas_ids, false);
    renderChips("cc-itens-chips", estado.itens_ids, estado.itens_ids, true);

    const temDefesaPermitida =
      armadurasPermitidas.length + escudosPermitidos.length + elmosPermitidos.length > 0;
    const btnDefesa = document.querySelector('#cc-loja-categorias [data-loja-cat="defesa"]');
    if (btnDefesa) {
      btnDefesa.classList.toggle("oculto", !temDefesaPermitida);
    }
    if (!temDefesaPermitida && estado.loja_categoria === "defesa") {
      estado.loja_categoria = "todos";
    }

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
        ...marcar(armasPermitidas, "armas", "arma"),
        ...marcar(armadurasPermitidas, "defesa", "armadura"),
        ...marcar(escudosPermitidos, "defesa", "escudo"),
        ...marcar(elmosPermitidos, "defesa", "elmo"),
        ...marcar(eq.roupas, "roupas", "item"),
        ...marcar(eq.provisoes_e_alojamento, "provisoes", "item"),
        ...marcar(eq.transporte_e_arreios, "transporte", "item"),
      ];

      const catAtual = estado.loja_categoria || "todos";
      let filtrados = todosItensLoja.filter((it) => {
        if (catAtual === "recipientes") {
          if (_parseCapacidadeNumericaCliente(it.capacidade) === null) return false;
        } else if (catAtual !== "todos" && it._lojaGrupo !== catAtual) {
          return false;
        }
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
              const sbUnit = Number(it.sb || 0);
              const acimaSaldo = custoPc > saldoPc;
              const capNum = _parseCapacidadeNumericaCliente(it.capacidade);
              const capTxt = capNum !== null ? `Cap. ${capNum} • ` : it.capacidade ? `Cap. ${escapeHtml(String(it.capacidade))} • ` : "";
              const detalheExtra = it.dano ? `${escapeHtml(it.dano)} • ` : it.ca ? `CA ${it.ca} • ` : capTxt;
              const ehEquipavelUnico =
                it._slotTipo === "armadura" || it._slotTipo === "escudo" || it._slotTipo === "elmo";
              const lblAcao = ehEquipavelUnico ? "Equipar" : "Comprar";
              const tagSaldo = acimaSaldo ? ` <span class="cc-loja-acima-saldo">(acima do saldo)</span>` : "";
              const aberto = !ehEquipavelUnico && estado.loja_item_aberto_id === it.id;
              const qtdAtual = Math.max(1, Math.min(99, parseInt(estado.loja_qtd_aberta || 1, 10) || 1));
              const totalPcQtd = custoPc * qtdAtual;
              const totalSbQtd = Math.round(sbUnit * qtdAtual * 10) / 10;
              const excedeQtd = totalPcQtd > saldoPc;
              const presets = ["flecha", "flecha_prata", "virote"].includes(it.id)
                ? [1, 3, 5, 10, 20]
                : [1, 3, 5, 10];
              const barraQtdHtml = aberto
                ? `
                  <div class="cc-loja-qtd-bar" data-qtd-bar="${escapeHtml(it.id)}" data-custo-pc="${custoPc}" data-sb-unit="${sbUnit}">
                    <div class="cc-loja-qtd-controles">
                      <span class="cc-nota" style="margin:0">Qtd:</span>
                      <button type="button" class="cc-btn cc-btn-secundario cc-btn-mini" data-qtd-step="-1" aria-label="Diminuir quantidade">−</button>
                      <input type="number" class="cc-loja-qtd-input" min="1" max="99" value="${qtdAtual}" aria-label="Quantidade de ${escapeHtml(it.nome)}">
                      <button type="button" class="cc-btn cc-btn-secundario cc-btn-mini" data-qtd-step="1" aria-label="Aumentar quantidade">+</button>
                      <div class="cc-loja-qtd-presets">
                        ${presets
                          .map(
                            (p) =>
                              `<button type="button" class="cc-btn cc-btn-secundario cc-btn-mini" data-qtd-preset="${p}">×${p}</button>`
                          )
                          .join("")}
                      </div>
                    </div>
                    <div class="cc-loja-qtd-rodape">
                      <span class="cc-loja-qtd-resumo">Total: <strong>${escapeHtml(fmtMoedasCliente(totalPcQtd))}</strong> • SB ${totalSbQtd}${excedeQtd ? ` <span class="cc-loja-acima-saldo">(acima do saldo)</span>` : ""}</span>
                      <div class="cc-loja-qtd-acoes">
                        <button type="button" class="cc-btn cc-btn-primario cc-btn-mini" data-confirm-item="${escapeHtml(it.id)}" data-slot-tipo="${escapeHtml(it._slotTipo)}">✓ Comprar</button>
                        <button type="button" class="cc-btn cc-btn-secundario cc-btn-mini" data-cancel-qtd="1" aria-label="Cancelar compra">✕</button>
                      </div>
                    </div>
                  </div>
                `
                : "";
              return `
                <div class="cc-catalogo-item${aberto ? " cc-catalogo-item-aberto" : ""}">
                  <div class="cc-catalogo-item-linha">
                    <span><strong>${escapeHtml(it.nome)}</strong> — ${detalheExtra}${escapeHtml(it.custo)} (SB ${it.sb_texto || it.sb || 0})${tagSaldo}</span>
                    <button
                      type="button"
                      class="cc-btn cc-btn-secundario cc-btn-mini"
                      data-add-item="${escapeHtml(it.id)}"
                      data-slot-tipo="${escapeHtml(it._slotTipo)}"
                      aria-expanded="${aberto ? "true" : "false"}"
                    >+ ${lblAcao}</button>
                  </div>
                  ${barraQtdHtml}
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
          if (slotTipo === "armadura") {
            estado.armadura_id = iid;
            estado.loja_item_aberto_id = null;
          } else if (slotTipo === "escudo") {
            estado.escudo_id = iid;
            estado.loja_item_aberto_id = null;
          } else if (slotTipo === "elmo") {
            estado.elmo_id = iid;
            estado.loja_item_aberto_id = null;
          } else {
            if (estado.loja_item_aberto_id === iid) {
              estado.loja_item_aberto_id = null;
            } else {
              estado.loja_item_aberto_id = iid;
              estado.loja_qtd_aberta = 1;
            }
          }
          renderizarEquipamentosUI();
          if (estado.loja_item_aberto_id === iid) {
            const inp = catalogoEl.querySelector(`.cc-loja-qtd-bar[data-qtd-bar="${iid}"] .cc-loja-qtd-input`);
            inp?.focus();
            inp?.select?.();
          }
        });
      });

      const atualizarBarraQtd = (bar, novaQtd) => {
        const qtd = Math.max(1, Math.min(99, parseInt(novaQtd, 10) || 1));
        estado.loja_qtd_aberta = qtd;
        const inp = bar.querySelector(".cc-loja-qtd-input");
        if (inp && Number(inp.value) !== qtd) inp.value = String(qtd);
        const custoPc = Number(bar.getAttribute("data-custo-pc") || 0);
        const sbUnit = Number(bar.getAttribute("data-sb-unit") || 0);
        const totalPc = custoPc * qtd;
        const totalSb = Math.round(sbUnit * qtd * 10) / 10;
        const excede = totalPc > saldoPc;
        const resEl = bar.querySelector(".cc-loja-qtd-resumo");
        if (resEl) {
          resEl.innerHTML = `Total: <strong>${escapeHtml(fmtMoedasCliente(totalPc))}</strong> • SB ${totalSb}${excede ? ` <span class="cc-loja-acima-saldo">(acima do saldo)</span>` : ""}`;
        }
      };

      catalogoEl.querySelectorAll(".cc-loja-qtd-bar").forEach((bar) => {
        const inp = bar.querySelector(".cc-loja-qtd-input");
        inp?.addEventListener("input", () => {
          atualizarBarraQtd(bar, inp.value);
        });
        bar.querySelectorAll("[data-qtd-step]").forEach((stBtn) => {
          stBtn.addEventListener("click", () => {
            const delta = parseInt(stBtn.getAttribute("data-qtd-step") || "0", 10);
            const atual = parseInt(inp?.value || "1", 10) || 1;
            atualizarBarraQtd(bar, atual + delta);
          });
        });
        bar.querySelectorAll("[data-qtd-preset]").forEach((prBtn) => {
          prBtn.addEventListener("click", () => {
            const val = parseInt(prBtn.getAttribute("data-qtd-preset") || "1", 10) || 1;
            atualizarBarraQtd(bar, val);
          });
        });
        bar.querySelector("[data-cancel-qtd]")?.addEventListener("click", () => {
          estado.loja_item_aberto_id = null;
          renderizarEquipamentosUI();
        });
        bar.querySelector("[data-confirm-item]")?.addEventListener("click", (ev) => {
          const btnConf = ev.currentTarget;
          const iid = btnConf.getAttribute("data-confirm-item");
          const slotTipo = btnConf.getAttribute("data-slot-tipo");
          const qtd = Math.max(1, Math.min(99, parseInt(inp?.value || "1", 10) || 1));
          if (!iid) return;
          const destino = slotTipo === "arma" ? estado.armas_ids : estado.itens_ids;
          for (let i = 0; i < qtd; i += 1) {
            destino.push(iid);
          }
          estado.loja_item_aberto_id = null;
          estado.loja_qtd_aberta = 1;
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
