(() => {
  "use strict";

  const { ORDEM_ATRIBUTOS, fmtMod, escapeHtml } = window.CCApp;

  function fmtMov(m) {
    const n = Number(m) || 9;
    return Number.isInteger(n) ? `${n} m` : `${String(n).replace(".", ",")} m`;
  }

  function formatarNivelCabecalho(cab) {
    const nivel = Number(cab.nivel) || 1;
    const modo = String(cab.modo_classe || "simples").trim().toLowerCase();
    if (modo === "multiclasse") {
      const qtd = Math.max(2, Array.isArray(cab.classes_ids) ? cab.classes_ids.length : 0);
      return Array(qtd).fill(String(nivel)).join(" / ");
    }
    if (modo === "classe_e_meia_tardia") {
      if (cab.nivel_apoio !== null && cab.nivel_apoio !== undefined) {
        const desde = cab.nivel_entrada_apoio ? ` (desde Nv. ${cab.nivel_entrada_apoio})` : "";
        return `${nivel} / Apoio ${cab.nivel_apoio}${desde}`;
      }
    }
    if (modo === "classe_e_meia") {
      if (cab.nivel_apoio !== null && cab.nivel_apoio !== undefined) {
        return `${nivel} / Apoio ${cab.nivel_apoio}`;
      }
    }
    return String(nivel);
  }

  function renderizarFichaCC(ficha) {
    const container = document.getElementById("cc-ficha-pronta");
    if (!container || !ficha) return;

    const cab = ficha.cabecalho;
    const attrBloco = ficha.atributos;
    const attrs = attrBloco.atributos;
    const comb = ficha.combate;
    const ca = comb.ca;
    const pv = comb.pv;
    const habs = ficha.habilidades;
    const eq = ficha.equipamentos;
    const sc = eq.sobrecarga;
    const moedas = eq.moedas_restantes;
    const magias = ficha.magias;
    const notas = ficha.notas || {};
    const avisos = ficha.avisos || [];

    const racaTxt = cab.linhagem_meio_elfo
      ? `${cab.raca_nome} (Linhagem ${cab.linhagem_meio_elfo.charAt(0).toUpperCase() + cab.linhagem_meio_elfo.slice(1)})`
      : cab.raca_nome;
    const proxExp = cab.prox_exp !== null && cab.prox_exp !== undefined ? cab.prox_exp : "Máx.";

    const attrHtml = ORDEM_ATRIBUTOS.map((k) => {
      const a = attrs[k];
      const origemRacial = a.ajuste_racial ? `base ${a.base} (${fmtMod(a.ajuste_racial)} raça) • ` : "";
      const bonusMe = a.bonus_extra_teste ? ` • +${a.bonus_extra_teste} teste` : "";
      const bonusEp = a.bonus_classe_epico ? ` • +${a.bonus_classe_epico} épico` : "";
      return `
        <div class="cc-attr-linha-ficha">
          <span class="cc-bolinha${a.primario ? " cheia" : ""}" title="${a.primario ? "Atributo Primário (CB 12)" : "Atributo Secundário (CB 18)"}"></span>
          <strong>${escapeHtml(a.sigla)}</strong>
          <span><strong>${a.valor}</strong></span>
          <span>(${fmtMod(a.modificador)})</span>
          <small class="cc-attr-jp-texto">
            ${escapeHtml(origemRacial)}CB ${a.classe_base_siege}${escapeHtml(bonusMe)}${escapeHtml(bonusEp)} — JP: ${escapeHtml((a.jogadas_protecao || []).join(", "))}
          </small>
        </div>
      `;
    }).join("");

    function formatarEntradaPV(p) {
      const nv = Number(p.nivel) || 1;
      const pvVal = Number(p.pv) || 0;
      const origem = String(p.origem || "padrao");

      if (origem === "fixo_pos_10") {
        return `${nv}º: +${pvVal} (fixo pós-10)`;
      }
      if (origem === "manual") {
        return `${nv}º: ${pvVal} (manual)`;
      }

      const rol = Number(p.rolagem) || 0;
      const modCon = Number(p.mod_con) || 0;
      let parteDado = String(rol);
      if (origem === "maximo_cheio" && nv === 1) {
        parteDado = `${rol} (máx.)`;
      } else if (origem === "rolar_2x_maior" && Array.isArray(p.rolagens) && p.rolagens.length >= 2) {
        parteDado = `[${p.rolagens[0]},${p.rolagens[1]}]→${rol}`;
      }
      const modStr = modCon > 0 ? ` +${modCon}` : modCon < 0 ? ` -${Math.abs(modCon)}` : " +0";
      const notaMin = rol + modCon < 1 && pvVal === 1 ? " (mín.)" : "";
      return `${nv}º: ${parteDado}${modStr} = ${pvVal}${notaMin}`;
    }

    const pvPorNivelHtml = (pv.por_nivel || [])
      .map(
        (p) =>
          `<span class="cc-badge cc-badge-secundario cc-pv-item">${escapeHtml(formatarEntradaPV(p))}</span>`
      )
      .join(" ");

    const espArmas = comb.especializacao_armas;
    const espResumoHtml =
      espArmas && espArmas.resumo
        ? `<div class="cc-nota" style="margin-top:6px"><strong>⚔️ Especialização em Armas:</strong> ${escapeHtml(espArmas.resumo)}</div>`
        : "";
    const lutInfo = comb.lutador;
    const lutResumoHtml =
      lutInfo && lutInfo.resumo
        ? `<div class="cc-nota" style="margin-top:6px"><strong>🥋 Artes Marciais (Lutador):</strong> ${escapeHtml(lutInfo.resumo)}</div>`
        : "";
    const habsCalcLista = Array.isArray(comb.habilidades_calculadas) ? comb.habilidades_calculadas : [];
    const habsCalcHtml = habsCalcLista.length
      ? habsCalcLista
          .map(
            (q) =>
              `<div class="cc-nota" style="margin-top:6px"><strong>📊 Habilidades Calculadas — ${escapeHtml(q.rotulo || q.classe_nome)}:</strong> ${escapeHtml(q.resumo)}</div>`
          )
          .join("")
        : "";

    const ataquesHtml =
      comb.ataques && comb.ataques.length
        ? `
          <div class="cc-tabela-wrap">
            <table class="cc-tabela">
              <thead>
                <tr><th>Arma</th><th>BpA</th><th>Mod</th><th>Esp.</th><th>Total</th><th>Dano</th><th>Alcance</th></tr>
              </thead>
              <tbody>
                ${comb.ataques
                  .map((atq) => {
                    const espB = Number(atq.especializacao_bonus || 0);
                    const elfB = Number(atq.treinamento_elfo_bonus || 0);
                    const badges = [];
                    if (espB > 0) badges.push(`<span class="cc-badge">+${espB}/+${espB}</span>`);
                    if (elfB > 0) badges.push(`<span class="cc-badge">+${elfB} atq (Elfo)</span>`);
                    const espBadge = badges.length ? badges.join(" ") : "—";
                    return `
                    <tr>
                      <td><strong>${escapeHtml(atq.nome)}</strong></td>
                      <td>${fmtMod(atq.bpa)}</td>
                      <td>${fmtMod(atq.mod_ataque)}</td>
                      <td>${espBadge}</td>
                      <td><strong>${fmtMod(atq.total_ataque)}</strong></td>
                      <td><strong>${escapeHtml(atq.total_dano)}</strong></td>
                      <td>${escapeHtml(atq.alcance)}</td>
                    </tr>
                  `;
                  })
                  .join("")}
              </tbody>
            </table>
          </div>
          ${espResumoHtml}
          ${lutResumoHtml}
          ${habsCalcHtml}
        `
        : `<p class="cc-nota">Nenhuma arma equipada.</p>${espResumoHtml}${lutResumoHtml}${habsCalcHtml}`;

    const habRacaHtml = (habs.raca || []).length
      ? `<ul class="cc-lista-limpa">${habs.raca
          .map((h) => `<li><strong>${escapeHtml(h.nome)}:</strong> ${escapeHtml(h.descricao)}</li>`)
          .join("")}</ul>`
      : `<p class="cc-nota">Nenhum traço racial registrado.</p>`;

    const habClasseHtml = (habs.classe || []).length
      ? `<ul class="cc-lista-limpa">${habs.classe
          .map(
            (h) =>
              `<li><strong>${escapeHtml(h.nome)} (${h.nivel}º):</strong>${h.classe_origem ? ` <small style="color:var(--cc-text-muted)">[${escapeHtml(h.classe_origem)}]</small>` : ""} ${escapeHtml(h.resumo)}</li>`
          )
          .join("")}</ul>`
      : `<p class="cc-nota">Nenhuma habilidade de classe desbloqueada.</p>`;

    const ICONE_MOCHILA_HTML = `<img class="cc-ico-mochila-img" src="/static/img/icone-mochila-cc.png" alt="Na mochila">`;

    const itensBrutos = Array.isArray(eq.todos_itens_resumo) ? eq.todos_itens_resumo : [];
    const itensCorpoCinto = itensBrutos.filter((it) => !(it.na_mochila || it.guardado_em));
    const itensMochila = itensBrutos.filter((it) => Boolean(it.na_mochila || it.guardado_em));
    const itensOrdenados = [...itensCorpoCinto, ...itensMochila];

    const itensHtml = itensOrdenados.length
      ? `<ul class="cc-lista-limpa cc-lista-equipamentos">${[
          ...itensCorpoCinto.map((it) => `<li>${escapeHtml(it.nome)} <small>(SB ${it.sb}, ${escapeHtml(it.custo)})</small></li>`),
          ...(itensCorpoCinto.length && itensMochila.length
            ? [`<li class="cc-itens-sep-mochila" aria-hidden="true"><span>Na Mochila / Recipientes</span></li>`]
            : []),
          ...itensMochila.map((it) => {
            const locTxt = it.guardado_em ? ` <small>[em ${escapeHtml(it.guardado_em)}]</small>` : "";
            const tituloMochila = it.guardado_em ? `Na mochila (${it.guardado_em})` : "Na mochila";
            return `<li class="cc-item-na-mochila" title="${escapeHtml(tituloMochila)}"><span class="cc-ico-mochila-wrap">${ICONE_MOCHILA_HTML}</span><span>${escapeHtml(it.nome)} <small>(SB ${it.sb}, ${escapeHtml(it.custo)})</small>${locTxt}</span></li>`;
          }),
        ].join("")}</ul>`
      : `<p class="cc-nota">Nenhum equipamento comprado.</p>`;

    const recsFicha = sc.gestao_recipientes?.recipientes || [];
    const recsFichaHtml = recsFicha.length
      ? `<div class="cc-mochila-espaco-lista" aria-label="Espaço em recipientes">
          ${recsFicha
            .map((r) => {
              const cap = Math.max(1, Number(r.capacidade) || 1);
              const usados = Number(r.usados) || 0;
              const livres = Number(r.livres) || 0;
              const pct = Math.min(100, Math.round((usados / cap) * 100));
              return `
                <div class="cc-mochila-espaco-card">
                  <div class="cc-mochila-espaco-topo">
                    <span class="cc-mochila-espaco-nome">${ICONE_MOCHILA_HTML} <strong>${escapeHtml(r.nome)}</strong></span>
                    <span class="cc-mochila-espaco-contagem"><strong>${usados}</strong> usados • <strong>${livres}</strong> livres <small>(Cap. ${cap}${r.sb_mitigada > 0 ? ` • -${r.sb_mitigada} SB` : ""})</small></span>
                  </div>
                  <div class="cc-mochila-barra"><div class="cc-mochila-barra-fill" style="width: ${pct}%"></div></div>
                </div>
              `;
            })
            .join("")}
        </div>`
      : "";
    const mitigacaoTxt =
      Number(sc.sb_mitigada || 0) > 0
        ? ` <small>(SB bruta ${sc.sb_bruta} • -${sc.sb_mitigada} SB em recipientes)</small>`
        : "";

    let magiasHtml = "";
    if (magias && magias.conjurador) {
      const espacos = magias.espacos_por_circulo || {};
      const porCirc = magias.feiticos_por_circulo || {};
      const prepPorCirc = magias.preparadas_por_circulo || null;
      const linhasMag = Object.keys(espacos)
        .sort((a, b) => Number(a) - Number(b))
        .map((circ) => {
          const info = espacos[circ];
          const lista = porCirc[circ] || [];
          const prepIds = prepPorCirc ? (prepPorCirc[circ] || []) : null;
          const bonusTxt = info.bonus_atributo ? ` (+${info.bonus_atributo} bônus)` : "";
          const prepContTxt = prepIds !== null ? ` • Prep. ${prepIds.length}/${info.total}` : "";
          const nomes = lista.length
            ? lista
                .map((f) => {
                  const marcado = prepIds !== null && prepIds.includes(f.id) ? "★ " : "";
                  return `<button type="button" class="cc-magia-link" data-ver-magia-id="${escapeHtml(f.id)}" data-ver-magia-circ="${escapeHtml(circ)}">${marcado}${escapeHtml(f.nome)}${f.reversivel ? "*" : ""}</button>`;
                })
                .join(", ")
            : "<em>(Nenhum feitiço selecionado)</em>";
          return `
            <tr>
              <td><strong>${circ === "0" ? "Truques (0)" : `Nível ${escapeHtml(circ)}`}</strong></td>
              <td>${info.total}/dia${escapeHtml(bonusTxt)}${escapeHtml(prepContTxt)}</td>
              <td>${nomes}</td>
            </tr>
          `;
        })
        .join("");

      magiasHtml = `
        <div class="cc-secao-box">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:8px">
            <h3 style="margin:0">Feitiços Conhecidos / Preparados (${escapeHtml(String(magias.tradicao || "").toUpperCase())} — ${escapeHtml(String(magias.atributo_conjuracao || "").toUpperCase())} ${magias.valor_atributo_conjuracao})</h3>
            <button type="button" id="btn-cc-abrir-grimorio-ficha" class="cc-btn cc-btn-secundario cc-btn-mini nao-imprimir">📖 Grimório &amp; Preparação</button>
          </div>
          <div class="cc-tabela-wrap">
            <table class="cc-tabela">
              <thead><tr><th>Círculo</th><th>Espaços</th><th>Feitiços</th></tr></thead>
              <tbody>${linhasMag}</tbody>
            </table>
          </div>
        </div>
      `;
    }

    const inatosRaciais = Array.isArray(magias?.feiticos_inatos_raciais) ? magias.feiticos_inatos_raciais : [];
    if (inatosRaciais.length) {
      const chipsInatos = inatosRaciais
        .map((f) => `<strong>${escapeHtml(f.nome || f.id)}</strong> <small>(1x/dia)</small>`)
        .join(" • ");
      magiasHtml += `
        <div class="cc-secao-box">
          <h3 style="margin:0 0 6px">Feitiços Inatos (Gnomo — Nv. Conjurador 1)</h3>
          <p class="cc-nota" style="margin:0">${chipsInatos}</p>
        </div>
      `;
    }

    const avisosHtml = avisos.length
      ? `<div class="cc-status-msg aviso"><strong>Avisos:</strong><ul class="cc-lista-limpa">${avisos
          .map((a) => `<li>${escapeHtml(a)}</li>`)
          .join("")}</ul></div>`
      : "";

    const refSecoes = Array.isArray(ficha.referencia_completa) ? ficha.referencia_completa : [];
    const referenciaHtml = refSecoes.length
      ? `<div class="cc-secao-box cc-referencia-box">
          <h3>📖 Referência Completa — Raça, Classe, Magias &amp; Particularidades</h3>
          <p class="cc-nota" style="margin-bottom: 10px">Textos completos para consulta direta na mesa, na ordem: Raça → Classe → Magias → Outras Particularidades.</p>
          ${refSecoes
            .map((sec) => {
              if (sec.id === "magias" && Array.isArray(sec.grupos) && sec.grupos.length) {
                return `
                  <div class="cc-ref-secao cc-grimorio-secao">
                    <h4>${escapeHtml(sec.titulo)}</h4>
                    ${sec.resumo_conjuracao ? `<div class="cc-grimorio-resumo">${escapeHtml(sec.resumo_conjuracao)}</div>` : ""}
                    ${sec.grupos
                      .map((gr) => {
                        const renderListaItens = (lista) => `
                          <ul class="cc-ref-lista">
                            ${(lista || [])
                              .map(
                                (it) =>
                                  `<li class="cc-ref-item"><strong>${escapeHtml(it.titulo)}:</strong> ${it.componentes ? `<span class="cc-grimorio-comp">(Comp.: ${escapeHtml(it.componentes)})</span> ` : ""}${escapeHtml(it.descricao)}</li>`
                              )
                              .join("")}
                          </ul>
                        `;
                        const corpoGrupo =
                          Array.isArray(gr.subgrupos) && gr.subgrupos.length
                            ? gr.subgrupos
                                .map(
                                  (sg, idxSg) => `
                                  ${idxSg > 0 ? `<hr class="cc-grimorio-classe-divisoria">` : ""}
                                  <div class="cc-grimorio-subgrupo">
                                    <div class="cc-grimorio-subgrupo-titulo">▸ ${escapeHtml(sg.titulo)}</div>
                                    ${renderListaItens(sg.itens)}
                                  </div>
                                `
                                )
                                .join("")
                            : renderListaItens(gr.itens);
                        return `
                        <div class="cc-grimorio-circulo">
                          <div class="cc-grimorio-circulo-titulo">◆ ${escapeHtml(gr.titulo)}</div>
                          ${corpoGrupo}
                        </div>
                      `;
                      })
                      .join("")}
                  </div>
                `;
              }
              return `
                <div class="cc-ref-secao">
                  <h4>${escapeHtml(sec.titulo)}</h4>
                  <ul class="cc-ref-lista">
                    ${(sec.itens || [])
                      .map(
                        (it) =>
                          `<li class="cc-ref-item"><strong>${escapeHtml(it.titulo)}:</strong> ${escapeHtml(it.descricao)}</li>`
                      )
                      .join("")}
                  </ul>
                </div>
              `;
            })
            .join("")}
        </div>`
      : "";

    const movAjustadoSub =
      cab.movimento_base_m && Number(cab.movimento_m) < Number(cab.movimento_base_m)
        ? `<small style="text-transform:none">(base ${escapeHtml(fmtMov(cab.movimento_base_m))} — ${escapeHtml(sc.categoria_nome)})</small>`
        : "";

    const nivelAtualNum = Number(cab.nivel) || 1;
    const podeAdotarApoio = (cab.modo_classe || "simples") === "simples" && nivelAtualNum < 24;
    const botaoSubirNivelHtml =
      nivelAtualNum < 24
        ? `<button type="button" id="btn-cc-subir-nivel" class="cc-btn cc-btn-primario">⬆️ Subir de Nível (${nivelAtualNum} → ${nivelAtualNum + 1})</button>`
        : `<button type="button" id="btn-cc-subir-nivel" class="cc-btn cc-btn-secundario" disabled>★ Nível Máximo (24º)</button>`;
    const botaoAdotarApoioHtml = podeAdotarApoio
      ? `<button type="button" id="btn-cc-abrir-adotar-apoio" class="cc-btn cc-btn-secundario">✨ Adotar Classe de Apoio (Nv. ${nivelAtualNum + 1})</button>`
      : "";
    const painelAdotarApoioHtml = podeAdotarApoio
      ? `<div id="cc-painel-adotar-apoio" class="cc-adotar-apoio-box nao-imprimir oculto">
          <div class="cc-adotar-apoio-topo">
            <strong>✨ Adotar Classe-e-Meia Tardia ao Subir para o ${nivelAtualNum + 1}º Nível</strong>
            <button type="button" id="btn-cc-cancelar-adotar-apoio" class="cc-btn cc-btn-secundario cc-btn-mini" aria-label="Fechar painel de adoção">✕</button>
          </div>
          <p class="cc-nota" style="margin: 4px 0 8px">
            O personagem mantém todo o histórico de PV e classe principal, adota uma <strong>Classe de Apoio no Nv. 0</strong> a partir do ${nivelAtualNum + 1}º nível (+1 nível de apoio a cada 2 níveis posteriores) e passa a somar +50% do XP da apoio apenas nos níveis novos.
          </p>
          <div class="cc-adotar-apoio-controles">
            <select id="cc-adotar-apoio-select" aria-label="Escolha a Classe de Apoio"></select>
            <button type="button" id="btn-cc-confirmar-adotar-apoio" class="cc-btn cc-btn-primario">✓ Subir p/ Nv. ${nivelAtualNum + 1} com Apoio</button>
          </div>
          <p id="cc-adotar-apoio-info" class="cc-nota" style="margin: 8px 0 0"></p>
        </div>`
      : "";

    let avancoBannerHtml = "";
    const av = ficha.ultimo_avanco_nivel;
    if (av && av.nivel_novo) {
      const novPvTxt = (av.entradas_pv_novas || []).map((p) => formatarEntradaPV(p)).join(" | ");
      const bpaTxt =
        av.bpa_novo > av.bpa_anterior
          ? `BpA: ${fmtMod(av.bpa_anterior)} → <strong>${fmtMod(av.bpa_novo)}</strong>`
          : `BpA: ${fmtMod(av.bpa_novo)}`;
      const adocaoTxt = av.adotou_classe_apoio
        ? `<div class="cc-avanco-linha">✨ <strong>Classe-e-Meia Tardia adotada:</strong> ½ ${escapeHtml(av.adotou_classe_apoio)} (Apoio Nv. 0 • desde Nv. ${av.nivel_entrada_apoio})</div>`
        : "";
      const apoioTxt =
        av.nivel_apoio_novo !== null &&
        av.nivel_apoio_novo !== undefined &&
        av.nivel_apoio_novo > (av.nivel_apoio_anterior ?? -1)
          ? ` • Apoio: Nv. ${av.nivel_apoio_anterior ?? 0} → <strong>Nv. ${av.nivel_apoio_novo}</strong>`
          : "";
      const habsTxt =
        Array.isArray(av.habilidades_novas) && av.habilidades_novas.length
          ? `<div class="cc-avanco-linha"><strong>Novas Habilidades:</strong> ${av.habilidades_novas.map((h) => escapeHtml(h)).join(" • ")}</div>`
          : "";
      const espNovosEnt = Object.entries(av.novos_espacos_magia || {}).sort((a, b) => Number(a[0]) - Number(b[0]));
      const magTxt = espNovosEnt.length
        ? `<div class="cc-avanco-linha"><strong>Novos Espaços de Magia:</strong> ${espNovosEnt
            .map(([c, q]) => `${c === "0" ? "Truques (N0)" : `${escapeHtml(c)}º Círculo`} (+${q})`)
            .join(", ")}</div>`
        : "";
      const epicosTxt =
        Array.isArray(av.bonus_atributos_epicos) && av.bonus_atributos_epicos.length
          ? `<div class="cc-avanco-linha">🌟 <strong>Bônus Épico de Classe:</strong> ${av.bonus_atributos_epicos
              .map((b) => `+1 ${escapeHtml(b.atributo_nome)} (${b.valor_anterior} → ${b.valor_novo})`)
              .join(", ")}</div>`
          : "";
      avancoBannerHtml = `
        <div id="cc-avanco-nivel-banner" class="cc-avanco-nivel-banner nao-imprimir" role="status">
          <div class="cc-avanco-topo">
            <strong>⬆️ Avanço de Nível: ${av.nivel_anterior}º → ${av.nivel_novo}º Nível</strong>
            <button type="button" id="btn-cc-fechar-avanco" class="cc-btn cc-btn-secundario cc-btn-mini" aria-label="Fechar resumo de avanço">✕</button>
          </div>
          ${adocaoTxt}
          <div class="cc-avanco-linha">
            <strong>+${av.pv_ganho} PV</strong> (${escapeHtml(novPvTxt)}) • ${bpaTxt}${apoioTxt}
          </div>
          ${epicosTxt}
          ${habsTxt}
          ${magTxt}
        </div>
      `;
    }

    container.innerHTML = `
      <div class="cc-ficha-toolbar nao-imprimir">
        <div>
          <strong>Ficha Pronta para Mesa e Exportação</strong>
          <div class="cc-nota">Método de atributos e estilo de HP no cabeçalho; PDF Oficial, Ficha Texto (PDF) e DOCX exportam com trava somente leitura contra edição.</div>
        </div>
        <div class="cc-ficha-export-acoes">
          ${botaoSubirNivelHtml}
          ${botaoAdotarApoioHtml}
          <button type="button" id="btn-cc-editar-passo" class="cc-btn cc-btn-secundario">✏️ Editar no Passo a Passo</button>
          <button type="button" id="btn-cc-export-pdf" class="cc-btn cc-btn-primario">📄 Baixar PDF Oficial</button>
          <button type="button" id="btn-cc-export-docx" class="cc-btn cc-btn-secundario">📝 Baixar DOCX</button>
          <button type="button" id="btn-cc-export-txt" class="cc-btn cc-btn-secundario">📃 Baixar Ficha Texto (PDF)</button>
          <button type="button" id="btn-cc-imprimir" class="cc-btn cc-btn-secundario">🖨 Imprimir</button>
        </div>
      </div>
      ${painelAdotarApoioHtml}
      ${avancoBannerHtml}

      <div class="cc-ficha-header">
        <div>
          <h2>${escapeHtml(cab.nome)}</h2>
          <div class="cc-nota">${escapeHtml(cab.titulos || "Aventureiro de Castles & Crusades")}${cab.jogador ? ` • Jogador: ${escapeHtml(cab.jogador)}` : ""}</div>
        </div>
        <div class="cc-ficha-selos">
          <span class="cc-metodo-pill">${escapeHtml(cab.rotulo_metodo)}</span>
          <span class="cc-metodo-pill cc-metodo-pill-hp">${escapeHtml(cab.rotulo_pv || "")}</span>
          ${cab.modo_classe && cab.modo_classe !== "simples" ? `<span class="cc-metodo-pill">${escapeHtml(cab.rotulo_modo_classe || cab.modo_classe)}${cab.nivel_apoio !== null && cab.nivel_apoio !== undefined ? ` • Apoio Nv. ${cab.nivel_apoio}${cab.modo_classe === "classe_e_meia_tardia" && cab.nivel_entrada_apoio ? ` (desde Nv. ${cab.nivel_entrada_apoio})` : ""}` : ""}</span>` : ""}
        </div>
      </div>

      <div class="cc-ficha-id-grid">
        <div class="cc-dado-cell"><small>Raça</small><strong>${escapeHtml(racaTxt)}</strong></div>
        <div class="cc-dado-cell"><small>Classe &amp; Nível</small><strong>${escapeHtml(cab.classe_nome)} — Nv. ${escapeHtml(formatarNivelCabecalho(cab))}</strong></div>
        <div class="cc-dado-cell"><small>Disposição</small><strong>${escapeHtml(cab.disposicao_nome)}</strong></div>
        <div class="cc-dado-cell"><small>Movimento</small><strong>${escapeHtml(fmtMov(cab.movimento_m))}</strong>${movAjustadoSub}</div>
        <div class="cc-dado-cell"><small>Exp / Próx. Nível</small><strong>${cab.exp} / ${escapeHtml(String(proxExp))}</strong></div>
        <div class="cc-dado-cell"><small>Idiomas</small><strong>${escapeHtml((cab.idiomas || []).join(", "))}</strong></div>
      </div>

      ${
        cab.conceito
          ? `<div class="cc-ficha-conceito-box">
              <div class="cc-ficha-conceito-topo">
                <strong>Papel na Mesa &amp; Conceito — ${escapeHtml(cab.conceito.nome || "")}</strong>
              </div>
              <p class="cc-nota" style="margin: 4px 0 6px">${escapeHtml(cab.conceito.descricao || "")}</p>
              <div class="cc-conceito-meta">
                ${Array.isArray(cab.conceito.atributos_destaque) && cab.conceito.atributos_destaque.length ? `<div><strong>Atributos priorizados:</strong> ${escapeHtml(cab.conceito.atributos_destaque.join(", "))}</div>` : ""}
                ${cab.conceito.equipamentos_resumo ? `<div><strong>Equipamentos base:</strong> ${escapeHtml(cab.conceito.equipamentos_resumo)}</div>` : ""}
                ${cab.conceito.foco ? `<div><strong>Foco:</strong> ${escapeHtml(cab.conceito.foco)}</div>` : ""}
              </div>
            </div>`
          : ""
      }

      <div class="cc-ficha-colunas">
        <div>
          <div class="cc-secao-box">
            <h3>Atributos &amp; Sistema SIEGE</h3>
            ${attrHtml}
          </div>

          <div class="cc-secao-box">
            <h3>Equipamentos &amp; Moedas</h3>
            <p class="cc-nota" style="margin-bottom: 8px">
              <strong>Sobrecarga:</strong> SB ${sc.sb_total} / CS ${sc.categoria_sobrecarga_cs} (<strong>${escapeHtml(sc.categoria_nome)}</strong>)${mitigacaoTxt} — ${escapeHtml(sc.efeito)}
            </p>
            ${recsFichaHtml}
            ${itensHtml}
            <p style="margin: 10px 0 0; font-size: 0.86rem">
              <strong>Moedas:</strong> ${moedas.ouro} po • ${moedas.prata} pp • ${moedas.cobre} pc
            </p>
          </div>
        </div>

        <div>
          <div class="cc-secao-box">
            <h3>Combate, CA &amp; Pontos de Vida</h3>
            <div class="cc-ficha-id-grid" style="margin-bottom: 10px">
              <div class="cc-dado-cell">
                <small>Classe de Armadura (CA)</small>
                <strong>${ca.total}</strong>
                <small style="text-transform:none">(10 + Arm ${ca.armadura} + Esc ${ca.escudo} ${Number(ca.mod_destreza) < 0 ? `- ${Math.abs(Number(ca.mod_destreza))}` : `+ ${Number(ca.mod_destreza)}`} (DES)${Number(ca.bonus_lutador || 0) > 0 ? ` + ${Number(ca.bonus_lutador)} Lutador` : ""})</small>
              </div>
              <div class="cc-dado-cell">
                <small>Pontos de Vida (PV)</small>
                <strong>${pv.total} (${escapeHtml(pv.dado_vida)})</strong>
              </div>
              <div class="cc-dado-cell">
                <small>Bônus para Acertar (BpA)</small>
                <strong>${fmtMod(comb.bpa)}</strong>
              </div>
            </div>
            <div class="cc-pv-registro-box">
              <div class="cc-pv-registro-topo">
                <strong>Registro de HP (PV por Nível — ${escapeHtml(pv.dado_vida)})</strong>
                <span>Total: <strong>${pv.total} PV</strong></span>
              </div>
              <div class="cc-pv-registro-lista">${pvPorNivelHtml}</div>
            </div>
            <p class="cc-nota" style="margin-bottom: 8px">
              <strong>Armadura:</strong> ${escapeHtml(ca.armadura_nome)} |
              <strong>Escudo:</strong> ${escapeHtml(ca.escudo_nome)} |
              <strong>Elmo:</strong> ${escapeHtml(ca.elmo_nome)}
            </p>
            ${ataquesHtml}
          </div>

          <div class="cc-secao-box">
            <h3>Habilidades da Raça</h3>
            ${habRacaHtml}
          </div>

          <div class="cc-secao-box">
            <h3>Habilidades da Classe</h3>
            ${habClasseHtml}
          </div>

          ${magiasHtml}

          ${
            notas.anotacoes || (notas.itens_magicos && notas.itens_magicos.length) || (notas.pocoes && notas.pocoes.length)
              ? `<div class="cc-secao-box">
                  <h3>Itens Mágicos, Poções &amp; Anotações</h3>
                  ${notas.itens_magicos?.length ? `<p class="cc-nota"><strong>Itens Mágicos:</strong> ${escapeHtml(notas.itens_magicos.join(", "))}</p>` : ""}
                  ${notas.pocoes?.length ? `<p class="cc-nota"><strong>Poções:</strong> ${escapeHtml(notas.pocoes.join(", "))}</p>` : ""}
                  ${notas.anotacoes ? `<p class="cc-nota"><strong>Anotações:</strong> ${escapeHtml(notas.anotacoes)}</p>` : ""}
                </div>`
              : ""
          }
        </div>
      </div>

      ${referenciaHtml}
      ${avisosHtml}
    `;

    container.classList.remove("oculto");
  }

  window.CCApp.renderizarFichaCC = renderizarFichaCC;
})();
