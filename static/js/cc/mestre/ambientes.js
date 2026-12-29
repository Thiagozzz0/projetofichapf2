/* Área do Mestre (Castle Keeper) — C&C
 * Ferramenta: Ambientes & Viagem (#ambientes) — Gerador + Consultar Listas.
 *
 * - Constrói todo o DOM via createElement + textContent (zero HTML interpretado).
 * - Mobile-first: 2 abas limpas (Gerar Ambiente / Consultar Listas), busca 16px,
 *   selects 16px, alvos de toque >= 44px e zero overflow horizontal.
 * - Na consulta, permite ver todos os 8 biomas de uma vez (com botão ⚡ Gerar em cada),
 *   terrenos de viagem, regras rápidas, subhex, clima (1d10) e dano de queda.
 */
(() => {
  "use strict";

  const CCMestre = window.CCMestre;
  if (!CCMestre || typeof CCMestre.registrarFerramenta !== "function") return;

  const ID = "ambientes";
  const URL_CATALOGO = "/api/cc/mestre/ambientes/catalogo";

  const BIOMAS_OPCOES = [
    { id: "aleatorio", rotulo: "Qualquer Bioma (Aleatório)" },
    { id: "oceano_costa", rotulo: "Oceano / Costa" },
    { id: "geleira_tundra", rotulo: "Geleira / Tundra" },
    { id: "pantano", rotulo: "Pântano" },
    { id: "floresta", rotulo: "Floresta" },
    { id: "planicie", rotulo: "Planície" },
    { id: "deserto", rotulo: "Deserto" },
    { id: "colina", rotulo: "Colina" },
    { id: "montanha", rotulo: "Montanha" },
  ];

  const QUANTIDADES = [1, 3, 5];

  const SUBABAS = [
    { id: "viagem", rotulo: "Viagem & Hex" },
    { id: "biomas", rotulo: "Biomas (8)" },
    { id: "clima", rotulo: "Clima (1d10)" },
    { id: "queda", rotulo: "Dano de Queda" },
  ];

  const ESTADO_PADRAO = {
    bioma: "aleatorio",
    quantidade: 1,
    incluir_subhex: false,
  };

  let montado = false;
  let estado = { ...ESTADO_PADRAO };
  let abaAtiva = "gerar";
  let subabaConsulta = "viagem";
  let biomaConsulta = "todos";
  let termoBusca = "";
  let catalogo = null;
  let carregandoCatalogo = false;

  let botoesAba = [];
  let painelGerar = null;
  let painelConsulta = null;
  let selectBioma = null;
  let botoesQtd = [];
  let checkSubhex = null;
  let containerSaida = null;

  let botoesSubaba = [];
  let inputBusca = null;
  let metaConsulta = null;
  let conteudoConsulta = null;

  function el(tag, classe, texto) {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto !== undefined && texto !== null) no.textContent = String(texto);
    return no;
  }

  function limpar(no) {
    while (no && no.firstChild) no.removeChild(no.firstChild);
  }

  function normalizarBusca(texto) {
    return String(texto || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .trim();
  }

  function linhaDetalhe(rotulo, valor) {
    const p = el("div", "ccm-consulta-detalhe");
    p.appendChild(el("strong", "", rotulo + ": "));
    p.appendChild(document.createTextNode(valor));
    return p;
  }

  function lerEstadoSalvo() {
    if (CCMestre.armazenamento && typeof CCMestre.armazenamento.lerEstado === "function") {
      const salvo = CCMestre.armazenamento.lerEstado(ID, null);
      if (salvo && typeof salvo === "object") {
        const biomaValido = BIOMAS_OPCOES.some((b) => b.id === salvo.bioma)
          ? salvo.bioma
          : ESTADO_PADRAO.bioma;
        const qtdValida = QUANTIDADES.includes(Number(salvo.quantidade))
          ? Number(salvo.quantidade)
          : ESTADO_PADRAO.quantidade;
        return {
          bioma: biomaValido,
          quantidade: qtdValida,
          incluir_subhex: Boolean(salvo.incluir_subhex),
        };
      }
    }
    return { ...ESTADO_PADRAO };
  }

  function salvarEstado() {
    if (CCMestre.armazenamento && typeof CCMestre.armazenamento.gravarEstado === "function") {
      CCMestre.armazenamento.gravarEstado(ID, { ...estado });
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
    abaAtiva = aba === "consulta" ? "consulta" : "gerar";
    botoesAba.forEach((item) => {
      const ativa = item.id === abaAtiva;
      item.botao.setAttribute("aria-selected", ativa ? "true" : "false");
      item.botao.classList.toggle("ccm-tab--ativa", ativa);
    });
    if (painelGerar) painelGerar.hidden = abaAtiva !== "gerar";
    if (painelConsulta) painelConsulta.hidden = abaAtiva !== "consulta";

    if (abaAtiva === "consulta" && !catalogo && !carregandoCatalogo) {
      carregarCatalogo();
    }
  }

  function gerar(biomaOpcional) {
    if (typeof biomaOpcional === "string" && BIOMAS_OPCOES.some((b) => b.id === biomaOpcional)) {
      estado.bioma = biomaOpcional;
      if (selectBioma) selectBioma.value = biomaOpcional;
    }
    if (!containerSaida || !CCMestre.resultado) return Promise.resolve([]);
    salvarEstado();
    return CCMestre.resultado.executar(containerSaida, ID, {
      bioma: estado.bioma,
      quantidade: biomaOpcional ? 1 : estado.quantidade,
      incluir_subhex: estado.incluir_subhex,
    });
  }

  function gerarPorBioma(biomaId) {
    alternarAba("gerar");
    gerar(biomaId);
  }

  function renderizarViagem(filtro) {
    const vp = catalogo.viagem_por_hex || {};
    const terrenos = vp.terrenos || [];
    const filtrados = filtro
      ? terrenos.filter((t) => {
          const alvo = normalizarBusca(
            (t.terreno || "") +
              " " +
              (t.referencia_pratica || "") +
              " " +
              (t.clima_ruim_terreno_extremo || "")
          );
          return alvo.includes(filtro);
        })
      : terrenos;

    if (metaConsulta) {
      metaConsulta.textContent =
        "Exibindo " + filtrados.length + " de " + terrenos.length + " terrenos";
    }

    if (vp.escala) {
      conteudoConsulta.appendChild(el("p", "ccm-consulta-nota", vp.escala));
    }

    if (!filtrados.length) {
      conteudoConsulta.appendChild(
        el("p", "ccm-resultado-carregando", "Nenhum terreno encontrado para essa busca.")
      );
    } else {
      const listaTerrenos = el("div", "ccm-tabela-lista");
      filtrados.forEach((t) => {
        const item = el("div", "ccm-tabela-item");
        const rotCiclo = String(t.ciclos) + (Number(t.ciclos) === 1 ? " ciclo" : " ciclos");
        item.appendChild(el("span", "ccm-faixa-badge", rotCiclo));
        const corpo = el("div", "ccm-tabela-texto");
        corpo.appendChild(el("div", "ccm-item-npc-nome", t.terreno || ""));
        if (t.referencia_pratica) {
          corpo.appendChild(linhaDetalhe("Referência", t.referencia_pratica));
        }
        if (t.clima_ruim_terreno_extremo) {
          corpo.appendChild(linhaDetalhe("Clima ruim / Extremo", t.clima_ruim_terreno_extremo));
        }
        item.appendChild(corpo);
        listaTerrenos.appendChild(item);
      });
      conteudoConsulta.appendChild(listaTerrenos);
    }

    const regras = vp.regras_rapidas || [];
    if (regras.length) {
      const sec = el("section", "ccm-coluna-card");
      sec.appendChild(el("h3", "ccm-coluna-titulo", "Regras Rápidas"));
      const listaRegras = el("div", "ccm-tabela-lista");
      regras.forEach((r) => {
        const bloco = el("div", "ccm-consulta-nota");
        bloco.appendChild(el("strong", "", (r.titulo || "") + ": "));
        bloco.appendChild(document.createTextNode(r.regra || ""));
        listaRegras.appendChild(bloco);
      });
      sec.appendChild(listaRegras);
      conteudoConsulta.appendChild(sec);
    }

    const sub = catalogo.diagrama_subhex || {};
    const gradeSub = el("div", "ccm-grid-2-cols");
    const c7 = el("section", "ccm-coluna-card");
    c7.appendChild(el("h3", "ccm-coluna-titulo", "Subhex (1–7)"));
    const l7 = el("div", "ccm-tabela-lista");
    Object.entries(sub.subhex_7 || {}).forEach(([k, v]) => {
      const linha = el("div", "ccm-tabela-item");
      linha.appendChild(el("span", "ccm-faixa-badge", k));
      linha.appendChild(el("span", "ccm-tabela-texto", v));
      l7.appendChild(linha);
    });
    c7.appendChild(l7);
    gradeSub.appendChild(c7);

    const c6 = el("section", "ccm-coluna-card");
    c6.appendChild(el("h3", "ccm-coluna-titulo", "Direções (1d6)"));
    const l6 = el("div", "ccm-tabela-lista");
    Object.entries(sub.direcoes_1d6 || {}).forEach(([k, v]) => {
      const linha = el("div", "ccm-tabela-item");
      linha.appendChild(el("span", "ccm-faixa-badge", k));
      linha.appendChild(el("span", "ccm-tabela-texto", v));
      l6.appendChild(linha);
    });
    c6.appendChild(l6);
    gradeSub.appendChild(c6);
    conteudoConsulta.appendChild(gradeSub);
  }

  function renderizarBiomas(filtro) {
    const biomas = catalogo.biomas || {};
    const chaves = Object.keys(biomas);

    const box = el("div", "ccm-form");
    box.appendChild(el("label", "ccm-campo-rotulo", "Filtrar Bioma"));
    const sel = el("select", "ccm-select");
    sel.setAttribute("aria-label", "Escolher bioma para consulta");
    const optTodos = el("option", "", "Todos os " + chaves.length + " Biomas");
    optTodos.value = "todos";
    sel.appendChild(optTodos);
    chaves.forEach((bid) => {
      const opt = el("option", "", biomas[bid].rotulo || bid);
      opt.value = bid;
      sel.appendChild(opt);
    });
    if (biomaConsulta !== "todos" && !biomas[biomaConsulta]) {
      biomaConsulta = "todos";
    }
    sel.value = biomaConsulta;
    sel.addEventListener("change", () => {
      biomaConsulta = sel.value;
      renderizarConsulta();
    });
    box.appendChild(sel);
    conteudoConsulta.appendChild(box);

    const selecionadas = biomaConsulta === "todos" ? chaves : [biomaConsulta];
    let exibidos = 0;

    selecionadas.forEach((bid) => {
      const info = biomas[bid];
      if (!info) return;
      const rotulo = info.rotulo || bid;
      const veg = info.vegetacao || [];
      const solo = info.solo || [];

      const nomeCasa = !filtro || normalizarBusca(rotulo).includes(filtro);
      const vegVisiveis = [];
      veg.forEach((txt, idx) => {
        if (nomeCasa || normalizarBusca(txt).includes(filtro)) {
          vegVisiveis.push({ num: idx + 1, txt });
        }
      });
      const soloVisiveis = [];
      solo.forEach((txt, idx) => {
        if (nomeCasa || normalizarBusca(txt).includes(filtro)) {
          soloVisiveis.push({ num: idx + 1, txt });
        }
      });

      if (!vegVisiveis.length && !soloVisiveis.length) return;
      exibidos += 1;

      const bloco = el("section", "ccm-bioma-bloco");
      const cab = el("div", "ccm-bioma-cab");
      cab.appendChild(el("h3", "ccm-bioma-titulo", rotulo));
      const btn = el("button", "ccm-btn ccm-item-npc-btn", "⚡ Gerar");
      btn.type = "button";
      btn.setAttribute("aria-label", "Gerar ambiente " + rotulo);
      btn.addEventListener("click", () => gerarPorBioma(bid));
      cab.appendChild(btn);
      bloco.appendChild(cab);

      const grade = el("div", "ccm-grid-2-cols");
      [
        { titulo: "Vegetação (" + (info.dado || "1d10") + ")", itens: vegVisiveis },
        { titulo: "Solo (" + (info.dado || "1d10") + ")", itens: soloVisiveis },
      ].forEach((bl) => {
        if (!bl.itens.length) return;
        const card = el("div", "ccm-coluna-card");
        card.appendChild(el("h4", "ccm-coluna-titulo", bl.titulo));
        const ol = el("ol", "ccm-coluna-lista");
        bl.itens.forEach((entry) => {
          const li = el("li", "ccm-coluna-item", entry.txt);
          li.value = entry.num;
          ol.appendChild(li);
        });
        card.appendChild(ol);
        grade.appendChild(card);
      });
      bloco.appendChild(grade);
      conteudoConsulta.appendChild(bloco);
    });

    if (metaConsulta) {
      metaConsulta.textContent =
        "Exibindo " + exibidos + " de " + selecionadas.length + " biomas";
    }

    if (!exibidos) {
      conteudoConsulta.appendChild(
        el("p", "ccm-resultado-carregando", "Nenhum bioma ou característica encontrada para essa busca.")
      );
    }
  }

  function renderizarClima(filtro) {
    const cc = catalogo.clima_e_cheiros || {};
    const itens = cc.itens || [];
    const filtrados = filtro
      ? itens.filter((item) => {
          const alvo = normalizarBusca(
            (item.clima_atmosfera || "") + " " + (item.cheiros || "") + " " + String(item.rolagem || "")
          );
          return alvo.includes(filtro);
        })
      : itens;

    if (metaConsulta) {
      metaConsulta.textContent =
        "Exibindo " + filtrados.length + " de " + itens.length + " climas (1d10)";
    }

    conteudoConsulta.appendChild(el("p", "ccm-consulta-nota", cc.titulo || "Clima, Sons e Cheiros (1d10)"));

    if (!filtrados.length) {
      conteudoConsulta.appendChild(
        el("p", "ccm-resultado-carregando", "Nenhum clima encontrado para essa busca.")
      );
      return;
    }

    const lista = el("div", "ccm-tabela-lista");
    filtrados.forEach((item) => {
      const linha = el("div", "ccm-tabela-item");
      linha.appendChild(el("span", "ccm-faixa-badge", String(item.rolagem || "")));
      const corpo = el("div", "ccm-tabela-texto");
      corpo.appendChild(el("div", "ccm-item-npc-nome", item.clima_atmosfera || ""));
      if (item.cheiros) {
        corpo.appendChild(linhaDetalhe("Cheiro", item.cheiros));
      }
      linha.appendChild(corpo);
      lista.appendChild(linha);
    });
    conteudoConsulta.appendChild(lista);
  }

  function renderizarQueda(filtro) {
    const dq = catalogo.dano_de_queda || {};
    const itens = dq.tabela || [];
    const filtrados = filtro
      ? itens.filter((item) => {
          const alvo = normalizarBusca(String(item.altura_m) + " m " + (item.dano || ""));
          return alvo.includes(filtro);
        })
      : itens;

    if (metaConsulta) {
      metaConsulta.textContent =
        "Exibindo " + filtrados.length + " de " + itens.length + " faixas de altura";
    }

    const resumo = el("div", "ccm-consulta-nota");
    resumo.appendChild(el("strong", "", "Sem dano até: "));
    resumo.appendChild(document.createTextNode((dq.sem_dano_ate || "1,5 m") + " • "));
    resumo.appendChild(el("strong", "", "Teste: "));
    resumo.appendChild(document.createTextNode(dq.teste || "—"));
    conteudoConsulta.appendChild(resumo);

    if (!filtrados.length) {
      conteudoConsulta.appendChild(
        el("p", "ccm-resultado-carregando", "Nenhuma faixa encontrada para essa busca.")
      );
      return;
    }

    const lista = el("div", "ccm-tabela-lista");
    filtrados.forEach((item) => {
      const linha = el("div", "ccm-tabela-item");
      linha.appendChild(el("span", "ccm-faixa-badge", String(item.altura_m) + " m"));
      linha.appendChild(el("span", "ccm-tabela-texto", item.dano || ""));
      lista.appendChild(linha);
    });
    conteudoConsulta.appendChild(lista);
  }

  function renderizarConsulta() {
    if (!conteudoConsulta) return;
    limpar(conteudoConsulta);
    if (!catalogo) return;

    const filtro = normalizarBusca(termoBusca);
    if (subabaConsulta === "viagem") {
      renderizarViagem(filtro);
    } else if (subabaConsulta === "biomas") {
      renderizarBiomas(filtro);
    } else if (subabaConsulta === "clima") {
      renderizarClima(filtro);
    } else {
      renderizarQueda(filtro);
    }
  }

  async function carregarCatalogo() {
    if (!conteudoConsulta) return;
    carregandoCatalogo = true;
    if (metaConsulta) metaConsulta.textContent = "Carregando listas...";
    limpar(conteudoConsulta);
    conteudoConsulta.appendChild(el("p", "ccm-resultado-carregando", "Carregando listas e tabelas de viagem..."));

    try {
      const resp = await fetch(URL_CATALOGO);
      const dados = await resp.json();
      if (!resp.ok) {
        throw new Error((dados && dados.erro) || "Não foi possível carregar as listas de ambiente.");
      }
      catalogo = dados;
      renderizarConsulta();
    } catch (erro) {
      if (metaConsulta) metaConsulta.textContent = "";
      limpar(conteudoConsulta);
      conteudoConsulta.appendChild(
        el("p", "ccm-resultado-erro", erro && erro.message ? erro.message : "Erro ao carregar listas.")
      );
    } finally {
      carregandoCatalogo = false;
    }
  }

  function montarAbas(corpo) {
    const nav = el("div", "ccm-tabs");
    nav.setAttribute("role", "tablist");
    nav.setAttribute("aria-label", "Modo de Ambientes & Viagem");

    [
      { id: "gerar", rotulo: "🎲 Gerar Ambiente" },
      { id: "consulta", rotulo: "📜 Consultar Listas" },
    ].forEach((d) => {
      const b = el("button", "ccm-tab", d.rotulo);
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("data-ccm-amb-aba", d.id);
      b.addEventListener("click", () => alternarAba(d.id));
      nav.appendChild(b);
      botoesAba.push({ id: d.id, botao: b });
    });
    corpo.appendChild(nav);
  }

  function montarPainelGerar(corpo) {
    painelGerar = el("div", "ccm-painel-aba");
    painelGerar.setAttribute("role", "tabpanel");

    const form = el("div", "ccm-form");
    form.setAttribute("aria-label", "Configurações do Gerador de Ambientes");

    const campoBioma = el("div", "ccm-campo");
    campoBioma.appendChild(el("label", "ccm-campo-rotulo", "Bioma"));
    selectBioma = el("select", "ccm-select");
    selectBioma.setAttribute("aria-label", "Bioma");
    BIOMAS_OPCOES.forEach((b) => {
      const opt = el("option", "", b.rotulo);
      opt.value = b.id;
      selectBioma.appendChild(opt);
    });
    selectBioma.value = estado.bioma;
    selectBioma.addEventListener("change", () => {
      estado.bioma = selectBioma.value || "aleatorio";
      salvarEstado();
    });
    campoBioma.appendChild(selectBioma);
    form.appendChild(campoBioma);

    const campoQtd = el("div", "ccm-campo");
    campoQtd.appendChild(el("span", "ccm-campo-rotulo", "Quantidade"));
    const grupoQtd = el("div", "ccm-chips");
    grupoQtd.setAttribute("role", "group");
    grupoQtd.setAttribute("aria-label", "Quantidade");
    botoesQtd = QUANTIDADES.map((qtd) => {
      const b = el("button", "ccm-chip", String(qtd));
      b.type = "button";
      b.addEventListener("click", () => {
        estado.quantidade = qtd;
        atualizarChips(botoesQtd, estado.quantidade);
        salvarEstado();
      });
      grupoQtd.appendChild(b);
      return { valor: qtd, botao: b };
    });
    atualizarChips(botoesQtd, estado.quantidade);
    campoQtd.appendChild(grupoQtd);
    form.appendChild(campoQtd);

    const labelSubhex = el("label", "ccm-check");
    checkSubhex = el("input", "ccm-check-input");
    checkSubhex.type = "checkbox";
    checkSubhex.checked = estado.incluir_subhex;
    checkSubhex.addEventListener("change", () => {
      estado.incluir_subhex = Boolean(checkSubhex.checked);
      salvarEstado();
    });
    labelSubhex.appendChild(checkSubhex);
    labelSubhex.appendChild(el("span", "", "Sortear Subhex (1d7) e Direção (1d6)"));
    form.appendChild(labelSubhex);

    const btnGerar = el("button", "ccm-btn ccm-btn--primario ccm-btn--gerar", "🎲 Gerar Ambiente");
    btnGerar.type = "button";
    btnGerar.setAttribute("data-ccm-amb-gerar", "1");
    btnGerar.addEventListener("click", () => gerar());
    form.appendChild(btnGerar);

    containerSaida = el("div", "ccm-ferramenta-saida");
    containerSaida.setAttribute("aria-live", "polite");

    painelGerar.appendChild(form);
    painelGerar.appendChild(containerSaida);
    corpo.appendChild(painelGerar);
  }

  function montarPainelConsulta(corpo) {
    painelConsulta = el("div", "ccm-painel-aba");
    painelConsulta.setAttribute("role", "tabpanel");
    painelConsulta.hidden = true;

    const topo = el("div", "ccm-form");
    const grupoSub = el("div", "ccm-chips");
    grupoSub.setAttribute("role", "group");
    grupoSub.setAttribute("aria-label", "Listas de viagem e ambiente");
    botoesSubaba = SUBABAS.map((s) => {
      const b = el("button", "ccm-chip", s.rotulo);
      b.type = "button";
      b.addEventListener("click", () => {
        subabaConsulta = s.id;
        atualizarChips(botoesSubaba, subabaConsulta);
        renderizarConsulta();
      });
      grupoSub.appendChild(b);
      return { valor: s.id, botao: b };
    });
    atualizarChips(botoesSubaba, subabaConsulta);
    topo.appendChild(grupoSub);

    const campoBusca = el("div", "ccm-campo");
    campoBusca.appendChild(el("label", "ccm-campo-rotulo", "Buscar na lista"));
    inputBusca = el("input", "ccm-busca-input");
    inputBusca.type = "search";
    inputBusca.placeholder = "Filtrar terreno, bioma, clima ou dano...";
    inputBusca.addEventListener("input", () => {
      termoBusca = inputBusca.value || "";
      renderizarConsulta();
    });
    campoBusca.appendChild(inputBusca);
    topo.appendChild(campoBusca);

    metaConsulta = el("p", "ccm-consulta-meta");
    metaConsulta.setAttribute("aria-live", "polite");
    topo.appendChild(metaConsulta);

    conteudoConsulta = el("div", "ccm-consulta-conteudo");

    painelConsulta.appendChild(topo);
    painelConsulta.appendChild(conteudoConsulta);
    corpo.appendChild(painelConsulta);
  }

  function montar(corpo) {
    if (!corpo || montado) return;
    montado = true;
    estado = lerEstadoSalvo();

    montarAbas(corpo);
    montarPainelGerar(corpo);
    montarPainelConsulta(corpo);
    alternarAba("gerar");
  }

  CCMestre.registrarFerramenta(ID, {
    aoAbrir(_tela, corpo) {
      montar(corpo);
    },
    gerar,
  });
})();
