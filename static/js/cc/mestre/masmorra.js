/* Área do Mestre (Castle Keeper) — C&C
 * Ferramenta: Gerador de Masmorra (#masmorra) — Gerador + Consulta das 40 tabelas.
 *
 * - Constrói todo o DOM via createElement + textContent (zero HTML interpretado).
 * - Mobile-first: 2 abas limpas (Gerar Masmorra / Consultar Tabelas), selects 16px,
 *   alvos de toque >= 44px e zero overflow horizontal.
 * - Usa CCMestre.resultado.executar(saida, "masmorra", params), herdando
 *   Copiar, Sortear outro e Salvar do renderizador único.
 */
(() => {
  "use strict";

  const CCMestre = window.CCMestre;
  if (!CCMestre || typeof CCMestre.registrarFerramenta !== "function") return;

  const ID = "masmorra";
  const URL_CATALOGO = "/api/cc/mestre/masmorra/catalogo";

  const MODOS = [
    { id: "sala", rotulo: "Câmara Completa" },
    { id: "area_inicial", rotulo: "Área Inicial" },
    { id: "passagem", rotulo: "Passagem" },
    { id: "porta", rotulo: "Porta" },
    { id: "armadilha", rotulo: "Armadilha / Arapuca" },
    { id: "detalhes", rotulo: "Detalhes & Mobília" },
  ];

  const TEMAS_PADRAO = [
    { id: "geral", rotulo: "Geral" },
    { id: "armadilha_mortal", rotulo: "Armadilha Mortal" },
    { id: "covil", rotulo: "Covil" },
    { id: "labirinto", rotulo: "Labirinto" },
    { id: "mina", rotulo: "Mina" },
    { id: "portal_planar", rotulo: "Portal Planar" },
    { id: "fortaleza", rotulo: "Fortaleza" },
    { id: "templo_ou_santuario", rotulo: "Templo ou Santuário" },
    { id: "tumba", rotulo: "Tumba" },
    { id: "camara_de_tesouro", rotulo: "Câmara de Tesouro" },
  ];

  const QUANTIDADES = [1, 3, 5];

  const ESTADO_PADRAO = {
    modo: "sala",
    tema: "geral",
    quantidade: 1,
    incluir_detalhes: true,
  };

  let montado = false;
  let estado = { ...ESTADO_PADRAO };
  let abaAtiva = "gerar";
  let catalogo = null;
  let carregandoCatalogo = false;
  let categoriaSel = "";
  let tabelaSel = "";
  let termoBusca = "";

  let botoesAba = [];
  let painelGerar = null;
  let painelConsulta = null;
  let botoesModo = [];
  let campoTema = null;
  let selectTema = null;
  let botoesQtd = [];
  let labelDetalhes = null;
  let checkDetalhes = null;
  let containerSaida = null;

  let selectCategoria = null;
  let selectTabela = null;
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

  function lerEstadoSalvo() {
    if (CCMestre.armazenamento && typeof CCMestre.armazenamento.lerEstado === "function") {
      const salvo = CCMestre.armazenamento.lerEstado(ID, null);
      if (salvo && typeof salvo === "object") {
        const modoValido = MODOS.some((m) => m.id === salvo.modo)
          ? salvo.modo
          : ESTADO_PADRAO.modo;
        const temaValido = TEMAS_PADRAO.some((t) => t.id === salvo.tema)
          ? salvo.tema
          : ESTADO_PADRAO.tema;
        const qtdValida = QUANTIDADES.includes(Number(salvo.quantidade))
          ? Number(salvo.quantidade)
          : ESTADO_PADRAO.quantidade;
        return {
          modo: modoValido,
          tema: temaValido,
          quantidade: qtdValida,
          incluir_detalhes:
            typeof salvo.incluir_detalhes === "boolean"
              ? salvo.incluir_detalhes
              : ESTADO_PADRAO.incluir_detalhes,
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

  function atualizarControlesSala() {
    const ehSala = estado.modo === "sala";
    if (campoTema) campoTema.hidden = !ehSala;
    if (labelDetalhes) labelDetalhes.hidden = !ehSala;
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

  function gerar() {
    if (!containerSaida || !CCMestre.resultado) return Promise.resolve([]);
    salvarEstado();
    return CCMestre.resultado.executar(containerSaida, ID, {
      modo: estado.modo,
      tema: estado.tema,
      quantidade: estado.quantidade,
      incluir_detalhes: estado.incluir_detalhes,
    });
  }

  function formatarFaixa(item) {
    const min = item && item.min !== undefined ? Number(item.min) : 0;
    const max = item && item.max !== undefined ? Number(item.max) : min;
    if (min === max) return String(min);
    return String(min) + "–" + String(max);
  }

  function formatarTextoItem(item) {
    if (item && typeof item.texto === "string" && item.texto.trim()) {
      return item.texto.trim();
    }
    if (item && (item.normal !== undefined || item.grande !== undefined)) {
      return "Normal: " + String(item.normal ?? "—") + " • Grande: " + String(item.grande ?? "—");
    }
    return "—";
  }

  function obterCategoriaAtual() {
    if (!catalogo || !Array.isArray(catalogo.categorias)) return null;
    return catalogo.categorias.find((c) => c.id === categoriaSel) || catalogo.categorias[0] || null;
  }

  function obterTabelaAtual() {
    const cat = obterCategoriaAtual();
    if (!cat || !Array.isArray(cat.tabelas)) return null;
    return cat.tabelas.find((t) => t.id === tabelaSel) || cat.tabelas[0] || null;
  }

  function preencherSelectTabelas() {
    if (!selectTabela) return;
    limpar(selectTabela);
    const cat = obterCategoriaAtual();
    const tabelas = cat && Array.isArray(cat.tabelas) ? cat.tabelas : [];
    tabelas.forEach((t) => {
      const opt = el("option", "", t.titulo + (t.dado ? " (" + t.dado + ")" : ""));
      opt.value = t.id;
      selectTabela.appendChild(opt);
    });
    if (!tabelas.some((t) => t.id === tabelaSel)) {
      tabelaSel = tabelas.length ? tabelas[0].id : "";
    }
    selectTabela.value = tabelaSel;
  }

  function renderizarConsulta() {
    if (!conteudoConsulta || !metaConsulta) return;
    limpar(conteudoConsulta);
    const tabela = obterTabelaAtual();
    if (!tabela) return;

    const itens = Array.isArray(tabela.itens) ? tabela.itens : [];
    const filtro = normalizarBusca(termoBusca);
    const filtrados = filtro
      ? itens.filter((item) => {
          const texto = formatarTextoItem(item) + " " + formatarFaixa(item);
          return normalizarBusca(texto).includes(filtro);
        })
      : itens;

    const dadoTxt = tabela.dado ? " • " + tabela.dado : "";
    metaConsulta.textContent =
      "Exibindo " + filtrados.length + " de " + itens.length + " faixas" + dadoTxt;

    if (tabela.nota) {
      conteudoConsulta.appendChild(el("p", "ccm-consulta-nota", tabela.nota));
    }

    if (!filtrados.length) {
      conteudoConsulta.appendChild(
        el("p", "ccm-resultado-carregando", "Nenhum item encontrado para essa busca.")
      );
      return;
    }

    const lista = el("div", "ccm-tabela-lista");
    filtrados.forEach((item) => {
      const linha = el("div", "ccm-tabela-item");
      linha.appendChild(el("span", "ccm-faixa-badge", formatarFaixa(item)));
      linha.appendChild(el("span", "ccm-tabela-texto", formatarTextoItem(item)));
      lista.appendChild(linha);
    });
    conteudoConsulta.appendChild(lista);
  }

  async function carregarCatalogo() {
    if (!conteudoConsulta || !metaConsulta) return;
    carregandoCatalogo = true;
    metaConsulta.textContent = "Carregando tabelas...";
    limpar(conteudoConsulta);
    conteudoConsulta.appendChild(el("p", "ccm-resultado-carregando", "Carregando 40 tabelas de masmorra..."));

    try {
      const resp = await fetch(URL_CATALOGO);
      const dados = await resp.json();
      if (!resp.ok) {
        throw new Error((dados && dados.erro) || "Não foi possível carregar as tabelas de masmorra.");
      }
      catalogo = dados;

      if (selectCategoria) {
        limpar(selectCategoria);
        (catalogo.categorias || []).forEach((c) => {
          const opt = el("option", "", c.titulo);
          opt.value = c.id;
          selectCategoria.appendChild(opt);
        });
        categoriaSel = catalogo.categorias && catalogo.categorias.length ? catalogo.categorias[0].id : "";
        selectCategoria.value = categoriaSel;
      }

      preencherSelectTabelas();
      renderizarConsulta();
    } catch (erro) {
      metaConsulta.textContent = "";
      limpar(conteudoConsulta);
      conteudoConsulta.appendChild(
        el("p", "ccm-resultado-erro", erro && erro.message ? erro.message : "Erro ao carregar tabelas.")
      );
    } finally {
      carregandoCatalogo = false;
    }
  }

  function montarAbas(corpo) {
    const nav = el("div", "ccm-tabs");
    nav.setAttribute("role", "tablist");
    nav.setAttribute("aria-label", "Modo do Gerador de Masmorra");

    const defs = [
      { id: "gerar", rotulo: "🎲 Gerar Masmorra" },
      { id: "consulta", rotulo: "📜 Consultar Tabelas" },
    ];
    botoesAba = defs.map((d) => {
      const b = el("button", "ccm-tab", d.rotulo);
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("data-ccm-masmorra-aba", d.id);
      b.addEventListener("click", () => alternarAba(d.id));
      nav.appendChild(b);
      return { id: d.id, botao: b };
    });
    corpo.appendChild(nav);
  }

  function montarPainelGerar(corpo) {
    painelGerar = el("div", "ccm-painel-aba");
    painelGerar.setAttribute("role", "tabpanel");

    const form = el("div", "ccm-form");
    form.setAttribute("aria-label", "Configurações do Gerador de Masmorra");

    const campoModo = el("div", "ccm-campo");
    campoModo.appendChild(el("span", "ccm-campo-rotulo", "O que gerar"));
    const grupoModo = el("div", "ccm-chips");
    grupoModo.setAttribute("role", "group");
    grupoModo.setAttribute("aria-label", "Modo de geração");
    botoesModo = MODOS.map((m) => {
      const b = el("button", "ccm-chip", m.rotulo);
      b.type = "button";
      b.setAttribute("data-ccm-masmorra-modo", m.id);
      b.addEventListener("click", () => {
        estado.modo = m.id;
        atualizarChips(botoesModo, estado.modo);
        atualizarControlesSala();
        salvarEstado();
      });
      grupoModo.appendChild(b);
      return { valor: m.id, botao: b };
    });
    atualizarChips(botoesModo, estado.modo);
    campoModo.appendChild(grupoModo);
    form.appendChild(campoModo);

    campoTema = el("div", "ccm-campo");
    const rotuloTema = el("label", "ccm-campo-rotulo", "Tema da Masmorra");
    selectTema = el("select", "ccm-select");
    selectTema.setAttribute("aria-label", "Tema da Masmorra");
    TEMAS_PADRAO.forEach((t) => {
      const opt = el("option", "", t.rotulo);
      opt.value = t.id;
      selectTema.appendChild(opt);
    });
    selectTema.value = estado.tema;
    selectTema.addEventListener("change", () => {
      estado.tema = selectTema.value || "geral";
      salvarEstado();
    });
    campoTema.appendChild(rotuloTema);
    campoTema.appendChild(selectTema);
    form.appendChild(campoTema);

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

    labelDetalhes = el("label", "ccm-check");
    checkDetalhes = el("input", "ccm-check-input");
    checkDetalhes.type = "checkbox";
    checkDetalhes.checked = estado.incluir_detalhes;
    checkDetalhes.addEventListener("change", () => {
      estado.incluir_detalhes = Boolean(checkDetalhes.checked);
      salvarEstado();
    });
    labelDetalhes.appendChild(checkDetalhes);
    labelDetalhes.appendChild(el("span", "", "Incluir detalhes sensoriais e mobília"));
    form.appendChild(labelDetalhes);

    atualizarControlesSala();

    const btnGerar = el("button", "ccm-btn ccm-btn--primario ccm-btn--gerar", "🎲 Sortear");
    btnGerar.type = "button";
    btnGerar.setAttribute("data-ccm-masmorra-gerar", "1");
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
    topo.setAttribute("aria-label", "Filtros de consulta das tabelas de masmorra");

    const campoCat = el("div", "ccm-campo");
    campoCat.appendChild(el("label", "ccm-campo-rotulo", "Categoria"));
    selectCategoria = el("select", "ccm-select");
    selectCategoria.setAttribute("aria-label", "Categoria das tabelas");
    selectCategoria.addEventListener("change", () => {
      categoriaSel = selectCategoria.value;
      preencherSelectTabelas();
      renderizarConsulta();
    });
    campoCat.appendChild(selectCategoria);
    topo.appendChild(campoCat);

    const campoTbl = el("div", "ccm-campo");
    campoTbl.appendChild(el("label", "ccm-campo-rotulo", "Tabela"));
    selectTabela = el("select", "ccm-select");
    selectTabela.setAttribute("aria-label", "Tabela de masmorra");
    selectTabela.addEventListener("change", () => {
      tabelaSel = selectTabela.value;
      renderizarConsulta();
    });
    campoTbl.appendChild(selectTabela);
    topo.appendChild(campoTbl);

    const campoBusca = el("div", "ccm-campo");
    campoBusca.appendChild(el("label", "ccm-campo-rotulo", "Buscar na tabela"));
    inputBusca = el("input", "ccm-busca-input");
    inputBusca.type = "search";
    inputBusca.placeholder = "Filtrar por texto ou número...";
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
