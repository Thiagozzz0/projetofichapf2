/* Área do Mestre (Castle Keeper) — C&C
 * Ferramenta: Gerador Rápido de Nomes (#nomes) — Masculino, Feminino e Alcunha.
 *
 * - Constrói os controles via DOM (zero HTML interpretado).
 * - 1 toque em Masculino, Feminino ou Alcunha já sorteia imediatamente.
 * - Persiste a quantidade preferida em CCMestre.armazenamento (`cc_mestre_v1`).
 * - Usa CCMestre.resultado.executar(saida, "nomes", params), herdando
 *   Copiar, Sortear outro e Salvar do renderizador único.
 */
(() => {
  "use strict";

  const CCMestre = window.CCMestre;
  if (!CCMestre || typeof CCMestre.registrarFerramenta !== "function") return;

  const ID = "nomes";

  const TIPOS_PADRAO = [
    { id: "masculino", rotulo: "Masculino" },
    { id: "feminino", rotulo: "Feminino" },
    { id: "alcunha", rotulo: "Alcunha" },
  ];

  const QUANTIDADES = [1, 3, 5];

  const ESTADO_PADRAO = {
    tipo: "masculino",
    quantidade: 1,
  };

  let montado = false;
  let estado = { ...ESTADO_PADRAO };
  let botoesQtd = [];
  let botoesTipo = [];
  let containerSaida = null;

  function el(tag, classe, texto) {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto !== undefined && texto !== null) no.textContent = String(texto);
    return no;
  }

  function lerEstadoSalvo() {
    if (CCMestre.armazenamento && typeof CCMestre.armazenamento.lerEstado === "function") {
      const salvo = CCMestre.armazenamento.lerEstado(ID, null);
      if (salvo && typeof salvo === "object") {
        const tipoValido = TIPOS_PADRAO.some((t) => t.id === salvo.tipo)
          ? salvo.tipo
          : ESTADO_PADRAO.tipo;
        const qtdValida = QUANTIDADES.includes(Number(salvo.quantidade))
          ? Number(salvo.quantidade)
          : ESTADO_PADRAO.quantidade;
        return { tipo: tipoValido, quantidade: qtdValida };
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

  function atualizarBotoesTipo() {
    botoesTipo.forEach((item) => {
      const ativo = item.valor === estado.tipo;
      item.botao.setAttribute("aria-pressed", ativo ? "true" : "false");
      item.botao.classList.toggle("ccm-btn--primario", ativo);
    });
  }

  function gerar(tipoOpcional) {
    if (tipoOpcional && TIPOS_PADRAO.some((t) => t.id === tipoOpcional)) {
      estado.tipo = tipoOpcional;
      atualizarBotoesTipo();
    }
    if (!containerSaida || !CCMestre.resultado) return Promise.resolve([]);
    salvarEstado();
    return CCMestre.resultado.executar(containerSaida, ID, {
      tipo: estado.tipo,
      quantidade: estado.quantidade,
    });
  }

  function montar(corpo) {
    if (!corpo || montado) return;
    montado = true;
    estado = lerEstadoSalvo();

    const painel = el("div", "ccm-form");
    painel.setAttribute("aria-label", "Gerador Rápido de Nomes");

    const campoTipos = el("div", "ccm-campo");
    campoTipos.appendChild(el("span", "ccm-campo-rotulo", "Sortear agora"));
    const grade = el("div", "ccm-acoes-rapidas");
    grade.setAttribute("role", "group");
    grade.setAttribute("aria-label", "Tipo de sorteio");

    botoesTipo = TIPOS_PADRAO.map((t) => {
      const b = el("button", "ccm-btn ccm-btn--gerar", t.rotulo);
      b.type = "button";
      b.setAttribute("data-ccm-nome-tipo", t.id);
      b.addEventListener("click", () => gerar(t.id));
      grade.appendChild(b);
      return { valor: t.id, botao: b };
    });
    atualizarBotoesTipo();
    campoTipos.appendChild(grade);
    painel.appendChild(campoTipos);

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
    painel.appendChild(campoQtd);

    containerSaida = el("div", "ccm-ferramenta-saida");
    containerSaida.setAttribute("aria-live", "polite");

    corpo.appendChild(painel);
    corpo.appendChild(containerSaida);
  }

  CCMestre.registrarFerramenta(ID, {
    aoAbrir(_tela, corpo) {
      montar(corpo);
    },
    gerar,
  });
})();
