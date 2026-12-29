/* Área do Mestre (Castle Keeper) — C&C
 * Ferramenta: Salvos (#salvos) — Favoritos da Sessão & Notas Rápidas.
 *
 * - Lê e gerencia tudo que foi salvo em CCMestre.armazenamento (`cc_mestre_v1`).
 * - Constrói todo o DOM via createElement + textContent (zero HTML interpretado).
 * - Mobile-first: 2 abas limpas (Favoritos / Notas da Sessão), busca 16px,
 *   chips dinâmicos por ferramenta, confirmação em 2 toques para limpar
 *   e alvos de toque >= 44px.
 */
(() => {
  "use strict";

  const CCMestre = window.CCMestre;
  if (!CCMestre || typeof CCMestre.registrarFerramenta !== "function") return;

  const ID = "salvos";
  const CHAVE_NOTAS = "salvos_notas";

  const ROTULOS_FERRAMENTA = {
    nomes: "Nomes",
    npcs_civis: "NPCs",
    ambientes: "Ambientes",
    lugares: "Estalagem",
    masmorra: "Masmorra",
    escudo: "Dados",
    rumores_loot: "Rumores & Loot",
    lacaios: "Lacaios",
    combate: "Combate",
    oraculo: "Reação, Moral e Oráculo",
  };

  let montado = false;
  let abaAtiva = "favoritos";
  let filtroFerramenta = "todos";
  let termoBusca = "";
  let confirmarLimparTimer = null;
  let confirmandoLimpar = false;
  let confirmandoLimparNotas = false;
  let confirmarLimparNotasTimer = null;

  let botoesAba = [];
  let painelFavoritos = null;
  let painelNotas = null;
  let grupoFiltros = null;
  let inputBusca = null;
  let metaSalvos = null;
  let btnCopiarTodos = null;
  let btnLimpar = null;
  let listaSalvos = null;
  let areaNotas = null;
  let statusNotas = null;
  let btnLimparNotas = null;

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

  function rotuloFerramenta(fid) {
    return ROTULOS_FERRAMENTA[fid] || fid || "Salvo";
  }

  function formatarData(iso) {
    if (!iso) return "";
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return "";
    const pad = (n) => String(n).padStart(2, "0");
    return pad(d.getDate()) + "/" + pad(d.getMonth() + 1) + " " + pad(d.getHours()) + ":" + pad(d.getMinutes());
  }

  async function copiarTexto(texto, mensagemOk) {
    let ok = false;
    if (CCMestre.resultado && typeof CCMestre.resultado.copiar === "function") {
      ok = await CCMestre.resultado.copiar(texto);
    }
    if (CCMestre.resultado && typeof CCMestre.resultado.avisar === "function") {
      CCMestre.resultado.avisar(ok ? mensagemOk : "Não foi possível copiar.");
    }
    return ok;
  }

  function resetarConfirmacaoLimpar() {
    confirmandoLimpar = false;
    if (confirmarLimparTimer) {
      clearTimeout(confirmarLimparTimer);
      confirmarLimparTimer = null;
    }
    if (btnLimpar) {
      btnLimpar.textContent =
        filtroFerramenta === "todos" ? "🗑️ Limpar tudo" : "🗑️ Limpar filtro";
    }
  }

  function resetarConfirmacaoNotas() {
    confirmandoLimparNotas = false;
    if (confirmarLimparNotasTimer) {
      clearTimeout(confirmarLimparNotasTimer);
      confirmarLimparNotasTimer = null;
    }
    if (btnLimparNotas) btnLimparNotas.textContent = "🗑️ Limpar notas";
  }

  function obterTodosSalvos() {
    if (!CCMestre.armazenamento || typeof CCMestre.armazenamento.listarSalvos !== "function") {
      return [];
    }
    return CCMestre.armazenamento.listarSalvos();
  }

  function obterFiltrados(todos) {
    const porFerramenta =
      filtroFerramenta === "todos"
        ? todos
        : todos.filter((item) => item.resultado && item.resultado.ferramenta === filtroFerramenta);

    const filtro = normalizarBusca(termoBusca);
    if (!filtro) return porFerramenta;

    return porFerramenta.filter((item) => {
      const r = item.resultado || {};
      const alvo = normalizarBusca(
        (r.titulo || "") + " " + (r.subtitulo || "") + " " + (r.texto_copiavel || "")
      );
      return alvo.includes(filtro);
    });
  }

  function renderizarFiltros(todos) {
    if (!grupoFiltros) return;
    limpar(grupoFiltros);

    const contagens = new Map();
    todos.forEach((item) => {
      const fid = (item.resultado && item.resultado.ferramenta) || "";
      if (!fid) return;
      contagens.set(fid, (contagens.get(fid) || 0) + 1);
    });

    if (filtroFerramenta !== "todos" && !contagens.has(filtroFerramenta)) {
      filtroFerramenta = "todos";
    }

    const opcoes = [{ id: "todos", rotulo: "Todos (" + todos.length + ")" }];
    contagens.forEach((qtd, fid) => {
      opcoes.push({ id: fid, rotulo: rotuloFerramenta(fid) + " (" + qtd + ")" });
    });

    opcoes.forEach((op) => {
      const b = el("button", "ccm-chip", op.rotulo);
      b.type = "button";
      const ativo = op.id === filtroFerramenta;
      b.setAttribute("aria-pressed", ativo ? "true" : "false");
      b.classList.toggle("ccm-chip--ativo", ativo);
      b.addEventListener("click", () => {
        filtroFerramenta = op.id;
        resetarConfirmacaoLimpar();
        renderizarFavoritos();
      });
      grupoFiltros.appendChild(b);
    });
  }

  function criarCardSalvo(item) {
    const r = item.resultado || {};
    const card = el("article", "ccm-resultado");

    const meta = el("div", "ccm-salvo-meta");
    meta.appendChild(el("span", "ccm-faixa-badge", rotuloFerramenta(r.ferramenta)));
    const dataTxt = formatarData(item.salvo_em);
    if (dataTxt) meta.appendChild(el("span", "ccm-salvo-data", dataTxt));
    card.appendChild(meta);

    const cab = el("header", "ccm-resultado-cab");
    cab.appendChild(el("h3", "ccm-resultado-titulo", r.titulo || ""));
    if (r.subtitulo) cab.appendChild(el("p", "ccm-resultado-sub", r.subtitulo));
    card.appendChild(cab);

    const blocos = Array.isArray(r.blocos) ? r.blocos : [];
    if (blocos.length) {
      const dl = el("dl", "ccm-resultado-blocos");
      blocos.forEach((b) => {
        const linha = el("div", "ccm-bloco");
        linha.appendChild(el("dt", "ccm-bloco-rotulo", b.rotulo || ""));
        const dd = el("dd", "ccm-bloco-valor");
        if (b.tipo === "lista" && Array.isArray(b.valor)) {
          const ul = el("ul", "ccm-bloco-lista");
          b.valor.forEach((v) => ul.appendChild(el("li", "", v)));
          dd.appendChild(ul);
        } else {
          dd.textContent = String(b.valor ?? "");
        }
        linha.appendChild(dd);
        dl.appendChild(linha);
      });
      card.appendChild(dl);
    }

    const acoes = el("div", "ccm-resultado-acoes");
    const btnCopiar = el("button", "ccm-btn", "📋 Copiar");
    btnCopiar.type = "button";
    btnCopiar.addEventListener("click", () => {
      copiarTexto(r.texto_copiavel || r.titulo || "", "Copiado!");
    });

    const btnRemover = el("button", "ccm-btn", "🗑️ Remover");
    btnRemover.type = "button";
    btnRemover.addEventListener("click", () => {
      if (CCMestre.armazenamento && typeof CCMestre.armazenamento.removerSalvo === "function") {
        CCMestre.armazenamento.removerSalvo(item.id);
      }
      resetarConfirmacaoLimpar();
      renderizarFavoritos();
    });

    acoes.appendChild(btnCopiar);
    acoes.appendChild(btnRemover);
    card.appendChild(acoes);
    return card;
  }

  function renderizarFavoritos() {
    if (!listaSalvos) return;
    const todos = obterTodosSalvos();
    renderizarFiltros(todos);
    const filtrados = obterFiltrados(todos);

    if (metaSalvos) {
      metaSalvos.textContent = todos.length
        ? "Exibindo " + filtrados.length + " de " + todos.length + " favoritos"
        : "Nenhum favorito salvo ainda";
    }
    if (btnCopiarTodos) btnCopiarTodos.disabled = filtrados.length === 0;
    if (btnLimpar) btnLimpar.disabled = filtrados.length === 0;

    limpar(listaSalvos);
    if (!todos.length) {
      listaSalvos.appendChild(
        el(
          "p",
          "ccm-resultado-carregando",
          "Use o botão ☆ Salvar nos geradores (Nomes, NPCs, Ambientes, Estalagem, Masmorra ou Dados) para guardar itens aqui."
        )
      );
      return;
    }
    if (!filtrados.length) {
      listaSalvos.appendChild(
        el("p", "ccm-resultado-carregando", "Nenhum favorito encontrado para esse filtro.")
      );
      return;
    }

    filtrados.forEach((item) => listaSalvos.appendChild(criarCardSalvo(item)));
  }

  function alternarAba(aba) {
    abaAtiva = aba === "notas" ? "notas" : "favoritos";
    botoesAba.forEach((item) => {
      const ativa = item.id === abaAtiva;
      item.botao.setAttribute("aria-selected", ativa ? "true" : "false");
      item.botao.classList.toggle("ccm-tab--ativa", ativa);
    });
    if (painelFavoritos) painelFavoritos.hidden = abaAtiva !== "favoritos";
    if (painelNotas) painelNotas.hidden = abaAtiva !== "notas";
    if (abaAtiva === "favoritos") renderizarFavoritos();
  }

  function montarAbas(corpo) {
    const nav = el("div", "ccm-tabs");
    nav.setAttribute("role", "tablist");
    nav.setAttribute("aria-label", "Abas de Salvos");

    [
      { id: "favoritos", rotulo: "⭐ Favoritos" },
      { id: "notas", rotulo: "📝 Notas da Sessão" },
    ].forEach((d) => {
      const b = el("button", "ccm-tab", d.rotulo);
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("data-ccm-salvos-aba", d.id);
      b.addEventListener("click", () => alternarAba(d.id));
      nav.appendChild(b);
      botoesAba.push({ id: d.id, botao: b });
    });
    corpo.appendChild(nav);
  }

  function montarPainelFavoritos(corpo) {
    painelFavoritos = el("div", "ccm-painel-aba");
    painelFavoritos.setAttribute("role", "tabpanel");

    const topo = el("div", "ccm-form");
    grupoFiltros = el("div", "ccm-chips");
    grupoFiltros.setAttribute("role", "group");
    grupoFiltros.setAttribute("aria-label", "Filtrar favoritos por ferramenta");
    topo.appendChild(grupoFiltros);

    const campoBusca = el("div", "ccm-campo");
    campoBusca.appendChild(el("label", "ccm-campo-rotulo", "Buscar nos favoritos"));
    inputBusca = el("input", "ccm-busca-input");
    inputBusca.type = "search";
    inputBusca.placeholder = "Filtrar por nome, detalhe ou texto...";
    inputBusca.addEventListener("input", () => {
      termoBusca = inputBusca.value || "";
      renderizarFavoritos();
    });
    campoBusca.appendChild(inputBusca);
    topo.appendChild(campoBusca);

    const barra = el("div", "ccm-salvos-barra");
    metaSalvos = el("p", "ccm-consulta-meta");
    metaSalvos.setAttribute("aria-live", "polite");
    barra.appendChild(metaSalvos);

    const acoesLote = el("div", "ccm-salvos-acoes");
    btnCopiarTodos = el("button", "ccm-btn ccm-item-npc-btn", "📋 Copiar todos");
    btnCopiarTodos.type = "button";
    btnCopiarTodos.addEventListener("click", () => {
      const filtrados = obterFiltrados(obterTodosSalvos());
      if (!filtrados.length) return;
      const texto = filtrados
        .map((item) => (item.resultado && item.resultado.texto_copiavel) || "")
        .filter(Boolean)
        .join("\n\n---\n\n");
      copiarTexto(texto, "Todos os exibidos copiados!");
    });

    btnLimpar = el("button", "ccm-btn ccm-item-npc-btn", "🗑️ Limpar tudo");
    btnLimpar.type = "button";
    btnLimpar.addEventListener("click", () => {
      if (!confirmandoLimpar) {
        confirmandoLimpar = true;
        btnLimpar.textContent = "Confirmar?";
        confirmarLimparTimer = setTimeout(resetarConfirmacaoLimpar, 3000);
        return;
      }
      if (CCMestre.armazenamento && typeof CCMestre.armazenamento.limparSalvos === "function") {
        if (filtroFerramenta === "todos") {
          CCMestre.armazenamento.limparSalvos();
        } else {
          CCMestre.armazenamento.limparSalvos(filtroFerramenta);
        }
      }
      resetarConfirmacaoLimpar();
      renderizarFavoritos();
    });

    acoesLote.appendChild(btnCopiarTodos);
    acoesLote.appendChild(btnLimpar);
    barra.appendChild(acoesLote);
    topo.appendChild(barra);

    listaSalvos = el("div", "ccm-resultados");
    listaSalvos.setAttribute("aria-live", "polite");

    painelFavoritos.appendChild(topo);
    painelFavoritos.appendChild(listaSalvos);
    corpo.appendChild(painelFavoritos);
  }

  function montarPainelNotas(corpo) {
    painelNotas = el("div", "ccm-painel-aba");
    painelNotas.setAttribute("role", "tabpanel");
    painelNotas.hidden = true;

    const form = el("div", "ccm-form");
    form.appendChild(el("label", "ccm-campo-rotulo", "Anotações rápidas da sessão"));

    areaNotas = el("textarea", "ccm-notas-area");
    areaNotas.rows = 10;
    areaNotas.placeholder = "Anote pistas, nomes, PV ou decisões da mesa...";
    if (CCMestre.armazenamento && typeof CCMestre.armazenamento.lerEstado === "function") {
      areaNotas.value = String(CCMestre.armazenamento.lerEstado(CHAVE_NOTAS, "") || "");
    }
    areaNotas.addEventListener("input", () => {
      if (CCMestre.armazenamento && typeof CCMestre.armazenamento.gravarEstado === "function") {
        CCMestre.armazenamento.gravarEstado(CHAVE_NOTAS, areaNotas.value);
      }
      if (statusNotas) statusNotas.textContent = "Salvo automaticamente neste aparelho";
    });
    form.appendChild(areaNotas);

    statusNotas = el("p", "ccm-consulta-meta", "Salvo automaticamente neste aparelho");
    form.appendChild(statusNotas);

    const acoes = el("div", "ccm-salvos-acoes");
    const btnCopiarNotas = el("button", "ccm-btn", "📋 Copiar notas");
    btnCopiarNotas.type = "button";
    btnCopiarNotas.addEventListener("click", () => {
      copiarTexto(areaNotas.value || "", "Notas copiadas!");
    });

    btnLimparNotas = el("button", "ccm-btn", "🗑️ Limpar notas");
    btnLimparNotas.type = "button";
    btnLimparNotas.addEventListener("click", () => {
      if (!confirmandoLimparNotas) {
        confirmandoLimparNotas = true;
        btnLimparNotas.textContent = "Confirmar?";
        confirmarLimparNotasTimer = setTimeout(resetarConfirmacaoNotas, 3000);
        return;
      }
      areaNotas.value = "";
      if (CCMestre.armazenamento && typeof CCMestre.armazenamento.gravarEstado === "function") {
        CCMestre.armazenamento.gravarEstado(CHAVE_NOTAS, "");
      }
      resetarConfirmacaoNotas();
      if (statusNotas) statusNotas.textContent = "Notas limpas";
    });

    acoes.appendChild(btnCopiarNotas);
    acoes.appendChild(btnLimparNotas);
    form.appendChild(acoes);

    painelNotas.appendChild(form);
    corpo.appendChild(painelNotas);
  }

  function montar(corpo) {
    if (!corpo || montado) return;
    montado = true;

    montarAbas(corpo);
    montarPainelFavoritos(corpo);
    montarPainelNotas(corpo);
    alternarAba("favoritos");
  }

  CCMestre.registrarFerramenta(ID, {
    aoAbrir(_tela, corpo) {
      montar(corpo);
      if (abaAtiva === "favoritos") renderizarFavoritos();
    },
  });
})();
