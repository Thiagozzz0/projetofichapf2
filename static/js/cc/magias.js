(() => {
  "use strict";

  const { estado, escapeHtml, atributosUI } = window.CCApp;

  function calcularEspacosConjuracaoCliente() {
    const cls = window.CCApp.obterClasseAtual?.() || null;
    if (!cls || !cls.conjurador || !cls.conjuracao) return {};

    const conj = cls.conjuracao;
    const tabela = conj.feiticos_diarios || {};
    let chaveNv = String(estado.nivel);
    if (!tabela[chaveNv]) {
      const disp = Object.keys(tabela)
        .map(Number)
        .filter((n) => n <= estado.nivel)
        .sort((a, b) => a - b);
      chaveNv = disp.length ? String(disp[disp.length - 1]) : Object.keys(tabela)[0];
    }

    const baseCirc = tabela[chaveNv] || {};
    const attrConj = conj.atributo_conjuracao || cls.atributo_principal;
    const modsRaciais = atributosUI.obterAjustesRaciaisAtuais();
    const valorAttr = (Number(estado.valoresBase[attrConj]) || 10) + Number(modsRaciais[attrConj] || 0);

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

  function renderizarEtapaMagias() {
    const card = document.getElementById("cc-etapa-magias");
    const boxLista = document.getElementById("cc-magias-selecao");
    const cls = window.CCApp.obterClasseAtual?.() || null;
    if (!card || !boxLista) return;

    const podeConjurarOuAleatorio = estado.classe_id === "aleatorio" || (cls && cls.conjurador);
    if (!podeConjurarOuAleatorio) {
      card.classList.add("oculto");
      window.CCApp.atualizarResumosEtapas?.();
      return;
    }

    card.classList.remove("oculto");
    const isManual = estado.modo_feiticos === "manual" && cls && cls.conjurador;
    boxLista.classList.toggle("oculto", !isManual);

    if (isManual) {
      const espacos = calcularEspacosConjuracaoCliente();
      const listaClasse = estado.opcoes?.listas_magias?.[cls.id] || {};
      const circs = Object.keys(espacos).sort((a, b) => Number(a) - Number(b));

      boxLista.innerHTML = `<div class="cc-circulos-grid">${circs
        .map((c) => {
          const info = espacos[c];
          const disp = listaClasse[c] || [];
          const sels = estado.feiticos_escolhidos[c] || [];
          return `
            <div class="cc-circulo-box">
              <h4><span>Nível ${escapeHtml(c)}</span><span>${sels.length}/${info.total} espaços</span></h4>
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
          const fid = chk.value;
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
