(() => {
  "use strict";

  const { estado } = window.CCApp;

  function mostrarOverlayDownloadCC(ativo, mensagem = "Processando seu arquivo...") {
    const overlay = document.getElementById("cc-overlay-download");
    const txt = document.getElementById("cc-overlay-download-texto");
    if (txt) txt.textContent = mensagem;
    if (overlay) {
      overlay.hidden = !ativo;
      overlay.classList.toggle("oculto", !ativo);
    }
    ["btn-cc-export-pdf", "btn-cc-export-docx", "btn-cc-export-txt", "btn-cc-imprimir"].forEach((id) => {
      const btn = document.getElementById(id);
      if (btn) btn.disabled = Boolean(ativo);
    });
  }

  async function exportarFormato(formato) {
    if (!estado.fichaAtual) return;
    const msgs = {
      pdf: "Preparando PDF Oficial...",
      "txt-pdf": "Preparando Ficha Texto (PDF)...",
      docx: "Preparando documento DOCX...",
    };
    const erroBox = document.getElementById("cc-erro-geracao");
    if (erroBox) {
      erroBox.classList.add("oculto");
      erroBox.textContent = "";
    }

    mostrarOverlayDownloadCC(true, msgs[formato] || "Processando seu arquivo...");
    try {
      const resp = await fetch(`/api/cc/exportar/${formato}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ficha: estado.fichaAtual }),
      });
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        throw new Error(err.erro || `Falha ao exportar ${formato.toUpperCase()}.`);
      }

      const disp = resp.headers.get("Content-Disposition") || "";
      const match = disp.match(/filename="?([^"]+)"?/i);
      const fallbackNome = formato === "txt-pdf" ? "ficha_cc_texto.pdf" : `ficha_cc.${formato}`;
      const nomeArq = match ? match[1] : fallbackNome;
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = nomeArq;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      if (erroBox) {
        erroBox.textContent = err.message || String(err);
        erroBox.classList.remove("oculto");
      }
    } finally {
      mostrarOverlayDownloadCC(false);
    }
  }

  window.CCApp.exportacaoUI = {
    mostrarOverlayDownloadCC,
    exportarFormato,
  };
})();
