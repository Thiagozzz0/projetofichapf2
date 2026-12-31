/* Área do Mestre (Castle Keeper) — C&C
 * Ferramenta: Gerador de NPCs Civis (#npcs_civis) — Gerador Aleatório + Consulta das Tabelas.
 *
 * - Constrói todo o DOM via createElement + textContent (zero HTML interpretado).
 * - Mobile-first: 2 abas limpas (Gerar NPC / Consultar Tabelas), busca com 16px,
 *   alvos de toque >= 44px e zero overflow horizontal.
 * - Usa CCMestre.resultado.executar(saida, "npcs_civis", params), herdando
 *   Copiar, Sortear outro e Salvar do renderizador único.
 */
(() => {
  "use strict";

  const CCMestre = window.CCMestre;
  if (!CCMestre || typeof CCMestre.registrarFerramenta !== "function") return;
  const { el, limpar, atualizarChips, normalizarBusca } = CCMestre.ui;

  const ID = "npcs_civis";
  const URL_CATALOGO = "/api/cc/mestre/npcs_civis/catalogo";

  const GENEROS = [
    { id: "aleatorio", rotulo: "Aleatório" },
    { id: "masculino", rotulo: "Masculino" },
    { id: "feminino", rotulo: "Feminino" },
  ];

  const CLASSES = [
    { id: "aleatorio", rotulo: "Qualquer classe" },
    { id: "miseravel", rotulo: "Miserável" },
    { id: "bracal", rotulo: "Braçal" },
    { id: "oficio_simples", rotulo: "Ofício simples" },
    { id: "artesao", rotulo: "Artesão" },
    { id: "especialista", rotulo: "Especialista" },
    { id: "elite", rotulo: "Elite" },
    { id: "por_servico", rotulo: "Por serviço" },
  ];

  const QUANTIDADES = [1, 3, 5];

  const SUBABAS_CONSULTA = [
    { id: "profissoes", rotulo: "Profissões (134)" },
    { id: "fisico", rotulo: "Físico (76)" },
    { id: "personalidade", rotulo: "Personalidade (76)" },
  ];

  const ESTADO_PADRAO = {
    genero: "aleatorio",
    classe: "aleatorio",
    quantidade: 1,
    incluir_alcunha: false,
  };

  let montado = false;
  let estado = { ...ESTADO_PADRAO };
  let profissaoFixa = "";
  let abaAtiva = "gerar";
  let subabaConsulta = "profissoes";
  let termoBusca = "";
  let catalogo = null;
  let carregandoCatalogo = false;

  let botoesAba = [];
  let painelGerar = null;
  let painelConsulta = null;
  let botoesGenero = [];
  let selectClasse = null;
  let botoesQtd = [];
  let checkAlcunha = null;
  let barraProfissao = null;
  let textoProfissao = null;
  let containerSaida = null;
  let botoesSubaba = [];
  let inputBusca = null;
  let metaConsulta = null;
  let conteudoConsulta = null;

  function lerEstadoSalvo() {
    if (CCMestre.armazenamento && typeof CCMestre.armazenamento.lerEstado === "function") {
      const salvo = CCMestre.armazenamento.lerEstado(ID, null);
      if (salvo && typeof salvo === "object") {
        const generoValido = GENEROS.some((g) => g.id === salvo.genero)
          ? salvo.genero
          : ESTADO_PADRAO.genero;
        const classeValida = CLASSES.some((c) => c.id === salvo.classe)
          ? salvo.classe
          : ESTADO_PADRAO.classe;
        const qtdValida = QUANTIDADES.includes(Number(salvo.quantidade))
          ? Number(salvo.quantidade)
          : ESTADO_PADRAO.quantidade;
        return {
          genero: generoValido,
          classe: classeValida,
          quantidade: qtdValida,
          incluir_alcunha: Boolean(salvo.incluir_alcunha),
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

  function atualizarBarraProfissao() {
    if (!barraProfissao || !textoProfissao) return;
    if (profissaoFixa) {
      textoProfissao.textContent = "Profissão fixada: " + profissaoFixa;
      barraProfissao.hidden = false;
    } else {
      textoProfissao.textContent = "";
      barraProfissao.hidden = true;
    }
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

  async function rolarReacaoNpc(_npc, helpers) {
    const btn = helpers && helpers.botao;
    if (btn) btn.disabled = true;
    try {
      const resp = await CCMestre.gerar("oraculo", { modo: "reacao", modificador: 0 });
      const reacao = resp && Array.isArray(resp.resultados) ? resp.resultados[0] : null;
      if (!reacao || !reacao.titulo) {
        throw new Error("Não foi possível rolar reação.");
      }
      const blocos = Array.isArray(reacao.blocos) ? reacao.blocos : [];
      const buscar = (rotulo) => {
        const b = blocos.find((item) => item && item.rotulo === rotulo);
        return b && b.valor ? String(b.valor).trim() : "";
      };
      const rolagem = buscar("Rolagem");
      const orientacao = buscar("Orientação de Mesa");
      const cab = rolagem ? rolagem + " — " + reacao.titulo : reacao.titulo;
      const texto = orientacao ? cab + ". " + orientacao : cab;
      helpers.definirBloco("Reação inicial", texto);
      helpers.avisar("Reação: " + reacao.titulo);
    } catch (erro) {
      helpers.avisar((erro && erro.message) || "Não foi possível rolar reação.");
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function gerar(profissaoOpcional) {
    if (typeof profissaoOpcional === "string") {
      profissaoFixa = profissaoOpcional.trim();
      if (profissaoFixa) {
        estado.classe = "aleatorio";
        if (selectClasse) selectClasse.value = estado.classe;
      }
      atualizarBarraProfissao();
    }
    if (!containerSaida || !CCMestre.resultado) return Promise.resolve([]);
    salvarEstado();
    const qtd = profissaoOpcional ? 1 : estado.quantidade;
    return CCMestre.resultado.executar(
      containerSaida,
      ID,
      {
        genero: estado.genero,
        classe: estado.classe,
        quantidade: qtd,
        profissao: profissaoFixa,
        incluir_alcunha: estado.incluir_alcunha,
      },
      {
        acoesExtras: [
          {
            rotulo: "🎲 Reação (1d10)",
            classe: "ccm-btn--reacao",
            aoClicar: rolarReacaoNpc,
          },
        ],
      }
    );
  }

  function gerarPorProfissao(nomeProfissao) {
    alternarAba("gerar");
    gerar(nomeProfissao);
  }

  function renderizarClassesTrabalho(classes, nota) {
    const secao = el("section", "ccm-coluna-card");
    secao.appendChild(el("h3", "ccm-coluna-titulo", "Classes e diárias"));
    const lista = el("div", "ccm-tabela-lista");
    classes.forEach((classe) => {
      const linha = el("div", "ccm-tabela-item");
      linha.appendChild(el("span", "ccm-faixa-badge", classe.valor || ""));
      const texto = el("div", "ccm-tabela-texto");
      texto.appendChild(el("div", "ccm-item-npc-nome", classe.nome || ""));
      if (classe.exemplos) {
        texto.appendChild(el("div", "ccm-item-npc-desc", classe.exemplos));
      }
      linha.appendChild(texto);
      lista.appendChild(linha);
    });
    secao.appendChild(lista);
    if (nota) secao.appendChild(el("p", "ccm-consulta-nota", nota));
    conteudoConsulta.appendChild(secao);
  }

  function renderizarProfissoes(filtro) {
    const tabela = catalogo.profissoes;
    const classes = Array.isArray(tabela.classes_trabalho) ? tabela.classes_trabalho : [];
    const classePorId = new Map(classes.map((c) => [c.id, c]));
    const nomeClasse = (item) => (classePorId.get(item.classe) || {}).nome || "";
    const itens = Array.isArray(tabela.itens) ? tabela.itens : [];
    const filtrados = filtro
      ? itens.filter((item) => {
          const alvo = normalizarBusca(
            [item.nome, item.descricao, nomeClasse(item)].filter(Boolean).join(" ")
          );
          return alvo.includes(filtro);
        })
      : itens;

    metaConsulta.textContent = "Exibindo " + filtrados.length + " de " + itens.length + " profissões";

    if (!filtrados.length) {
      conteudoConsulta.appendChild(
        el("p", "ccm-resultado-carregando", "Nenhuma profissão encontrada para essa busca.")
      );
      return;
    }

    if (!filtro && classes.length) {
      renderizarClassesTrabalho(classes, tabela.nota_classes);
    }

    const lista = el("div", "ccm-lista-npcs");
    filtrados.forEach((item) => {
      const card = el("div", "ccm-item-npc");
      const info = el("div", "ccm-item-npc-texto");
      info.appendChild(el("div", "ccm-item-npc-nome", item.nome || ""));
      if (item.descricao) {
        info.appendChild(el("div", "ccm-item-npc-desc", item.descricao));
      }
      const classe = classePorId.get(item.classe);
      if (classe) {
        const valor = item.valor || classe.valor;
        info.appendChild(el("div", "ccm-consulta-detalhe", classe.nome + " · " + valor));
      }
      const btn = el("button", "ccm-btn ccm-item-npc-btn", "⚡ Gerar");
      btn.type = "button";
      btn.setAttribute("aria-label", "Gerar NPC " + (item.nome || ""));
      btn.addEventListener("click", () => gerarPorProfissao(item.nome || ""));

      card.appendChild(info);
      card.appendChild(btn);
      lista.appendChild(card);
    });
    conteudoConsulta.appendChild(lista);

    if (tabela.nota) {
      conteudoConsulta.appendChild(el("p", "ccm-consulta-nota", tabela.nota));
    }
  }

  function renderizarTabela4Colunas(tabela, rotuloTotal, filtro) {
    const colunas = tabela.colunas || {};
    const chaves = Object.keys(colunas).sort((a, b) => Number(a) - Number(b));
    let totalItens = 0;
    let totalFiltrados = 0;

    const grade = el("div", "ccm-colunas-grid");
    chaves.forEach((colKey) => {
      const listaItens = Array.isArray(colunas[colKey]) ? colunas[colKey] : [];
      totalItens += listaItens.length;

      const visiveis = [];
      listaItens.forEach((texto, idx) => {
        if (!filtro || normalizarBusca(texto).includes(filtro)) {
          visiveis.push({ num: idx + 1, texto });
        }
      });

      if (!visiveis.length) return;
      totalFiltrados += visiveis.length;

      const card = el("section", "ccm-coluna-card");
      card.appendChild(el("h3", "ccm-coluna-titulo", "Coluna " + colKey));
      const ol = el("ol", "ccm-coluna-lista");
      visiveis.forEach((entry) => {
        const li = el("li", "ccm-coluna-item");
        li.value = entry.num;
        li.textContent = entry.texto;
        ol.appendChild(li);
      });
      card.appendChild(ol);
      grade.appendChild(card);
    });

    metaConsulta.textContent =
      "Exibindo " + totalFiltrados + " de " + totalItens + " " + rotuloTotal;

    const cabNota = [];
    if (tabela.dado_coluna && tabela.dado_linha) {
      cabNota.push("Rolagem: " + tabela.dado_coluna + " (coluna) + " + tabela.dado_linha + " (linha).");
    }
    if (tabela.regra_20) {
      cabNota.push("No 20: " + tabela.regra_20 + ".");
    }
    if (cabNota.length) {
      conteudoConsulta.appendChild(el("p", "ccm-consulta-nota", cabNota.join(" ")));
    }

    if (!totalFiltrados) {
      conteudoConsulta.appendChild(
        el("p", "ccm-resultado-carregando", "Nenhum item encontrado para essa busca.")
      );
      return;
    }

    conteudoConsulta.appendChild(grade);

    if (tabela.observacao) {
      conteudoConsulta.appendChild(el("p", "ccm-consulta-nota", tabela.observacao));
    }
  }

  function renderizarConsulta() {
    if (!conteudoConsulta || !metaConsulta) return;
    limpar(conteudoConsulta);
    if (!catalogo) return;

    const filtro = normalizarBusca(termoBusca);
    if (subabaConsulta === "profissoes") {
      renderizarProfissoes(filtro);
    } else if (subabaConsulta === "fisico") {
      renderizarTabela4Colunas(catalogo.caracteristicas_fisicas, "características físicas", filtro);
    } else {
      renderizarTabela4Colunas(catalogo.personalidades, "personalidades", filtro);
    }
  }

  async function carregarCatalogo() {
    if (!conteudoConsulta || !metaConsulta) return;
    carregandoCatalogo = true;
    metaConsulta.textContent = "Carregando tabelas...";
    limpar(conteudoConsulta);
    conteudoConsulta.appendChild(el("p", "ccm-resultado-carregando", "Carregando lista de NPCs..."));

    try {
      const dados = await CCMestre.buscarJson(URL_CATALOGO);
      catalogo = dados;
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
    nav.setAttribute("aria-label", "Modo do Gerador de NPCs");

    const defs = [
      { id: "gerar", rotulo: "🎲 Gerar NPC" },
      { id: "consulta", rotulo: "📜 Consultar Tabelas" },
    ];
    botoesAba = defs.map((d) => {
      const b = el("button", "ccm-tab", d.rotulo);
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("data-ccm-npc-aba", d.id);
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
    form.setAttribute("aria-label", "Configurações do Gerador de NPCs");

    const campoGenero = el("div", "ccm-campo");
    campoGenero.appendChild(el("span", "ccm-campo-rotulo", "Gênero do nome"));
    const grupoGenero = el("div", "ccm-chips");
    grupoGenero.setAttribute("role", "group");
    grupoGenero.setAttribute("aria-label", "Gênero do nome");
    botoesGenero = GENEROS.map((g) => {
      const b = el("button", "ccm-chip", g.rotulo);
      b.type = "button";
      b.addEventListener("click", () => {
        estado.genero = g.id;
        atualizarChips(botoesGenero, estado.genero);
        salvarEstado();
      });
      grupoGenero.appendChild(b);
      return { valor: g.id, botao: b };
    });
    atualizarChips(botoesGenero, estado.genero);
    campoGenero.appendChild(grupoGenero);
    form.appendChild(campoGenero);

    const campoClasse = el("div", "ccm-campo");
    campoClasse.appendChild(el("label", "ccm-campo-rotulo", "Classe de trabalhador"));
    selectClasse = el("select", "ccm-select");
    selectClasse.setAttribute("aria-label", "Classe de trabalhador");
    CLASSES.forEach((c) => {
      const opt = el("option", "", c.rotulo);
      opt.value = c.id;
      selectClasse.appendChild(opt);
    });
    selectClasse.value = estado.classe;
    selectClasse.addEventListener("change", () => {
      estado.classe = selectClasse.value || "aleatorio";
      profissaoFixa = "";
      atualizarBarraProfissao();
      salvarEstado();
    });
    campoClasse.appendChild(selectClasse);
    form.appendChild(campoClasse);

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

    const labelAlcunha = el("label", "ccm-check");
    checkAlcunha = el("input", "ccm-check-input");
    checkAlcunha.type = "checkbox";
    checkAlcunha.checked = estado.incluir_alcunha;
    checkAlcunha.addEventListener("change", () => {
      estado.incluir_alcunha = Boolean(checkAlcunha.checked);
      salvarEstado();
    });
    labelAlcunha.appendChild(checkAlcunha);
    labelAlcunha.appendChild(el("span", "", "Incluir alcunha no nome"));
    form.appendChild(labelAlcunha);

    barraProfissao = el("div", "ccm-filtro-ativo");
    barraProfissao.hidden = true;
    textoProfissao = el("span", "ccm-filtro-ativo-texto");
    const btnLimparProf = el("button", "ccm-btn ccm-filtro-ativo-btn", "✕ Qualquer profissão");
    btnLimparProf.type = "button";
    btnLimparProf.addEventListener("click", () => {
      profissaoFixa = "";
      atualizarBarraProfissao();
    });
    barraProfissao.appendChild(textoProfissao);
    barraProfissao.appendChild(btnLimparProf);
    form.appendChild(barraProfissao);

    const btnGerar = el("button", "ccm-btn ccm-btn--primario ccm-btn--gerar", "🎲 Gerar NPC");
    btnGerar.type = "button";
    btnGerar.setAttribute("data-ccm-npc-gerar", "1");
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
    topo.setAttribute("aria-label", "Filtros de consulta de NPCs");

    const grupoSub = el("div", "ccm-chips");
    grupoSub.setAttribute("role", "group");
    grupoSub.setAttribute("aria-label", "Tabela de consulta");
    botoesSubaba = SUBABAS_CONSULTA.map((s) => {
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
    const rotuloBusca = el("label", "ccm-campo-rotulo", "Buscar na tabela");
    inputBusca = el("input", "ccm-busca-input");
    inputBusca.type = "search";
    inputBusca.placeholder = "Filtrar profissão, classe ou característica...";
    inputBusca.addEventListener("input", () => {
      termoBusca = inputBusca.value || "";
      renderizarConsulta();
    });
    campoBusca.appendChild(rotuloBusca);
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
