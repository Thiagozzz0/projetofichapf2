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

  function esc(val) {
    return String(val ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function fmtMod(v) {
    const n = Number(v || 0);
    return n > 0 ? `+${n}` : String(n);
  }

  function fmtMov(m) {
    const f = Number(m || 0);
    return Number.isInteger(f) ? `${f} m` : `${f.toFixed(1).replace(".", ",")} m`;
  }

  async function baixarExportacao(formato, ficha) {
    const resp = await fetch(`/api/dnd35/exportar/${formato}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ficha }),
    });
    if (!resp.ok) {
      let msg = `Falha ao exportar (${resp.status})`;
      try {
        const err = await resp.json();
        if (err && err.erro) msg = err.erro;
      } catch {
        // mantém mensagem padrão
      }
      throw new Error(msg);
    }

    const disp = resp.headers.get("Content-Disposition") || "";
    const match = disp.match(/filename="([^"]+)"/);
    const filename = match ? match[1] : `ficha_dnd35.${formato}`;
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function renderizarFichaDnd35(container, ficha, opcoes, callbacks) {
    if (!container || !ficha) return;

    const cab = ficha.cabecalho;
    const attrs = ficha.atributos.atributos;
    const cls = ficha.classe;
    const comb = ficha.combate;
    const eq = comb.equipamento_carga;
    const carga = eq.carga;
    const resMap = cls.resistencias;
    const talentosMap = new Map((opcoes?.talentos || []).map((t) => [t.id, t]));
    const periciasMap = new Map((opcoes?.pericias || []).map((p) => [p.id, p]));
    const armasMap = new Map((opcoes?.armas || []).map((a) => [a.id, a]));
    const tracos = cls.tracos_raciais?.tracos_raciais || [];
    const idiomas = [...(cls.tracos_raciais?.idiomas_basicos || ["Comum"])];
    const idiomasEscolhidos = cls.tracos_raciais?.idiomas_escolhidos || [];
    idiomasEscolhidos.forEach((idExtra) => {
      if (idExtra && !idiomas.includes(idExtra)) idiomas.push(idExtra);
    });
    const extrasInt = Number(cls.tracos_raciais?.idiomas_adicionais_qtd || 0);
    const extrasPer = Number(ficha.pericias?.pericias?.falar_idioma?.graduacao_efetiva || 0);
    const restInt = Math.max(0, extrasInt - idiomasEscolhidos.length);
    const restPer = Math.max(0, extrasPer - Math.max(0, idiomasEscolhidos.length - extrasInt));
    if (restInt > 0) idiomas.push(`+${restInt} adicional(is) por INT`);
    if (restPer > 0) idiomas.push(`+${restPer} por Falar Idioma`);

    let falhaEfetiva = 0;
    let falhaNota = "";
    if (!ficha.magia?.conjura) {
      falhaNota = Number(eq.falha_magia_arcana_pct || 0) > 0 ? " (não conjurador)" : "";
    } else if (String(ficha.magia.tipo || "").toLowerCase() !== "arcana") {
      falhaNota = Number(eq.falha_magia_arcana_pct || 0) > 0 ? " (conjuração divina)" : "";
    } else {
      falhaEfetiva = Number(ficha.magia.falha_magia_arcana_pct || 0);
      if (falhaEfetiva === 0 && Number(eq.falha_magia_arcana_pct || 0) > 0) {
        falhaNota = " (isento: Bardo em armadura leve)";
      }
    }
    const todasPericias = Object.values(ficha.pericias.pericias || {}).sort((a, b) =>
      String(a.nome).localeCompare(String(b.nome), "pt-BR")
    );

    const atrHtml = ORDEM_ATRIBUTOS.map(([id, sigla, nome]) => {
      const a = attrs[id];
      return `
        <div class="dnd35-ficha-atr-box">
          <span class="sigla" title="${esc(nome)}">${esc(sigla)}</span>
          <span class="mod">${esc(fmtMod(a.modificador))}</span>
          <span class="valor">Valor ${esc(a.total)}</span>
        </div>`;
    }).join("");

    const ataquesHtml = (comb.ataques || []).length
      ? `<div class="dnd35-table-wrap"><table class="dnd35-table">
          <thead><tr><th>Arma</th><th>Ataque</th><th>Dano</th><th>Decisivo</th><th>Alcance</th></tr></thead>
          <tbody>
            ${comb.ataques
              .map((a) => {
                const condsAtq = (a.calculo_ataque?.condicionais || [])
                  .map((c) => `${fmtMod(c.valor)} ${c.condicao}`)
                  .filter(Boolean);
                const condHtml = condsAtq.length
                  ? ` <small class="dnd35-hint">(${esc(condsAtq.join("; "))})</small>`
                  : "";
                const arrTxt =
                  a.bonus_ataque_arremesso !== null && typeof a.bonus_ataque_arremesso !== "undefined"
                    ? ` <small class="dnd35-hint">(Arremesso: ${esc(fmtMod(a.bonus_ataque_arremesso))})</small>`
                    : "";
                const alcTxt =
                  a.bonus_ataque_arremesso !== null && typeof a.bonus_ataque_arremesso !== "undefined" && a.incremento_distancia_m
                    ? `C.a.C. / ${esc(a.incremento_distancia_m)} m`
                    : a.incremento_distancia_m
                      ? `${esc(a.incremento_distancia_m)} m`
                      : "Corpo a corpo";
                return `<tr>
                  <td><strong>${esc(a.nome)}</strong>${a.proficiente === false ? ` <small>(Sem proficiência)</small>` : ""}</td>
                  <td>${esc(fmtMod(a.bonus_ataque))}${arrTxt}${condHtml}</td>
                  <td>${esc(a.dano_texto)}</td>
                  <td>${esc(a.decisivo)}</td>
                  <td>${alcTxt}</td>
                </tr>`;
              })
              .join("")}
          </tbody>
        </table></div>`
      : `<p class="dnd35-hint">Nenhuma arma equipada.</p>`;

    const espTalentos = ficha.talentos.talentos_especializacoes || {};
    const idxEspTal = {};
    const talentosHtml = (ficha.talentos.talentos_finais || [])
      .map((tid) => {
        const t = talentosMap.get(tid);
        const nome = t ? t.nome : tid;
        const idx = idxEspTal[tid] || 0;
        idxEspTal[tid] = idx + 1;
        const alvos = Array.isArray(espTalentos[tid]) ? espTalentos[tid] : [];
        const alvoId = alvos[idx];
        let alvoNome = "";
        if (alvoId) {
          if (tid === "foco_em_pericia") alvoNome = periciasMap.get(alvoId)?.nome || alvoId;
          else if (tid === "foco_em_arma" || tid === "especializacao_em_arma") {
            alvoNome = alvoId === "ataque_desarmado" ? "Ataque Desarmado" : armasMap.get(alvoId)?.nome || alvoId;
          } else alvoNome = alvoId;
        }
        const titulo = alvoNome ? `${nome} (${alvoNome})` : nome;
        const res = t?.resumo ? ` — ${t.resumo}` : "";
        return `<li><strong>${esc(titulo)}</strong>${esc(res)}</li>`;
      })
      .join("");

    const habsClasse = cls.habilidades_classe || cls.habilidades_nivel_1 || [];
    const tracosHtml = [
      ...tracos.map((tr) => `<li><strong>[Raça] ${esc(tr.nome)}:</strong> ${esc(tr.descricao)}</li>`),
      ...habsClasse.map((h) => {
        const nivTag = Number(h.nivel_aquisicao || 1) > 1 ? ` (Nv. ${esc(h.nivel_aquisicao)})` : "";
        return `<li><strong>[Classe] ${esc(h.nome)}${nivTag}:</strong> ${esc(h.descricao)}</li>`;
      }),
    ].join("");

    let magiaHtml = `<p class="dnd35-hint">${esc(ficha.magia?.motivo || "Sem conjuração neste nível.")}</p>`;
    if (ficha.magia?.conjura) {
      const mag = ficha.magia;
      const domTxt = (mag.dominios || []).length
        ? `<p><strong>Domínios:</strong> ${mag.dominios
            .map((d) => {
              const porCirc = d.magias_por_circulo || {};
              const magsDom = Object.entries(porCirc)
                .filter(([c]) => mag.espacos_por_circulo?.[c] && !mag.espacos_por_circulo[c].bloqueado_por_atributo)
                .map(([c, m]) => `${c}º: ${m.nome}`);
              const suf = magsDom.length ? magsDom.join("; ") : (d.magia_nivel_1?.nome || "—");
              return `${esc(d.nome)} (${esc(suf)})`;
            })
            .join(" | ")}</p>`
        : "";
      const linhasMag = Object.keys(mag.espacos_por_circulo || {})
        .sort((a, b) => Number(a) - Number(b))
        .map((cStr) => {
          const esp = mag.espacos_por_circulo[cStr];
          if (esp.bloqueado_por_atributo) {
            return `<tr><td>${esc(cStr)}º</td><td>Bloqueado</td><td>—</td><td>Requer atributo ≥ ${esc(esp.atributo_minimo)}</td></tr>`;
          }
          if (esp.sem_espacos_bonus) {
            const conh = mag.conhecidas_sugeridas?.[cStr] || [];
            const msg = conh.length
              ? `Conhecidas: ${conh.map((m) => esc(m.nome)).join(", ")}`
              : "Requer bônus de atributo";
            return `<tr><td><strong>${esc(cStr)}º</strong></td><td>0 (bônus)</td><td>CD ${esc(esp.cd)}</td><td>${msg}</td></tr>`;
          }
          const prep = mag.preparadas_sugeridas?.[cStr] || [];
          const conh = mag.conhecidas_sugeridas?.[cStr] || [];
          const ehPreparadaDivina = mag.estilo === "preparada" && mag.tipo === "divina";
          const lista = prep.length ? prep : !ehPreparadaDivina ? conh : [];
          const nomes = lista.length ? lista.map((m) => esc(m.nome)).join(", ") : "Lista completa da classe";
          const espTexto = esp.espacos_dominio
            ? `${Number(esp.espacos_base || 0) + Number(esp.espacos_bonus || 0)} + ${esp.espacos_dominio} dom.`
            : String(esp.espacos_total);
          return `<tr>
            <td><strong>${esc(cStr)}º</strong></td>
            <td>${esc(espTexto)}</td>
            <td>CD ${esc(esp.cd)}</td>
            <td>${nomes}</td>
          </tr>`;
        })
        .join("");

      magiaHtml = `
        <p class="dnd35-hint">
          Conjuração ${esc(mag.tipo)} (${esc(mag.estilo)}) • Atributo ${esc(mag.atributo_chave?.toUpperCase())} ${esc(mag.valor_atributo)} (${esc(fmtMod(mag.mod_atributo))}) • Falha Arcana: <strong>${esc(mag.falha_magia_arcana_pct)}%</strong>
        </p>
        ${domTxt}
        <div class="dnd35-table-wrap"><table class="dnd35-table">
          <thead><tr><th>Círculo</th><th>Espaços/Dia</th><th>CD</th><th>Magias</th></tr></thead>
          <tbody>${linhasMag}</tbody>
        </table></div>`;
    }

    const avisosHtml = (ficha.avisos || []).length
      ? `<div class="dnd35-avisos-box" role="alert">
          <strong>Avisos de Regras:</strong>
          <ul>
            ${ficha.avisos
              .map(
                (av) =>
                  `<li class="dnd35-aviso-item ${av.nivel === "critico" ? "is-critico" : ""}">${esc(av.mensagem)}</li>`
              )
              .join("")}
          </ul>
        </div>`
      : "";

    container.innerHTML = `
      <div class="dnd35-ficha-barra">
        <div class="dnd35-ficha-acoes">
          <button type="button" class="dnd35-btn-mini dnd35-btn-mini--destaque" data-export="pdf">📄 PDF Oficial</button>
          <button type="button" class="dnd35-btn-mini dnd35-btn-mini--ouro" data-export="docx">📘 DOCX</button>
          <button type="button" class="dnd35-btn-mini" data-export="txt">📝 TXT</button>
        </div>
        <div class="dnd35-ficha-acoes">
          <button type="button" id="btn-ficha-editar" class="dnd35-btn-mini">✏️ Editar no Montador</button>
          <button type="button" id="btn-ficha-fechar" class="dnd35-btn-mini">↺ Nova Ficha</button>
        </div>
      </div>

      <div class="dnd35-ficha-header">
        <div>
          <h3>${esc(cab.nome)}</h3>
          <p class="dnd35-ficha-sub">
            ${esc(cab.raca_nome)} (${esc(cab.tamanho)}) • ${esc(cab.classe_nome)} Nível ${esc(cab.nivel)} • Tendência ${esc(cab.tendencia)}${cab.deus ? ` • Deus: ${esc(cab.deus)}` : ""}
          </p>
          <p class="dnd35-ficha-metodo">
            Método de Atributos: ${esc(cab.metodo_atributos_nome || cab.metodo_atributos)} • Idiomas: ${esc(idiomas.join(", "))}
          </p>
        </div>
        <div class="dnd35-saldo-pill">Ouro Inicial: ${esc(cls.ouro_inicial.total_po)} PO</div>
      </div>

      ${avisosHtml}

      <div class="dnd35-ficha-atr-grid">${atrHtml}</div>

      <div class="dnd35-ficha-kpi-grid">
        <div class="dnd35-kpi">
          <span class="dnd35-kpi-titulo">Pontos de Vida</span>
          <span class="dnd35-kpi-valor">${esc(cls.pv.total)} PV</span>
          <span class="dnd35-kpi-det">${esc(cls.pv.rotulo_pv || `d${cls.pv.dado_vida_lados} cheio no 1º nível`)}${Number(cab.nivel || 1) > 1 && Array.isArray(cls.pv.por_nivel) ? ` (${cls.pv.por_nivel.map((x) => `Nv${x.nivel}:${x.pv}`).join(", ")})` : ""}</span>
        </div>
        <div class="dnd35-kpi">
          <span class="dnd35-kpi-titulo">Classe de Armadura</span>
          <span class="dnd35-kpi-valor">${esc(comb.ca.normal)}</span>
          <span class="dnd35-kpi-det">Toque ${esc(comb.ca.toque)} • Surpreso ${esc(comb.ca.surpreso)}</span>
        </div>
        <div class="dnd35-kpi">
          <span class="dnd35-kpi-titulo">Iniciativa / BBA / Agarrar</span>
          <span class="dnd35-kpi-valor">${esc(fmtMod(comb.iniciativa.total))} / ${esc(fmtMod(cls.bba))} / ${esc(fmtMod(comb.agarrar.total))}</span>
          <span class="dnd35-kpi-det">Deslocamento: ${esc(fmtMov(eq.deslocamento.deslocamento_efetivo_m))}</span>
        </div>
        <div class="dnd35-kpi">
          <span class="dnd35-kpi-titulo">Testes de Resistência</span>
          <span class="dnd35-kpi-valor">F ${esc(fmtMod(resMap.fortitude.total))} • R ${esc(fmtMod(resMap.reflexos.total))} • V ${esc(fmtMod(resMap.vontade.total))}</span>
          <span class="dnd35-kpi-det">Carga: ${esc(carga.peso_total_kg)} kg (${esc(carga.categoria)})</span>
        </div>
      </div>

      <div class="dnd35-ficha-secao">
        <h4>Ataques &amp; Equipamento</h4>
        <p class="dnd35-hint">
          Armadura: <strong>${esc(eq.armadura?.nome || "Nenhuma")}</strong> •
          Escudo: <strong>${esc(eq.escudo?.nome || "Nenhum")}</strong> •
          Penalidade efetiva: <strong>${esc(eq.penalidade_armadura_efetiva)}</strong> •
          Falha arcana: <strong>${esc(falhaEfetiva)}%</strong>${esc(falhaNota)}
        </p>
        ${ataquesHtml}
      </div>

      <div class="dnd35-ficha-secao">
        <div class="dnd35-subpainel-cab">
          <h4>Perícias (Gastos ${esc(ficha.pericias.validacao.pontos_gastos)} / ${esc(ficha.pericias.validacao.pontos_disponiveis)} pts)</h4>
          <label class="dnd35-check-item" style="padding:4px 10px; min-height:38px;">
            <input type="checkbox" id="chk-ficha-pericias-todas">
            <span class="dnd35-check-nome">Mostrar todas as 45 perícias</span>
          </label>
        </div>
        <div class="dnd35-table-wrap">
          <table class="dnd35-table">
            <thead><tr><th>Perícia</th><th>Classe/Cruz.</th><th>Grad.</th><th>Total</th></tr></thead>
            <tbody id="ficha-pericias-tbody"></tbody>
          </table>
        </div>
        ${(ficha.pericias.sinergias_habilidades_classe || []).length ? `<p class="dnd35-hint" style="margin-top:8px;"><strong>Sinergias em Habilidades de Classe:</strong> ${ficha.pericias.sinergias_habilidades_classe.map((s) => `+${s.bonus} (${s.fonte} → ${String(s.destino || "").replaceAll("_", " ")})`).join(" • ")}</p>` : ""}
      </div>

      <div class="dnd35-info-grid">
        <div class="dnd35-ficha-secao">
          <h4>Talentos</h4>
          <ul class="dnd35-lista-detalhes">${talentosHtml || "<li>Nenhum talento.</li>"}</ul>
        </div>
        <div class="dnd35-ficha-secao">
          <h4>Traços Raciais &amp; Habilidades</h4>
          <ul class="dnd35-lista-detalhes">${tracosHtml}</ul>
        </div>
      </div>

      <div class="dnd35-ficha-secao">
        <h4>Magias</h4>
        ${magiaHtml}
      </div>
    `;

    function preencherTabelaPericias(mostrarTodas) {
      const tbody = container.querySelector("#ficha-pericias-tbody");
      if (!tbody) return;
      const filtradas = mostrarTodas
        ? todasPericias
        : todasPericias.filter((p) => Number(p.graduacao || 0) > 0);
      if (!filtradas.length) {
        tbody.innerHTML = `<tr><td colspan="4" class="dnd35-hint">Nenhuma perícia com graduação alocada.</td></tr>`;
        return;
      }
      tbody.innerHTML = filtradas
        .map((p) => {
          let tot = p.total !== null && typeof p.total !== "undefined" ? fmtMod(p.total) : "N/T";
          if (p.id === "falar_idioma" || p.atributo_chave === null) {
            const qtd = Math.trunc(Number(p.graduacao || 0));
            tot = qtd > 0 ? `${qtd} idioma(s)` : "—";
          }
          const sinAtivos = (p.calculo?.ativos || []).filter((m) => m.tipo === "sinergia");
          const sinConds = (p.calculo?.condicionais || []).filter((m) => m.tipo === "sinergia");
          const sinTags = [...sinAtivos, ...sinConds].map((s) => `${fmtMod(s.valor)}${s.condicao ? ` ${s.condicao}` : ""}`);
          const sinHtml = sinTags.length ? ` <small class="dnd35-hint">(${esc(sinTags.join("; "))})</small>` : "";
          return `<tr>
            <td>${esc(p.nome)}</td>
            <td><span class="dnd35-tag-classe ${p.de_classe ? "dnd35-tag-classe--sim" : "dnd35-tag-classe--nao"}">${p.de_classe ? "Classe" : "Cruzada"}</span></td>
            <td>${esc(p.graduacao)}</td>
            <td><strong>${esc(tot)}</strong>${sinHtml}</td>
          </tr>`;
        })
        .join("");
    }

    preencherTabelaPericias(false);
    const chkTodas = container.querySelector("#chk-ficha-pericias-todas");
    if (chkTodas) {
      chkTodas.addEventListener("change", (ev) => {
        preencherTabelaPericias(Boolean(ev.target.checked));
      });
    }

    container.querySelectorAll("[data-export]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const formato = btn.getAttribute("data-export");
        const txtOrig = btn.textContent;
        btn.disabled = true;
        btn.textContent = "Gerando...";
        try {
          await baixarExportacao(formato, ficha);
          if (callbacks?.onStatus) callbacks.onStatus(`Exportação .${formato.toUpperCase()} gerada com sucesso.`);
        } catch (err) {
          if (callbacks?.onErro) callbacks.onErro(err.message);
        } finally {
          btn.disabled = false;
          btn.textContent = txtOrig;
        }
      });
    });

    const btnEditar = container.querySelector("#btn-ficha-editar");
    if (btnEditar && callbacks?.onEditar) {
      btnEditar.addEventListener("click", () => callbacks.onEditar(ficha));
    }

    const btnFechar = container.querySelector("#btn-ficha-fechar");
    if (btnFechar && callbacks?.onNova) {
      btnFechar.addEventListener("click", () => callbacks.onNova());
    }

    container.hidden = false;
    container.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  window.Dnd35RenderFicha = { renderizarFichaDnd35 };
})();
