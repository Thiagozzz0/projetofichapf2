/* Área do Mestre (Castle Keeper) — C&C
 * Ferramenta: Gerador de Estalagem (#lugares) — Gerador + Consultar Tabelas d100.
 *
 * - Constrói todo o DOM via createElement + textContent (zero HTML interpretado).
 * - Mobile-first: 2 abas limpas (Gerar Estalagem / Consultar Tabelas), busca 16px,
 *   selects 16px, alvos de toque >= 44px e zero overflow horizontal.
 * - Usa CCMestre.resultado.executar(saida, "lugares", params), herdando
 *   Copiar, Sortear outro e Salvar do renderizador único.
 */
(() => {
  "use strict";

  const CCMestre = window.CCMestre;
  if (!CCMestre || typeof CCMestre.registrarFerramenta !== "function") return;

  const ID = "lugares";
  const URL_CATALOGO = "/api/cc/mestre/lugares/catalogo";

  const TIPOS = [
    { id: "aleatorio", rotulo: "Aleatório" },
    { id: "estalagem", rotulo: "Estalagem" },
    { id: "taverna", rotulo: "Taverna" },
    { id: "taberna", rotulo: "Taberna" },
    { id: "casa", rotulo: "Casa" },
  ];

  const FORMATOS_PADRAO = [
    { id: "aleatorio", rotulo: "Qualquer Formato (1d4)" },
    { id: "1", rotulo: "1. Taverna/Estalagem do [Personagem] [Qualidade]" },
    { id: "2", rotulo: "2. Taverna/Estalagem do [Objeto] e do [Objeto]" },
    { id: "3", rotulo: "3. Taverna/Estalagem do [Personagem] e do [Personagem]" },
    { id: "4", rotulo: "4. Taverna/Estalagem do [Objeto] [Qualidade]" },
  ];

  const QUANTIDADES = [1, 3, 5];

  const SUBABAS = [
    { id: "objetos", rotulo: "Objetos (100)" },
    { id: "qualidades_objeto", rotulo: "Qualid. Objeto (100)" },
    { id: "personagens", rotulo: "Personagens (100)" },
    { id: "qualidades_personagem", rotulo: "Qualid. Pers. (100)" },
    { id: "formatos", rotulo: "Formatos & Dica" },
  ];

  const ESTADO_PADRAO = {
    categoria: "estalagens",
    tipo: "aleatorio",
    formato: "aleatorio",
    quantidade: 1,
  };

  let montado = false;
  let estado = { ...ESTADO_PADRAO };
  let abaAtiva = "gerar";
  let subabaConsulta = "objetos";
  let termoBusca = "";
  let catalogo = null;
  let carregandoCatalogo = false;

  let botoesAba = [];
  let painelGerar = null;
  let painelConsulta = null;
  let botoesTipo = [];
  let selectFormato = null;
  let botoesQtd = [];
  let containerSaida = null;

  let botoesSubaba = [];
  let inputBusca = null;
  let campoBusca = null;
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
        const tipoValido = TIPOS.some((t) => t.id === salvo.tipo)
          ? salvo.tipo
          : ESTADO_PADRAO.tipo;
        const fmtValido = FORMATOS_PADRAO.some((f) => f.id === String(salvo.formato))
          ? String(salvo.formato)
          : ESTADO_PADRAO.formato;
        const qtdValida = QUANTIDADES.includes(Number(salvo.quantidade))
          ? Number(salvo.quantidade)
          : ESTADO_PADRAO.quantidade;
        return {
          categoria: typeof salvo.categoria === "string" && salvo.categoria.trim() ? salvo.categoria : ESTADO_PADRAO.categoria,
          tipo: tipoValido,
          formato: fmtValido,
          quantidade: qtdValida,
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

  function gerar() {
    if (!containerSaida || !CCMestre.resultado) return Promise.resolve([]);
    salvarEstado();
    return CCMestre.resultado.executar(containerSaida, ID, {
      categoria: estado.categoria,
      tipo: estado.tipo,
      formato: estado.formato,
      quantidade: estado.quantidade,
    });
  }

  function obterCategoriaCatalogo() {
    if (catalogo && Array.isArray(catalogo.categorias)) {
      return (
        catalogo.categorias.find((c) => c.id === estado.categoria) ||
        catalogo.categorias[0] ||
        null
      );
    }
    return (catalogo && catalogo.tavernas) || null;
  }

  function renderizarFormatos() {
    const tav = obterCategoriaCatalogo() || {};
    if (campoBusca) campoBusca.hidden = true;
    if (metaConsulta) metaConsulta.textContent = "Tabela I (1d4), exemplos e dica do autor";

    if (tav.instrucoes) {
      conteudoConsulta.appendChild(el("p", "ccm-consulta-nota", tav.instrucoes));
    }

    const fmt = tav.formatos || {};
    const secFmt = el("section", "ccm-coluna-card");
    secFmt.appendChild(el("h3", "ccm-coluna-titulo", fmt.titulo || "Tabela I — Formatos (1d4)"));
    const listaFmt = el("div", "ccm-tabela-lista");
    (fmt.itens || []).forEach((item) => {
      const linha = el("div", "ccm-tabela-item");
      linha.appendChild(el("span", "ccm-faixa-badge", String(item.rolagem || "")));
      linha.appendChild(el("span", "ccm-tabela-texto", item.modelo || ""));
      listaFmt.appendChild(linha);
    });
    secFmt.appendChild(listaFmt);
    conteudoConsulta.appendChild(secFmt);

    if (Array.isArray(tav.exemplos) && tav.exemplos.length) {
      const secEx = el("section", "ccm-coluna-card");
      secEx.appendChild(el("h3", "ccm-coluna-titulo", "Exemplos"));
      const ul = el("ul", "ccm-bloco-lista");
      tav.exemplos.forEach((ex) => {
        ul.appendChild(el("li", "", ex));
      });
      secEx.appendChild(ul);
      conteudoConsulta.appendChild(secEx);
    }

    if (tav.dica) {
      conteudoConsulta.appendChild(el("p", "ccm-consulta-nota", tav.dica));
    }
  }

  function renderizarListaD100(chave) {
    if (campoBusca) campoBusca.hidden = false;
    const cat = obterCategoriaCatalogo() || {};
    const tabelas = cat.tabelas || {};
    const itens = Array.isArray(tabelas[chave]) ? tabelas[chave] : [];
    const filtro = normalizarBusca(termoBusca);

    const visiveis = [];
    itens.forEach((texto, idx) => {
      const num = idx + 1;
      if (!filtro || normalizarBusca(texto + " " + String(num)).includes(filtro)) {
        visiveis.push({ num, texto });
      }
    });

    if (metaConsulta) {
      metaConsulta.textContent =
        "Exibindo " + visiveis.length + " de " + itens.length + " itens (d100)";
    }

    if (!visiveis.length) {
      conteudoConsulta.appendChild(
        el("p", "ccm-resultado-carregando", "Nenhum item encontrado para essa busca.")
      );
      return;
    }

    const lista = el("div", "ccm-tabela-lista");
    visiveis.forEach((entry) => {
      const linha = el("div", "ccm-tabela-item");
      linha.appendChild(el("span", "ccm-faixa-badge", String(entry.num)));
      linha.appendChild(el("span", "ccm-tabela-texto", entry.texto));
      lista.appendChild(linha);
    });
    conteudoConsulta.appendChild(lista);
  }

  function renderizarConsulta() {
    if (!conteudoConsulta) return;
    limpar(conteudoConsulta);
    if (!catalogo) return;

    if (subabaConsulta === "formatos") {
      renderizarFormatos();
    } else {
      renderizarListaD100(subabaConsulta);
    }
  }

  async function carregarCatalogo() {
    if (!conteudoConsulta) return;
    carregandoCatalogo = true;
    if (metaConsulta) metaConsulta.textContent = "Carregando tabelas...";
    limpar(conteudoConsulta);
    conteudoConsulta.appendChild(el("p", "ccm-resultado-carregando", "Carregando tabelas de estalagens..."));

    try {
      const resp = await fetch(URL_CATALOGO);
      const dados = await resp.json();
      if (!resp.ok) {
        throw new Error((dados && dados.erro) || "Não foi possível carregar as tabelas.");
      }
      catalogo = dados;
      renderizarConsulta();
    } catch (erro) {
      if (metaConsulta) metaConsulta.textContent = "";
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
    nav.setAttribute("aria-label", "Modo do Gerador de Estalagem");

    [
      { id: "gerar", rotulo: "🎲 Gerar Estalagem" },
      { id: "consulta", rotulo: "📜 Consultar Tabelas" },
    ].forEach((d) => {
      const b = el("button", "ccm-tab", d.rotulo);
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("data-ccm-lugares-aba", d.id);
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
    form.setAttribute("aria-label", "Configurações do Gerador de Estalagem");

    const campoTipo = el("div", "ccm-campo");
    campoTipo.appendChild(el("span", "ccm-campo-rotulo", "Tipo / Prefixo"));
    const grupoTipo = el("div", "ccm-chips");
    grupoTipo.setAttribute("role", "group");
    grupoTipo.setAttribute("aria-label", "Tipo de estabelecimento");
    botoesTipo = TIPOS.map((t) => {
      const b = el("button", "ccm-chip", t.rotulo);
      b.type = "button";
      b.addEventListener("click", () => {
        estado.tipo = t.id;
        atualizarChips(botoesTipo, estado.tipo);
        salvarEstado();
      });
      grupoTipo.appendChild(b);
      return { valor: t.id, botao: b };
    });
    atualizarChips(botoesTipo, estado.tipo);
    campoTipo.appendChild(grupoTipo);
    form.appendChild(campoTipo);

    const campoFmt = el("div", "ccm-campo");
    campoFmt.appendChild(el("label", "ccm-campo-rotulo", "Formato (Tabela I — 1d4)"));
    selectFormato = el("select", "ccm-select");
    selectFormato.setAttribute("aria-label", "Formato do nome");
    FORMATOS_PADRAO.forEach((f) => {
      const opt = el("option", "", f.rotulo);
      opt.value = f.id;
      selectFormato.appendChild(opt);
    });
    selectFormato.value = estado.formato;
    selectFormato.addEventListener("change", () => {
      estado.formato = selectFormato.value || "aleatorio";
      salvarEstado();
    });
    campoFmt.appendChild(selectFormato);
    form.appendChild(campoFmt);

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

    const btnGerar = el("button", "ccm-btn ccm-btn--primario ccm-btn--gerar", "🎲 Gerar Estalagem");
    btnGerar.type = "button";
    btnGerar.setAttribute("data-ccm-lugares-gerar", "1");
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
    grupoSub.setAttribute("aria-label", "Tabelas de estalagem");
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

    campoBusca = el("div", "ccm-campo");
    campoBusca.appendChild(el("label", "ccm-campo-rotulo", "Buscar na lista"));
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
