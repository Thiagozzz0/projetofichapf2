(() => {
  "use strict";

  const {
    ORDEM_ATRIBUTOS,
    NOMES_ATRIBUTOS,
    SIGLAS_ATRIBUTOS,
    escapeHtml,
    estado,
    atributosUI,
    equipamentosUI,
    magiasUI,
    exportacaoUI,
    renderizarFichaCC,
  } = window.CCApp;

  const {
    atualizarVisibilidadeModoEquipamentos,
    atualizarResumoEquipamentosAoVivo,
    renderizarEquipamentosUI,
    rolarOuroInicialLoja,
    limparComprasLoja,
  } = equipamentosUI;
  const { renderizarEtapaMagias } = magiasUI;
  const { exportarFormato } = exportacaoUI;

  function setupAcordeao() {
    if (window.matchMedia && window.matchMedia("(max-width: 640px)").matches) {
      ["cc-corpo-raca-classe"].forEach((id) => {
        document.getElementById(id)?.classList.add("oculto");
        const hdr = document.querySelector(`[data-cc-toggle="${id}"]`);
        if (hdr) hdr.setAttribute("aria-expanded", "false");
      });
    }
    document.querySelectorAll("[data-cc-toggle]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const alvoId = btn.getAttribute("data-cc-toggle");
        const corpo = document.getElementById(alvoId);
        if (!corpo) return;
        const aberto = !corpo.classList.contains("oculto");
        corpo.classList.toggle("oculto", aberto);
        btn.setAttribute("aria-expanded", String(!aberto));
      });
    });
  }

  function filtrarEntradasIdentidadePorClasse(chave, classeId) {
    const catalogo = estado.opcoes?.nomes_titulos?.[chave] || [];
    if (!catalogo.length) return [];
    const cid = String(classeId || "").trim().toLowerCase();
    const filtrados =
      cid && cid !== "aleatorio"
        ? catalogo
            .filter(
              (item) =>
                item &&
                item.texto &&
                Array.isArray(item.classes) &&
                item.classes.some((c) => String(c).trim().toLowerCase() === cid)
            )
            .map((item) => item.texto)
        : [];
    if (filtrados.length) return filtrados;
    return catalogo.map((item) => item?.texto).filter(Boolean);
  }

  function sortearSemRepetir(lista, atual) {
    if (!lista || !lista.length) return "";
    const atualNorm = String(atual || "").trim();
    const candidatas = lista.length > 1 ? lista.filter((x) => x !== atualNorm) : lista;
    const pool = candidatas.length ? candidatas : lista;
    return pool[Math.floor(Math.random() * pool.length)];
  }

  function sortearNomeParaClasse(classeId, atual = "") {
    const banco = estado.opcoes?.banco_nomes;
    const primeirosBanco = banco?.primeiros || [];
    const sobrenomesBanco = banco?.sobrenomes || [];
    const usarBanco = primeirosBanco.length > 0 && sobrenomesBanco.length > 0;
    const nomes = usarBanco ? primeirosBanco : filtrarEntradasIdentidadePorClasse("nomes", classeId);
    const sobrenomes = usarBanco ? sobrenomesBanco : filtrarEntradasIdentidadePorClasse("sobrenomes", classeId);
    if (!nomes.length && !sobrenomes.length) return "Aldric de Castelhano";
    const atualStr = String(atual || "").trim();
    const maxTentativas = usarBanco ? 8 : 6;
    for (let tentativa = 0; tentativa < maxTentativas; tentativa += 1) {
      const pNome = nomes.length ? nomes[Math.floor(Math.random() * nomes.length)] : "Aldric";
      let pSobre = sobrenomes.length ? sobrenomes[Math.floor(Math.random() * sobrenomes.length)] : "da Fronteira";
      if (usarBanco && sobrenomes.length > 1) {
        while (pSobre.toLowerCase() === pNome.toLowerCase()) {
          pSobre = sobrenomes[Math.floor(Math.random() * sobrenomes.length)];
        }
      }
      const completo = `${pNome} ${pSobre}`.trim();
      if (!atualStr || completo !== atualStr || (nomes.length <= 1 && sobrenomes.length <= 1)) {
        return completo;
      }
    }
    const pNome = sortearSemRepetir(nomes, "");
    let pSobre = sortearSemRepetir(sobrenomes, usarBanco ? pNome : "");
    if (usarBanco && sobrenomes.length > 1 && pSobre.toLowerCase() === pNome.toLowerCase()) {
      pSobre = sobrenomes.find((s) => s.toLowerCase() !== pNome.toLowerCase()) || pSobre;
    }
    return `${pNome || "Aldric"} ${pSobre || "da Fronteira"}`.trim();
  }

  function sortearAlcunha(atual = "") {
    const alcunhas = estado.opcoes?.banco_nomes?.alcunhas || [];
    if (!alcunhas.length) return "";
    return sortearSemRepetir(alcunhas, atual);
  }

  function sortearTituloParaClasse(classeId, atual = "") {
    const titulos = filtrarEntradasIdentidadePorClasse("titulos", classeId);
    if (!titulos.length) return "";
    return sortearSemRepetir(titulos, atual);
  }

  function aplicarIdentidadeAleatoriaParaClasse(classeId, { forcarNome = false, forcarTitulo = false } = {}) {
    const inputNome = document.getElementById("cc-nome");
    const inputTitulos = document.getElementById("cc-titulos");
    if (inputNome && (forcarNome || !estado.nomeEditadoManualmente)) {
      inputNome.value = sortearNomeParaClasse(classeId, forcarNome ? inputNome.value : "");
      if (forcarNome) estado.nomeEditadoManualmente = false;
    }
    if (inputTitulos && (forcarTitulo || !estado.tituloEditadoManualmente)) {
      inputTitulos.value = sortearTituloParaClasse(classeId, forcarTitulo ? inputTitulos.value : "");
      if (forcarTitulo) estado.tituloEditadoManualmente = false;
    }
  }

  function obterClasseAtual() {
    return (estado.opcoes?.classes || []).find((c) => c.id === estado.classe_id) || null;
  }

  function obterRacaAtual() {
    return (estado.opcoes?.racas || []).find((r) => r.id === estado.raca_id) || null;
  }

  function obterClassesAtuais() {
    if (estado.classe_id === "aleatorio" || !estado.opcoes) return [];
    const classes = estado.opcoes.classes || [];
    const principal = classes.find((c) => c.id === estado.classe_id);
    if (!principal) return [];
    if (estado.modo_classe === "multiclasse") {
      const secs = (estado.classes_secundarias_ids || [])
        .map((id) => classes.find((c) => c.id === id))
        .filter((c) => c && c.id !== principal.id);
      return [principal, ...secs];
    }
    if (estado.modo_classe === "classe_e_meia" || estado.modo_classe === "classe_e_meia_tardia") {
      const apoio = classes.find((c) => c.id === estado.classe_apoio_id && c.id !== principal.id);
      return apoio ? [principal, apoio] : [principal];
    }
    return [principal];
  }

  function obterAtributosPrincipaisObrigatorios() {
    const lista = obterClassesAtuais();
    if (!lista.length) return [];
    if (estado.modo_classe === "multiclasse") {
      const obrs = [];
      lista.forEach((c) => {
        if (c.atributo_principal && !obrs.includes(c.atributo_principal)) {
          obrs.push(c.atributo_principal);
        }
      });
      return obrs;
    }
    return lista[0].atributo_principal ? [lista[0].atributo_principal] : [];
  }

  function obterNomeClasseComposto() {
    const lista = obterClassesAtuais();
    if (!lista.length) return "Classe";
    if ((estado.modo_classe === "classe_e_meia" || estado.modo_classe === "classe_e_meia_tardia") && lista.length >= 2) {
      return `${lista[0].nome} / ½ ${lista[1].nome}`;
    }
    if (estado.modo_classe === "multiclasse" && lista.length >= 2) {
      return lista.map((c) => c.nome).join(" / ");
    }
    return lista[0].nome;
  }

  window.CCApp.obterClasseAtual = obterClasseAtual;
  window.CCApp.obterRacaAtual = obterRacaAtual;
  window.CCApp.obterClassesAtuais = obterClassesAtuais;
  window.CCApp.obterAtributosPrincipaisObrigatorios = obterAtributosPrincipaisObrigatorios;

  function atualizarResumosEtapas() {
    const raca = obterRacaAtual();
    const cls = obterClasseAtual();
    const classesAtuais = obterClassesAtuais();
    const resRC = document.getElementById("resumo-cc-raca-classe");
    if (resRC) {
      const rTxt = estado.raca_id === "aleatorio" ? "Raça Aleatória" : (raca ? raca.nome : "Raça");
      const cTxt = estado.classe_id === "aleatorio" ? "Classe Aleatória" : obterNomeClasseComposto();
      const nTxt =
        estado.nivel === "aleatorio"
          ? "Nv. 1–12"
          : estado.nivel === "aleatorio_24"
            ? "Nv. 1–24"
            : `Nv. ${estado.nivel}`;
      resRC.textContent = `${rTxt} • ${cTxt} ${nTxt}`;
    }

    const resPrim = document.getElementById("resumo-cc-primarios");
    if (resPrim) {
      const obrs = obterAtributosPrincipaisObrigatorios();
      if (!raca || !cls) {
        resPrim.textContent = "Automático (sorteio)";
      } else {
        const total = raca.total_atributos_primarios || 2;
        const siglas = obrs.map((a) => SIGLAS_ATRIBUTOS[a]).join(", ");
        const sufixoLivres = obrs.length < total ? " + livres" : " (fixos)";
        resPrim.textContent = `${total} Primários (${siglas}${sufixoLivres})`;
      }
    }

    const resEq = document.getElementById("resumo-cc-equipamentos");
    if (resEq) {
      if (estado.modo_equipamentos === "procedural") {
        resEq.textContent = "Procedural (kit classe)";
      } else if (estado.modo_equipamentos === "aleatorio") {
        resEq.textContent = "Aleatório (dentro do ouro)";
      } else {
        const qtd =
          (estado.armadura_id ? 1 : 0) +
          (estado.escudo_id ? 1 : 0) +
          (estado.elmo_id ? 1 : 0) +
          estado.armas_ids.length +
          estado.itens_ids.length;
        resEq.textContent = `${qtd} ite${qtd === 1 ? "m" : "ns"} manual`;
      }
    }

    const resMag = document.getElementById("resumo-cc-magias");
    if (resMag) {
      const temConjurador = classesAtuais.some((c) => c.conjurador);
      if (estado.classe_id === "aleatorio") {
        resMag.textContent = estado.modo_feiticos === "aleatorio" ? "Aleatório (se conjurador)" : "Procedural (se conjurador)";
      } else if (!temConjurador) {
        resMag.textContent = "Não conjurador";
      } else {
        resMag.textContent =
          estado.modo_feiticos === "aleatorio"
            ? "Aleatório"
            : estado.modo_feiticos === "manual"
              ? "Manual"
              : "Procedural";
      }
    }
  }

  window.CCApp.atualizarResumosEtapas = atualizarResumosEtapas;

  function ehParClassesCompativel(clsA, clsB, racaIdOpt = null, linhagemOpt = null, modoClasse = "multiclasse") {
    if (!clsA || !clsB || clsA === clsB) return false;
    const par = new Set([clsA, clsB]);
    if (par.has("paladino") && (par.has("trapaceiro") || par.has("assassino") || par.has("druida"))) return false;
    if (par.has("cavaleiro") && (par.has("trapaceiro") || par.has("assassino") || par.has("barbaro"))) return false;
    if (par.has("barbaro") && (par.has("mago") || par.has("ilusionista"))) return false;

    if (
      (par.has("cavaleiro") || par.has("paladino")) &&
      (par.has("mago") || par.has("ilusionista") || par.has("druida"))
    ) {
      const rId = racaIdOpt ?? estado.raca_id;
      const linEf = linhagemOpt ?? estado.linhagem_meio_elfo ?? "elfica";
      const linElfica = rId === "elfo" || (rId === "meio_elfo" && linEf === "elfica");
      if (!linElfica) return false;
    }

    if ((modoClasse === "classe_e_meia" || modoClasse === "classe_e_meia_tardia") && clsB === "paladino") {
      return false;
    }
    return true;
  }

  function ehApoioValidoClasseMeia(princId, apoioId, racaIdOpt = null, linhagemOpt = null) {
    return ehParClassesCompativel(princId, apoioId, racaIdOpt, linhagemOpt, "classe_e_meia");
  }

  function chaveDvClasse(c) {
    return `${c.dado_vida}/${c.pv_apos_nivel_10 ?? 2}`;
  }

  function obterConceitosMulticlasse() {
    return estado.opcoes?.conceitos_multiclasse || [];
  }

  function obterConceitosClasseMeia() {
    return estado.opcoes?.conceitos_classe_meia || [];
  }

  function renderizarCardConceitoHtml(conceito) {
    if (!conceito) return "";
    const atrs = Array.isArray(conceito.atributos_destaque) && conceito.atributos_destaque.length
      ? conceito.atributos_destaque.join(", ")
      : "";
    return `
      <div class="cc-conceito-card-titulo">${escapeHtml(conceito.nome || "Conceito")}</div>
      <p class="cc-conceito-card-desc">${escapeHtml(conceito.descricao || "")}</p>
      <div class="cc-conceito-meta">
        ${atrs ? `<div><strong>Atributos priorizados:</strong> ${escapeHtml(atrs)}</div>` : ""}
        ${conceito.equipamentos_resumo ? `<div><strong>Equipamentos base:</strong> ${escapeHtml(conceito.equipamentos_resumo)}</div>` : ""}
        ${conceito.foco ? `<div><strong>Foco:</strong> ${escapeHtml(conceito.foco)}</div>` : ""}
      </div>
    `;
  }

  function obterConceitoClasseAtual() {
    if (!estado.opcoes || !estado.classe_id || estado.classe_id === "aleatorio" || !estado.papel_classe) {
      return null;
    }
    const lista = (estado.opcoes.papeis_por_classe || {})[estado.classe_id] || [];
    return lista.find((p) => p.id === estado.papel_classe) || null;
  }
  window.CCApp.obterConceitoClasseAtual = obterConceitoClasseAtual;

  const DESCRICOES_MODO_CLASSE = {
    simples:
      "Classe Única (Padrão): Evolui apenas uma classe com custo normal de XP, Dado de Vida integral e 1 Atributo Primário obrigatório da classe.",
    multiclasse:
      "Multiclasse (Híbrido): Evolui 2 classes ao mesmo tempo (ou até 3 para Humanos). Impacto: soma o XP necessário das classes (evolução mais lenta), usa o DV combinado da tabela oficial, exige os Atributos Primários de todas as classes e divide o ouro inicial.",
    classe_e_meia:
      "Classe-e-Meia (Principal + ½ Apoio): Mantém a Classe Principal no nível cheio e uma Classe de Apoio na metade do nível (⌊Nv ÷ 2⌋). Impacto: exige o Primário apenas da Principal, soma metade do XP da Apoio (penalidade menor) e usa o DV combinado.",
    classe_e_meia_tardia:
      "Classe-e-Meia Tardia (Apoio pós-Nv. 1): Adiciona uma Classe de Apoio a partir de um nível >= 2. O apoio começa no Nv. 0 ao entrar e sobe +1 a cada 2 níveis após a entrada, preservando o PV anterior e somando +50% do XP da Apoio apenas nos níveis pós-entrada.",
  };

  function atualizarSelectConceitosCombinados(selectId, cardId, lista, rotuloPadrao) {
    const sel = document.getElementById(selectId);
    if (!sel) return;
    const valorAtual = sel.value || "";
    sel.innerHTML =
      `<option value="">${escapeHtml(rotuloPadrao)}</option>` +
      lista.map((c) => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.nome)}</option>`).join("");
    const aindaValido = lista.some((c) => c.id === valorAtual);
    sel.value = aindaValido ? valorAtual : "";
    if (!aindaValido && cardId) {
      const card = document.getElementById(cardId);
      if (card) {
        card.innerHTML = "";
        card.classList.add("oculto");
      }
    }
  }

  function popularConceitosClasse() {
    const isHumanoManual = estado.raca_id === "humano";
    const procRacaVal = document.getElementById("cc-proc-raca")?.value || "";
    const isHumanoProc = procRacaVal === "humano";

    const filtrarMulti = (lista, isHum) =>
      isHum ? lista : lista.filter((c) => !c.requer_humano && (!Array.isArray(c.secs) || c.secs.length < 2));

    const conceitosMulti = obterConceitosMulticlasse();
    const conceitosMeia = obterConceitosClasseMeia();
    atualizarSelectConceitosCombinados(
      "cc-conceito-multiclasse",
      "cc-conceito-multiclasse-card",
      filtrarMulti(conceitosMulti, isHumanoManual),
      "Personalizado (escolha as classes abaixo)"
    );
    atualizarSelectConceitosCombinados(
      "cc-proc-conceito-multiclasse",
      "cc-proc-conceito-multiclasse-card",
      filtrarMulti(conceitosMulti, isHumanoProc),
      "Personalizado / Aleatório (escolha abaixo)"
    );
    atualizarSelectConceitosCombinados(
      "cc-conceito-classe-meia",
      "cc-conceito-classe-meia-card",
      conceitosMeia,
      "Personalizado (escolha as classes abaixo)"
    );
    atualizarSelectConceitosCombinados(
      "cc-proc-conceito-classe-meia",
      "cc-proc-conceito-classe-meia-card",
      conceitosMeia,
      "Personalizado / Aleatório (escolha abaixo)"
    );
  }

  function aplicarVisibilidadeOpcoesModo(sel, permiteNv1, permiteTardia) {
    const toggleOpt = (val, permitido) => {
      const opt = sel.querySelector(`option[value="${val}"]`);
      if (opt) {
        opt.hidden = !permitido;
        opt.disabled = !permitido;
      }
    };
    toggleOpt("multiclasse", permiteNv1);
    toggleOpt("classe_e_meia", permiteNv1);
    toggleOpt("classe_e_meia_tardia", permiteTardia);
  }

  function sincronizarOpcoesModoClassePorNivel() {
    const selModo = document.getElementById("cc-modo-classe");
    if (selModo) {
      const nvStr = String(estado.nivel || "1");
      const nvNum = parseInt(nvStr, 10);
      const isAleat = nvStr === "aleatorio" || nvStr === "aleatorio_24";
      const permiteNv1 = isAleat || nvNum === 1;
      const permiteTardia = isAleat || (!Number.isNaN(nvNum) && nvNum >= 2);
      aplicarVisibilidadeOpcoesModo(selModo, permiteNv1, permiteTardia);

      if (!permiteTardia && estado.modo_classe === "classe_e_meia_tardia") {
        estado.modo_classe = "classe_e_meia";
      } else if (!permiteNv1 && estado.modo_classe === "classe_e_meia") {
        estado.modo_classe = "classe_e_meia_tardia";
      } else if (!permiteNv1 && estado.modo_classe === "multiclasse") {
        estado.modo_classe = "simples";
      }
    }

    const selProcModo = document.getElementById("cc-proc-modo-classe");
    const selProcNivel = document.getElementById("cc-proc-nivel");
    if (selProcModo && selProcNivel) {
      const nvRaw = String(selProcNivel.value || "1");
      const nvProc = parseInt(nvRaw, 10);
      const isAleatProc = nvRaw.startsWith("aleatorio");
      const permiteNv1Proc = isAleatProc || nvProc === 1;
      const permiteTardiaProc = isAleatProc || (!Number.isNaN(nvProc) && nvProc >= 2);
      aplicarVisibilidadeOpcoesModo(selProcModo, permiteNv1Proc, permiteTardiaProc);

      if (!permiteTardiaProc && selProcModo.value === "classe_e_meia_tardia") {
        selProcModo.value = "simples";
      } else if (!permiteNv1Proc && selProcModo.value === "classe_e_meia") {
        selProcModo.value = "classe_e_meia_tardia";
      } else if (!permiteNv1Proc && selProcModo.value === "multiclasse") {
        selProcModo.value = "simples";
      }
      const descProcModo = document.getElementById("cc-proc-modo-desc");
      if (descProcModo) {
        descProcModo.textContent = DESCRICOES_MODO_CLASSE[selProcModo.value] || DESCRICOES_MODO_CLASSE.simples;
      }
    }
  }

  function renderizarControlesModoClasse() {
    const selModo = document.getElementById("cc-modo-classe");
    const boxMulti = document.getElementById("cc-box-multiclasse");
    const boxMeia = document.getElementById("cc-box-classe-e-meia");
    const selSec1 = document.getElementById("cc-classe-sec-1");
    const boxSec2 = document.getElementById("cc-box-classe-sec-2");
    const selSec2 = document.getElementById("cc-classe-sec-2");
    const infoMulti = document.getElementById("cc-multiclasse-info");
    const selApoio = document.getElementById("cc-classe-apoio");
    const boxEntrada = document.getElementById("cc-box-nivel-entrada-apoio");
    const selEntrada = document.getElementById("cc-nivel-entrada-apoio");
    const regrasMeiaDesc = document.getElementById("cc-classe-meia-regras-desc");
    const infoMeia = document.getElementById("cc-classe-meia-info");
    if (!estado.opcoes || !selModo) return;

    sincronizarOpcoesModoClassePorNivel();

    const classeAleatoria = estado.classe_id === "aleatorio";
    if (classeAleatoria && estado.modo_classe !== "simples") {
      estado.modo_classe = "simples";
    }
    selModo.disabled = classeAleatoria;
    selModo.value = estado.modo_classe;

    const isMulti = !classeAleatoria && estado.modo_classe === "multiclasse";
    const isTardia = !classeAleatoria && estado.modo_classe === "classe_e_meia_tardia";
    const isMeia = !classeAleatoria && (estado.modo_classe === "classe_e_meia" || isTardia);
    boxMulti?.classList.toggle("oculto", !isMulti);
    boxMeia?.classList.toggle("oculto", !isMeia);
    boxEntrada?.classList.toggle("oculto", !isTardia);
    popularConceitosClasse();

    const classes = estado.opcoes.classes || [];
    const regras = estado.opcoes.multiclasse_regras || {};

    if (isMulti && selSec1) {
      const racaEf = estado.raca_id === "aleatorio" ? "elfo" : estado.raca_id;
      const disp1 = classes.filter((c) =>
        ehParClassesCompativel(estado.classe_id, c.id, racaEf, estado.linhagem_meio_elfo, "multiclasse")
      );
      let sec1 = estado.classes_secundarias_ids?.[0];
      if (!disp1.some((c) => c.id === sec1)) {
        sec1 = (disp1.find((c) => c.id === "mago") || disp1[0])?.id || "";
      }
      selSec1.innerHTML = disp1
        .map((c) => `<option value="${escapeHtml(c.id)}" ${c.id === sec1 ? "selected" : ""}>${escapeHtml(c.nome)} (${SIGLAS_ATRIBUTOS[c.atributo_principal]}, ${c.dado_vida})</option>`)
        .join("");

      const isHumano = estado.raca_id === "humano";
      boxSec2?.classList.toggle("oculto", !isHumano);

      let sec2 = isHumano ? (estado.classes_secundarias_ids?.[1] || "") : "";
      if (sec2 === estado.classe_id || sec2 === sec1) sec2 = "";
      if (isHumano && selSec2) {
        const disp2 = classes.filter(
          (c) =>
            ehParClassesCompativel(estado.classe_id, c.id, "humano", null, "multiclasse") &&
            ehParClassesCompativel(sec1, c.id, "humano", null, "multiclasse")
        );
        if (!disp2.some((c) => c.id === sec2)) sec2 = "";
        selSec2.innerHTML =
          `<option value="">Nenhuma (apenas 2 classes)</option>` +
          disp2
            .map((c) => `<option value="${escapeHtml(c.id)}" ${c.id === sec2 ? "selected" : ""}>${escapeHtml(c.nome)} (${SIGLAS_ATRIBUTOS[c.atributo_principal]}, ${c.dado_vida})</option>`)
            .join("");
      }

      estado.classes_secundarias_ids = [sec1, sec2].filter(Boolean);

      if (infoMulti) {
        const tabDv = regras.multiclasse?.tabela_dado_vida || {};
        const objs = obterClassesAtuais();
        let dvComb = objs[0]?.dado_vida || "d8";
        if (objs.length >= 2 && tabDv[chaveDvClasse(objs[0])]?.[chaveDvClasse(objs[1])]) {
          const chaves = objs.map(chaveDvClasse).sort((a, b) => parseInt(b.slice(1), 10) - parseInt(a.slice(1), 10));
          let resDv = tabDv[chaves[0]][chaves[1]];
          if (chaves[2] && tabDv[resDv]?.[chaves[2]]) resDv = tabDv[resDv][chaves[2]];
          dvComb = resDv.split("/")[0];
        }
        const obrsTxt = obterAtributosPrincipaisObrigatorios().map((a) => SIGLAS_ATRIBUTOS[a]).join(", ");
        const limiteTxt = isHumano
          ? "Humano pode combinar até 3 classes."
          : estado.raca_id === "aleatorio"
            ? "Raça Aleatória será escolhida entre raças compatíveis."
            : `${obterRacaAtual()?.nome || "Raça não-humana"} pode combinar até 2 classes.`;
        infoMulti.innerHTML = `<strong>Multiclasse:</strong> DV combinado <strong>${escapeHtml(dvComb)}</strong> • Primários exigidos: <strong>${escapeHtml(obrsTxt)}</strong> • Ouro inicial somado e dividido por ${objs.length}. ${escapeHtml(limiteTxt)}`;
      }
    }

    if (isMeia && selApoio) {
      const dispApoio = classes.filter((c) => ehApoioValidoClasseMeia(estado.classe_id, c.id));
      let apoioId = estado.classe_apoio_id;
      if (!dispApoio.some((c) => c.id === apoioId)) {
        apoioId = (dispApoio.find((c) => c.id === "mago" || c.id === "trapaceiro") || dispApoio[0])?.id || "";
      }
      estado.classe_apoio_id = apoioId;
      selApoio.innerHTML = dispApoio
        .map((c) => `<option value="${escapeHtml(c.id)}" ${c.id === apoioId ? "selected" : ""}>${escapeHtml(c.nome)} (${c.dado_vida})</option>`)
        .join("");

      if (isTardia && selEntrada) {
        const nvNum = parseInt(estado.nivel, 10);
        const maxEnt = !Number.isNaN(nvNum) && nvNum >= 2 ? nvNum : 2;
        let entAtual = parseInt(estado.nivel_entrada_apoio, 10);
        if (Number.isNaN(entAtual) || entAtual < 2 || entAtual > maxEnt) {
          entAtual = maxEnt;
        }
        estado.nivel_entrada_apoio = entAtual;
        const optsEnt = [];
        for (let n = 2; n <= maxEnt; n += 1) {
          optsEnt.push(`<option value="${n}" ${n === entAtual ? "selected" : ""}>Nível ${n}</option>`);
        }
        selEntrada.innerHTML = optsEnt.join("");
      }

      if (regrasMeiaDesc) {
        regrasMeiaDesc.innerHTML = isTardia
          ? `<strong>Como funciona (Classe-e-Meia Tardia):</strong> Adota uma Classe de Apoio após o 1º nível (nível &ge; 2). Ao entrar, o apoio inicia no <strong>Nv. 0</strong> e sobe +1 a cada 2 níveis posteriores. <strong>Impacto nas regras:</strong> preserva o DV/PV dos níveis anteriores, exige o Primário apenas da Principal e soma +50% do XP da Apoio apenas nos níveis pós-entrada.`
          : `<strong>Como funciona (Classe-e-Meia):</strong> Mantém uma Classe Principal no nível cheio e adiciona uma Classe de Apoio que evolui à metade do nível (⌊Nível ÷ 2⌋). <strong>Impacto nas regras:</strong> exige o Primário apenas da Principal, soma metade do XP da Apoio ao custo da Principal (penalidade menor), usa o DV combinado e concede as habilidades de apoio da tabela oficial.`;
      }

      if (infoMeia) {
        const princ = obterClasseAtual();
        const apoio = dispApoio.find((c) => c.id === apoioId);
        const tabDvMeia = regras.classe_e_meia?.tabela_dado_vida_principal_apoio || {};
        const dvMeia = princ && apoio ? (tabDvMeia[chaveDvClasse(princ)]?.[chaveDvClasse(apoio)] || chaveDvClasse(princ)).split("/")[0] : "—";
        const nvNum = parseInt(estado.nivel, 10);
        const entNum = parseInt(estado.nivel_entrada_apoio, 10) || nvNum;
        let nvApoioTxt = "⌊Nv/2⌋";
        if (!Number.isNaN(nvNum)) {
          const nvAp = isTardia
            ? (nvNum <= entNum ? 0 : Math.floor((nvNum - entNum + 1) / 2))
            : Math.floor(nvNum / 2);
          nvApoioTxt = String(nvAp);
        }
        const habsApoio = regras.classe_e_meia?.habilidades_como_apoio || {};
        let regraHab = "Ver tabela de Classe-e-Meia.";
        if (apoio) {
          if ((habsApoio.todas || []).includes(apoio.id)) {
            regraHab = "Ganha todas as habilidades da classe de apoio (Nv. 0: apenas com teste em +0 e 2 truques para conjuradores).";
          } else if (habsApoio[apoio.id]) {
            regraHab = habsApoio[apoio.id];
          }
        }
        const dvResumo = isTardia && princ
          ? `${princ.dado_vida} (Nv. 1–${entNum}) → ${dvMeia} (Nv. ${entNum + 1}+)`
          : dvMeia;
        const tituloResumo = isTardia ? `Classe-e-Meia Tardia (desde Nv. ${entNum})` : "Classe-e-Meia";
        infoMeia.innerHTML = `<strong>${escapeHtml(tituloResumo)}:</strong> Apoio no <strong>Nv. ${nvApoioTxt}</strong> • DV <strong>${escapeHtml(dvResumo)}</strong> • Primário obrigatório: apenas <strong>${SIGLAS_ATRIBUTOS[princ?.atributo_principal] || "—"}</strong>. ${escapeHtml(regraHab)}`;
      }
    }
  }

  function renderizarControlesMeioElfo() {
    const box = document.getElementById("cc-box-meio-elfo");
    const boxSec = document.getElementById("cc-box-meio-elfo-secundario");
    const selSec = document.getElementById("cc-meio-elfo-secundario");
    if (!box) return;

    const isME = estado.raca_id === "meio_elfo";
    box.classList.toggle("oculto", !isME);
    if (!isME) return;

    const linHumana = estado.linhagem_meio_elfo === "humana";
    if (boxSec) boxSec.classList.toggle("oculto", !linHumana);

    if (linHumana && selSec) {
      const obrs = obterAtributosPrincipaisObrigatorios();
      const prims = new Set([...obrs, ...estado.primariosEscolhidos].filter(Boolean));
      const secs = ORDEM_ATRIBUTOS.filter((a) => !prims.has(a));
      if (!secs.includes(estado.atributo_secundario_meio_elfo)) {
        estado.atributo_secundario_meio_elfo = secs[0] || "";
      }
      selSec.innerHTML = secs
        .map((a) => `<option value="${a}" ${a === estado.atributo_secundario_meio_elfo ? "selected" : ""}>${escapeHtml(NOMES_ATRIBUTOS[a])}</option>`)
        .join("");
    }
  }

  function renderizarPrimariosSIEGE() {
    const container = document.getElementById("cc-primarios-container");
    const info = document.getElementById("cc-primarios-info");
    if (!container || !estado.opcoes) return;

    const raca = obterRacaAtual();
    const cls = obterClasseAtual();
    if (!raca || !cls) {
      if (info) {
        info.textContent = "Como a Raça ou Classe está em Aleatório, os Atributos Primários serão escolhidos automaticamente ao gerar a ficha.";
      }
      container.innerHTML = "";
      return;
    }

    const obrigatorios = obterAtributosPrincipaisObrigatorios();
    const totalPrimRaca = Number(raca.total_atributos_primarios || (1 + Number(raca.primarios_escolha_jogador || 1)));
    const qtdLivres = Math.max(0, totalPrimRaca - obrigatorios.length);

    // Mantém apenas escolhidos válidos que não sejam os obrigatórios
    estado.primariosEscolhidos = estado.primariosEscolhidos
      .filter((a) => !obrigatorios.includes(a) && ORDEM_ATRIBUTOS.includes(a))
      .slice(0, qtdLivres);

    if (info) {
      const nomesObr = obrigatorios.map((a) => `<strong>${escapeHtml(NOMES_ATRIBUTOS[a])}</strong>`).join(" e ");
      const restoTxt =
        qtdLivres > 0
          ? `Como <strong>${escapeHtml(raca.nome)}</strong>, escolha mais <strong>${qtdLivres}</strong> atributo(s) primário(s) livre(s).`
          : `Todas as vagas de atributos primários de <strong>${escapeHtml(raca.nome)}</strong> estão preenchidas pelas classes combinadas.`;
      info.innerHTML = `Atributo(s) fixo(s) de ${escapeHtml(obterNomeClasseComposto())}: ${nomesObr}. ${restoTxt}`;
    }

    container.innerHTML = ORDEM_ATRIBUTOS.map((attr) => {
      const isObr = obrigatorios.includes(attr);
      const checked = isObr || estado.primariosEscolhidos.includes(attr);
      return `
        <label class="cc-check-pill">
          <input
            type="checkbox"
            value="${attr}"
            data-primario-check="${attr}"
            ${checked ? "checked" : ""}
            ${isObr ? "disabled" : ""}
          >
          <span>${SIGLAS_ATRIBUTOS[attr]} — ${escapeHtml(NOMES_ATRIBUTOS[attr])}${isObr ? " (Classe)" : ""}</span>
        </label>
      `;
    }).join("");

    container.querySelectorAll("[data-primario-check]").forEach((chk) => {
      chk.addEventListener("change", () => {
        const selecionados = Array.from(container.querySelectorAll("[data-primario-check]:not(:disabled):checked")).map(
          (el) => el.value
        );
        if (selecionados.length > qtdLivres) {
          chk.checked = false;
          return;
        }
        estado.primariosEscolhidos = selecionados;
        atributosUI.renderizarGridAtributos(window.CCApp._onAtributosAlterados);
        renderizarControlesMeioElfo();
        atualizarResumoEquipamentosAoVivo();
        window.CCApp._atualizarBoxesEpicosClasse?.();
        atualizarResumosEtapas();
      });
    });
  }

  function montarPayloadGeracao() {
    const parseListaTxt = (id) =>
      (document.getElementById(id)?.value || "")
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);

    const ouroManualEl = document.getElementById("cc-ouro-manual");
    const ouroManualVal =
      estado.modo_ouro === "manual" && ouroManualEl && ouroManualEl.value !== ""
        ? Number(ouroManualEl.value)
        : estado.modo_ouro === "rolar" && estado.ouro_rolado_po !== null && estado.ouro_rolado_po !== undefined
          ? Number(estado.ouro_rolado_po)
          : null;

    return {
      nome: (document.getElementById("cc-nome")?.value || "").trim(),
      alcunha: (document.getElementById("cc-alcunha")?.value || "").trim(),
      titulos: (document.getElementById("cc-titulos")?.value || "").trim(),
      jogador: document.getElementById("cc-jogador")?.value || "",
      raca_id: estado.raca_id,
      linhagem_meio_elfo: estado.raca_id === "meio_elfo" ? estado.linhagem_meio_elfo : null,
      atributo_secundario_meio_elfo:
        estado.raca_id === "meio_elfo" && estado.linhagem_meio_elfo === "humana"
          ? estado.atributo_secundario_meio_elfo
          : null,
      classe_id: estado.classe_id,
      papel_classe: estado.classe_id !== "aleatorio" ? (estado.papel_classe || null) : null,
      especializacao_arma_id: estado.especializacao_arma_id || null,
      especializacao_arma_avancada_id: estado.especializacao_arma_avancada_id || null,
      maestria_arma_id: estado.maestria_arma_id || null,
      treinamento_arma_elfo_id: estado.raca_id === "elfo" ? (estado.treinamento_arma_elfo_id || null) : null,
      bonus_atributo_nv15: Number(estado.nivel || 1) >= 15 ? (estado.bonus_atributo_nv15 || null) : null,
      bonus_atributo_nv19_combatente: estado.bonus_atributo_nv19_combatente || "forca",
      modo_classe: estado.modo_classe,
      classes_secundarias_ids: estado.modo_classe === "multiclasse" ? [...estado.classes_secundarias_ids] : [],
      classe_apoio_id:
        estado.modo_classe === "classe_e_meia" || estado.modo_classe === "classe_e_meia_tardia"
          ? (estado.classe_apoio_id || null)
          : null,
      nivel_entrada_apoio: estado.modo_classe === "classe_e_meia_tardia" ? Number(estado.nivel_entrada_apoio || 2) : null,
      nivel: estado.nivel,
      disposicao_id: estado.disposicao_id,
      metodo_geracao: estado.metodo_geracao,
      regra_pv: estado.regra_pv,
      atributos_base: { ...estado.valoresBase },
      primarios_escolhidos: [...estado.primariosEscolhidos],
      armadura_id: estado.modo_equipamentos === "manual" ? (estado.armadura_id || null) : null,
      escudo_id: estado.modo_equipamentos === "manual" ? (estado.escudo_id || null) : null,
      elmo_id: estado.modo_equipamentos === "manual" ? (estado.elmo_id || null) : null,
      armas_ids: estado.modo_equipamentos === "manual" ? [...estado.armas_ids] : [],
      itens_ids: estado.modo_equipamentos === "manual" ? [...estado.itens_ids] : [],
      modo_equipamentos: estado.modo_equipamentos,
      modo_ouro: estado.modo_ouro === "manual" ? "media" : estado.modo_ouro,
      ouro_manual_po: ouroManualVal,
      modo_feiticos: estado.modo_feiticos,
      auto_completar_feiticos: estado.modo_feiticos === "procedural",
      feiticos_escolhidos: estado.modo_feiticos === "manual" ? estado.feiticos_escolhidos : {},
      feiticos_por_classe:
        estado.modo_feiticos === "manual" && Object.keys(estado.feiticos_por_classe || {}).length
          ? estado.feiticos_por_classe
          : null,
      itens_magicos: parseListaTxt("cc-itens-magicos"),
      pocoes: parseListaTxt("cc-pocoes"),
      anotacoes: document.getElementById("cc-anotacoes")?.value || "",
    };
  }

  async function iniciar() {
    setupAcordeao();

    window.CCApp._onAtributosAlterados = () => {
      renderizarEtapaMagias();
      atualizarResumoEquipamentosAoVivo();
    };

    const resp = await fetch("/api/cc/opcoes");
    const opcoes = await resp.json();
    estado.opcoes = opcoes;

    function popularSelectNiveis(selId, valorInicial = "1") {
      const sel = document.getElementById(selId);
      if (!sel) return;
      let opts = "";
      for (let nv = 1; nv <= 24; nv += 1) {
        opts += `<option value="${nv}">${nv}º Nível</option>`;
      }
      opts += `<option value="aleatorio">Aleatório (Níveis 1 a 12)</option>`;
      opts += `<option value="aleatorio_24">Aleatório (Níveis 1 a 24)</option>`;
      sel.innerHTML = opts;
      sel.value = String(valorInicial);
    }

    // Popular selects principais (com opções Aleatório iguais ao PF2e)
    const selRaca = document.getElementById("cc-raca");
    if (selRaca) {
      selRaca.innerHTML =
        `<option value="aleatorio">Aleatória (sortear raça)</option>` +
        opcoes.racas
          .map((r) => `<option value="${escapeHtml(r.id)}">${escapeHtml(r.nome)} (${r.total_atributos_primarios} Primários, Mov. ${r.movimento_m}m)</option>`)
          .join("");
      selRaca.value = estado.raca_id;
    }

    const selClasse = document.getElementById("cc-classe");
    if (selClasse) {
      selClasse.innerHTML =
        `<option value="aleatorio">Aleatória (sortear classe)</option>` +
        opcoes.classes
          .map((c) => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.nome)} (${SIGLAS_ATRIBUTOS[c.atributo_principal]}, ${c.dado_vida})</option>`)
          .join("");
      selClasse.value = estado.classe_id;
    }

    const selModoClasse = document.getElementById("cc-modo-classe");
    if (selModoClasse) {
      selModoClasse.innerHTML = (opcoes.modos_classe || [
        { id: "simples", nome: "Classe Única (Padrão)" },
        { id: "multiclasse", nome: "Multiclasse (2 ou 3 classes)" },
        { id: "classe_e_meia", nome: "Classe-e-Meia (Principal + Apoio)" },
        { id: "classe_e_meia_tardia", nome: "Classe-e-Meia Tardia (Apoio pós-Nv. 1)" },
      ])
        .map((m) => `<option value="${escapeHtml(m.id)}">${escapeHtml(m.nome)}</option>`)
        .join("");
      selModoClasse.value = estado.modo_classe;
    }

    popularSelectNiveis("cc-nivel", "1");
    popularSelectNiveis("cc-proc-nivel", "1");
    sincronizarOpcoesModoClassePorNivel();

    const selDisp = document.getElementById("cc-disposicao");
    if (selDisp) {
      selDisp.innerHTML =
        `<option value="aleatorio">Aleatória (compatível com a classe)</option>` +
        opcoes.disposicoes
          .map((d) => `<option value="${escapeHtml(d.id)}">${escapeHtml(d.nome)}</option>`)
          .join("");
      selDisp.value = estado.disposicao_id;
    }

    function atualizarDescricaoHP(regraId) {
      const descEl = document.getElementById("cc-regra-pv-desc");
      if (!descEl) return;
      if (regraId === "aleatorio") {
        descEl.textContent = "Sorteia aleatoriamente uma das regras de Pontos de Vida disponíveis no momento da geração.";
        return;
      }
      const encontrada = (opcoes.regras_pv || []).find((p) => p.id === regraId);
      if (encontrada?.descricao) descEl.textContent = encontrada.descricao;
    }

    const htmlOpcoesPV =
      `<option value="aleatorio">Aleatória (sortear estilo de HP)</option>` +
      opcoes.regras_pv
        .map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.nome)}</option>`)
        .join("");

    const selPV = document.getElementById("cc-regra-pv");
    if (selPV) {
      selPV.innerHTML = htmlOpcoesPV;
      selPV.value = estado.regra_pv;
      atualizarDescricaoHP(estado.regra_pv);
    }

    // Painel Geração Rápida Procedural
    const selProcMetodo = document.getElementById("cc-proc-metodo");
    if (selProcMetodo) {
      selProcMetodo.innerHTML =
        `<option value="aleatorio">Aleatório (sortear estilo de dados)</option>` +
        (opcoes.metodos_atributos || [])
          .map((m) => `<option value="${escapeHtml(m.id)}">${escapeHtml(m.nome)}</option>`)
          .join("");
      selProcMetodo.value = estado.metodo_geracao;
      selProcMetodo.addEventListener("change", () => {
        if (selProcMetodo.value === "aleatorio") {
          atributosUI.renderizarPreviewOldSchool?.();
        } else {
          estado.metodo_geracao = selProcMetodo.value;
          atributosUI.rolarOuInicializarAtributos();
        }
      });
    }

    document.getElementById("btn-cc-proc-rolar-3d6")?.addEventListener("click", () => {
      if (atributosUI.metodoJaRolado?.("old_school_3d6_ordem")) return;
      estado.metodo_geracao = "old_school_3d6_ordem";
      if (selProcMetodo) selProcMetodo.value = "old_school_3d6_ordem";
      atributosUI.rolarOuInicializarAtributos();
    });

    document.getElementById("btn-cc-etapa1-rolar-3d6")?.addEventListener("click", () => {
      if (atributosUI.metodoJaRolado?.("old_school_3d6_ordem")) return;
      estado.metodo_geracao = "old_school_3d6_ordem";
      if (selProcMetodo && selProcMetodo.value !== "aleatorio") {
        selProcMetodo.value = "old_school_3d6_ordem";
      }
      atributosUI.rolarOuInicializarAtributos();
    });

    const selProcPV = document.getElementById("cc-proc-regra-pv");
    if (selProcPV) {
      selProcPV.innerHTML = htmlOpcoesPV;
      selProcPV.value = estado.regra_pv;
      selProcPV.addEventListener("change", () => {
        estado.regra_pv = selProcPV.value;
        if (selPV) selPV.value = estado.regra_pv;
        atualizarDescricaoHP(estado.regra_pv);
      });
    }

    const selProcClasse = document.getElementById("cc-proc-classe");
    const boxProcPapel = document.getElementById("cc-box-proc-papel");
    const selProcPapel = document.getElementById("cc-proc-papel");
    const descProcPapel = document.getElementById("cc-proc-papel-desc");
    const cardProcPapel = document.getElementById("cc-proc-papel-card");

    function atualizarDescPapelProcedural() {
      if (!descProcPapel || !selProcClasse || !selProcPapel) return;
      const cid = selProcClasse.value;
      const pid = selProcPapel.value;
      const lista = (opcoes.papeis_por_classe || {})[cid] || [];
      const encontrado = lista.find((p) => p.id === pid);
      descProcPapel.textContent = encontrado
        ? encontrado.foco || encontrado.descricao
        : "Sorteia automaticamente um dos 4 papéis/conceitos da classe.";
      if (cardProcPapel) {
        if (encontrado) {
          cardProcPapel.innerHTML = renderizarCardConceitoHtml(encontrado);
          cardProcPapel.classList.remove("oculto");
        } else {
          cardProcPapel.innerHTML = "";
          cardProcPapel.classList.add("oculto");
        }
      }
    }

    function atualizarPapeisDaClasseProcedural() {
      const cid = selProcClasse?.value || "";
      if (!cid) {
        boxProcPapel?.classList.add("oculto");
        if (selProcPapel) selProcPapel.innerHTML = "";
        if (descProcPapel) descProcPapel.textContent = "";
        if (cardProcPapel) {
          cardProcPapel.innerHTML = "";
          cardProcPapel.classList.add("oculto");
        }
        return;
      }
      const lista = (opcoes.papeis_por_classe || {})[cid] || [];
      if (selProcPapel) {
        selProcPapel.innerHTML =
          `<option value="aleatorio">Aleatório / Procedural (sortear papel)</option>` +
          lista
            .map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.nome)}</option>`)
            .join("");
        selProcPapel.value = "aleatorio";
      }
      boxProcPapel?.classList.remove("oculto");
      atualizarDescPapelProcedural();
    }

    if (selProcClasse) {
      selProcClasse.innerHTML =
        `<option value="">Aleatória (Procedural)</option>` +
        opcoes.classes
          .map((c) => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.nome)}</option>`)
          .join("");
      selProcClasse.addEventListener("change", atualizarPapeisDaClasseProcedural);
      atualizarPapeisDaClasseProcedural();
    }
    selProcPapel?.addEventListener("change", atualizarDescPapelProcedural);

    const selProcRaca = document.getElementById("cc-proc-raca");
    if (selProcRaca) {
      selProcRaca.innerHTML =
        `<option value="">Aleatória</option>` +
        opcoes.racas
          .map((r) => `<option value="${escapeHtml(r.id)}">${escapeHtml(r.nome)}</option>`)
          .join("");
    }

    const selProcModo = document.getElementById("cc-proc-modo-classe");
    const descProcModo = document.getElementById("cc-proc-modo-desc");
    const boxProcMulti = document.getElementById("cc-proc-box-multiclasse");
    const boxProcMeia = document.getElementById("cc-proc-box-classe-e-meia");
    const selProcSec1 = document.getElementById("cc-proc-classe-sec-1");
    const boxProcSec2 = document.getElementById("cc-proc-box-classe-sec-2");
    const selProcSec2 = document.getElementById("cc-proc-classe-sec-2");
    const infoProcMulti = document.getElementById("cc-proc-multiclasse-info");
    const selProcApoio = document.getElementById("cc-proc-classe-apoio");
    const boxProcEntrada = document.getElementById("cc-proc-box-nivel-entrada-apoio");
    const selProcEntrada = document.getElementById("cc-proc-nivel-entrada-apoio");
    const infoProcMeia = document.getElementById("cc-proc-classe-meia-info");

    function renderizarControlesModoClasseProcedural(overrides = {}) {
      if (!estado.opcoes || !selProcModo) return;
      const modo = selProcModo.value || "simples";
      if (descProcModo) {
        descProcModo.textContent = DESCRICOES_MODO_CLASSE[modo] || DESCRICOES_MODO_CLASSE.simples;
      }

      const procClasseId = selProcClasse?.value || "";
      const procRacaId = selProcRaca?.value || "";
      const nvRaw = String(document.getElementById("cc-proc-nivel")?.value || "1");
      const isMulti = modo === "multiclasse";
      const isTardia = modo === "classe_e_meia_tardia";
      const isMeia = modo === "classe_e_meia" || isTardia;

      boxProcMulti?.classList.toggle("oculto", !isMulti);
      boxProcMeia?.classList.toggle("oculto", !isMeia);
      boxProcEntrada?.classList.toggle("oculto", !isTardia);
      popularConceitosClasse();

      const classes = estado.opcoes.classes || [];
      const regras = estado.opcoes.multiclasse_regras || {};

      if (isMulti && selProcSec1) {
        const racaEfProc = procRacaId || "elfo";
        const disp1 = procClasseId
          ? classes.filter((c) => ehParClassesCompativel(procClasseId, c.id, racaEfProc, "elfica", "multiclasse"))
          : classes;
        let sec1Val = overrides.sec1 !== undefined ? overrides.sec1 : selProcSec1.value;
        if (!disp1.some((c) => c.id === sec1Val)) sec1Val = "";
        selProcSec1.innerHTML =
          `<option value="">Aleatória (sortear 2ª classe)</option>` +
          disp1
            .map(
              (c) =>
                `<option value="${escapeHtml(c.id)}" ${c.id === sec1Val ? "selected" : ""}>${escapeHtml(c.nome)} (${SIGLAS_ATRIBUTOS[c.atributo_principal]}, ${c.dado_vida})</option>`
            )
            .join("");
        selProcSec1.value = sec1Val;

        const podeTerSec2 = procRacaId === "humano" && Boolean(sec1Val);
        boxProcSec2?.classList.toggle("oculto", !podeTerSec2);

        let sec2Val = podeTerSec2 ? (overrides.sec2 !== undefined ? overrides.sec2 : (selProcSec2?.value || "")) : "";
        if (sec2Val === procClasseId || sec2Val === sec1Val) sec2Val = "";
        if (podeTerSec2 && selProcSec2) {
          const disp2 = classes.filter(
            (c) =>
              (!procClasseId || ehParClassesCompativel(procClasseId, c.id, "humano", null, "multiclasse")) &&
              ehParClassesCompativel(sec1Val, c.id, "humano", null, "multiclasse")
          );
          if (!disp2.some((c) => c.id === sec2Val)) sec2Val = "";
          selProcSec2.innerHTML =
            `<option value="">Nenhuma (apenas 2 classes)</option>` +
            disp2
              .map(
                (c) =>
                  `<option value="${escapeHtml(c.id)}" ${c.id === sec2Val ? "selected" : ""}>${escapeHtml(c.nome)} (${SIGLAS_ATRIBUTOS[c.atributo_principal]}, ${c.dado_vida})</option>`
              )
              .join("");
          selProcSec2.value = sec2Val;
        } else if (selProcSec2) {
          selProcSec2.value = "";
        }

        if (infoProcMulti) {
          const princObj = classes.find((c) => c.id === procClasseId) || null;
          const sec1Obj = classes.find((c) => c.id === sec1Val) || null;
          const sec2Obj = classes.find((c) => c.id === sec2Val) || null;
          if (princObj && sec1Obj) {
            const objs = [princObj, sec1Obj, sec2Obj].filter(Boolean);
            const tabDv = regras.multiclasse?.tabela_dado_vida || {};
            let dvComb = objs[0].dado_vida || "d8";
            if (tabDv[chaveDvClasse(objs[0])]?.[chaveDvClasse(objs[1])]) {
              const chaves = objs.map(chaveDvClasse).sort((a, b) => parseInt(b.slice(1), 10) - parseInt(a.slice(1), 10));
              let resDv = tabDv[chaves[0]][chaves[1]];
              if (chaves[2] && tabDv[resDv]?.[chaves[2]]) resDv = tabDv[resDv][chaves[2]];
              dvComb = resDv.split("/")[0];
            }
            const obrs = [];
            objs.forEach((c) => {
              if (c.atributo_principal && !obrs.includes(c.atributo_principal)) obrs.push(c.atributo_principal);
            });
            const obrsTxt = obrs.map((a) => SIGLAS_ATRIBUTOS[a]).join(", ");
            const aviso3 = sec2Obj && !procRacaId ? " Com 3 classes, a Raça será Humano." : "";
            infoProcMulti.innerHTML = `<strong>Multiclasse:</strong> DV combinado <strong>${escapeHtml(dvComb)}</strong> • Primários exigidos: <strong>${escapeHtml(obrsTxt)}</strong> • Ouro inicial somado e dividido por ${objs.length}.${escapeHtml(aviso3)}`;
          } else if (sec1Obj) {
            const sufixo3 = sec2Obj ? ` + <strong>${escapeHtml(sec2Obj.nome)}</strong>` : "";
            const aviso3 = sec2Obj && !procRacaId ? " (Raça Humano será aplicada para 3 classes)" : "";
            infoProcMulti.innerHTML = `<strong>2ª Classe fixa:</strong> ${escapeHtml(sec1Obj.nome)}${sufixo3}. A classe principal será sorteada de forma compatível${escapeHtml(aviso3)}.`;
          } else {
            infoProcMulti.textContent = "Deixe em Aleatória para sortear a combinação automaticamente ou escolha as classes acima.";
          }
        }
      }

      if (isMeia && selProcApoio) {
        const dispApoio = procClasseId
          ? classes.filter((c) => ehApoioValidoClasseMeia(procClasseId, c.id, procRacaId || "elfo", "elfica"))
          : classes.filter((c) => c.id !== "paladino");
        let apoioId = overrides.apoio !== undefined ? overrides.apoio : selProcApoio.value;
        if (!dispApoio.some((c) => c.id === apoioId)) apoioId = "";
        selProcApoio.innerHTML =
          `<option value="">Aleatória (sortear classe de apoio)</option>` +
          dispApoio
            .map(
              (c) =>
                `<option value="${escapeHtml(c.id)}" ${c.id === apoioId ? "selected" : ""}>${escapeHtml(c.nome)} (${c.dado_vida})</option>`
            )
            .join("");
        selProcApoio.value = apoioId;

        if (isTardia && selProcEntrada) {
          const nvProc = parseInt(nvRaw, 10);
          const maxEnt = !Number.isNaN(nvProc) && nvProc >= 2 ? nvProc : (nvRaw.startsWith("aleatorio") ? 12 : 2);
          let entAtual = overrides.entrada !== undefined ? String(overrides.entrada) : selProcEntrada.value;
          const entNum = parseInt(entAtual, 10);
          if (entAtual !== "" && (Number.isNaN(entNum) || entNum < 2 || entNum > maxEnt)) {
            entAtual = "";
          }
          let optsEnt = `<option value="">Aleatório (entre Nv. 2 e o nível)</option>`;
          if (!nvRaw.startsWith("aleatorio")) {
            for (let n = 2; n <= maxEnt; n += 1) {
              optsEnt += `<option value="${n}" ${String(n) === entAtual ? "selected" : ""}>Nível ${n}</option>`;
            }
          }
          selProcEntrada.innerHTML = optsEnt;
          selProcEntrada.value = entAtual;
        }

        if (infoProcMeia) {
          const princ = classes.find((c) => c.id === procClasseId) || null;
          const apoio = dispApoio.find((c) => c.id === apoioId) || null;
          if (princ && apoio) {
            const tabDvMeia = regras.classe_e_meia?.tabela_dado_vida_principal_apoio || {};
            const dvMeia = (tabDvMeia[chaveDvClasse(princ)]?.[chaveDvClasse(apoio)] || chaveDvClasse(princ)).split("/")[0];
            const nvNum = parseInt(nvRaw, 10);
            const entNum = parseInt(selProcEntrada?.value || "", 10);
            let nvApoioTxt = "⌊Nv/2⌋";
            if (!Number.isNaN(nvNum)) {
              const nvAp = isTardia
                ? (!Number.isNaN(entNum) ? (nvNum <= entNum ? 0 : Math.floor((nvNum - entNum + 1) / 2)) : "0 a ⌊Nv/2⌋")
                : Math.floor(nvNum / 2);
              nvApoioTxt = String(nvAp);
            }
            const habsApoio = regras.classe_e_meia?.habilidades_como_apoio || {};
            let regraHab = "Ver tabela de Classe-e-Meia.";
            if ((habsApoio.todas || []).includes(apoio.id)) {
              regraHab = "Ganha todas as habilidades da classe de apoio (Nv. 0: apenas com teste em +0 e 2 truques para conjuradores).";
            } else if (habsApoio[apoio.id]) {
              regraHab = habsApoio[apoio.id];
            }
            const avisoElfo =
              ["cavaleiro", "paladino"].includes(princ.id) &&
              ["mago", "ilusionista", "druida"].includes(apoio.id) &&
              !procRacaId
                ? " Raça será sorteada entre Elfo ou Meio-Elfo (linhagem élfica)."
                : "";
            infoProcMeia.innerHTML = `<strong>${isTardia ? "Classe-e-Meia Tardia" : "Classe-e-Meia"}:</strong> Apoio no <strong>Nv. ${escapeHtml(nvApoioTxt)}</strong> • DV combinado <strong>${escapeHtml(dvMeia)}</strong> • Primário obrigatório: apenas <strong>${SIGLAS_ATRIBUTOS[princ.atributo_principal] || "—"}</strong>. ${escapeHtml(regraHab)}${escapeHtml(avisoElfo)}`;
          } else if (apoio) {
            infoProcMeia.innerHTML = `<strong>Apoio fixo:</strong> ${escapeHtml(apoio.nome)} (${apoio.dado_vida}). A classe principal será sorteada de forma compatível.`;
          } else {
            infoProcMeia.textContent = "Deixe em Aleatória para sortear a Classe de Apoio automaticamente ou escolha acima.";
          }
        }
      }
    }

    if (selProcClasse) {
      selProcClasse.addEventListener("change", () => renderizarControlesModoClasseProcedural());
    }
    if (selProcRaca) {
      selProcRaca.addEventListener("change", () => renderizarControlesModoClasseProcedural());
    }
    if (selProcModo) {
      selProcModo.addEventListener("change", () => renderizarControlesModoClasseProcedural());
    }
    document.getElementById("cc-proc-nivel")?.addEventListener("change", () => {
      sincronizarOpcoesModoClassePorNivel();
      renderizarControlesModoClasseProcedural();
    });
    selProcSec1?.addEventListener("change", () => renderizarControlesModoClasseProcedural());
    selProcSec2?.addEventListener("change", () => renderizarControlesModoClasseProcedural());
    selProcApoio?.addEventListener("change", () => renderizarControlesModoClasseProcedural());
    selProcEntrada?.addEventListener("change", () => renderizarControlesModoClasseProcedural());

    document.getElementById("cc-proc-conceito-multiclasse")?.addEventListener("change", (e) => {
      const conceitosMulti = obterConceitosMulticlasse();
      const conc = conceitosMulti.find((c) => c.id === e.target.value) || null;
      atualizarCardConceitoCombinado("cc-proc-conceito-multiclasse", "cc-proc-conceito-multiclasse-card", conceitosMulti);
      if (!conc) return;
      if (conc.requer_humano && selProcRaca) selProcRaca.value = "humano";
      if (selProcClasse) {
        selProcClasse.value = conc.classe_id;
        atualizarPapeisDaClasseProcedural();
      }
      renderizarControlesModoClasseProcedural({
        sec1: conc.secs[0] || "",
        sec2: conc.secs[1] || "",
      });
    });

    document.getElementById("cc-proc-conceito-classe-meia")?.addEventListener("change", (e) => {
      const conceitosMeia = obterConceitosClasseMeia();
      const conc = conceitosMeia.find((c) => c.id === e.target.value) || null;
      atualizarCardConceitoCombinado("cc-proc-conceito-classe-meia", "cc-proc-conceito-classe-meia-card", conceitosMeia);
      if (!conc) return;
      if (selProcClasse) {
        selProcClasse.value = conc.classe_id;
        atualizarPapeisDaClasseProcedural();
      }
      renderizarControlesModoClasseProcedural({
        apoio: conc.apoio_id || "",
      });
    });

    renderizarControlesModoClasseProcedural();

    function alternarAbaCriacao(aba, opcoes = {}) {
      const painelMontador = document.querySelector(".cc-painel-montador");
      const formManual = document.getElementById("form-cc-gerador");
      const painelProc = document.getElementById("cc-painel-procedural");

      if (aba === null || aba === undefined || aba === "") {
        if (painelMontador) {
          painelMontador.classList.remove("cc-modo-selecionado");
        }
        document.querySelectorAll("[data-cc-aba]").forEach((btn) => {
          btn.classList.remove("ativo");
          btn.setAttribute("aria-selected", "false");
        });
        if (formManual) formManual.classList.add("oculto");
        if (painelProc) painelProc.classList.add("oculto");
        if (opcoes.registrarHistorico !== false) {
          window.CCApp.navegacao?.registrarAba(null);
        }
        return;
      }

      const modo = aba === "procedural" ? "procedural" : "manual";
      const rolar = opcoes.rolar !== false;

      if (painelMontador) {
        painelMontador.classList.add("cc-modo-selecionado");
      }

      document.querySelectorAll("[data-cc-aba]").forEach((btn) => {
        const ativo = btn.getAttribute("data-cc-aba") === modo;
        btn.classList.toggle("ativo", ativo);
        btn.setAttribute("aria-selected", String(ativo));
      });
      if (formManual) formManual.classList.toggle("oculto", modo !== "manual");
      if (painelProc) painelProc.classList.toggle("oculto", modo !== "procedural");
      if (modo === "procedural") {
        if (selProcPV) selProcPV.value = estado.regra_pv;
        if (selProcMetodo && selProcMetodo.value !== "aleatorio") {
          selProcMetodo.value = estado.metodo_geracao;
        }
      }

      if (opcoes.registrarHistorico !== false) {
        window.CCApp.navegacao?.registrarAba(modo);
      }

      const alvo = modo === "procedural" ? painelProc : formManual;
      if (rolar && alvo) {
        requestAnimationFrame(() => {
          alvo.scrollIntoView({ behavior: "smooth", block: "start" });
        });
      }
    }

    window.CCApp.navegacao?.definirHandlerAba((aba, opts) => {
      alternarAbaCriacao(aba, opts);
    });

    document.querySelectorAll("[data-cc-aba]").forEach((btn) => {
      btn.addEventListener("click", () => {
        alternarAbaCriacao(btn.getAttribute("data-cc-aba"), { rolar: true });
      });
    });

    function continuarSubirNivelComEscolhasEpicas(
      adotarClasseApoioId = null,
      espArmaIdOverride = null,
      espAvancadaIdOverride = null
    ) {
      const ficha = estado.fichaAtual;
      if (!ficha) return;
      const cab = ficha.cabecalho || {};
      const nvAtual = Number(cab.nivel) || 1;
      const proxNv = nvAtual + 1;
      const modoAtual = adotarClasseApoioId ? "classe_e_meia_tardia" : (cab.modo_classe || "simples");
      const cidsAtual = adotarClasseApoioId
        ? [cab.classe_id, adotarClasseApoioId]
        : (cab.classes_ids || [cab.classe_id]);
      const ehMeia = modoAtual === "classe_e_meia" || modoAtual === "classe_e_meia_tardia";
      const comoApoioComb = ehMeia && cidsAtual.length >= 2 && cidsAtual[1] === "combatente";
      const comoApoioLut = ehMeia && cidsAtual.length >= 2 && cidsAtual[1] === "lutador";

      const precisaNv15 = nvAtual < 15 && proxNv >= 15 && !cab.bonus_atributo_nv15;
      const precisaNv19Comb =
        cidsAtual.includes("combatente") && !comoApoioComb && nvAtual < 19 && proxNv >= 19;
      const precisaNv20Lut =
        cidsAtual.includes("lutador") && !comoApoioLut && nvAtual < 20 && proxNv >= 20 && !cab.maestria_arma_id;

      if (precisaNv15 || precisaNv19Comb || precisaNv20Lut) {
        abrirModalEscolhasEpicasNivel({
          ficha,
          proxNv,
          cidsAtual,
          precisaNv15,
          precisaNv19Comb,
          precisaNv20Lut,
          aoConfirmar: (escolhasEpicas) =>
            executarSubirNivel(adotarClasseApoioId, espArmaIdOverride, espAvancadaIdOverride, escolhasEpicas),
        });
        return;
      }
      executarSubirNivel(adotarClasseApoioId, espArmaIdOverride, espAvancadaIdOverride, null);
    }

    function executarSubirNivelComEspecializacao(adotarClasseApoioId = null) {
      if (!estado.fichaAtual) return;
      const cab = estado.fichaAtual.cabecalho || {};
      const proxNv = (Number(cab.nivel) || 1) + 1;
      const modoAtual = adotarClasseApoioId ? "classe_e_meia_tardia" : (cab.modo_classe || "simples");
      const cidsAtual = adotarClasseApoioId
        ? [cab.classe_id, adotarClasseApoioId]
        : (cab.classes_ids || [cab.classe_id]);
      const comoApoio =
        (modoAtual === "classe_e_meia" || modoAtual === "classe_e_meia_tardia") &&
        cidsAtual.length >= 2 &&
        cidsAtual[1] === "combatente";

      const precisaEscolher1a = adotarClasseApoioId === "combatente" && !cab.especializacao_arma_id;
      const precisaEscolherAvancada =
        cidsAtual.includes("combatente") &&
        !comoApoio &&
        proxNv >= 13 &&
        Number(cab.nivel || 1) < 13 &&
        !cab.especializacao_arma_avancada_id;

      if (precisaEscolher1a || precisaEscolherAvancada) {
        abrirModalEspecializacao({
          origem: "subir_nivel",
          nivel: proxNv,
          modo_classe: modoAtual,
          classes_ids: cidsAtual,
          nivel_entrada_apoio: adotarClasseApoioId ? proxNv : cab.nivel_entrada_apoio,
          slotInicial: precisaEscolherAvancada ? 2 : 1,
          arma1Inicial: cab.especializacao_arma_id || "",
          arma2Inicial: cab.especializacao_arma_avancada_id || cab.especializacao_arma_id || "",
          aoConfirmar: (a1, a2) => continuarSubirNivelComEscolhasEpicas(adotarClasseApoioId, a1, a2),
        });
        return;
      }
      continuarSubirNivelComEscolhasEpicas(adotarClasseApoioId);
    }

    async function executarSubirNivel(
      adotarClasseApoioId = null,
      espArmaIdOverride = null,
      espAvancadaIdOverride = null,
      escolhasEpicas = null
    ) {
      if (!estado.fichaAtual) return;
      const btnSubir = document.getElementById("btn-cc-subir-nivel");
      const btnConfirmarApoio = document.getElementById("btn-cc-confirmar-adotar-apoio");
      const erroBox = document.getElementById("cc-erro-geracao");
      if (erroBox) {
        erroBox.classList.add("oculto");
        erroBox.textContent = "";
      }
      if (btnSubir) btnSubir.disabled = true;
      if (btnConfirmarApoio) btnConfirmarApoio.disabled = true;
      try {
        const bodyReq = { ficha: estado.fichaAtual };
        if (adotarClasseApoioId) {
          bodyReq.adotar_classe_apoio_id = adotarClasseApoioId;
        }
        if (espArmaIdOverride) {
          bodyReq.especializacao_arma_id = espArmaIdOverride;
        }
        if (espAvancadaIdOverride) {
          bodyReq.especializacao_arma_avancada_id = espAvancadaIdOverride;
        }
        if (escolhasEpicas && escolhasEpicas.bonus_atributo_nv15) {
          bodyReq.bonus_atributo_nv15 = escolhasEpicas.bonus_atributo_nv15;
        }
        if (escolhasEpicas && escolhasEpicas.bonus_atributo_nv19_combatente) {
          bodyReq.bonus_atributo_nv19_combatente = escolhasEpicas.bonus_atributo_nv19_combatente;
        }
        if (escolhasEpicas && escolhasEpicas.maestria_arma_id) {
          bodyReq.maestria_arma_id = escolhasEpicas.maestria_arma_id;
        }
        const resp = await fetch("/api/cc/subir-nivel", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(bodyReq),
        });
        const dados = await resp.json();
        if (!resp.ok) throw new Error(dados.erro || "Não foi possível subir o nível do personagem.");

        estado.fichaAtual = dados;
        estado.nivel = Number(dados.cabecalho?.nivel || estado.nivel);
        estado.modo_classe = dados.cabecalho?.modo_classe || estado.modo_classe;
        estado.classe_apoio_id = dados.cabecalho?.classe_apoio_id || "";
        estado.especializacao_arma_id = dados.cabecalho?.especializacao_arma_id || "";
        estado.especializacao_arma_avancada_id = dados.cabecalho?.especializacao_arma_avancada_id || "";
        estado.maestria_arma_id = dados.cabecalho?.maestria_arma_id || "";
        estado.treinamento_arma_elfo_id = dados.cabecalho?.treinamento_arma_elfo_id || "";
        estado.bonus_atributo_nv15 = dados.cabecalho?.bonus_atributo_nv15 || estado.bonus_atributo_nv15 || "";
        estado.bonus_atributo_nv19_combatente = dados.cabecalho?.bonus_atributo_nv19_combatente || estado.bonus_atributo_nv19_combatente || "forca";
        if (dados.cabecalho?.nivel_entrada_apoio) {
          estado.nivel_entrada_apoio = Number(dados.cabecalho.nivel_entrada_apoio);
        }
        const selNv = document.getElementById("cc-nivel");
        if (selNv) selNv.value = String(estado.nivel);

        if (dados.magias?.conjurador && dados.magias.feiticos_por_circulo) {
          const mapaFeit = {};
          Object.entries(dados.magias.feiticos_por_circulo).forEach(([c, lista]) => {
            mapaFeit[c] = (lista || []).map((f) => f.id).filter(Boolean);
          });
          estado.feiticos_escolhidos = mapaFeit;
          const mapaPorClasse = {};
          (dados.magias.conjuracoes_por_classe || []).forEach((blk) => {
            const cidBlk = blk?.classe_conjuradora_id || blk?.classe_id;
            if (!cidBlk || !blk.feiticos_por_circulo) return;
            mapaPorClasse[cidBlk] = {};
            Object.entries(blk.feiticos_por_circulo).forEach(([c, lista]) => {
              mapaPorClasse[cidBlk][c] = (lista || []).map((f) => f.id).filter(Boolean);
            });
          });
          estado.feiticos_por_classe = mapaPorClasse;
        }

        renderizarControlesModoClasse();
        renderizarEquipamentosUI();
        renderizarEtapaMagias();
        atualizarResumosEtapas();
        renderizarFichaCC(dados);
        conectarBotoesFicha();
      } catch (err) {
        if (btnSubir) btnSubir.disabled = false;
        if (btnConfirmarApoio) btnConfirmarApoio.disabled = false;
        if (erroBox) {
          erroBox.textContent = err.message || String(err);
          erroBox.classList.remove("oculto");
        }
      }
    }

    function conectarBotoesFicha() {
      document.getElementById("btn-cc-subir-nivel")?.addEventListener("click", () => executarSubirNivelComEspecializacao(null));

      const painelAdotar = document.getElementById("cc-painel-adotar-apoio");
      const selAdotarApoio = document.getElementById("cc-adotar-apoio-select");
      const infoAdotarApoio = document.getElementById("cc-adotar-apoio-info");

      function atualizarInfoAdotarApoio() {
        if (!infoAdotarApoio || !selAdotarApoio || !estado.fichaAtual || !estado.opcoes) return;
        const cab = estado.fichaAtual.cabecalho || {};
        const classes = estado.opcoes.classes || [];
        const princ = classes.find((c) => c.id === cab.classe_id);
        const apoio = classes.find((c) => c.id === selAdotarApoio.value);
        const regras = estado.opcoes.multiclasse_regras || {};
        const tabDvMeia = regras.classe_e_meia?.tabela_dado_vida_principal_apoio || {};
        const dvPrinc = princ?.dado_vida || "d8";
        const dvNovo = princ && apoio
          ? (tabDvMeia[chaveDvClasse(princ)]?.[chaveDvClasse(apoio)] || chaveDvClasse(princ)).split("/")[0]
          : dvPrinc;
        const habsApoio = regras.classe_e_meia?.habilidades_como_apoio || {};
        let regraHab = "Ver tabela oficial de Classe-e-Meia.";
        if (apoio) {
          if ((habsApoio.todas || []).includes(apoio.id)) {
            regraHab = "Concede todas as habilidades da classe de apoio (Nv. 0: testes em +0 e 2 truques para conjuradores).";
          } else if (habsApoio[apoio.id]) {
            regraHab = habsApoio[apoio.id];
          }
        }
        const proxNv = (Number(cab.nivel) || 1) + 1;
        infoAdotarApoio.innerHTML = `<strong>Previsão no Nv. ${proxNv}:</strong> DV <strong>${escapeHtml(dvPrinc)}</strong> neste nível (futuros: <strong>${escapeHtml(dvNovo)}</strong>) • Apoio inicia no <strong>Nv. 0</strong>. ${escapeHtml(regraHab)}`;
      }

      document.getElementById("btn-cc-abrir-adotar-apoio")?.addEventListener("click", () => {
        if (!painelAdotar || !selAdotarApoio || !estado.fichaAtual || !estado.opcoes) return;
        const abrindo = painelAdotar.classList.contains("oculto");
        if (!abrindo) {
          painelAdotar.classList.add("oculto");
          return;
        }
        const cab = estado.fichaAtual.cabecalho || {};
        const classes = estado.opcoes.classes || [];
        const validas = classes.filter((c) =>
          ehApoioValidoClasseMeia(cab.classe_id, c.id, cab.raca_id, cab.linhagem_meio_elfo)
        );
        selAdotarApoio.innerHTML = validas
          .map((c) => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.nome)} (${c.dado_vida})</option>`)
          .join("");
        painelAdotar.classList.remove("oculto");
        atualizarInfoAdotarApoio();
      });

      selAdotarApoio?.addEventListener("change", atualizarInfoAdotarApoio);
      document.getElementById("btn-cc-cancelar-adotar-apoio")?.addEventListener("click", () => {
        painelAdotar?.classList.add("oculto");
      });
      document.getElementById("btn-cc-confirmar-adotar-apoio")?.addEventListener("click", () => {
        const apoioId = selAdotarApoio?.value;
        if (apoioId) executarSubirNivelComEspecializacao(apoioId);
      });
      document.getElementById("btn-cc-fechar-avanco")?.addEventListener("click", () => {
        document.getElementById("cc-avanco-nivel-banner")?.remove();
        if (estado.fichaAtual) delete estado.fichaAtual.ultimo_avanco_nivel;
      });
      document.getElementById("btn-cc-editar-passo")?.addEventListener("click", () => {
        alternarAbaCriacao("manual", { rolar: true });
      });
      document.getElementById("btn-cc-abrir-grimorio-ficha")?.addEventListener("click", () => {
        window.CCApp.grimorioUI?.abrirGrimorio({ origem: "ficha" });
      });
      document.querySelectorAll("[data-ver-magia-id]").forEach((btn) => {
        btn.addEventListener("click", () => {
          window.CCApp.grimorioUI?.abrirGrimorio({
            origem: "ficha",
            magiaId: btn.getAttribute("data-ver-magia-id"),
            circulo: btn.getAttribute("data-ver-magia-circ"),
          });
        });
      });
      document.getElementById("btn-cc-export-pdf")?.addEventListener("click", () => exportarFormato("pdf"));
      document.getElementById("btn-cc-export-docx")?.addEventListener("click", () => exportarFormato("docx"));
      document.getElementById("btn-cc-export-txt")?.addEventListener("click", () => exportarFormato("txt-pdf"));
      document.getElementById("btn-cc-imprimir")?.addEventListener("click", () => window.print());
    }
    window.CCApp.conectarBotoesFicha = conectarBotoesFicha;

    function sincronizarEstadoComPayloadProcedural(ficha) {
      const mp = ficha.meta_procedural || {};
      const pl = mp.payload_gerado || {};
      estado.metodo_geracao = pl.metodo_geracao || estado.metodo_geracao;
      estado.valoresBase = { ...(pl.atributos_base || estado.valoresBase) };
      estado.rolagens = mp.rolagens || [];
      estado.raca_id = pl.raca_id || estado.raca_id;
      estado.linhagem_meio_elfo = pl.linhagem_meio_elfo || "elfica";
      estado.atributo_secundario_meio_elfo = pl.atributo_secundario_meio_elfo || "";
      estado.classe_id = pl.classe_id || estado.classe_id;
      estado.papel_classe = pl.papel_classe || mp.papel_classe || "";
      estado.modo_classe = pl.modo_classe || "simples";
      estado.classes_secundarias_ids = [...(pl.classes_secundarias_ids || [])];
      estado.classe_apoio_id = pl.classe_apoio_id || "";
      estado.nivel_entrada_apoio = pl.nivel_entrada_apoio ? Number(pl.nivel_entrada_apoio) : 2;
      estado.nivel = Number(pl.nivel || 1);
      estado.disposicao_id = pl.disposicao_id || "neutro";
      estado.regra_pv = pl.regra_pv || estado.regra_pv;
      estado.primariosEscolhidos = [...(pl.primarios_escolhidos || [])];
      estado.armadura_id = pl.armadura_id || "";
      estado.escudo_id = pl.escudo_id || "";
      estado.elmo_id = pl.elmo_id || "";
      estado.armas_ids = [...(pl.armas_ids || [])];
      estado.itens_ids = [...(pl.itens_ids || [])];
      estado.especializacao_arma_id = pl.especializacao_arma_id || ficha.cabecalho?.especializacao_arma_id || "";
      estado.especializacao_arma_avancada_id = pl.especializacao_arma_avancada_id || ficha.cabecalho?.especializacao_arma_avancada_id || "";
      estado.maestria_arma_id = pl.maestria_arma_id || ficha.cabecalho?.maestria_arma_id || "";
      estado.treinamento_arma_elfo_id = pl.treinamento_arma_elfo_id || ficha.cabecalho?.treinamento_arma_elfo_id || "";
      estado.bonus_atributo_nv15 = pl.bonus_atributo_nv15 || ficha.cabecalho?.bonus_atributo_nv15 || "";
      estado.bonus_atributo_nv19_combatente = pl.bonus_atributo_nv19_combatente || ficha.cabecalho?.bonus_atributo_nv19_combatente || "forca";
      estado.modo_ouro = pl.modo_ouro || "manual";
      estado.ouro_manual_po = pl.ouro_manual_po ?? null;
      estado.modo_equipamentos = pl.modo_equipamentos || "procedural";
      estado.modo_feiticos = pl.modo_feiticos || "procedural";
      estado.auto_completar_feiticos = estado.modo_feiticos === "procedural";
      estado.feiticos_escolhidos = { ...(pl.feiticos_escolhidos || {}) };
      const mapaPorClasseProc = {};
      (ficha.magias?.conjuracoes_por_classe || []).forEach((blk) => {
        const cidBlk = blk?.classe_conjuradora_id || blk?.classe_id;
        if (!cidBlk || !blk.feiticos_por_circulo) return;
        mapaPorClasseProc[cidBlk] = {};
        Object.entries(blk.feiticos_por_circulo).forEach(([c, lista]) => {
          mapaPorClasseProc[cidBlk][c] = (lista || []).map((f) => f.id).filter(Boolean);
        });
      });
      estado.feiticos_por_classe = Object.keys(mapaPorClasseProc).length
        ? mapaPorClasseProc
        : { ...(pl.feiticos_por_classe || {}) };

      const setVal = (id, v) => {
        const el = document.getElementById(id);
        if (el) el.value = v ?? "";
      };
      setVal("cc-nome", pl.nome);
      setVal("cc-alcunha", pl.alcunha || ficha.cabecalho?.alcunha || "");
      setVal("cc-titulos", pl.titulos);
      estado.nomeEditadoManualmente = false;
      estado.tituloEditadoManualmente = false;
      setVal("cc-raca", estado.raca_id);
      setVal("cc-classe", estado.classe_id);
      setVal("cc-nivel", estado.nivel);
      setVal("cc-disposicao", estado.disposicao_id);
      setVal("cc-regra-pv", estado.regra_pv);
      setVal("cc-proc-regra-pv", estado.regra_pv);
      atualizarDescricaoHP(estado.regra_pv);
      setVal("cc-meio-elfo-linhagem", estado.linhagem_meio_elfo);
      setVal("cc-proc-metodo", estado.metodo_geracao);

      setVal("cc-modo-ouro", estado.modo_ouro);
      document.getElementById("cc-box-ouro-manual")?.classList.toggle("oculto", estado.modo_ouro !== "manual");
      if (estado.ouro_manual_po !== null) setVal("cc-ouro-manual", estado.ouro_manual_po);

      setVal("cc-modo-equipamentos", estado.modo_equipamentos);
      atualizarVisibilidadeModoEquipamentos();
      setVal("cc-modo-feiticos", estado.modo_feiticos);

      atributosUI.renderizarMetodosAtributos();
      atributosUI.renderizarGridAtributos(window.CCApp._onAtributosAlterados);
      atributosUI.renderizarPreviewOldSchool?.();
      renderizarControlesModoClasse();
      renderizarPrimariosSIEGE();
      renderizarControlesMeioElfo();
      window.CCApp._atualizarBoxesEpicosClasse = atualizarBoxesEpicosClasse;
    atualizarBoxEspecializacaoCombatente();
      renderizarEquipamentosUI();
      renderizarEtapaMagias();
      atualizarResumosEtapas();
    }

    async function executarProcedural(tudoAleatorio = false) {
      const erroBox = document.getElementById("cc-erro-geracao");
      if (erroBox) {
        erroBox.classList.add("oculto");
        erroBox.textContent = "";
      }
      try {
        const seedTxt = document.getElementById("cc-proc-seed")?.value?.trim();
        const nvProcRaw = document.getElementById("cc-proc-nivel")?.value || "1";
        const classeEscolhida = document.getElementById("cc-proc-classe")?.value || "";
        const papelClasseEscolhido = classeEscolhida
          ? (document.getElementById("cc-proc-papel")?.value || "aleatorio")
          : null;
        const modoClasseProc = document.getElementById("cc-proc-modo-classe")?.value || "simples";
        let procSecs = [];
        let procApoio = null;
        let procNivelEntrada = null;
        if (modoClasseProc === "multiclasse") {
          const s1 = document.getElementById("cc-proc-classe-sec-1")?.value || "";
          const boxS2 = document.getElementById("cc-proc-box-classe-sec-2");
          const s2 =
            boxS2 && !boxS2.classList.contains("oculto")
              ? (document.getElementById("cc-proc-classe-sec-2")?.value || "")
              : "";
          procSecs = [s1, s2].filter(Boolean);
        } else if (modoClasseProc === "classe_e_meia" || modoClasseProc === "classe_e_meia_tardia") {
          procApoio = document.getElementById("cc-proc-classe-apoio")?.value || null;
          if (modoClasseProc === "classe_e_meia_tardia") {
            const entTxt = document.getElementById("cc-proc-nivel-entrada-apoio")?.value || "";
            procNivelEntrada = entTxt ? Number(entTxt) : null;
          }
        }
        if (tudoAleatorio && estado.proceduralAleatorioTravado) {
          return;
        }
        const metodoProcAtual = document.getElementById("cc-proc-metodo")?.value || estado.metodo_geracao;
        const metodoEfetivo =
          !tudoAleatorio && metodoProcAtual === "aleatorio" && estado.metodoAleatorioSorteado
            ? estado.metodoAleatorioSorteado
            : metodoProcAtual;
        let attrsEnvio = null;
        let rolsEnvio = null;
        if (!tudoAleatorio && atributosUI.ehMetodoRolagemAleatoria?.(metodoEfetivo)) {
          if (!atributosUI.metodoJaRolado?.(metodoEfetivo)) {
            estado.metodo_geracao = metodoEfetivo;
            await atributosUI.rolarOuInicializarAtributos();
          }
          const travado = estado.rolagensTravadas?.[metodoEfetivo];
          if (travado) {
            attrsEnvio = { ...travado.valores };
            rolsEnvio = Array.isArray(travado.rolagens) ? travado.rolagens : null;
          }
        }
        const alcunhaProc = (document.getElementById("cc-proc-alcunha")?.value || "").trim();
        const body = tudoAleatorio
          ? {
              metodo_geracao: "aleatorio",
              alcunha: alcunhaProc,
              papel: "qualquer",
              papel_classe: "aleatorio",
              classe_id: "aleatorio",
              raca_id: "aleatorio",
              nivel: nvProcRaw.startsWith("aleatorio") ? nvProcRaw : "aleatorio",
              disposicao_id: "aleatorio",
              regra_pv: "aleatorio",
              modo_equipamentos: "aleatorio",
              modo_feiticos: "aleatorio",
              seed: seedTxt ? Number(seedTxt) : null,
            }
          : {
              metodo_geracao: metodoEfetivo,
              alcunha: alcunhaProc,
              ...(attrsEnvio
                ? {
                    atributos_base: attrsEnvio,
                    rolagens: rolsEnvio,
                  }
                : {}),
              papel: "qualquer",
              papel_classe: papelClasseEscolhido,
              classe_id: classeEscolhida || null,
              modo_classe: modoClasseProc,
              classes_secundarias_ids: procSecs,
              classe_apoio_id: procApoio,
              nivel_entrada_apoio: procNivelEntrada,
              raca_id: document.getElementById("cc-proc-raca")?.value || null,
              nivel: nvProcRaw.startsWith("aleatorio") ? nvProcRaw : (parseInt(nvProcRaw, 10) || 1),
              regra_pv: document.getElementById("cc-proc-regra-pv")?.value || estado.regra_pv,
              modo_equipamentos: estado.modo_equipamentos === "manual" ? "procedural" : estado.modo_equipamentos,
              modo_feiticos: estado.modo_feiticos === "manual" ? "procedural" : estado.modo_feiticos,
              seed: seedTxt ? Number(seedTxt) : null,
            };
        const r = await fetch("/api/cc/procedural", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
        const ficha = await r.json();
        if (!r.ok) throw new Error(ficha.erro || "Erro ao gerar personagem procedural.");

        estado.fichaAtual = ficha;
        const metodoGerado = ficha.meta_procedural?.payload_gerado?.metodo_geracao;
        const attrsGerados = ficha.meta_procedural?.payload_gerado?.atributos_base;
        if (!tudoAleatorio && metodoProcAtual === "aleatorio" && metodoGerado && !estado.metodoAleatorioSorteado) {
          estado.metodoAleatorioSorteado = metodoGerado;
        }
        if (
          metodoGerado &&
          attrsGerados &&
          atributosUI.ehMetodoRolagemAleatoria?.(metodoGerado) &&
          !atributosUI.metodoJaRolado?.(metodoGerado)
        ) {
          estado.rolagensTravadas = estado.rolagensTravadas || {};
          estado.rolagensTravadas[metodoGerado] = {
            valores: { ...attrsGerados },
            rolagens: [...(ficha.meta_procedural?.rolagens || [])],
            sugestoes_classes: [],
          };
        }
        if (tudoAleatorio) {
          estado.proceduralAleatorioTravado = true;
          ["btn-cc-aleatorio-total", "btn-cc-gerar-aleatorio"].forEach((idBtn) => {
            const btn = document.getElementById(idBtn);
            if (!btn) return;
            btn.disabled = true;
            btn.textContent = "🔒 Aleatório Gerado";
            btn.title = "Ficha aleatória já gerada nesta sessão. Para rolar novamente, saia em '← Sistemas' e inicie uma nova ficha.";
          });
        }
        sincronizarEstadoComPayloadProcedural(ficha);
        renderizarFichaCC(ficha);
        conectarBotoesFicha();
        document.getElementById("cc-ficha-pronta")?.scrollIntoView({ behavior: "smooth", block: "start" });
      } catch (err) {
        if (erroBox) {
          erroBox.textContent = err.message || String(err);
          erroBox.classList.remove("oculto");
        }
      }
    }

    document.getElementById("btn-cc-procedural")?.addEventListener("click", () => executarProcedural(false));
    document.getElementById("btn-cc-aleatorio-total")?.addEventListener("click", () => executarProcedural(true));
    document.getElementById("btn-cc-gerar-aleatorio")?.addEventListener("click", () => executarProcedural(true));

    function atualizarCardConceitoCombinado(selectId, cardId, lista) {
      const sel = document.getElementById(selectId);
      const card = document.getElementById(cardId);
      if (!sel || !card) return;
      const conc = lista.find((c) => c.id === sel.value) || null;
      if (conc) {
        card.innerHTML = renderizarCardConceitoHtml(conc);
        card.classList.remove("oculto");
      } else {
        card.innerHTML = "";
        card.classList.add("oculto");
      }
    }

    function atualizarTudoPorClasseOuRaca() {
      renderizarControlesModoClasse();
      renderizarPrimariosSIEGE();
      renderizarControlesMeioElfo();
      atributosUI.renderizarGridAtributos(window.CCApp._onAtributosAlterados);
      renderizarEtapaMagias();
      renderizarEquipamentosUI();
      window.CCApp._atualizarBoxesEpicosClasse = atualizarBoxesEpicosClasse;
    atualizarBoxEspecializacaoCombatente();
      atualizarResumosEtapas();
    }

    const _IDS_MUNICAO_SEM_ESP = new Set(["flecha", "flecha_prata", "virote"]);
    let _espModalContexto = null;
    let _epicoModalContexto = null;

    function obterContextoCombatente(override = null) {
      const modo = override?.modo_classe || estado.modo_classe || "simples";
      const classesIds = override?.classes_ids
        ? [...override.classes_ids]
        : obterClassesAtuais().map((c) => c.id);
      const temCombatente = classesIds.includes("combatente");
      const comoApoio =
        (modo === "classe_e_meia" || modo === "classe_e_meia_tardia") &&
        classesIds.length >= 2 &&
        classesIds[1] === "combatente";
      const nvRaw = override?.nivel !== undefined ? override.nivel : estado.nivel;
      let nvNum = parseInt(nvRaw, 10);
      if (Number.isNaN(nvNum)) nvNum = 1;
      let nvComb = nvNum;
      if (comoApoio) {
        if (modo === "classe_e_meia_tardia") {
          const ent = parseInt(override?.nivel_entrada_apoio ?? estado.nivel_entrada_apoio, 10) || nvNum;
          nvComb = nvNum <= ent ? 0 : Math.max(0, Math.floor((nvNum - ent + 1) / 2));
        } else {
          nvComb = Math.max(0, Math.floor(nvNum / 2));
        }
      }
      return { modo, classesIds, temCombatente, comoApoio, nvNum, nvComb };
    }

    function obterArmasElegiveisEspecializacaoUI(modo, classesIds) {
      if (!estado.opcoes) return [];
      const classes = estado.opcoes.classes || [];
      const eq = estado.opcoes.equipamentos || {};
      const todasArmas = [...(eq.armas_corpo_a_corpo || []), ...(eq.armas_projeteis || [])];

      const comoApoio =
        (modo === "classe_e_meia" || modo === "classe_e_meia_tardia") &&
        classesIds.length >= 2 &&
        classesIds[1] === "combatente";

      const permitidosSet = new Set();
      if (comoApoio) {
        const princ = classes.find((c) => c.id === classesIds[0]);
        (princ?.proficiencias_ids?.armas || []).forEach((id) => permitidosSet.add(id));
      } else {
        classesIds.forEach((cid) => {
          const cls = classes.find((c) => c.id === cid);
          (cls?.proficiencias_ids?.armas || []).forEach((id) => permitidosSet.add(id));
        });
      }

      return todasArmas.filter((a) => permitidosSet.has(a.id) && !_IDS_MUNICAO_SEM_ESP.has(a.id));
    }

    function nomeArmaPorId(armaId) {
      if (!armaId || !estado.opcoes) return "";
      const eq = estado.opcoes.equipamentos || {};
      const todas = [...(eq.armas_corpo_a_corpo || []), ...(eq.armas_projeteis || [])];
      return todas.find((a) => a.id === armaId)?.nome || armaId;
    }

    function calcularBonusEspUI(nvComb, temAvancada) {
      let bonus1 = 0;
      if (nvComb >= 19) bonus1 = 3;
      else if (nvComb >= 7) bonus1 = 2;
      else if (nvComb >= 1) bonus1 = 1;
      const bonus2 = temAvancada ? (nvComb >= 19 ? 2 : 1) : 0;
      return { bonus1, bonus2 };
    }

    function atualizarBoxesEpicosClasse() {
      const modo = estado.modo_classe || "simples";
      const classesAtuais = obterClassesAtuais();
      const classesIds = classesAtuais.map((c) => c.id);
      const ehMeia = modo === "classe_e_meia" || modo === "classe_e_meia_tardia";
      const nv = parseInt(estado.nivel, 10) || 1;

      const boxNv15 = document.getElementById("cc-box-bonus-nv15");
      const selNv15 = document.getElementById("cc-bonus-nv15");
      const ativoNv15 = nv >= 15 && classesAtuais.length > 0;
      if (boxNv15) boxNv15.classList.toggle("oculto", !ativoNv15);
      if (selNv15) {
        if (!ativoNv15) {
          estado.bonus_atributo_nv15 = "";
          selNv15.innerHTML = "";
        } else {
          const primarios = window.CCApp.atributosUI?.obterPrimariosEfetivos?.() || [];
          const attrPrinc = classesAtuais[0]?.atributo_principal || primarios[0] || "forca";
          const listaOpts = primarios.length ? primarios : [attrPrinc];
          selNv15.innerHTML = listaOpts
            .map((aid) => {
              const nomeAttr = NOMES_ATRIBUTOS[aid] || aid;
              const tag = aid === attrPrinc ? " (+1 permanente — padrão da classe)" : " (+1 permanente)";
              return `<option value="${escapeHtml(aid)}">${escapeHtml(nomeAttr)}${tag}</option>`;
            })
            .join("");
          if (!estado.bonus_atributo_nv15 || !listaOpts.includes(estado.bonus_atributo_nv15)) {
            estado.bonus_atributo_nv15 = listaOpts.includes(attrPrinc) ? attrPrinc : listaOpts[0];
          }
          selNv15.value = estado.bonus_atributo_nv15;
        }
      }

      const boxNv19 = document.getElementById("cc-box-bonus-nv19-combatente");
      const selNv19 = document.getElementById("cc-bonus-nv19-combatente");
      const combAtivoNv19 =
        classesIds.includes("combatente") &&
        !(ehMeia && classesIds.length >= 2 && classesIds[1] === "combatente") &&
        nv >= 19;
      if (boxNv19) boxNv19.classList.toggle("oculto", !combAtivoNv19);
      if (selNv19) {
        if (!combAtivoNv19) {
          estado.bonus_atributo_nv19_combatente = "forca";
        }
        selNv19.value = estado.bonus_atributo_nv19_combatente || "forca";
      }

      const boxLut = document.getElementById("cc-box-maestria-lutador");
      const selLut = document.getElementById("cc-maestria-arma-lutador");
      const lutAtivoNv20 =
        classesIds.includes("lutador") &&
        !(ehMeia && classesIds.length >= 2 && classesIds[1] === "lutador") &&
        nv >= 20;
      if (boxLut) boxLut.classList.toggle("oculto", !lutAtivoNv20);
      if (selLut) {
        if (!lutAtivoNv20) {
          estado.maestria_arma_id = "";
        } else if (estado.opcoes) {
          const clsLut = (estado.opcoes.classes || []).find((c) => c.id === "lutador");
          const armasPermitidas = new Set(
            (clsLut?.proficiencias_ids?.armas || []).filter((id) => !_IDS_MUNICAO_SEM_ESP.has(id))
          );
          const eq = estado.opcoes.equipamentos || {};
          const armasLista = [...(eq.armas_corpo_a_corpo || []), ...(eq.armas_projeteis || [])]
            .filter((a) => armasPermitidas.has(a.id))
            .sort((a, b) => String(a.nome || "").localeCompare(String(b.nome || ""), "pt-BR"));
          selLut.innerHTML =
            '<option value="">Automática (arma equipada / padrão)</option>' +
            armasLista
              .map((a) => `<option value="${escapeHtml(a.id)}">${escapeHtml(a.nome)}</option>`)
              .join("");
          if (estado.maestria_arma_id && !armasPermitidas.has(estado.maestria_arma_id)) {
            estado.maestria_arma_id = "";
          }
          selLut.value = estado.maestria_arma_id || "";
        }
      }

      const boxElfo = document.getElementById("cc-box-treinamento-elfo");
      const selElfo = document.getElementById("cc-treinamento-arma-elfo");
      const ehElfo = estado.raca_id === "elfo";
      if (boxElfo) boxElfo.classList.toggle("oculto", !ehElfo);
      if (selElfo) {
        if (!ehElfo) {
          estado.treinamento_arma_elfo_id = "";
        }
        selElfo.value = estado.treinamento_arma_elfo_id || "";
      }
    }

    function atualizarBoxEspecializacaoCombatente() {
      atualizarBoxesEpicosClasse();
      const box = document.getElementById("cc-box-especializacao-combatente");
      const texto = document.getElementById("cc-esp-resumo-texto");
      if (!box || !texto) return;

      const ctx = obterContextoCombatente();
      if (!ctx.temCombatente) {
        box.classList.add("oculto");
        estado.especializacao_arma_id = "";
        estado.especializacao_arma_avancada_id = "";
        return;
      }

      const elegiveis = obterArmasElegiveisEspecializacaoUI(ctx.modo, ctx.classesIds);
      const elegSet = new Set(elegiveis.map((a) => a.id));
      if (estado.especializacao_arma_id && !elegSet.has(estado.especializacao_arma_id)) {
        estado.especializacao_arma_id = "";
      }
      if (estado.especializacao_arma_avancada_id && !elegSet.has(estado.especializacao_arma_avancada_id)) {
        estado.especializacao_arma_avancada_id = "";
      }

      const temAvancada = !ctx.comoApoio && ctx.nvComb >= 13;
      if (temAvancada && estado.especializacao_arma_id && !estado.especializacao_arma_avancada_id) {
        estado.especializacao_arma_avancada_id = estado.especializacao_arma_id;
      }

      const { bonus1, bonus2 } = calcularBonusEspUI(ctx.nvComb, temAvancada);
      const nome1 = nomeArmaPorId(estado.especializacao_arma_id);
      const nome2 = nomeArmaPorId(estado.especializacao_arma_avancada_id);

      if (!nome1) {
        texto.innerHTML = ctx.nvComb <= 0
          ? `Apoio Nv. 0 (bônus +0 até o Apoio Nv. 1). <em>Clique ao lado para escolher sua arma desde já.</em>`
          : `Nenhuma arma selecionada (concede <strong>+${bonus1}/+${bonus1}</strong> ataque e dano).`;
      } else if (ctx.nvComb <= 0) {
        texto.innerHTML = `<strong>${escapeHtml(nome1)}</strong> — Apoio Nv. 0 (bônus +0; ativa <strong>+1/+1</strong> no Apoio Nv. 1).`;
      } else if (temAvancada && nome2) {
        if (estado.especializacao_arma_avancada_id === estado.especializacao_arma_id) {
          const tot = bonus1 + bonus2;
          texto.innerHTML = `<strong>${escapeHtml(nome1)}</strong>: <strong>+${tot} ataque / +${tot} dano</strong> (+${bonus1} base + +${bonus2} Avançada acumulada).`;
        } else {
          texto.innerHTML = `1ª: <strong>${escapeHtml(nome1)}</strong> (+${bonus1}/+${bonus1}) • 2ª (Avançada): <strong>${escapeHtml(nome2)}</strong> (+${bonus2}/+${bonus2}).`;
        }
      } else {
        texto.innerHTML = `<strong>${escapeHtml(nome1)}</strong>: <strong>+${bonus1} ataque / +${bonus1} dano</strong>.`;
      }

      box.classList.remove("oculto");
    }

    function abrirModalEspecializacao(opcoesModal = {}) {
      const modal = document.getElementById("cc-modal-especializacao");
      const listaEl = document.getElementById("cc-esp-lista");
      const buscaEl = document.getElementById("cc-esp-busca");
      const tabsAv = document.getElementById("cc-esp-modal-avancada-tabs");
      const acumBox = document.getElementById("cc-esp-avancada-acumular-box");
      const selAtualEl = document.getElementById("cc-esp-selecao-atual");
      const subtitEl = document.getElementById("cc-esp-modal-subtitulo");
      if (!modal || !listaEl) return;

      const ctx = obterContextoCombatente(opcoesModal);
      if (!ctx.temCombatente) return;

      const temAvancada = !ctx.comoApoio && ctx.nvComb >= 13;
      const elegiveis = obterArmasElegiveisEspecializacaoUI(ctx.modo, ctx.classesIds);

      _espModalContexto = {
        ctx,
        temAvancada,
        elegiveis,
        slotAtivo: opcoesModal.slotInicial === 2 && temAvancada ? 2 : 1,
        catAtiva: "todas",
        arma1Temp: opcoesModal.arma1Inicial !== undefined ? opcoesModal.arma1Inicial : (estado.especializacao_arma_id || ""),
        arma2Temp: opcoesModal.arma2Inicial !== undefined ? opcoesModal.arma2Inicial : (estado.especializacao_arma_avancada_id || ""),
        aoConfirmar: typeof opcoesModal.aoConfirmar === "function" ? opcoesModal.aoConfirmar : null,
      };

      if (subtitEl) {
        const regraApoio = ctx.comoApoio
          ? " Como Classe de Apoio, a arma deve ser permitida pela Classe Principal."
          : "";
        subtitEl.textContent = `Selecione sua arma de melhoria (+1/+1 Nv. 1–6, +2/+2 Nv. 7–18, +3/+3 Nv. 19+).${regraApoio}`;
      }
      if (buscaEl) buscaEl.value = "";
      document.querySelectorAll("#cc-esp-cat-tabs [data-esp-cat]").forEach((b) => {
        b.classList.toggle("ativo", b.getAttribute("data-esp-cat") === "todas");
      });
      tabsAv?.classList.toggle("oculto", !temAvancada);

      function renderListaModal() {
        if (!_espModalContexto) return;
        const { slotAtivo, catAtiva, elegiveis: armasDisp, temAvancada: temAv, ctx: c } = _espModalContexto;
        const termo = (buscaEl?.value || "").trim().toLowerCase();

        document.querySelectorAll("#cc-esp-modal-avancada-tabs [data-esp-slot]").forEach((b) => {
          const ativo = Number(b.getAttribute("data-esp-slot")) === slotAtivo;
          b.classList.toggle("ativo", ativo);
          b.setAttribute("aria-selected", String(ativo));
        });
        acumBox?.classList.toggle("oculto", !(temAv && slotAtivo === 2 && Boolean(_espModalContexto.arma1Temp)));

        const filtradas = armasDisp.filter((a) => {
          if (catAtiva !== "todas" && a.categoria !== catAtiva) return false;
          if (termo && !String(a.nome || "").toLowerCase().includes(termo)) return false;
          return true;
        });

        const selecionadoId = slotAtivo === 2 ? _espModalContexto.arma2Temp : _espModalContexto.arma1Temp;
        listaEl.innerHTML = filtradas.length
          ? filtradas
              .map((a) => {
                const ativo = a.id === selecionadoId ? " ativo" : "";
                const catTxt = a.categoria === "armas_projeteis" ? "À Distância" : "Corpo a Corpo";
                const danoTxt = a.dano ? `Dano ${a.dano}` : "";
                const alcTxt = a.distancia ? ` • Alc. ${a.distancia}` : "";
                return `
                  <button type="button" class="cc-esp-arma-card${ativo}" data-esp-arma-id="${escapeHtml(a.id)}" role="option" aria-selected="${a.id === selecionadoId}">
                    <strong>${escapeHtml(a.nome)}</strong>
                    <small>${escapeHtml(catTxt)} • ${escapeHtml(danoTxt)}${escapeHtml(alcTxt)} • ${escapeHtml(a.custo || "")}</small>
                  </button>
                `;
              })
              .join("")
          : `<p class="cc-nota" style="grid-column:1/-1">Nenhuma arma encontrada para os filtros aplicados.</p>`;

        const { bonus1, bonus2 } = calcularBonusEspUI(c.nvComb, temAv);
        const n1 = nomeArmaPorId(_espModalContexto.arma1Temp);
        const n2 = nomeArmaPorId(_espModalContexto.arma2Temp);
        if (selAtualEl) {
          if (!n1) {
            selAtualEl.textContent = "Toque em uma arma acima para selecionar.";
          } else if (temAv) {
            const eff2 = n2 || n1;
            const acum = (_espModalContexto.arma2Temp || _espModalContexto.arma1Temp) === _espModalContexto.arma1Temp;
            selAtualEl.textContent = acum
              ? `1ª + Avançada acumulada: ${n1} (+${bonus1 + bonus2}/+${bonus1 + bonus2})`
              : `1ª: ${n1} (+${bonus1}/+${bonus1}) • 2ª: ${eff2} (+${bonus2}/+${bonus2})`;
          } else {
            selAtualEl.textContent = `Selecionada: ${n1} (${bonus1 > 0 ? `+${bonus1}/+${bonus1}` : "Apoio Nv. 0"})`;
          }
        }
      }

      _espModalContexto.renderLista = renderListaModal;
      renderListaModal();

      modal.hidden = false;
      modal.classList.remove("oculto");
      window.CCApp.navegacao?.empilharCamada("modal_especializacao", _fecharModalEspecializacaoDOM);
      buscaEl?.focus();
    }

    function _fecharModalEspecializacaoDOM() {
      const modal = document.getElementById("cc-modal-especializacao");
      if (!modal) return;
      modal.classList.add("oculto");
      modal.hidden = true;
      _espModalContexto = null;
    }

    function fecharModalEspecializacao() {
      if (window.CCApp.navegacao) {
        window.CCApp.navegacao.fecharCamada("modal_especializacao", _fecharModalEspecializacaoDOM);
      } else {
        _fecharModalEspecializacaoDOM();
      }
    }

    function abrirModalEscolhasEpicasNivel(opcoes = {}) {
      const modal = document.getElementById("cc-modal-epico-nivel");
      const tituloEl = document.getElementById("cc-epico-modal-titulo");
      const secNv15 = document.getElementById("cc-epico-sec-nv15");
      const selNv15 = document.getElementById("cc-epico-select-nv15");
      const secNv19 = document.getElementById("cc-epico-sec-nv19");
      const selNv19 = document.getElementById("cc-epico-select-nv19");
      const secNv20 = document.getElementById("cc-epico-sec-nv20");
      const selNv20 = document.getElementById("cc-epico-select-nv20");
      if (!modal) {
        if (typeof opcoes.aoConfirmar === "function") opcoes.aoConfirmar(null);
        return;
      }

      const ficha = opcoes.ficha || estado.fichaAtual || {};
      const attrsMapa = ficha.atributos?.atributos || {};
      const precisaNv15 = Boolean(opcoes.precisaNv15);
      const precisaNv19Comb = Boolean(opcoes.precisaNv19Comb);
      const precisaNv20Lut = Boolean(opcoes.precisaNv20Lut);

      if (tituloEl) {
        tituloEl.textContent = `★ Escolha Épica — Nível ${Number(opcoes.proxNv) || ""}`;
      }

      if (secNv15) secNv15.classList.toggle("oculto", !precisaNv15);
      if (precisaNv15 && selNv15) {
        const primarios = ORDEM_ATRIBUTOS.filter((aid) => Boolean(attrsMapa[aid]?.primario));
        const cidPrinc = opcoes.cidsAtual?.[0] || ficha.cabecalho?.classe_id;
        const clsPrinc = (estado.opcoes?.classes || []).find((c) => c.id === cidPrinc);
        const attrPrinc = clsPrinc?.atributo_principal || primarios[0] || "forca";
        const optsNv15 = primarios.length ? primarios : [attrPrinc];
        selNv15.innerHTML = optsNv15
          .map((aid) => {
            const nomeAttr = NOMES_ATRIBUTOS[aid] || aid;
            const valAtual = Number(attrsMapa[aid]?.valor ?? 10);
            const tag = aid === attrPrinc ? " — padrão da classe" : "";
            return `<option value="${escapeHtml(aid)}">${escapeHtml(nomeAttr)} (${valAtual} → ${valAtual + 1}, +1 permanente${tag})</option>`;
          })
          .join("");
        selNv15.value = optsNv15.includes(attrPrinc) ? attrPrinc : optsNv15[0];
      }

      if (secNv19) secNv19.classList.toggle("oculto", !precisaNv19Comb);
      if (precisaNv19Comb && selNv19) {
        selNv19.innerHTML = ["forca", "destreza"]
          .map((aid) => {
            const nomeAttr = NOMES_ATRIBUTOS[aid] || aid;
            const valAtual = Number(attrsMapa[aid]?.valor ?? 10);
            return `<option value="${escapeHtml(aid)}">${escapeHtml(nomeAttr)} (${valAtual} → ${valAtual + 1}, +1 permanente)</option>`;
          })
          .join("");
        selNv19.value = "forca";
      }

      if (secNv20) secNv20.classList.toggle("oculto", !precisaNv20Lut);
      if (precisaNv20Lut && selNv20) {
        const clsLut = (estado.opcoes?.classes || []).find((c) => c.id === "lutador");
        const armasPermitidas = new Set(
          (clsLut?.proficiencias_ids?.armas || []).filter((id) => !_IDS_MUNICAO_SEM_ESP.has(id))
        );
        const eq = estado.opcoes?.equipamentos || {};
        const armasLista = [...(eq.armas_corpo_a_corpo || []), ...(eq.armas_projeteis || [])]
          .filter((a) => armasPermitidas.has(a.id))
          .sort((a, b) => String(a.nome || "").localeCompare(String(b.nome || ""), "pt-BR"));
        selNv20.innerHTML =
          '<option value="">Automática (arma equipada / padrão)</option>' +
          armasLista
            .map((a) => `<option value="${escapeHtml(a.id)}">${escapeHtml(a.nome)}</option>`)
            .join("");
        const eqArmas = ficha.equipamentos?.armas || [];
        const armaEq = eqArmas.find((a) => a && armasPermitidas.has(a.id));
        selNv20.value = armaEq ? armaEq.id : "";
      }

      _epicoModalContexto = {
        precisaNv15,
        precisaNv19Comb,
        precisaNv20Lut,
        aoConfirmar: typeof opcoes.aoConfirmar === "function" ? opcoes.aoConfirmar : null,
      };

      modal.hidden = false;
      modal.classList.remove("oculto");
      window.CCApp.navegacao?.empilharCamada("modal_epico", _fecharModalEscolhasEpicasNivelDOM);
      const primeiroFoco = precisaNv15 ? selNv15 : precisaNv19Comb ? selNv19 : selNv20;
      primeiroFoco?.focus();
    }

    function _fecharModalEscolhasEpicasNivelDOM() {
      const modal = document.getElementById("cc-modal-epico-nivel");
      if (!modal) return;
      modal.classList.add("oculto");
      modal.hidden = true;
      _epicoModalContexto = null;
    }

    function fecharModalEscolhasEpicasNivel() {
      if (window.CCApp.navegacao) {
        window.CCApp.navegacao.fecharCamada("modal_epico", _fecharModalEscolhasEpicasNivelDOM);
      } else {
        _fecharModalEscolhasEpicasNivelDOM();
      }
    }

    function maybeAbrirPopupEspecializacaoManual() {
      const formManual = document.getElementById("form-cc-gerador");
      if (!formManual || formManual.classList.contains("oculto")) return;
      const ctx = obterContextoCombatente();
      if (!ctx.temCombatente) return;
      if (!estado.especializacao_arma_id) {
        abrirModalEspecializacao({ origem: "manual" });
      }
    }

    function limparOuroRoladoSeClasseMudou() {
      estado.ouro_rolado_po = null;
      estado.ouro_rolagem_detalhe = "";
    }

    // Eventos dos controles
    selRaca?.addEventListener("change", () => {
      estado.raca_id = selRaca.value;
      atualizarTudoPorClasseOuRaca();
    });

    document.getElementById("cc-meio-elfo-linhagem")?.addEventListener("change", (e) => {
      estado.linhagem_meio_elfo = e.target.value;
      atualizarTudoPorClasseOuRaca();
    });

    document.getElementById("cc-meio-elfo-secundario")?.addEventListener("change", (e) => {
      estado.atributo_secundario_meio_elfo = e.target.value;
    });

    document.getElementById("cc-nome")?.addEventListener("input", () => {
      estado.nomeEditadoManualmente = true;
    });

    document.getElementById("cc-titulos")?.addEventListener("input", () => {
      estado.tituloEditadoManualmente = true;
    });

    document.getElementById("btn-cc-sortear-nome")?.addEventListener("click", () => {
      const inputNome = document.getElementById("cc-nome");
      if (!inputNome) return;
      inputNome.value = sortearNomeParaClasse(estado.classe_id, inputNome.value);
      estado.nomeEditadoManualmente = false;
    });

    document.getElementById("btn-cc-sortear-titulo")?.addEventListener("click", () => {
      const inputTitulos = document.getElementById("cc-titulos");
      if (!inputTitulos) return;
      inputTitulos.value = sortearTituloParaClasse(estado.classe_id, inputTitulos.value);
      estado.tituloEditadoManualmente = false;
    });

    document.getElementById("btn-cc-sortear-alcunha")?.addEventListener("click", () => {
      const inputAlcunha = document.getElementById("cc-alcunha");
      if (!inputAlcunha) return;
      inputAlcunha.value = sortearAlcunha(inputAlcunha.value);
    });

    document.getElementById("btn-cc-proc-sortear-alcunha")?.addEventListener("click", () => {
      const inputAlcunha = document.getElementById("cc-proc-alcunha");
      if (!inputAlcunha) return;
      inputAlcunha.value = sortearAlcunha(inputAlcunha.value);
    });

    selClasse?.addEventListener("change", () => {
      estado.classe_id = selClasse.value;
      estado.papel_classe = "";
      estado.feiticos_escolhidos = {};
      estado.feiticos_por_classe = {};
      limparOuroRoladoSeClasseMudou();
      atualizarTudoPorClasseOuRaca();
      aplicarIdentidadeAleatoriaParaClasse(estado.classe_id, { forcarNome: false, forcarTitulo: false });
      maybeAbrirPopupEspecializacaoManual();
    });

    selModoClasse?.addEventListener("change", () => {
      estado.modo_classe = selModoClasse.value;
      estado.feiticos_escolhidos = {};
      estado.feiticos_por_classe = {};
      limparOuroRoladoSeClasseMudou();
      atualizarTudoPorClasseOuRaca();
      maybeAbrirPopupEspecializacaoManual();
    });

    document.getElementById("cc-classe-sec-1")?.addEventListener("change", (e) => {
      const sec2 = estado.classes_secundarias_ids?.[1] || "";
      estado.classes_secundarias_ids = [e.target.value, sec2].filter((x, i, arr) => x && arr.indexOf(x) === i);
      estado.feiticos_escolhidos = {};
      estado.feiticos_por_classe = {};
      limparOuroRoladoSeClasseMudou();
      atualizarTudoPorClasseOuRaca();
      maybeAbrirPopupEspecializacaoManual();
    });

    document.getElementById("cc-classe-sec-2")?.addEventListener("change", (e) => {
      const sec1 = estado.classes_secundarias_ids?.[0] || "";
      estado.classes_secundarias_ids = [sec1, e.target.value].filter(Boolean);
      estado.feiticos_escolhidos = {};
      estado.feiticos_por_classe = {};
      limparOuroRoladoSeClasseMudou();
      atualizarTudoPorClasseOuRaca();
      maybeAbrirPopupEspecializacaoManual();
    });

    document.getElementById("cc-classe-apoio")?.addEventListener("change", (e) => {
      estado.classe_apoio_id = e.target.value;
      estado.feiticos_escolhidos = {};
      estado.feiticos_por_classe = {};
      limparOuroRoladoSeClasseMudou();
      atualizarTudoPorClasseOuRaca();
      maybeAbrirPopupEspecializacaoManual();
    });

    document.getElementById("cc-nivel-entrada-apoio")?.addEventListener("change", (e) => {
      estado.nivel_entrada_apoio = Math.max(2, parseInt(e.target.value, 10) || 2);
      estado.feiticos_escolhidos = {};
      renderizarControlesModoClasse();
      renderizarEtapaMagias();
      window.CCApp._atualizarBoxesEpicosClasse = atualizarBoxesEpicosClasse;
    atualizarBoxEspecializacaoCombatente();
      atualizarResumosEtapas();
    });

    document.getElementById("cc-conceito-multiclasse")?.addEventListener("change", (e) => {
      const conceitosMulti = obterConceitosMulticlasse();
      const conc = conceitosMulti.find((c) => c.id === e.target.value);
      atualizarCardConceitoCombinado("cc-conceito-multiclasse", "cc-conceito-multiclasse-card", conceitosMulti);
      if (!conc) return;
      if (conc.requer_humano && estado.raca_id !== "humano") {
        estado.raca_id = "humano";
        if (selRaca) selRaca.value = "humano";
      }
      estado.classe_id = conc.classe_id;
      if (selClasse) selClasse.value = conc.classe_id;
      estado.classes_secundarias_ids = [...conc.secs];
      estado.feiticos_escolhidos = {};
      limparOuroRoladoSeClasseMudou();
      atualizarTudoPorClasseOuRaca();
      maybeAbrirPopupEspecializacaoManual();
    });

    document.getElementById("cc-conceito-classe-meia")?.addEventListener("change", (e) => {
      const conceitosMeia = obterConceitosClasseMeia();
      const conc = conceitosMeia.find((c) => c.id === e.target.value);
      atualizarCardConceitoCombinado("cc-conceito-classe-meia", "cc-conceito-classe-meia-card", conceitosMeia);
      if (!conc) return;
      estado.classe_id = conc.classe_id;
      if (selClasse) selClasse.value = conc.classe_id;
      estado.classe_apoio_id = conc.apoio_id;
      estado.feiticos_escolhidos = {};
      limparOuroRoladoSeClasseMudou();
      atualizarTudoPorClasseOuRaca();
      maybeAbrirPopupEspecializacaoManual();
    });

    document.getElementById("cc-nivel")?.addEventListener("change", (e) => {
      const val = e.target.value;
      if (val === "aleatorio" || val === "aleatorio_24") {
        estado.nivel = val;
      } else {
        let nv = parseInt(val, 10) || 1;
        nv = Math.max(1, Math.min(24, nv));
        e.target.value = String(nv);
        estado.nivel = nv;
      }
      renderizarControlesModoClasse();
      renderizarEtapaMagias();
      atualizarBoxEspecializacaoCombatente();
      atualizarResumoEquipamentosAoVivo();
      atualizarResumosEtapas();
    });

    document.getElementById("cc-bonus-nv15")?.addEventListener("change", (e) => {
      estado.bonus_atributo_nv15 = e.target.value || "";
      renderizarEtapaMagias();
      atualizarResumoEquipamentosAoVivo();
    });
    document.getElementById("cc-bonus-nv19-combatente")?.addEventListener("change", (e) => {
      estado.bonus_atributo_nv19_combatente = e.target.value || "forca";
      renderizarEtapaMagias();
      atualizarResumoEquipamentosAoVivo();
    });
    document.getElementById("cc-maestria-arma-lutador")?.addEventListener("change", (e) => {
      estado.maestria_arma_id = e.target.value || "";
    });
    document.getElementById("cc-treinamento-arma-elfo")?.addEventListener("change", (e) => {
      estado.treinamento_arma_elfo_id = e.target.value || "";
    });
    document.getElementById("btn-cc-escolher-especializacao")?.addEventListener("click", () => {
      abrirModalEspecializacao({ origem: "manual" });
    });
    document.getElementById("btn-cc-fechar-esp-modal")?.addEventListener("click", fecharModalEspecializacao);
    document.getElementById("cc-modal-especializacao")?.addEventListener("click", (e) => {
      if (e.target && e.target.id === "cc-modal-especializacao") fecharModalEspecializacao();
    });
    document.getElementById("cc-esp-busca")?.addEventListener("input", () => {
      _espModalContexto?.renderLista?.();
    });
    document.getElementById("cc-esp-cat-tabs")?.addEventListener("click", (e) => {
      const btn = e.target?.closest?.("[data-esp-cat]");
      if (!btn || !_espModalContexto) return;
      _espModalContexto.catAtiva = btn.getAttribute("data-esp-cat") || "todas";
      document.querySelectorAll("#cc-esp-cat-tabs [data-esp-cat]").forEach((b) => {
        b.classList.toggle("ativo", b === btn);
      });
      _espModalContexto.renderLista?.();
    });
    document.getElementById("cc-esp-modal-avancada-tabs")?.addEventListener("click", (e) => {
      const btn = e.target?.closest?.("[data-esp-slot]");
      if (!btn || !_espModalContexto) return;
      _espModalContexto.slotAtivo = Number(btn.getAttribute("data-esp-slot")) === 2 ? 2 : 1;
      _espModalContexto.renderLista?.();
    });
    document.getElementById("btn-cc-esp-acumular")?.addEventListener("click", () => {
      if (!_espModalContexto || !_espModalContexto.arma1Temp) return;
      _espModalContexto.arma2Temp = _espModalContexto.arma1Temp;
      _espModalContexto.renderLista?.();
    });
    document.getElementById("cc-esp-lista")?.addEventListener("click", (e) => {
      const btn = e.target?.closest?.("[data-esp-arma-id]");
      if (!btn || !_espModalContexto) return;
      const aid = btn.getAttribute("data-esp-arma-id") || "";
      if (_espModalContexto.slotAtivo === 2) {
        _espModalContexto.arma2Temp = aid;
      } else {
        const antiga1 = _espModalContexto.arma1Temp;
        _espModalContexto.arma1Temp = aid;
        if (_espModalContexto.temAvancada && (!_espModalContexto.arma2Temp || _espModalContexto.arma2Temp === antiga1)) {
          _espModalContexto.arma2Temp = aid;
        }
      }
      _espModalContexto.renderLista?.();
    });
    document.getElementById("btn-cc-confirmar-esp-modal")?.addEventListener("click", () => {
      if (!_espModalContexto) return;
      const a1 = _espModalContexto.arma1Temp || "";
      const a2 = _espModalContexto.temAvancada ? (_espModalContexto.arma2Temp || a1) : "";
      const cb = _espModalContexto.aoConfirmar;
      if (!cb) {
        estado.especializacao_arma_id = a1;
        estado.especializacao_arma_avancada_id = a2;
        window.CCApp._atualizarBoxesEpicosClasse = atualizarBoxesEpicosClasse;
    atualizarBoxEspecializacaoCombatente();
      }
      fecharModalEspecializacao();
      if (cb) cb(a1 || null, a2 || null);
    });

    document.getElementById("btn-cc-fechar-epico-modal")?.addEventListener("click", fecharModalEscolhasEpicasNivel);
    document.getElementById("btn-cc-cancelar-epico-modal")?.addEventListener("click", fecharModalEscolhasEpicasNivel);
    document.getElementById("cc-modal-epico-nivel")?.addEventListener("click", (e) => {
      if (e.target && e.target.id === "cc-modal-epico-nivel") fecharModalEscolhasEpicasNivel();
    });
    document.getElementById("btn-cc-confirmar-epico-modal")?.addEventListener("click", () => {
      if (!_epicoModalContexto) return;
      const ctx = _epicoModalContexto;
      const escolhas = {};
      if (ctx.precisaNv15) {
        const val15 = document.getElementById("cc-epico-select-nv15")?.value || "";
        if (val15) escolhas.bonus_atributo_nv15 = val15;
      }
      if (ctx.precisaNv19Comb) {
        const val19 = document.getElementById("cc-epico-select-nv19")?.value || "forca";
        escolhas.bonus_atributo_nv19_combatente = val19;
      }
      if (ctx.precisaNv20Lut) {
        const val20 = document.getElementById("cc-epico-select-nv20")?.value || "";
        if (val20) escolhas.maestria_arma_id = val20;
      }
      const cb = ctx.aoConfirmar;
      fecharModalEscolhasEpicasNivel();
      if (cb) cb(escolhas);
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && _epicoModalContexto) {
        fecharModalEscolhasEpicasNivel();
      }
    });

    selDisp?.addEventListener("change", () => {
      estado.disposicao_id = selDisp.value;
    });

    selPV?.addEventListener("change", () => {
      estado.regra_pv = selPV.value;
      if (selProcPV) selProcPV.value = estado.regra_pv;
      atualizarDescricaoHP(estado.regra_pv);
    });

    document.getElementById("btn-cc-rolar-atributos")?.addEventListener("click", () => {
      if (atributosUI.ehMetodoRolagemAleatoria?.(estado.metodo_geracao) && atributosUI.metodoJaRolado?.(estado.metodo_geracao)) {
        return;
      }
      atributosUI.rolarOuInicializarAtributos();
    });

    document.getElementById("btn-cc-otimizar-classe")?.addEventListener("click", () => {
      atributosUI.otimizarValoresParaClasseAtual();
    });

    document.getElementById("cc-armadura")?.addEventListener("change", (e) => {
      estado.armadura_id = e.target.value;
      renderizarEquipamentosUI();
    });
    document.getElementById("cc-escudo")?.addEventListener("change", (e) => {
      estado.escudo_id = e.target.value;
      renderizarEquipamentosUI();
    });
    document.getElementById("cc-elmo")?.addEventListener("change", (e) => {
      estado.elmo_id = e.target.value;
      renderizarEquipamentosUI();
    });

    document.getElementById("btn-cc-add-arma")?.addEventListener("click", () => {
      const sel = document.getElementById("cc-select-arma");
      const qtdInput = document.getElementById("cc-qtd-arma");
      const qtd = Math.max(1, Math.min(99, parseInt(qtdInput?.value || "1", 10) || 1));
      if (sel && sel.value) {
        for (let i = 0; i < qtd; i += 1) {
          estado.armas_ids.push(sel.value);
        }
        if (qtdInput) qtdInput.value = "1";
        renderizarEquipamentosUI();
      }
    });

    document.getElementById("cc-busca-item")?.addEventListener("input", () => {
      renderizarEquipamentosUI();
    });

    document.getElementById("cc-loja-categorias")?.addEventListener("click", (e) => {
      const btn = e.target?.closest?.("[data-loja-cat]");
      if (!btn) return;
      estado.loja_categoria = btn.getAttribute("data-loja-cat") || "todos";
      renderizarEquipamentosUI();
    });

    document.getElementById("cc-loja-apenas-saldo")?.addEventListener("change", (e) => {
      estado.loja_apenas_saldo = Boolean(e.target.checked);
      renderizarEquipamentosUI();
    });

    document.getElementById("btn-cc-rolar-ouro")?.addEventListener("click", () => {
      rolarOuroInicialLoja();
    });

    document.getElementById("btn-cc-limpar-compras")?.addEventListener("click", () => {
      limparComprasLoja();
    });

    document.getElementById("cc-modo-ouro")?.addEventListener("change", (e) => {
      estado.modo_ouro = e.target.value;
      document.getElementById("cc-box-ouro-manual")?.classList.toggle("oculto", estado.modo_ouro !== "manual");
      renderizarEquipamentosUI();
    });

    document.getElementById("cc-ouro-manual")?.addEventListener("input", (e) => {
      estado.ouro_manual_po = e.target.value !== "" ? Number(e.target.value) : 0;
      renderizarEquipamentosUI();
    });

    document.getElementById("cc-modo-equipamentos")?.addEventListener("change", (e) => {
      estado.modo_equipamentos = e.target.value;
      atualizarVisibilidadeModoEquipamentos();
      atualizarResumosEtapas();
    });

    document.getElementById("cc-modo-feiticos")?.addEventListener("change", (e) => {
      estado.modo_feiticos = e.target.value;
      estado.auto_completar_feiticos = estado.modo_feiticos === "procedural";
      renderizarEtapaMagias();
    });

    document.getElementById("btn-cc-abrir-grimorio-etapa5")?.addEventListener("click", () => {
      window.CCApp.grimorioUI?.abrirGrimorio({ origem: "etapa5" });
    });

    // Submissão do formulário
    document.getElementById("form-cc-gerador")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const erroBox = document.getElementById("cc-erro-geracao");
      if (erroBox) {
        erroBox.classList.add("oculto");
        erroBox.textContent = "";
      }

      try {
        const payload = montarPayloadGeracao();
        const r = await fetch("/api/cc/gerar", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const dados = await r.json();
        if (!r.ok) {
          throw new Error(dados.erro || "Erro ao gerar a ficha.");
        }
        estado.fichaAtual = dados;
        renderizarFichaCC(dados);

        // Conectar botões de exportação e impressão recém-renderizados
        conectarBotoesFicha();

        document.getElementById("cc-ficha-pronta")?.scrollIntoView({ behavior: "smooth", block: "start" });
      } catch (err) {
        if (erroBox) {
          erroBox.textContent = err.message || String(err);
          erroBox.classList.remove("oculto");
        }
      }
    });

    // Renderizações iniciais
    aplicarIdentidadeAleatoriaParaClasse(estado.classe_id, { forcarNome: true, forcarTitulo: true });
    atributosUI.renderizarMetodosAtributos();
    renderizarControlesModoClasse();
    renderizarPrimariosSIEGE();
    renderizarControlesMeioElfo();
    window.CCApp._atualizarBoxesEpicosClasse = atualizarBoxesEpicosClasse;
    atualizarBoxEspecializacaoCombatente();
    atualizarVisibilidadeModoEquipamentos();
    renderizarEquipamentosUI();
    renderizarEtapaMagias();
    atualizarResumosEtapas();
    await atributosUI.rolarOuInicializarAtributos();
  }

  document.addEventListener("DOMContentLoaded", iniciar);
})();
