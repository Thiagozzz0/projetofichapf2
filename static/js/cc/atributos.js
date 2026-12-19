(() => {
  "use strict";

  const {
    ORDEM_ATRIBUTOS,
    NOMES_ATRIBUTOS,
    SIGLAS_ATRIBUTOS,
    calcularModCC,
    fmtMod,
    escapeHtml,
    estado,
  } = window.CCApp;

  let atributoSelecionadoTroca = null;

  const METODOS_ROLAGEM_ALEATORIA = new Set([
    "old_school_3d6_ordem",
    "classico_3d6_livre",
    "heroico_4d6",
  ]);
  const promessasRolagem = {};

  function ehMetodoRolagemAleatoria(metodo) {
    return METODOS_ROLAGEM_ALEATORIA.has(metodo);
  }

  function metodoJaRolado(metodo) {
    return Boolean(estado.rolagensTravadas && estado.rolagensTravadas[metodo]);
  }

  function sincronizarRolagemTravadaAtual() {
    if (ehMetodoRolagemAleatoria(estado.metodo_geracao) && metodoJaRolado(estado.metodo_geracao)) {
      estado.rolagensTravadas[estado.metodo_geracao].valores = { ...estado.valoresBase };
      estado.rolagensTravadas[estado.metodo_geracao].rolagens = Array.isArray(estado.rolagens)
        ? [...estado.rolagens]
        : [];
    }
  }

  function obterAjustesRaciaisAtuais() {
    const racas = estado.opcoes?.racas || [];
    const raca = racas.find((r) => r.id === estado.raca_id);
    if (!raca) return {};
    const mods = { ...(raca.modificadores_atributos || {}) };
    if (raca.id === "meio_elfo" && raca.linhagens) {
      const lin = raca.linhagens[estado.linhagem_meio_elfo || "elfica"];
      if (lin && lin.modificadores_atributos) {
        Object.entries(lin.modificadores_atributos).forEach(([k, v]) => {
          mods[k] = (mods[k] || 0) + Number(v || 0);
        });
      }
    }
    return mods;
  }

  function obterPrimariosEfetivos() {
    const obrigatorios = window.CCApp.obterAtributosPrincipaisObrigatorios?.();
    const prims = [];
    if (Array.isArray(obrigatorios) && obrigatorios.length) {
      obrigatorios.forEach((p) => {
        if (p && !prims.includes(p)) prims.push(p);
      });
    } else {
      const classes = estado.opcoes?.classes || [];
      const cls = classes.find((c) => c.id === estado.classe_id);
      if (cls) prims.push(cls.atributo_principal);
    }
    (estado.primariosEscolhidos || []).forEach((p) => {
      if (!prims.includes(p)) prims.push(p);
    });
    return prims;
  }

  function obterBonusEpicosAtributosCliente() {
    const bonus = {
      forca: 0,
      destreza: 0,
      constituicao: 0,
      inteligencia: 0,
      sabedoria: 0,
      carisma: 0,
    };
    const nv = parseInt(estado.nivel, 10) || 1;
    const classesAtuais = window.CCApp.obterClassesAtuais?.() || [];
    const classesIds = classesAtuais.map((c) => c.id);
    const modo = estado.modo_classe || "simples";
    const ehMeia = modo === "classe_e_meia" || modo === "classe_e_meia_tardia";

    if (nv >= 15 && classesAtuais.length > 0) {
      const attr15 = estado.bonus_atributo_nv15 || classesAtuais[0].atributo_principal;
      if (attr15 && Object.prototype.hasOwnProperty.call(bonus, attr15)) {
        bonus[attr15] += 1;
      }
    }
    if (
      nv >= 19 &&
      classesIds.includes("combatente") &&
      !(ehMeia && classesIds.length >= 2 && classesIds[1] === "combatente")
    ) {
      const attr19 = estado.bonus_atributo_nv19_combatente === "destreza" ? "destreza" : "forca";
      bonus[attr19] += 1;
    }
    return bonus;
  }

  function atualizarResumoAtributos() {
    const resumo = document.getElementById("resumo-cc-atributos");
    const metodos = estado.opcoes?.metodos_atributos || [];
    const meta = metodos.find((m) => m.id === estado.metodo_geracao);
    const soma = ORDEM_ATRIBUTOS.reduce((acc, k) => acc + (Number(estado.valoresBase[k]) || 0), 0);
    if (resumo) {
      if (estado.metodo_geracao === "distribuido_62") {
        resumo.textContent = `${meta ? meta.rotulo_ficha : "62 pts"} (${soma}/62)`;
      } else {
        resumo.textContent = meta ? meta.rotulo_ficha : estado.metodo_geracao;
      }
    }
  }

  function renderizarPreviewOldSchool() {
    const montarTilesHtml = () =>
      ORDEM_ATRIBUTOS.map((attr, idx) => {
        const valor = Number(estado.valoresBase[attr]) || 10;
        const mod = fmtMod(calcularModCC(valor));
        const alto = valor >= 14 ? " cc-os-alto" : "";
        const rol = Array.isArray(estado.rolagens) ? estado.rolagens[idx] : null;
        const tituloDado =
          rol && Array.isArray(rol.dados)
            ? `${NOMES_ATRIBUTOS[attr]}: ${valor} (${mod}) — 3d6: [${rol.dados.join(", ")}]`
            : `${NOMES_ATRIBUTOS[attr]}: ${valor} (${mod})`;
        return `
          <div class="cc-os-tile${alto}" title="${escapeHtml(tituloDado)}">
            <span class="cc-os-sigla">${SIGLAS_ATRIBUTOS[attr]}</span>
            <strong class="cc-os-valor">${valor}</strong>
            <span class="cc-os-mod">${mod}</span>
          </div>
        `;
      }).join("");

    const tilesHtml = montarTilesHtml();

    // Etapa 1 (Montar Passo a Passo)
    const boxEtapa1 = document.getElementById("cc-etapa1-old-school-box");
    const gridEtapa1 = document.getElementById("cc-etapa1-old-school-grid");
    const sugEtapa1 = document.getElementById("cc-etapa1-old-school-sugestoes");
    const mostrarEtapa1 = estado.metodo_geracao === "old_school_3d6_ordem";
    if (boxEtapa1) boxEtapa1.classList.toggle("oculto", !mostrarEtapa1);
    if (mostrarEtapa1 && gridEtapa1) gridEtapa1.innerHTML = tilesHtml;
    if (sugEtapa1) {
      if (mostrarEtapa1) {
        const classes = estado.opcoes?.classes || [];
        const ranking =
          Array.isArray(estado.sugestoesClasses) && estado.sugestoesClasses.length
            ? estado.sugestoesClasses.slice(0, 4).map((s) => ({
                id: s.classe_id || s.id,
                nome: s.classe_nome || s.nome,
                sigla: s.sigla || SIGLAS_ATRIBUTOS[s.atributo_principal] || "",
                val: Number(s.valor ?? estado.valoresBase[s.atributo_principal] ?? 10),
              }))
            : [...classes]
                .map((c) => ({
                  id: c.id,
                  nome: c.nome,
                  sigla: SIGLAS_ATRIBUTOS[c.atributo_principal],
                  val: Number(estado.valoresBase[c.atributo_principal] || 10),
                }))
                .sort((a, b) => b.val - a.val || a.nome.localeCompare(b.nome))
                .slice(0, 4);

        sugEtapa1.innerHTML = ranking
          .map(
            (s) => `
            <button type="button" class="cc-btn cc-btn-secundario cc-btn-mini" data-aplicar-classe-etapa1="${escapeHtml(s.id)}">
              ${escapeHtml(s.nome)} (${s.sigla} ${s.val})
            </button>
          `
          )
          .join("");
        sugEtapa1.querySelectorAll("[data-aplicar-classe-etapa1]").forEach((btn) => {
          btn.addEventListener("click", () => {
            const cid = btn.getAttribute("data-aplicar-classe-etapa1");
            const selClasse = document.getElementById("cc-classe");
            if (selClasse && cid) {
              estado.classe_id = cid;
              selClasse.value = cid;
              selClasse.dispatchEvent(new Event("change"));
            }
          });
        });
      } else {
        sugEtapa1.innerHTML = "";
      }
    }

    // Gerador Rápido Procedural
    const selProcMetodo = document.getElementById("cc-proc-metodo");
    const boxProcOS = document.getElementById("cc-proc-box-old-school");
    const gridProcOS = document.getElementById("cc-proc-old-school-grid");
    const procGrid = document.getElementById("cc-proc-grid");
    const mostrarProcOS = selProcMetodo?.value === "old_school_3d6_ordem";
    if (boxProcOS) boxProcOS.classList.toggle("oculto", !mostrarProcOS);
    if (procGrid) procGrid.classList.toggle("cc-proc-grid-old-school", mostrarProcOS);
    if (mostrarProcOS && gridProcOS) gridProcOS.innerHTML = tilesHtml;

    const osTravado = metodoJaRolado("old_school_3d6_ordem");
    ["btn-cc-proc-rolar-3d6", "btn-cc-etapa1-rolar-3d6"].forEach((idBtn) => {
      const btn = document.getElementById(idBtn);
      if (!btn) return;
      if (osTravado) {
        btn.disabled = true;
        btn.textContent = "🔒 Rolagem Única";
        btn.title = "Atributos 3d6 em ordem já rolados nesta sessão. Para rolar novamente, saia em '← Sistemas' e inicie uma nova ficha.";
      } else {
        btn.disabled = false;
        btn.textContent = "🎲 Rolar 3d6";
        btn.title = "Rolar atributos 3d6 em ordem (1 única vez por ficha)";
      }
    });
  }

  function renderizarMetodosAtributos() {
    const container = document.getElementById("cc-metodos-grid");
    if (!container || !estado.opcoes) return;

    const metodos = estado.opcoes.metodos_atributos || [];
    container.innerHTML = metodos
      .map((m) => {
        const ativo = m.id === estado.metodo_geracao ? " ativo" : "";
        return `
          <button type="button" class="cc-metodo-card${ativo}" data-metodo-id="${escapeHtml(m.id)}">
            <strong>${escapeHtml(m.nome)}</strong>
            <span>${escapeHtml(m.descricao)}</span>
          </button>
        `;
      })
      .join("");

    container.querySelectorAll("[data-metodo-id]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const novo = btn.getAttribute("data-metodo-id");
        if (!novo || novo === estado.metodo_geracao) return;
        estado.metodo_geracao = novo;
        const selProcMetodo = document.getElementById("cc-proc-metodo");
        if (selProcMetodo && selProcMetodo.value !== "aleatorio") {
          selProcMetodo.value = novo;
        }
        atributoSelecionadoTroca = null;
        await rolarOuInicializarAtributos();
      });
    });

    renderizarPreviewOldSchool();
  }

  function renderizarGridAtributos(onMudancaValores) {
    const grid = document.getElementById("cc-atributos-grid");
    const infoBarra = document.getElementById("cc-attr-status-texto");
    const btnRolar = document.getElementById("btn-cc-rolar-atributos");
    const btnOtimizar = document.getElementById("btn-cc-otimizar-classe");
    const boxSug = document.getElementById("cc-sugestoes-old-school");
    const listaSug = document.getElementById("cc-sugestoes-lista");
    if (!grid) return;

    const isOldSchool = estado.metodo_geracao === "old_school_3d6_ordem";
    const isDistribuido = estado.metodo_geracao === "distribuido_62";
    const clsAtual = (estado.opcoes?.classes || []).find((c) => c.id === estado.classe_id) || null;

    if (btnRolar) {
      if (isDistribuido) {
        btnRolar.disabled = false;
        btnRolar.textContent = "↺ Resetar 62 pts";
        btnRolar.title = "Resetar distribuição de 62 pontos";
      } else if (metodoJaRolado(estado.metodo_geracao)) {
        btnRolar.disabled = true;
        btnRolar.textContent = "🔒 Rolagem Única";
        btnRolar.title = "Atributos já rolados nesta sessão. Para rolar novamente, saia em '← Sistemas' e inicie uma nova ficha.";
      } else {
        btnRolar.disabled = false;
        btnRolar.textContent = "🎲 Rolar Dados";
        btnRolar.title = "Rolar atributos (1 única vez por ficha)";
      }
    }
    if (btnOtimizar) {
      btnOtimizar.classList.toggle("oculto", isOldSchool || isDistribuido);
      btnOtimizar.disabled = !clsAtual;
      btnOtimizar.title = clsAtual
        ? `Alocar maiores valores para ${clsAtual.nome}`
        : "Selecione uma classe específica acima para otimizar automaticamente";
    }

    const soma = ORDEM_ATRIBUTOS.reduce((acc, k) => acc + (Number(estado.valoresBase[k]) || 0), 0);
    if (infoBarra) {
      if (isDistribuido) {
        const rest = 62 - soma;
        if (rest === 0) {
          infoBarra.innerHTML = `<strong style="color: var(--cc-ok)">62 / 62 pontos distribuídos corretamente!</strong>`;
        } else {
          const sinal = rest > 0 ? `Faltam ${rest}` : `Excedeu ${Math.abs(rest)}`;
          infoBarra.innerHTML = `<strong style="color: var(--cc-warn)">${sinal} ponto(s) — soma atual: ${soma}/62</strong>`;
        }
      } else if (isOldSchool) {
        infoBarra.textContent =
          "🎲 Modo Old School (3d6 em ordem): valores sorteados travados na ordem FOR → DES → CON → INT → SAB → CAR. Clique em 'Rolar Dados' para sortear novamente ou escolha uma classe sugerida abaixo.";
      } else if (atributoSelecionadoTroca) {
        const siglaSel = escapeHtml(SIGLAS_ATRIBUTOS[atributoSelecionadoTroca] || "");
        const valSel = escapeHtml(String(estado.valoresBase[atributoSelecionadoTroca] ?? ""));
        infoBarra.innerHTML = `⇄ Selecionado: <strong>${siglaSel} (${valSel})</strong>. Clique em "⇄ Trocar aqui" em outro atributo para permutar.`;
      } else {
        infoBarra.textContent =
          "🎲 Valores sorteados travados (não editáveis). Use '⇄ Trocar' em dois atributos para permutar os resultados, '⚡ Otimizar p/ Classe' ou '🎲 Rolar Dados' para sortear novamente.";
      }
    }

    const modsRaciais = obterAjustesRaciaisAtuais();
    const primarios = obterPrimariosEfetivos();

    grid.innerHTML = ORDEM_ATRIBUTOS.map((attr, idx) => {
      const base = Number(estado.valoresBase[attr]) || 10;
      const ajR = Number(modsRaciais[attr] || 0);
      const finalV = Math.max(1, base + ajR);
      const modF = calcularModCC(finalV);
      const isPrim = primarios.includes(attr);
      const rol = estado.rolagens?.[idx];
      const dadosTxt = rol
        ? `Dados: [${rol.dados.join(", ")}]${rol.descartado !== null && rol.descartado !== undefined ? ` (desc. ${rol.descartado})` : ""}`
        : "";
      const podeTrocar = !isOldSchool && !isDistribuido;
      const trocaAtiva = podeTrocar && atributoSelecionadoTroca === attr;
      const alvoTroca = podeTrocar && Boolean(atributoSelecionadoTroca) && !trocaAtiva;
      const classesBox = [
        "cc-attr-box",
        isPrim ? "primario" : "",
        trocaAtiva ? "em-troca" : "",
        alvoTroca ? "alvo-troca" : "",
      ]
        .filter(Boolean)
        .join(" ");

      const badgeTravadoTitle = isOldSchool
        ? "Valor sorteado travado em ordem fixa"
        : "Valor sorteado nos dados — use Trocar para permutar";

      const controleValorHtml = isDistribuido
        ? `<div class="cc-stepper">
            <button type="button" class="cc-btn cc-btn-secundario cc-stepper-btn" data-attr-step="${attr}:-1" aria-label="Diminuir ${escapeHtml(NOMES_ATRIBUTOS[attr])}">-</button>
            <input
              type="number"
              min="3"
              max="18"
              value="${base}"
              data-attr-input="${attr}"
              aria-label="${escapeHtml(NOMES_ATRIBUTOS[attr])} base"
            >
            <button type="button" class="cc-btn cc-btn-secundario cc-stepper-btn" data-attr-step="${attr}:1" aria-label="Aumentar ${escapeHtml(NOMES_ATRIBUTOS[attr])}">+</button>
          </div>`
        : `<span class="cc-attr-valor-travado" title="${badgeTravadoTitle}" aria-label="${escapeHtml(NOMES_ATRIBUTOS[attr])} base ${base}">${base}</span>`;

      const botaoTrocaHtml = podeTrocar
        ? `<button type="button" class="cc-btn cc-btn-secundario cc-btn-mini${trocaAtiva ? " cc-btn-troca-ativa" : alvoTroca ? " cc-btn-troca-alvo" : ""}" data-attr-troca="${attr}">${trocaAtiva ? "✕ Cancelar" : alvoTroca ? "⇄ Trocar aqui" : "⇄ Trocar"}</button>`
        : "";

      return `
        <div class="${classesBox}">
          <div class="cc-attr-topo">
            <span class="cc-attr-sigla" title="${escapeHtml(NOMES_ATRIBUTOS[attr])}">${SIGLAS_ATRIBUTOS[attr]}</span>
            <span class="cc-badge ${isPrim ? "cc-badge-primario" : "cc-badge-secundario"}">
              ${isPrim ? "Primário (CB 12)" : "Secundário (CB 18)"}
            </span>
          </div>
          <div class="cc-attr-controles">
            ${controleValorHtml}
            <span>→ <strong>${finalV}</strong> (${fmtMod(modF)})</span>
          </div>
          <div class="cc-attr-meta">
            <span>Raça: ${ajR === 0 ? "0" : fmtMod(ajR)}</span>
            ${botaoTrocaHtml}
          </div>
          ${dadosTxt ? `<small style="color: var(--cc-text-muted); font-size: 0.72rem">${escapeHtml(dadosTxt)}</small>` : ""}
        </div>
      `;
    }).join("");

    // Listeners exclusivos para distribuição manual de 62 pontos
    if (isDistribuido) {
      grid.querySelectorAll("[data-attr-input]").forEach((inp) => {
        inp.addEventListener("change", () => {
          const attr = inp.getAttribute("data-attr-input");
          let val = parseInt(inp.value, 10);
          if (Number.isNaN(val)) val = 10;
          val = Math.max(3, Math.min(18, val));
          estado.valoresBase[attr] = val;
          renderizarGridAtributos(onMudancaValores);
          if (onMudancaValores) onMudancaValores();
        });
      });

      grid.querySelectorAll("[data-attr-step]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const [attr, deltaStr] = (btn.getAttribute("data-attr-step") || "").split(":");
          const delta = parseInt(deltaStr, 10) || 0;
          if (!attr || !delta) return;
          const atual = Number(estado.valoresBase[attr]) || 10;
          const novo = Math.max(3, Math.min(18, atual + delta));
          if (novo === atual) return;
          estado.valoresBase[attr] = novo;
          renderizarGridAtributos(onMudancaValores);
          if (onMudancaValores) onMudancaValores();
        });
      });
    }

    // Listeners de troca (clássico / heróico)
    grid.querySelectorAll("[data-attr-troca]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const alvo = btn.getAttribute("data-attr-troca");
        if (!atributoSelecionadoTroca) {
          atributoSelecionadoTroca = alvo;
          renderizarGridAtributos(onMudancaValores);
        } else if (atributoSelecionadoTroca === alvo) {
          atributoSelecionadoTroca = null;
          renderizarGridAtributos(onMudancaValores);
        } else {
          const tmp = estado.valoresBase[atributoSelecionadoTroca];
          estado.valoresBase[atributoSelecionadoTroca] = estado.valoresBase[alvo];
          estado.valoresBase[alvo] = tmp;

          const idxA = ORDEM_ATRIBUTOS.indexOf(atributoSelecionadoTroca);
          const idxB = ORDEM_ATRIBUTOS.indexOf(alvo);
          if (
            Array.isArray(estado.rolagens) &&
            idxA >= 0 &&
            idxB >= 0 &&
            estado.rolagens[idxA] &&
            estado.rolagens[idxB]
          ) {
            const tmpRol = estado.rolagens[idxA];
            estado.rolagens[idxA] = estado.rolagens[idxB];
            estado.rolagens[idxB] = tmpRol;
          }

          atributoSelecionadoTroca = null;
          sincronizarRolagemTravadaAtual();
          renderizarGridAtributos(onMudancaValores);
          if (onMudancaValores) onMudancaValores();
        }
      });
    });

    // Sugestões de classes no modo Old School (ou com base nos valores sorteados)
    if (boxSug && listaSug) {
      const classes = estado.opcoes?.classes || [];
      const ranking = [...classes]
        .map((c) => ({
          id: c.id,
          nome: c.nome,
          attr: c.atributo_principal,
          sigla: SIGLAS_ATRIBUTOS[c.atributo_principal],
          val: Number(estado.valoresBase[c.atributo_principal] || 10),
        }))
        .sort((a, b) => b.val - a.val || a.nome.localeCompare(b.nome))
        .slice(0, 4);

      boxSug.classList.toggle("oculto", !isOldSchool);
      if (isOldSchool) {
        listaSug.innerHTML = ranking
          .map(
            (s) => `
            <button type="button" class="cc-btn cc-btn-secundario cc-btn-mini" data-aplicar-classe="${escapeHtml(s.id)}">
              ${escapeHtml(s.nome)} (${s.sigla} ${s.val})
            </button>
          `
          )
          .join("");
        listaSug.querySelectorAll("[data-aplicar-classe]").forEach((btn) => {
          btn.addEventListener("click", () => {
            const cid = btn.getAttribute("data-aplicar-classe");
            const selClasse = document.getElementById("cc-classe");
            if (selClasse && cid) {
              selClasse.value = cid;
              selClasse.dispatchEvent(new Event("change"));
            }
          });
        });
      }
    }

    atualizarResumoAtributos();
    renderizarPreviewOldSchool();
  }

  async function rolarOuInicializarAtributos(onDepois) {
    const metodoAlvo = estado.metodo_geracao;
    const isAleatorio = ehMetodoRolagemAleatoria(metodoAlvo);

    if (isAleatorio && promessasRolagem[metodoAlvo]) {
      await promessasRolagem[metodoAlvo];
    }

    if (isAleatorio && metodoJaRolado(metodoAlvo)) {
      const travado = estado.rolagensTravadas[metodoAlvo];
      if (estado.metodo_geracao === metodoAlvo) {
        estado.valoresBase = { ...travado.valores };
        estado.rolagens = [...(travado.rolagens || [])];
        estado.sugestoesClasses = [...(travado.sugestoes_classes || [])];
        atributoSelecionadoTroca = null;
        renderizarMetodosAtributos();
        renderizarGridAtributos(window.CCApp._onAtributosAlterados);
        if (window.CCApp._onAtributosAlterados) window.CCApp._onAtributosAlterados();
      }
      if (onDepois) onDepois(travado);
      return;
    }

    const executarFetch = async () => {
      const resp = await fetch("/api/cc/rolar-atributos", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ metodo: metodoAlvo }),
      });
      const dados = await resp.json();
      if (!resp.ok) throw new Error(dados.erro || "Falha ao rolar atributos.");

      if (isAleatorio) {
        estado.rolagensTravadas = estado.rolagensTravadas || {};
        estado.rolagensTravadas[metodoAlvo] = {
          valores: { ...dados.valores },
          rolagens: [...(dados.rolagens || [])],
          sugestoes_classes: [...(dados.sugestoes_classes || [])],
        };
      }
      return dados;
    };

    try {
      const p = executarFetch();
      if (isAleatorio) promessasRolagem[metodoAlvo] = p;
      const dados = await p;

      if (estado.metodo_geracao === metodoAlvo) {
        const fonte = isAleatorio && metodoJaRolado(metodoAlvo) ? estado.rolagensTravadas[metodoAlvo] : dados;
        estado.valoresBase = { ...fonte.valores };
        estado.rolagens = [...(fonte.rolagens || [])];
        estado.sugestoesClasses = [...(fonte.sugestoes_classes || [])];
        atributoSelecionadoTroca = null;

        renderizarMetodosAtributos();
        renderizarGridAtributos(window.CCApp._onAtributosAlterados);
        if (window.CCApp._onAtributosAlterados) window.CCApp._onAtributosAlterados();
      }
      if (onDepois) onDepois(dados);
    } catch (err) {
      console.error(err);
    } finally {
      if (isAleatorio) delete promessasRolagem[metodoAlvo];
    }
  }

  function otimizarValoresParaClasseAtual() {
    const classes = estado.opcoes?.classes || [];
    const cls = classes.find((c) => c.id === estado.classe_id);
    if (!cls) return;

    const obrs = window.CCApp.obterAtributosPrincipaisObrigatorios?.() || [cls.atributo_principal];
    const conceito = window.CCApp.obterConceitoClasseAtual?.();
    const paresOrdenados = ORDEM_ATRIBUTOS.map((a, idx) => ({
      valor: Number(estado.valoresBase[a]) || 10,
      rolagem: Array.isArray(estado.rolagens) ? estado.rolagens[idx] || null : null,
    })).sort((a, b) => b.valor - a.valor);

    let ordemDestino;
    if (conceito && Array.isArray(conceito.prioridade_atributos) && conceito.prioridade_atributos.length === ORDEM_ATRIBUTOS.length) {
      ordemDestino = [...conceito.prioridade_atributos];
    } else {
      const restantes = ORDEM_ATRIBUTOS.filter((a) => !obrs.includes(a));
      const ordemSec = ["constituicao", "destreza", "forca", "sabedoria", "inteligencia", "carisma"].filter(
        (a) => restantes.includes(a)
      );
      ordemDestino = [...obrs, ...ordemSec];
    }

    const novasRolagens = Array.isArray(estado.rolagens) && estado.rolagens.length === ORDEM_ATRIBUTOS.length
      ? new Array(ORDEM_ATRIBUTOS.length).fill(null)
      : null;

    ordemDestino.forEach((attr, pos) => {
      const item = paresOrdenados[pos];
      if (!item) return;
      estado.valoresBase[attr] = item.valor;
      if (novasRolagens) {
        const idxDestino = ORDEM_ATRIBUTOS.indexOf(attr);
        if (idxDestino >= 0) novasRolagens[idxDestino] = item.rolagem;
      }
    });
    if (novasRolagens) {
      estado.rolagens = novasRolagens;
    }

    atributoSelecionadoTroca = null;
    sincronizarRolagemTravadaAtual();
    renderizarGridAtributos(window.CCApp._onAtributosAlterados);
    if (window.CCApp._onAtributosAlterados) window.CCApp._onAtributosAlterados();
  }

  window.CCApp.atributosUI = {
    ehMetodoRolagemAleatoria,
    metodoJaRolado,
    obterAjustesRaciaisAtuais,
    obterPrimariosEfetivos,
    obterBonusEpicosAtributosCliente,
    renderizarMetodosAtributos,
    renderizarGridAtributos,
    renderizarPreviewOldSchool,
    rolarOuInicializarAtributos,
    otimizarValoresParaClasseAtual,
  };
})();
