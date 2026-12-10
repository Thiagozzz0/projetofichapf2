(() => {
  "use strict";

  const { estado, escapeHtml, atributosUI } = window.CCApp;

  function _espacosPorClasseCliente(cls, nivelEfetivo) {
    if (!cls || !cls.conjurador || !cls.conjuracao) return {};
    if (nivelEfetivo <= 0) {
      return { 0: { base: 2, bonus: 0, total: 2 } };
    }

    const conj = cls.conjuracao;
    const tabela = conj.feiticos_diarios || {};
    let chaveNv = String(nivelEfetivo);
    if (!tabela[chaveNv]) {
      const disp = Object.keys(tabela)
        .map(Number)
        .filter((n) => n <= nivelEfetivo)
        .sort((a, b) => a - b);
      chaveNv = disp.length ? String(disp[disp.length - 1]) : Object.keys(tabela)[0];
    }

    const baseCirc = tabela[chaveNv] || {};
    const attrConj = conj.atributo_conjuracao || cls.atributo_principal;
    const modsRaciais = atributosUI.obterAjustesRaciaisAtuais();
    const bonusEpicos = atributosUI.obterBonusEpicosAtributosCliente?.() || {};
    const valorAttr =
      (Number(estado.valoresBase[attrConj]) || 10) +
      Number(modsRaciais[attrConj] || 0) +
      Number(bonusEpicos[attrConj] || 0);

    const bonusMap = {};
    (conj.feiticos_bonus_por_atributo || []).forEach((r) => {
      const circStr = String(r.circulo);
      if (valorAttr >= r.min && (baseCirc[circStr] || 0) > 0) {
        bonusMap[circStr] = (bonusMap[circStr] || 0) + Number(r.quantidade || 0);
      }
    });

    const resultado = {};
    Object.entries(baseCirc).forEach(([c, q]) => {
      const baseQ = Number(q || 0);
      if (baseQ > 0) {
        resultado[c] = { base: baseQ, bonus: bonusMap[c] || 0, total: baseQ + (bonusMap[c] || 0) };
      }
    });
    return resultado;
  }

  function _obterConjuradorasAtuais() {
    const lista = window.CCApp.obterClassesAtuais?.() || [];
    const nvBase = Number(estado.nivel) || 1;
    const nvEntrada = Number(estado.nivel_entrada_apoio) || nvBase;
    return lista
      .map((cls, idx) => {
        let nvEfetivo = nvBase;
        if (idx === 1) {
          if (estado.modo_classe === "classe_e_meia") {
            nvEfetivo = Math.floor(nvBase / 2);
          } else if (estado.modo_classe === "classe_e_meia_tardia") {
            nvEfetivo = nvBase <= nvEntrada ? 0 : Math.floor((nvBase - nvEntrada + 1) / 2);
          }
        }
        return { cls, nvEfetivo };
      })
      .filter((x) => x.cls && x.cls.conjurador);
  }

  function calcularEspacosConjuracaoCliente() {
    const conjuradoras = _obterConjuradorasAtuais();
    if (!conjuradoras.length) return {};

    const consolidado = {};
    conjuradoras.forEach(({ cls, nvEfetivo }) => {
      const esp = _espacosPorClasseCliente(cls, nvEfetivo);
      Object.entries(esp).forEach(([c, info]) => {
        if (!consolidado[c]) consolidado[c] = { base: 0, bonus: 0, total: 0 };
        consolidado[c].base += info.base;
        consolidado[c].bonus += info.bonus;
        consolidado[c].total += info.total;
      });
    });
    return consolidado;
  }

  function renderizarEtapaMagias() {
    const card = document.getElementById("cc-etapa-magias");
    const boxLista = document.getElementById("cc-magias-selecao");
    const conjuradoras = _obterConjuradorasAtuais();
    if (!card || !boxLista) return;

    const podeConjurarOuAleatorio = estado.classe_id === "aleatorio" || conjuradoras.length > 0;
    if (!podeConjurarOuAleatorio) {
      card.classList.add("oculto");
      window.CCApp.atualizarResumosEtapas?.();
      return;
    }

    card.classList.remove("oculto");
    const isManual = estado.modo_feiticos === "manual" && conjuradoras.length > 0;
    boxLista.classList.toggle("oculto", !isManual);

    if (isManual) {
      const espacos = calcularEspacosConjuracaoCliente();
      const listas = estado.opcoes?.listas_magias || {};
      const circs = Object.keys(espacos).sort((a, b) => Number(a) - Number(b));
      const multiConj = conjuradoras.length > 1;

      boxLista.innerHTML = `<div class="cc-circulos-grid">${circs
        .map((c) => {
          const info = espacos[c];
          if (multiConj) {
            if (!estado.feiticos_por_classe || typeof estado.feiticos_por_classe !== "object") {
              estado.feiticos_por_classe = {};
            }
            const secoesHtml = [];
            let totalSelecionadosCirc = 0;
            conjuradoras.forEach(({ cls, nvEfetivo }) => {
              const espCls = _espacosPorClasseCliente(cls, nvEfetivo);
              const infoCls = espCls[c];
              if (!infoCls) return;
              const listaCls = (listas[cls.id] || {})[c] || [];
              const selsCls = (estado.feiticos_por_classe[cls.id]?.[c] || []).filter((id) =>
                listaCls.some((f) => f.id === id)
              );
              if (!estado.feiticos_por_classe[cls.id]) estado.feiticos_por_classe[cls.id] = {};
              estado.feiticos_por_classe[cls.id][c] = selsCls;
              totalSelecionadosCirc += selsCls.length;
              secoesHtml.push(`
                <div style="margin-top:6px">
                  <div class="cc-nota" style="margin:0 0 4px; font-weight:700">${escapeHtml(cls.nome)} (${selsCls.length}/${infoCls.total})</div>
                  ${listaCls
                    .map((f) => {
                      const checked = selsCls.includes(f.id) ? "checked" : "";
                      return `
                        <label class="cc-catalogo-item" style="cursor:pointer">
                          <span><input type="checkbox" data-feitico-classe="${escapeHtml(cls.id)}" data-feitico-circ="${escapeHtml(c)}" value="${escapeHtml(f.id)}" ${checked}> ${escapeHtml(f.nome)}${f.reversivel ? "*" : ""}</span>
                        </label>
                      `;
                    })
                    .join("")}
                </div>
              `);
            });
            return `
              <div class="cc-circulo-box">
                <h4><span>${c === "0" ? "Truques (Nível 0)" : `Nível ${escapeHtml(c)}`}</span><span>${totalSelecionadosCirc}/${info.total} espaços</span></h4>
                <div class="cc-catalogo-lista" style="max-height: 220px">
                  ${secoesHtml.join("")}
                </div>
              </div>
            `;
          }

          estado.feiticos_por_classe = {};
          const disp = [];
          const { cls, nvEfetivo } = conjuradoras[0];
          const espCls = _espacosPorClasseCliente(cls, nvEfetivo);
          if (espCls[c]) {
            ((listas[cls.id] || {})[c] || []).forEach((f) => {
              disp.push(f);
            });
          }
          const sels = estado.feiticos_escolhidos[c] || [];
          return `
            <div class="cc-circulo-box">
              <h4><span>${c === "0" ? "Truques (Nível 0)" : `Nível ${escapeHtml(c)}`}</span><span>${sels.length}/${info.total} espaços</span></h4>
              <div class="cc-catalogo-lista" style="max-height: 170px">
                ${disp
                  .map((f) => {
                    const checked = sels.includes(f.id) ? "checked" : "";
                    return `
                      <label class="cc-catalogo-item" style="cursor:pointer">
                        <span><input type="checkbox" data-feitico-circ="${escapeHtml(c)}" value="${escapeHtml(f.id)}" ${checked}> ${escapeHtml(f.nome)}${f.reversivel ? "*" : ""}</span>
                      </label>
                    `;
                  })
                  .join("")}
              </div>
            </div>
          `;
        })
        .join("")}</div>`;

      boxLista.querySelectorAll("[data-feitico-circ]").forEach((chk) => {
        chk.addEventListener("change", () => {
          const c = chk.getAttribute("data-feitico-circ");
          const clsId = chk.getAttribute("data-feitico-classe");
          const fid = chk.value;
          if (multiConj && clsId) {
            const par = conjuradoras.find((x) => x.cls.id === clsId);
            const espCls = par ? _espacosPorClasseCliente(par.cls, par.nvEfetivo) : {};
            const limCls = espCls[c]?.total || 0;
            if (!estado.feiticos_por_classe) estado.feiticos_por_classe = {};
            if (!estado.feiticos_por_classe[clsId]) estado.feiticos_por_classe[clsId] = {};
            const arrCls = estado.feiticos_por_classe[clsId][c] ? [...estado.feiticos_por_classe[clsId][c]] : [];
            if (chk.checked) {
              if (arrCls.length >= limCls) {
                chk.checked = false;
                return;
              }
              if (!arrCls.includes(fid)) arrCls.push(fid);
            } else {
              const idx = arrCls.indexOf(fid);
              if (idx >= 0) arrCls.splice(idx, 1);
            }
            estado.feiticos_por_classe[clsId][c] = arrCls;
            // Reconstrói lista consolidada por círculo (mantendo duplicidade intencional entre classes)
            const consolidado = [];
            conjuradoras.forEach(({ cls }) => {
              (estado.feiticos_por_classe[cls.id]?.[c] || []).forEach((idSel) => consolidado.push(idSel));
            });
            estado.feiticos_escolhidos[c] = consolidado;
            renderizarEtapaMagias();
            return;
          }

          const lim = espacos[c]?.total || 0;
          const arr = estado.feiticos_escolhidos[c] ? [...estado.feiticos_escolhidos[c]] : [];
          if (chk.checked) {
            if (arr.length >= lim) {
              chk.checked = false;
              return;
            }
            if (!arr.includes(fid)) arr.push(fid);
          } else {
            const idx = arr.indexOf(fid);
            if (idx >= 0) arr.splice(idx, 1);
          }
          estado.feiticos_escolhidos[c] = arr;
          renderizarEtapaMagias();
        });
      });
    }

    window.CCApp.atualizarResumosEtapas?.();
  }

  window.CCApp.magiasUI = {
    calcularEspacosConjuracaoCliente,
    renderizarEtapaMagias,
  };
})();
