/* Área do Mestre (Castle Keeper) — C&C
 * Ferramenta: Escudo do CK (#escudo) — Rolador de Dados (d4–d100) + Escudo SIEGE.
 *
 * - Constrói todo o DOM via createElement + textContent (zero HTML interpretado).
 * - Mobile-first: botões de dado 1-toque, steppers táteis >= 44px, histórico curto
 *   da sessão e referência oficial do Sistema SIEGE (dados/cc/introducao.json).
 */
(() => {
  "use strict";

  const CCMestre = window.CCMestre;
  if (!CCMestre || typeof CCMestre.registrarFerramenta !== "function") return;

  const ID = "escudo";
  const URL_REFERENCIA = "/api/cc/mestre/escudo/referencia";

  const DADOS = [4, 6, 8, 10, 12, 20, 100];
  const MODOS = [
    { id: "soma", rotulo: "Soma" },
    { id: "vantagem", rotulo: "Vantagem" },
    { id: "desvantagem", rotulo: "Desvantagem" },
  ];
  const ATRIBUTOS_SIEGE = [
    { id: "FOR", nome: "Força" },
    { id: "DES", nome: "Destreza" },
    { id: "CON", nome: "Constituição" },
    { id: "INT", nome: "Inteligência" },
    { id: "SAB", nome: "Sabedoria" },
    { id: "CAR", nome: "Carisma" },
  ];
  const MAX_HISTORICO = 12;

  const ESTADO_PADRAO = {
    quantidade: 1,
    modificador: 0,
    modo: "soma",
    historico: [],
  };

  let montado = false;
  let estado = { ...ESTADO_PADRAO };
  let abaAtiva = "dados";
  let referencia = null;
  let carregandoRef = false;

  let siegeAtributo = "FOR";
  let siegeBase = 12;
  let siegeNd = 0;
  let siegeBonus = 0;

  let botoesAba = [];
  let painelDados = null;
  let painelSiege = null;
  let valQtd = null;
  let valMod = null;
  let botoesModo = [];
  let containerSaida = null;
  let listaHistorico = null;
  let secaoHistorico = null;

  let botoesAttrSiege = [];
  let botoesTipoSiege = [];
  let valNd = null;
  let valBonus = null;
  let displayCd = null;
  let saidaSiege = null;
  let containerRef = null;

  function el(tag, classe, texto) {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto !== undefined && texto !== null) no.textContent = String(texto);
    return no;
  }

  function limpar(no) {
    while (no && no.firstChild) no.removeChild(no.firstChild);
  }

  function fmtMod(n) {
    return n > 0 ? "+" + String(n) : String(n);
  }

  function lerEstadoSalvo() {
    if (CCMestre.armazenamento && typeof CCMestre.armazenamento.lerEstado === "function") {
      const salvo = CCMestre.armazenamento.lerEstado(ID, null);
      if (salvo && typeof salvo === "object") {
        const qtd = Math.min(20, Math.max(1, parseInt(salvo.quantidade, 10) || 1));
        const mod = Math.min(20, Math.max(-20, parseInt(salvo.modificador, 10) || 0));
        const modo = MODOS.some((m) => m.id === salvo.modo) ? salvo.modo : "soma";
        const historico = Array.isArray(salvo.historico)
          ? salvo.historico.slice(0, MAX_HISTORICO)
          : [];
        return { quantidade: qtd, modificador: mod, modo, historico };
      }
    }
    return { ...ESTADO_PADRAO, historico: [] };
  }

  function salvarEstado() {
    if (CCMestre.armazenamento && typeof CCMestre.armazenamento.gravarEstado === "function") {
      CCMestre.armazenamento.gravarEstado(ID, {
        quantidade: estado.quantidade,
        modificador: estado.modificador,
        modo: estado.modo,
        historico: estado.historico.slice(0, MAX_HISTORICO),
      });
    }
  }

  function atualizarChips(botoes, valorAtivo) {
    botoes.forEach((item) => {
      const ativo = item.valor === valorAtivo;
      item.botao.setAttribute("aria-pressed", ativo ? "true" : "false");
      item.botao.classList.toggle("ccm-chip--ativo", ativo);
    });
  }

  function alternarAba(aba) {
    abaAtiva = aba === "siege" ? "siege" : "dados";
    botoesAba.forEach((item) => {
      const ativa = item.id === abaAtiva;
      item.botao.setAttribute("aria-selected", ativa ? "true" : "false");
      item.botao.classList.toggle("ccm-tab--ativa", ativa);
    });
    if (painelDados) painelDados.hidden = abaAtiva !== "dados";
    if (painelSiege) painelSiege.hidden = abaAtiva !== "siege";

    if (abaAtiva === "siege" && !referencia && !carregandoRef) {
      carregarReferencia();
    }
  }

  function renderizarHistorico() {
    if (!listaHistorico || !secaoHistorico) return;
    limpar(listaHistorico);
    if (!estado.historico.length) {
      secaoHistorico.hidden = true;
      return;
    }
    secaoHistorico.hidden = false;

    estado.historico.forEach((h) => {
      const li = el("div", "ccm-historico-item");
      const info = el("div", "ccm-item-npc-texto");
      info.appendChild(el("div", "ccm-item-npc-nome", h.titulo || ""));
      info.appendChild(el("div", "ccm-item-npc-desc", (h.subtitulo || "") + (h.dados ? " • [" + h.dados + "]" : "")));

      const btnRe = el("button", "ccm-btn ccm-item-npc-btn", "↻");
      btnRe.type = "button";
      btnRe.setAttribute("aria-label", "Rolar novamente " + (h.subtitulo || ""));
      btnRe.addEventListener("click", () => {
        if (h.parametros && h.parametros.lados) {
          rolarComParametros(h.parametros);
        }
      });

      li.appendChild(info);
      li.appendChild(btnRe);
      listaHistorico.appendChild(li);
    });
  }

  async function rolarComParametros(params) {
    if (!containerSaida || !CCMestre.resultado) return [];
    const resultados = await CCMestre.resultado.executar(containerSaida, ID, params);
    if (Array.isArray(resultados) && resultados.length) {
      const r = resultados[0];
      const blocoDados = (r.blocos || []).find((b) => b.rotulo === "Dados");
      estado.historico.unshift({
        titulo: r.titulo || "",
        subtitulo: r.subtitulo || "",
        dados: blocoDados ? blocoDados.valor : "",
        parametros: r.parametros || params,
      });
      estado.historico = estado.historico.slice(0, MAX_HISTORICO);
      salvarEstado();
      renderizarHistorico();
    }
    return resultados;
  }

  function gerar(ladosOpcional) {
    const lados = DADOS.includes(Number(ladosOpcional)) ? Number(ladosOpcional) : 20;
    return rolarComParametros({
      lados,
      quantidade: estado.quantidade,
      modificador: estado.modificador,
      modo: estado.modo,
    });
  }

  function atualizarDisplaySiege() {
    if (valNd) valNd.textContent = String(siegeNd);
    if (valBonus) valBonus.textContent = fmtMod(siegeBonus);
    if (displayCd) {
      const cd = siegeBase + siegeNd;
      const tipoTxt = siegeBase === 12 ? "Primário" : "Secundário";
      displayCd.textContent =
        siegeAtributo +
        " • " +
        tipoTxt +
        " (CB " +
        String(siegeBase) +
        ") + ND " +
        String(siegeNd) +
        " = CD " +
        String(cd);
    }
  }

  function rolarTesteSiege() {
    if (!saidaSiege) return;
    const d20 = Math.floor(Math.random() * 20) + 1;
    const total = d20 + siegeBonus;
    const cd = siegeBase + siegeNd;
    const sucesso = d20 === 20 || (d20 !== 1 && total >= cd);
    const tipoTxt = siegeBase === 12 ? "Primário" : "Secundário";
    const infoAttr = ATRIBUTOS_SIEGE.find((a) => a.id === siegeAtributo);
    const nomeAttr = infoAttr ? infoAttr.nome + " (" + infoAttr.id + ")" : siegeAtributo;

    limpar(saidaSiege);
    const card = el(
      "div",
      "ccm-siege-res " + (sucesso ? "ccm-siege-res--ok" : "ccm-siege-res--falha")
    );
    let rotulo = sucesso ? "SUCESSO" : "FALHA";
    if (d20 === 20) rotulo = "SUCESSO CRÍTICO (20 natural)";
    else if (d20 === 1) rotulo = "FALHA CRÍTICA (1 natural)";

    card.appendChild(el("div", "ccm-resultado-titulo", rotulo));
    card.appendChild(
      el(
        "div",
        "ccm-consulta-detalhe",
        "Atributo confrontado: " +
          nomeAttr +
          " — " +
          tipoTxt +
          " (CB " +
          String(siegeBase) +
          ") + ND " +
          String(siegeNd) +
          " = CD " +
          String(cd)
      )
    );
    card.appendChild(
      el(
        "div",
        "ccm-consulta-detalhe",
        "Rolagem: " +
          String(d20) +
          " (d20) " +
          (siegeBonus >= 0 ? "+ " : "- ") +
          String(Math.abs(siegeBonus)) +
          " (bônus) = " +
          String(total) +
          (sucesso ? " >= " : " < ") +
          "CD " +
          String(cd)
      )
    );
    saidaSiege.appendChild(card);
  }

  function renderizarReferencia() {
    if (!containerRef || !referencia) return;
    limpar(containerRef);

    const siege = referencia.sistema_siege || {};
    const testes = siege.testes_de_atributo || {};
    const cardSiege = el("section", "ccm-coluna-card");
    cardSiege.appendChild(el("h3", "ccm-coluna-titulo", "Mecânicas do Sistema SIEGE"));
    const lSiege = el("div", "ccm-tabela-lista");
    [
      [
        "Primário (CB 12)",
        "Atributo em que o personagem tem aptidão natural (Humano: 3 primários; demais raças: 2 primários, sendo 1 fixo da classe).",
      ],
      [
        "Secundário (CB 18)",
        "Demais atributos do personagem; exige resultado base 6 pontos maior que um primário.",
      ],
      [
        "CD do Teste",
        String(
          testes.formula_classe_desafio ||
            "Base (12 primário / 18 secundário) + Nível de Desafio (ND)"
        ) + " — ND típico 0 a 10 (ou DV/nível do oponente).",
      ],
      [
        "Jogada de Teste",
        String(
          testes.formula_rolagem ||
            "1d20 + Modificador do Atributo + Nível (quando aplicável) + Bônus Racial"
        ),
      ],
      [
        "Sucesso",
        "Resultado total >= CD (20 natural = sucesso; 1 natural = falha).",
      ],
    ].forEach(([rot, val]) => {
      const linha = el("div", "ccm-tabela-item");
      linha.appendChild(el("span", "ccm-faixa-badge", rot));
      linha.appendChild(el("span", "ccm-tabela-texto", val));
      lSiege.appendChild(linha);
    });
    cardSiege.appendChild(lSiege);
    if (testes.exemplo_oficial && testes.exemplo_oficial.rolagem_exemplo) {
      const ex = el("p", "ccm-consulta-nota");
      ex.style.marginTop = "8px";
      ex.appendChild(el("strong", "", "Exemplo oficial: "));
      ex.appendChild(
        document.createTextNode(
          (testes.exemplo_oficial.acao || "") + " — " + testes.exemplo_oficial.rolagem_exemplo
        )
      );
      cardSiege.appendChild(ex);
    }
    containerRef.appendChild(cardSiege);

    const mods = referencia.tabela_modificadores || [];
    if (mods.length) {
      const cardMod = el("section", "ccm-coluna-card");
      cardMod.appendChild(el("h3", "ccm-coluna-titulo", "Modificadores de Atributo"));
      const listaMod = el("div", "ccm-tabela-lista");
      mods.forEach((m) => {
        const linha = el("div", "ccm-tabela-item");
        linha.appendChild(el("span", "ccm-faixa-badge", String(m.faixa || "")));
        const mv = Number(m.modificador || 0);
        linha.appendChild(el("span", "ccm-tabela-texto", fmtMod(mv)));
        listaMod.appendChild(linha);
      });
      cardMod.appendChild(listaMod);
      containerRef.appendChild(cardMod);
    }

    const attrs = siege.atributos_primarios || {};
    const clsIntro = referencia.classes_introducao || {};
    const cardRegras = el("section", "ccm-coluna-card");
    cardRegras.appendChild(el("h3", "ccm-coluna-titulo", "Regras Rápidas de Mesa"));
    const listaR = el("div", "ccm-tabela-lista");
    if (attrs.humano && attrs.nao_humano) {
      const p = el("div", "ccm-consulta-nota");
      p.appendChild(el("strong", "", "Atributos Primários: "));
      p.appendChild(
        document.createTextNode(
          "Humano: " +
            String(attrs.humano.total_primarios) +
            " (1 da classe + " +
            String(attrs.humano.escolha_jogador) +
            " livres) | Demais raças: " +
            String(attrs.nao_humano.total_primarios) +
            " (1 da classe + " +
            String(attrs.nao_humano.escolha_jogador) +
            " livre)."
        )
      );
      listaR.appendChild(p);
    }
    if (clsIntro.penalidade_arma_nao_proficiente !== undefined) {
      const p = el("div", "ccm-consulta-nota");
      p.appendChild(el("strong", "", "Arma não proficiente: "));
      p.appendChild(
        document.createTextNode(String(clsIntro.penalidade_arma_nao_proficiente) + " nas jogadas de ataque.")
      );
      listaR.appendChild(p);
    }
    if (clsIntro.regras_armadura && clsIntro.regras_armadura.mago_e_ilusionista) {
      const p = el("div", "ccm-consulta-nota");
      p.appendChild(el("strong", "", "Armadura (Mago / Ilusionista): "));
      p.appendChild(document.createTextNode(clsIntro.regras_armadura.mago_e_ilusionista));
      listaR.appendChild(p);
    }
    cardRegras.appendChild(listaR);
    containerRef.appendChild(cardRegras);
  }

  async function carregarReferencia() {
    if (!containerRef) return;
    carregandoRef = true;
    limpar(containerRef);
    containerRef.appendChild(el("p", "ccm-resultado-carregando", "Carregando tabelas do Escudo SIEGE..."));
    try {
      const resp = await fetch(URL_REFERENCIA);
      const dados = await resp.json();
      if (!resp.ok) throw new Error((dados && dados.erro) || "Falha ao carregar referência.");
      referencia = dados;
      renderizarReferencia();
    } catch (erro) {
      limpar(containerRef);
      containerRef.appendChild(
        el("p", "ccm-resultado-erro", erro && erro.message ? erro.message : "Erro ao carregar referência.")
      );
    } finally {
      carregandoRef = false;
    }
  }

  function criarStepper(rotulo, valorInicial, aoMudar, extraBotao) {
    const campo = el("div", "ccm-campo");
    campo.appendChild(el("span", "ccm-campo-rotulo", rotulo));
    const box = el("div", "ccm-stepper");

    const btnMenos = el("button", "ccm-btn ccm-stepper-btn", "−");
    btnMenos.type = "button";
    btnMenos.setAttribute("aria-label", "Diminuir " + rotulo);
    btnMenos.addEventListener("click", () => aoMudar(-1));

    const val = el("span", "ccm-stepper-val", valorInicial);
    val.setAttribute("aria-live", "polite");

    const btnMais = el("button", "ccm-btn ccm-stepper-btn", "+");
    btnMais.type = "button";
    btnMais.setAttribute("aria-label", "Aumentar " + rotulo);
    btnMais.addEventListener("click", () => aoMudar(1));

    box.appendChild(btnMenos);
    box.appendChild(val);
    box.appendChild(btnMais);
    if (extraBotao) box.appendChild(extraBotao);
    campo.appendChild(box);
    return { campo, val };
  }

  function montarAbas(corpo) {
    const nav = el("div", "ccm-tabs");
    nav.setAttribute("role", "tablist");
    nav.setAttribute("aria-label", "Modo do Escudo do CK");

    [
      { id: "dados", rotulo: "🎲 Rolador de Dados" },
      { id: "siege", rotulo: "🛡️ Sistema SIEGE" },
    ].forEach((d) => {
      const b = el("button", "ccm-tab", d.rotulo);
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("data-ccm-escudo-aba", d.id);
      b.addEventListener("click", () => alternarAba(d.id));
      nav.appendChild(b);
      botoesAba.push({ id: d.id, botao: b });
    });
    corpo.appendChild(nav);
  }

  function montarPainelDados(corpo) {
    painelDados = el("div", "ccm-painel-aba");
    painelDados.setAttribute("role", "tabpanel");

    const form = el("div", "ccm-form");
    form.setAttribute("aria-label", "Rolador de dados d4 a d100");

    const campoDados = el("div", "ccm-campo");
    campoDados.appendChild(el("span", "ccm-campo-rotulo", "Toque para rolar"));
    const grade = el("div", "ccm-dados-grade");
    DADOS.forEach((lados) => {
      const b = el("button", "ccm-btn ccm-btn--primario ccm-dado-btn", "d" + String(lados));
      b.type = "button";
      b.setAttribute("data-ccm-dado", String(lados));
      b.addEventListener("click", () => gerar(lados));
      grade.appendChild(b);
    });
    campoDados.appendChild(grade);
    form.appendChild(campoDados);

    const steppers = el("div", "ccm-steppers-grid");
    const stQtd = criarStepper("Quantidade", String(estado.quantidade), (delta) => {
      estado.quantidade = Math.min(20, Math.max(1, estado.quantidade + delta));
      valQtd.textContent = String(estado.quantidade);
      salvarEstado();
    });
    valQtd = stQtd.val;
    steppers.appendChild(stQtd.campo);

    const btnZerar = el("button", "ccm-btn ccm-stepper-btn", "0");
    btnZerar.type = "button";
    btnZerar.setAttribute("aria-label", "Zerar modificador");
    btnZerar.addEventListener("click", () => {
      estado.modificador = 0;
      valMod.textContent = "0";
      salvarEstado();
    });
    const stMod = criarStepper(
      "Modificador",
      fmtMod(estado.modificador),
      (delta) => {
        estado.modificador = Math.min(20, Math.max(-20, estado.modificador + delta));
        valMod.textContent = fmtMod(estado.modificador);
        salvarEstado();
      },
      btnZerar
    );
    valMod = stMod.val;
    steppers.appendChild(stMod.campo);
    form.appendChild(steppers);

    const campoModo = el("div", "ccm-campo");
    campoModo.appendChild(el("span", "ccm-campo-rotulo", "Modo"));
    const grupoModo = el("div", "ccm-chips");
    grupoModo.setAttribute("role", "group");
    grupoModo.setAttribute("aria-label", "Modo de rolagem");
    botoesModo = MODOS.map((m) => {
      const b = el("button", "ccm-chip", m.rotulo);
      b.type = "button";
      b.addEventListener("click", () => {
        estado.modo = m.id;
        atualizarChips(botoesModo, estado.modo);
        salvarEstado();
      });
      grupoModo.appendChild(b);
      return { valor: m.id, botao: b };
    });
    atualizarChips(botoesModo, estado.modo);
    campoModo.appendChild(grupoModo);
    form.appendChild(campoModo);

    containerSaida = el("div", "ccm-ferramenta-saida");
    containerSaida.setAttribute("aria-live", "polite");

    secaoHistorico = el("section", "ccm-coluna-card");
    const cabHist = el("div", "ccm-historico-cab");
    cabHist.appendChild(el("h3", "ccm-coluna-titulo", "Histórico Recente"));
    const btnLimpar = el("button", "ccm-btn ccm-item-npc-btn", "Limpar");
    btnLimpar.type = "button";
    btnLimpar.addEventListener("click", () => {
      estado.historico = [];
      salvarEstado();
      renderizarHistorico();
    });
    cabHist.appendChild(btnLimpar);
    listaHistorico = el("div", "ccm-historico-lista");
    secaoHistorico.appendChild(cabHist);
    secaoHistorico.appendChild(listaHistorico);

    painelDados.appendChild(form);
    painelDados.appendChild(containerSaida);
    painelDados.appendChild(secaoHistorico);
    corpo.appendChild(painelDados);
    renderizarHistorico();
  }

  function montarPainelSiege(corpo) {
    painelSiege = el("div", "ccm-painel-aba");
    painelSiege.setAttribute("role", "tabpanel");
    painelSiege.hidden = true;

    const form = el("div", "ccm-form");

    const campoAttr = el("div", "ccm-campo");
    campoAttr.appendChild(el("span", "ccm-campo-rotulo", "Atributo confrontado"));
    const grupoAttr = el("div", "ccm-chips");
    grupoAttr.setAttribute("role", "group");
    grupoAttr.setAttribute("aria-label", "Atributo confrontado");
    botoesAttrSiege = ATRIBUTOS_SIEGE.map((a) => {
      const b = el("button", "ccm-chip", a.id);
      b.type = "button";
      b.title = a.nome;
      b.addEventListener("click", () => {
        siegeAtributo = a.id;
        atualizarChips(botoesAttrSiege, siegeAtributo);
        atualizarDisplaySiege();
      });
      grupoAttr.appendChild(b);
      return { valor: a.id, botao: b };
    });
    atualizarChips(botoesAttrSiege, siegeAtributo);
    campoAttr.appendChild(grupoAttr);
    form.appendChild(campoAttr);

    const campoTipoSiege = el("div", "ccm-campo");
    campoTipoSiege.appendChild(el("span", "ccm-campo-rotulo", "O atributo confrontado é"));
    const grupoTipo = el("div", "ccm-chips");
    grupoTipo.setAttribute("role", "group");
    grupoTipo.setAttribute("aria-label", "Tipo do atributo confrontado");
    botoesTipoSiege = [
      { valor: 12, rotulo: "Primário (CB 12)" },
      { valor: 18, rotulo: "Secundário (CB 18)" },
    ].map((t) => {
      const b = el("button", "ccm-chip", t.rotulo);
      b.type = "button";
      b.addEventListener("click", () => {
        siegeBase = t.valor;
        atualizarChips(botoesTipoSiege, siegeBase);
        atualizarDisplaySiege();
      });
      grupoTipo.appendChild(b);
      return { valor: t.valor, botao: b };
    });
    atualizarChips(botoesTipoSiege, siegeBase);
    campoTipoSiege.appendChild(grupoTipo);
    form.appendChild(campoTipoSiege);

    const steppers = el("div", "ccm-steppers-grid");
    const stNd = criarStepper("ND (Nível de Desafio)", String(siegeNd), (delta) => {
      siegeNd = Math.min(15, Math.max(0, siegeNd + delta));
      atualizarDisplaySiege();
    });
    valNd = stNd.val;
    steppers.appendChild(stNd.campo);

    const stBonus = criarStepper("Bônus (Mod + Nível)", fmtMod(siegeBonus), (delta) => {
      siegeBonus = Math.min(25, Math.max(-5, siegeBonus + delta));
      atualizarDisplaySiege();
    });
    valBonus = stBonus.val;
    steppers.appendChild(stBonus.campo);
    form.appendChild(steppers);

    displayCd = el("div", "ccm-siege-cd");
    atualizarDisplaySiege();
    form.appendChild(displayCd);

    const btnRolarSiege = el("button", "ccm-btn ccm-btn--primario ccm-btn--gerar", "🎲 Rolar Teste SIEGE (1d20)");
    btnRolarSiege.type = "button";
    btnRolarSiege.addEventListener("click", rolarTesteSiege);
    form.appendChild(btnRolarSiege);

    saidaSiege = el("div", "ccm-ferramenta-saida");
    saidaSiege.setAttribute("aria-live", "polite");

    containerRef = el("div", "ccm-consulta-conteudo");

    painelSiege.appendChild(form);
    painelSiege.appendChild(saidaSiege);
    painelSiege.appendChild(containerRef);
    corpo.appendChild(painelSiege);
  }

  function montar(corpo) {
    if (!corpo || montado) return;
    montado = true;
    estado = lerEstadoSalvo();

    montarAbas(corpo);
    montarPainelDados(corpo);
    montarPainelSiege(corpo);
    alternarAba("dados");
  }

  CCMestre.registrarFerramenta(ID, {
    aoAbrir(_tela, corpo) {
      montar(corpo);
    },
    gerar,
  });
})();
