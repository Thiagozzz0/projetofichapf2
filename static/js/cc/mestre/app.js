/* Área do Mestre (Castle Keeper) — C&C
 * Ponto de entrada único do JS do Mestre. Não depende de nenhum script de /cc.
 *
 * Ordem de carga em templates/cc_mestre.html:
 *   1. app.js        → núcleo (window.CCMestre, registro de ferramentas, API)
 *   2. resultado.js  → renderizador único do contrato de resultado (Passo 2)
 *   3. <ferramenta>.js (um por gerador, quando ativado)
 *
 * Próximos passos (ver controleprojeto/cc/mestre_arquitetura.md):
 *  - Passo 3: navegação por hash (#nomes, #escudo...) com suporte ao Voltar do celular.
 *  - Passo 4: armazenamento local versionado (chave "cc_mestre_v1").
 */
(() => {
  "use strict";

  const ferramentas = new Map();
  const CCMestre = {};

  function definir(nome, valor) {
    Object.defineProperty(CCMestre, nome, { value: valor, enumerable: true });
  }

  definir("VERSAO_STORAGE", "cc_mestre_v1");
  definir("VERSAO_CONTRATO", 1);

  /** Módulos compartilhados (ex.: "resultado", "armazenamento") se registram aqui, uma única vez. */
  definir("definirModulo", (nome, modulo) => {
    if (!nome || Object.prototype.hasOwnProperty.call(CCMestre, nome)) return false;
    definir(nome, Object.freeze(modulo || {}));
    return true;
  });

  definir("registrarFerramenta", (id, modulo) => {
    if (!id || ferramentas.has(id)) return false;
    ferramentas.set(id, modulo || {});
    return true;
  });

  definir("obterFerramenta", (id) => ferramentas.get(id) || null);

  function notificarSessaoExpirada() {
    if (typeof window.dispatchEvent !== "function") return;
    try {
      window.dispatchEvent(new CustomEvent("ccm:pin-expirado"));
    } catch (_) {
      /* fallback silencioso em ambientes sem CustomEvent */
    }
  }

  /**
   * Wrapper padrão de fetch JSON: em HTTP 401 dispara `ccm:pin-expirado` para reabrir o PIN.
   */
  definir("buscarJson", async (url, opcoes = {}) => {
    const resp = await fetch(url, opcoes);
    let dados = null;
    try {
      dados = await resp.json();
    } catch (_) {
      dados = null;
    }
    if (resp.status === 401) {
      notificarSessaoExpirada();
    }
    if (!resp.ok) {
      throw new Error((dados && dados.erro) || `Falha na requisição (${resp.status}).`);
    }
    return dados;
  });

  /**
   * Chamada padrão de um gerador: POST /api/cc/mestre/<ferramenta> com os parâmetros.
   * Resolve com o envelope do contrato: { versao_contrato, ferramenta, resultados: [...] }.
   * Rejeita com Error(mensagem) usando o campo "erro" do backend.
   */
  definir("gerar", async (ferramenta, parametros = {}) => {
    const dados = await CCMestre.buscarJson(`/api/cc/mestre/${encodeURIComponent(ferramenta)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(parametros || {}),
    });
    if (!dados || dados.versao_contrato !== CCMestre.VERSAO_CONTRATO || !Array.isArray(dados.resultados)) {
      throw new Error("Resposta fora do contrato de resultado do Mestre.");
    }
    return dados;
  });

  window.CCMestre = CCMestre;
})();
