/* Área do Mestre (Castle Keeper) — C&C
 * Armazenamento local versionado (`cc_mestre_v1`) da Área do Mestre (Passo 4).
 *
 * Esquema salvo em localStorage sob CHAVE:
 *   {
 *     versao: 1,
 *     salvos: [{ id: "salv_...", salvo_em: "ISO", resultado: { ... } }],
 *     estado: { "<ferramenta>": { ... } }
 *   }
 *
 * Resiliência:
 *  - Nunca lança exceção se localStorage estiver bloqueado, em modo privado ou cheio;
 *    nessas situações opera com fallback em memória.
 *  - JSON corrompido ou com versão incompatível é substituído por estrutura vazia válida.
 *  - Todos os objetos são clonados na entrada e na saída para evitar mutação por referência.
 */
(() => {
  "use strict";

  const CCMestre = window.CCMestre;
  if (!CCMestre || typeof CCMestre.definirModulo !== "function") return;

  const CHAVE = CCMestre.VERSAO_STORAGE || "cc_mestre_v1";
  const VERSAO_ESQUEMA = 1;
  const LIMITE_SALVOS = 200;
  const CHAVE_TESTE = "__ccm_teste_storage__";

  let memoria = estruturaVazia();
  let modoMemoria = false;

  function estruturaVazia() {
    return { versao: VERSAO_ESQUEMA, salvos: [], estado: {} };
  }

  function clonar(valor) {
    if (valor === undefined) return undefined;
    if (valor === null || typeof valor !== "object") return valor;
    try {
      return JSON.parse(JSON.stringify(valor));
    } catch (_) {
      return null;
    }
  }

  function obterStorage() {
    try {
      if (typeof window !== "undefined" && window.localStorage) {
        return window.localStorage;
      }
    } catch (_) {
      /* acesso bloqueado */
    }
    return null;
  }

  function disponivel() {
    const storage = obterStorage();
    if (!storage) return false;
    try {
      storage.setItem(CHAVE_TESTE, "1");
      storage.removeItem(CHAVE_TESTE);
      return true;
    } catch (_) {
      return false;
    }
  }

  function validarEstrutura(bruto) {
    if (!bruto || typeof bruto !== "object" || Array.isArray(bruto)) return estruturaVazia();
    if (bruto.versao !== VERSAO_ESQUEMA) return estruturaVazia();
    const salvos = Array.isArray(bruto.salvos)
      ? bruto.salvos.filter(
          (item) =>
            item &&
            typeof item === "object" &&
            typeof item.id === "string" &&
            item.resultado &&
            typeof item.resultado === "object"
        )
      : [];
    const estado =
      bruto.estado && typeof bruto.estado === "object" && !Array.isArray(bruto.estado)
        ? bruto.estado
        : {};
    return { versao: VERSAO_ESQUEMA, salvos, estado };
  }

  function ler() {
    const storage = obterStorage();
    if (storage && !modoMemoria) {
      try {
        const texto = storage.getItem(CHAVE);
        if (texto === null) {
          memoria = estruturaVazia();
          return clonar(memoria);
        }
        const parsed = JSON.parse(texto);
        const valido = validarEstrutura(parsed);
        memoria = clonar(valido) || estruturaVazia();
        return clonar(memoria);
      } catch (_) {
        /* JSON corrompido ou acesso negado: cai no fallback seguro */
      }
    }
    return clonar(validarEstrutura(memoria)) || estruturaVazia();
  }

  function gravar(dados) {
    const valido = validarEstrutura(dados);
    const copia = clonar(valido) || estruturaVazia();
    memoria = copia;
    const storage = obterStorage();
    if (!storage) {
      modoMemoria = true;
      return false;
    }
    try {
      storage.setItem(CHAVE, JSON.stringify(copia));
      modoMemoria = false;
      return true;
    } catch (_) {
      /* QuotaExceededError ou bloqueio: mantém em memória */
      modoMemoria = true;
      return false;
    }
  }

  function gerarId() {
    const parteTempo = Date.now().toString(36);
    const parteAleatoria = Math.random().toString(36).slice(2, 8);
    return `salv_${parteTempo}_${parteAleatoria}`;
  }

  function normalizarResultado(resultado) {
    if (!resultado || typeof resultado !== "object") return null;
    if (CCMestre.resultado && typeof CCMestre.resultado.normalizar === "function") {
      return CCMestre.resultado.normalizar(resultado);
    }
    if (resultado.versao_contrato !== CCMestre.VERSAO_CONTRATO) return null;
    const titulo = String(resultado.titulo || "").trim();
    if (!titulo) return null;
    return clonar({
      versao_contrato: resultado.versao_contrato,
      ferramenta: String(resultado.ferramenta || "").trim(),
      titulo,
      subtitulo: String(resultado.subtitulo || "").trim(),
      blocos: Array.isArray(resultado.blocos) ? resultado.blocos : [],
      texto_copiavel: String(resultado.texto_copiavel || titulo).trim(),
      parametros:
        resultado.parametros && typeof resultado.parametros === "object"
          ? resultado.parametros
          : {},
    });
  }

  function listarSalvos(ferramenta) {
    const dados = ler();
    const filtro = typeof ferramenta === "string" && ferramenta.trim() ? ferramenta.trim() : null;
    const lista = filtro
      ? dados.salvos.filter((item) => item.resultado && item.resultado.ferramenta === filtro)
      : dados.salvos;
    return clonar(lista) || [];
  }

  function salvar(resultado) {
    const normal = normalizarResultado(resultado);
    if (!normal) return null;

    const dados = ler();
    const chaveFerramenta = normal.ferramenta;
    const chaveTexto = normal.texto_copiavel;
    const idxExistente = dados.salvos.findIndex(
      (item) =>
        item.resultado &&
        item.resultado.ferramenta === chaveFerramenta &&
        item.resultado.texto_copiavel === chaveTexto
    );

    const id = idxExistente >= 0 ? dados.salvos[idxExistente].id : gerarId();
    if (idxExistente >= 0) {
      dados.salvos.splice(idxExistente, 1);
    }

    const registro = {
      id,
      salvo_em: new Date().toISOString(),
      resultado: normal,
    };

    dados.salvos.unshift(registro);
    if (dados.salvos.length > LIMITE_SALVOS) {
      dados.salvos = dados.salvos.slice(0, LIMITE_SALVOS);
    }

    gravar(dados);
    return clonar(registro);
  }

  function removerSalvo(id) {
    if (typeof id !== "string" || !id.trim()) return false;
    const dados = ler();
    const tamanhoAntes = dados.salvos.length;
    dados.salvos = dados.salvos.filter((item) => item.id !== id);
    if (dados.salvos.length === tamanhoAntes) return false;
    gravar(dados);
    return true;
  }

  function limparSalvos(ferramenta) {
    const dados = ler();
    const tamanhoAntes = dados.salvos.length;
    if (typeof ferramenta === "string" && ferramenta.trim()) {
      const alvo = ferramenta.trim();
      dados.salvos = dados.salvos.filter(
        (item) => !item.resultado || item.resultado.ferramenta !== alvo
      );
    } else {
      dados.salvos = [];
    }
    const removidos = tamanhoAntes - dados.salvos.length;
    if (removidos > 0) {
      gravar(dados);
    }
    return removidos;
  }

  function lerEstado(ferramenta, padrao = null) {
    if (typeof ferramenta !== "string" || !ferramenta.trim()) return clonar(padrao);
    const dados = ler();
    const chave = ferramenta.trim();
    if (!Object.prototype.hasOwnProperty.call(dados.estado, chave)) {
      return clonar(padrao);
    }
    const valor = clonar(dados.estado[chave]);
    return valor === undefined ? clonar(padrao) : valor;
  }

  function gravarEstado(ferramenta, valor) {
    if (typeof ferramenta !== "string" || !ferramenta.trim()) return false;
    const dados = ler();
    dados.estado[ferramenta.trim()] = clonar(valor);
    return gravar(dados);
  }

  function limparEstado(ferramenta) {
    const dados = ler();
    if (typeof ferramenta === "string" && ferramenta.trim()) {
      delete dados.estado[ferramenta.trim()];
    } else {
      dados.estado = {};
    }
    gravar(dados);
    return true;
  }

  function exportar() {
    return ler();
  }

  function limparTudo() {
    memoria = estruturaVazia();
    modoMemoria = false;
    const storage = obterStorage();
    if (storage) {
      try {
        storage.removeItem(CHAVE);
      } catch (_) {
        /* ignora falha ao remover */
      }
    }
    return true;
  }

  CCMestre.definirModulo("armazenamento", {
    CHAVE,
    VERSAO_ESQUEMA,
    LIMITE_SALVOS,
    disponivel,
    listarSalvos,
    salvar,
    removerSalvo,
    limparSalvos,
    lerEstado,
    gravarEstado,
    limparEstado,
    exportar,
    limparTudo,
  });
})();
