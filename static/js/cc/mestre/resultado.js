/* Área do Mestre (Castle Keeper) — C&C
 * Renderizador ÚNICO do contrato de resultado (Passo 2 da fundação).
 *
 * Todo gerador devolve { versao_contrato, ferramenta, resultados: [ {titulo, subtitulo, blocos,
 * texto_copiavel, parametros} ] } (ver motor/motor_cc/mestre/contrato.py). Este módulo desenha
 * qualquer resultado e implementa, uma única vez, as ações Copiar, Sortear outro e Salvar.
 *
 * Segurança: todo texto vindo do backend entra via textContent (nunca HTML interpretado).
 *
 * Uso típico numa ferramenta:
 *   CCMestre.resultado.executar(alvo, "nomes", { genero: "feminino" }, {
 *     aoSalvar: (r) => CCMestre.armazenamento.salvar(r),   // Passo 4
 *   });
 */
(() => {
  "use strict";

  const CCMestre = window.CCMestre;
  if (!CCMestre || typeof CCMestre.definirModulo !== "function") return;

  const TIPOS_BLOCO = ["texto", "lista"];

  const ui = CCMestre.ui || {};

  function el(tag, classe, texto) {
    if (typeof ui.el === "function") return ui.el(tag, classe, texto);
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto !== undefined && texto !== null) no.textContent = String(texto);
    return no;
  }

  function limpar(container) {
    if (typeof ui.limpar === "function") return ui.limpar(container);
    while (container && container.firstChild) container.removeChild(container.firstChild);
  }

  function txt(valor) {
    return valor === undefined || valor === null ? "" : String(valor).trim();
  }

  /** Normaliza um resultado do backend; retorna null se estiver fora do contrato. */
  function normalizar(r) {
    if (!r || typeof r !== "object" || r.versao_contrato !== CCMestre.VERSAO_CONTRATO) return null;
    const titulo = txt(r.titulo);
    if (!titulo) return null;
    const blocos = (Array.isArray(r.blocos) ? r.blocos : [])
      .map((b) => {
        if (!b || typeof b !== "object") return null;
        const tipo = TIPOS_BLOCO.includes(b.tipo) ? b.tipo : Array.isArray(b.valor) ? "lista" : "texto";
        const valor = tipo === "lista"
          ? (Array.isArray(b.valor) ? b.valor : [b.valor]).map(txt).filter(Boolean)
          : txt(b.valor);
        const rotulo = txt(b.rotulo);
        return rotulo ? { rotulo, valor, tipo } : null;
      })
      .filter(Boolean);
    const normal = {
      versao_contrato: r.versao_contrato,
      ferramenta: txt(r.ferramenta),
      titulo,
      subtitulo: txt(r.subtitulo),
      blocos,
      texto_copiavel: "",
      parametros: r.parametros && typeof r.parametros === "object" ? { ...r.parametros } : {},
    };
    normal.texto_copiavel = txt(r.texto_copiavel) || textoCopiavel(normal);
    return normal;
  }

  /** Mesmo formato de motor/motor_cc/mestre/contrato.py → gerar_texto_copiavel(). */
  function textoCopiavel(r) {
    const linhas = [r.subtitulo ? `${r.titulo} (${r.subtitulo})` : r.titulo];
    (r.blocos || []).forEach((b) => {
      const valor = Array.isArray(b.valor) ? b.valor.join("; ") : txt(b.valor);
      if (valor) linhas.push(`${b.rotulo}: ${valor}`);
    });
    return linhas.join("\n");
  }

  async function copiar(texto) {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(texto);
        return true;
      }
    } catch (_) {
      /* cai no fallback abaixo */
    }
    const area = el("textarea", "ccm-copia-oculta");
    area.value = texto;
    area.setAttribute("readonly", "");
    document.body.appendChild(area);
    area.select();
    let ok = false;
    try {
      ok = document.execCommand("copy");
    } catch (_) {
      ok = false;
    }
    document.body.removeChild(area);
    return ok;
  }

  let temporizadorAviso = null;
  function avisar(mensagem) {
    let aviso = document.getElementById("ccm-aviso");
    if (!aviso) {
      aviso = el("div", "ccm-aviso");
      aviso.id = "ccm-aviso";
      aviso.setAttribute("role", "status");
      aviso.setAttribute("aria-live", "polite");
      document.body.appendChild(aviso);
    }
    aviso.textContent = mensagem;
    aviso.classList.add("ccm-aviso--visivel");
    clearTimeout(temporizadorAviso);
    temporizadorAviso = setTimeout(() => aviso.classList.remove("ccm-aviso--visivel"), 1800);
  }

  function botao(rotulo, classe, aoClicar) {
    const b = el("button", `ccm-btn ${classe || ""}`.trim(), rotulo);
    b.type = "button";
    b.addEventListener("click", aoClicar);
    return b;
  }

  function criarCartao(r, opcoes) {
    const cartao = el("article", "ccm-resultado");
    cartao.dataset.ccmFerramenta = r.ferramenta;

    const cab = el("header", "ccm-resultado-cab");
    cab.appendChild(el("h3", "ccm-resultado-titulo", r.titulo));
    if (r.subtitulo) cab.appendChild(el("p", "ccm-resultado-sub", r.subtitulo));
    cartao.appendChild(cab);

    let listaBlocos = null;
    if (r.blocos.length) {
      listaBlocos = el("dl", "ccm-resultado-blocos");
      r.blocos.forEach((b) => {
        const linha = el("div", "ccm-bloco");
        linha.dataset.ccmBlocoRotulo = b.rotulo;
        linha.appendChild(el("dt", "ccm-bloco-rotulo", b.rotulo));
        const dd = el("dd", "ccm-bloco-valor");
        if (b.tipo === "lista") {
          const ul = el("ul", "ccm-bloco-lista");
          b.valor.forEach((item) => ul.appendChild(el("li", null, item)));
          dd.appendChild(ul);
        } else {
          dd.textContent = b.valor;
        }
        linha.appendChild(dd);
        listaBlocos.appendChild(linha);
      });
      cartao.appendChild(listaBlocos);
    }

    const acoes = el("div", "ccm-resultado-acoes");

    function definirBloco(rotulo, valor) {
      const rotuloNorm = txt(rotulo);
      const valorNorm = txt(valor);
      if (!rotuloNorm || !valorNorm) return;

      const existente = r.blocos.find((b) => b.rotulo === rotuloNorm);
      if (existente) {
        existente.tipo = "texto";
        existente.valor = valorNorm;
      } else {
        r.blocos.push({ rotulo: rotuloNorm, valor: valorNorm, tipo: "texto" });
      }
      r.texto_copiavel = textoCopiavel(r);

      if (!listaBlocos) {
        listaBlocos = el("dl", "ccm-resultado-blocos");
        cartao.insertBefore(listaBlocos, acoes);
      }

      const linhas = listaBlocos.querySelectorAll(".ccm-bloco");
      let linhaAlvo = null;
      for (let i = 0; i < linhas.length; i += 1) {
        if (linhas[i].dataset.ccmBlocoRotulo === rotuloNorm) {
          linhaAlvo = linhas[i];
          break;
        }
      }
      if (linhaAlvo) {
        const ddExistente = linhaAlvo.querySelector(".ccm-bloco-valor");
        if (ddExistente) ddExistente.textContent = valorNorm;
      } else {
        const linha = el("div", "ccm-bloco");
        linha.dataset.ccmBlocoRotulo = rotuloNorm;
        linha.appendChild(el("dt", "ccm-bloco-rotulo", rotuloNorm));
        linha.appendChild(el("dd", "ccm-bloco-valor", valorNorm));
        listaBlocos.appendChild(linha);
      }
    }

    acoes.appendChild(
      botao("📋 Copiar", "", async () => {
        avisar((await copiar(r.texto_copiavel)) ? "Copiado!" : "Não foi possível copiar.");
      })
    );
    const aoSalvar =
      opcoes.aoSalvar === false
        ? null
        : typeof opcoes.aoSalvar === "function"
          ? opcoes.aoSalvar
          : CCMestre.armazenamento && typeof CCMestre.armazenamento.salvar === "function"
            ? (item) => Boolean(CCMestre.armazenamento.salvar(item))
            : null;
    if (aoSalvar) {
      acoes.appendChild(
        botao("☆ Salvar", "", async (ev) => {
          const alvo = ev.currentTarget; // capturado antes do await (currentTarget zera depois)
          const ok = await aoSalvar(r);
          if (ok !== false) {
            alvo.textContent = "★ Salvo";
            alvo.disabled = true;
            avisar("Salvo!");
          }
        })
      );
    }
    if (Array.isArray(opcoes.acoesExtras)) {
      opcoes.acoesExtras.forEach((item) => {
        if (!item || typeof item.aoClicar !== "function") return;
        acoes.appendChild(
          botao(item.rotulo || "", item.classe || "", (ev) =>
            item.aoClicar(r, { definirBloco, avisar, botao: ev.currentTarget }, ev)
          )
        );
      });
    }
    cartao.appendChild(acoes);
    return cartao;
  }

  /**
   * Desenha 1..N resultados no container.
   * opcoes.aoSortear(parametros) → mostra o botão grande "🎲 Sortear outro".
   * opcoes.aoSalvar              → usa CCMestre.armazenamento.salvar por padrão; passe função
   *                                customizada ou `false` para ocultar "☆ Salvar".
   */
  function renderizar(container, resultados, opcoes = {}) {
    if (!container) return [];
    limpar(container);
    const lista = (Array.isArray(resultados) ? resultados : [resultados]).map(normalizar).filter(Boolean);
    if (!lista.length) {
      renderizarErro(container, "Nenhum resultado válido para exibir.");
      return [];
    }
    const grupo = el("div", "ccm-resultados");
    lista.forEach((r) => grupo.appendChild(criarCartao(r, opcoes)));
    container.appendChild(grupo);
    if (typeof opcoes.aoSortear === "function") {
      container.appendChild(
        botao(opcoes.rotuloSortear || "🎲 Sortear outro", "ccm-btn--primario ccm-btn--sortear", () =>
          opcoes.aoSortear({ ...lista[0].parametros })
        )
      );
    }
    return lista;
  }

  function renderizarErro(container, mensagem) {
    if (!container) return;
    limpar(container);
    const caixa = el("p", "ccm-resultado-erro", mensagem || "Algo deu errado.");
    caixa.setAttribute("role", "alert");
    container.appendChild(caixa);
  }

  function renderizarCarregando(container) {
    if (!container) return;
    limpar(container);
    const caixa = el("p", "ccm-resultado-carregando", "Rolando os dados…");
    caixa.setAttribute("aria-busy", "true");
    container.appendChild(caixa);
  }

  /** Fluxo completo: carregando → POST → render, com "Sortear outro" reenviando os mesmos parâmetros. */
  async function executar(container, ferramenta, parametros = {}, opcoes = {}) {
    renderizarCarregando(container);
    try {
      const resposta = await CCMestre.gerar(ferramenta, parametros);
      return renderizar(container, resposta.resultados, {
        ...opcoes,
        aoSortear: (params) => executar(container, ferramenta, params, opcoes),
      });
    } catch (erro) {
      renderizarErro(container, erro && erro.message);
      return [];
    }
  }

  CCMestre.definirModulo("resultado", {
    normalizar,
    textoCopiavel,
    copiar,
    avisar,
    renderizar,
    renderizarErro,
    renderizarCarregando,
    executar,
  });
})();
