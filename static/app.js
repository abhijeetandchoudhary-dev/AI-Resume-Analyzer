/**
 * ResumeMatch Studio Frontend
 */
(() => {
  const state = { theme: "dark", currentAnalysis: null, analyses: [] };
  const $ = (id) => document.getElementById(id);

  function escapeHtml(s) {
    return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  async function loadHealth() {
    try {
      const res = await fetch("/api/health");
      const d = await res.json();
      const pill = $("status-pill");
      pill.classList.toggle("online", d.ollama_connected);
      pill.classList.toggle("offline", !d.ollama_connected);
      $("status-text").textContent = d.ollama_connected ? `Ollama • ${d.default_ollama_model}` : "Ollama Offline";

      const sel = $("ollama-model-select");
      sel.innerHTML = "";
      const models = d.ollama_models?.length ? d.ollama_models : [d.default_ollama_model || "llama3.2:1b"];
      for (const m of models) {
        const opt = document.createElement("option");
        opt.value = m;
        opt.textContent = m;
        sel.appendChild(opt);
      }
    } catch {}
  }

  async function loadHistory() {
    const res = await fetch("/api/analyses");
    const data = await res.json();
    state.analyses = data.analyses || [];
    const list = $("history-list");
    if (!state.analyses.length) {
      list.innerHTML = `<div class="empty">No analyses yet.</div>`;
      return;
    }
    list.innerHTML = "";
    for (const item of state.analyses) {
      const row = document.createElement("div");
      row.className = "hist-item";
      row.innerHTML = `
        <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">📄 ${escapeHtml(item.filename)} (${Math.round(item.similarity_score * 100)}%)</span>
        <button class="btn-subtle btn-del" style="padding:2px 6px;">🗑</button>
      `;
      row.addEventListener("click", (e) => {
        if (e.target.closest(".btn-del")) return;
        renderAnalysis(item);
      });
      row.querySelector(".btn-del").addEventListener("click", async () => {
        window.ResumeMatchFX.disintegrateElement(row);
        await fetch(`/api/analyses/${item.id}`, { method: "DELETE" });
        setTimeout(loadHistory, 180);
      });
      list.appendChild(row);
    }
  }

  function renderAnalysis(a) {
    state.currentAnalysis = a;
    $("score-kpis").classList.remove("hidden");
    $("kpi-sim").textContent = `${(a.similarity_score * 100).toFixed(1)}%`;
    $("kpi-avg").textContent = `${(a.avg_score * 100).toFixed(1)}%`;
    $("btn-download").classList.remove("hidden");
    $("btn-download-2").classList.remove("hidden");

    $("report-title").textContent = `${a.filename} — ${a.backend}`;
    $("report-body").textContent = a.report || "";

    const cards = a.cards || [];
    const grid = $("req-cards-grid");
    const pinchStage = $("pinch-stage");
    if (cards.length) {
      $("flip-cards-section").classList.remove("hidden");
      grid.innerHTML = "";
      pinchStage.innerHTML = "";
      cards.forEach((c) => {
        const badgeCls = c.status === "strong" ? "badge-strong" : (c.status === "partial" ? "badge-partial" : "badge-gap");
        const flip = document.createElement("div");
        flip.className = "req-flip";
        flip.innerHTML = `
          <div class="req-flip-inner">
            <div class="req-face">
              <div>
                <span class="${badgeCls}">Score ${c.score}/5 • ${c.status.toUpperCase()}</span>
                <p style="font-weight:600;margin:8px 0;">${escapeHtml(c.title)}</p>
              </div>
              <span class="muted">Click to flip for details ↻</span>
            </div>
            <div class="req-face req-back">
              <div>${escapeHtml(c.detail)}</div>
            </div>
          </div>
        `;
        flip.addEventListener("click", () => flip.classList.toggle("flipped"));
        grid.appendChild(flip);

        const pCard = document.createElement("div");
        pCard.className = "pinch-card";
        pCard.innerHTML = `
          <div>
            <span class="${badgeCls}">${c.score}/5 (${c.status})</span>
            <h4 style="margin:8px 0;">${escapeHtml(c.title)}</h4>
          </div>
          <p class="muted">${escapeHtml(c.detail.slice(0, 140))}...</p>
        `;
        pinchStage.appendChild(pCard);
      });
      window.ResumeMatchFX.applyPinchSpread(pinchStage, parseInt($("pinch-range").value, 10));
    } else {
      $("flip-cards-section").classList.add("hidden");
      pinchStage.innerHTML = `<div class="empty">See Full Report tab for the complete evaluation text.</div>`;
    }
  }

  function bindEvents() {
    $("backend-select").addEventListener("change", (e) => {
      const val = e.target.value;
      $("ollama-model-wrap").classList.toggle("hidden", val !== "ollama");
      $("api-key-wrap").classList.toggle("hidden", val === "ollama");
    });

    $("resume-file").addEventListener("change", (e) => {
      const f = e.target.files?.[0];
      $("resume-label").textContent = f ? `Selected: ${f.name}` : "Click to select a PDF resume";
    });

    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        const target = btn.dataset.tab;
        window.ResumeMatchFX.triggerClickReveal(e, "rgba(99, 102, 241, 0.14)", () => {
          document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === target));
          document.querySelectorAll(".tab-pane").forEach((p) => p.classList.toggle("active", p.id === `tab-${target}`));
        });
      });
    });

    $("btn-theme").addEventListener("click", (e) => {
      const next = state.theme === "dark" ? "light" : "dark";
      window.ResumeMatchFX.triggerClickReveal(e, next === "light" ? "rgba(245,247,251,0.9)" : "rgba(11,13,18,0.9)", () => {
        state.theme = next;
        document.documentElement.setAttribute("data-theme", next);
        e.currentTarget.textContent = next === "dark" ? "☀️ Light" : "🌙 Dark";
      });
    });

    $("btn-fx").addEventListener("click", (e) => {
      const next = !window.ResumeMatchFX.isEnabled();
      window.ResumeMatchFX.setEnabled(next);
      e.currentTarget.classList.toggle("active", next);
    });

    $("pinch-range").addEventListener("input", (e) => {
      window.ResumeMatchFX.applyPinchSpread($("pinch-stage"), parseInt(e.target.value, 10));
    });
    $("pinch-stage").addEventListener("wheel", (e) => {
      e.preventDefault();
      const r = $("pinch-range");
      r.value = String(Math.max(-45, Math.min(36, parseInt(r.value, 10) + (e.deltaY > 0 ? -6 : 6))));
      window.ResumeMatchFX.applyPinchSpread($("pinch-stage"), parseInt(r.value, 10));
    }, { passive: false });

    $("analyze-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const file = $("resume-file").files?.[0];
      const jd = $("job-desc").value.trim();
      if (!file || !jd) return;

      const btn = $("btn-analyze");
      btn.disabled = true;
      btn.textContent = "Analyzing...";

      const form = new FormData();
      form.append("resume", file);
      form.append("job_desc", jd);
      form.append("backend", $("backend-select").value);
      form.append("model_name", $("ollama-model-select").value || "");
      form.append("api_key", $("api-key-input").value || "");

      try {
        const res = await fetch("/api/analyze", { method: "POST", body: form });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Analysis failed");
        renderAnalysis(data.analysis);
        await loadHistory();
      } catch (err) {
        alert(err.message);
      } finally {
        btn.disabled = false;
        btn.textContent = "Analyze Match ↗";
      }
    });

    const dl = () => {
      if (state.currentAnalysis?.id) window.open(`/api/analyses/${state.currentAnalysis.id}/download`, "_blank");
    };
    $("btn-download").addEventListener("click", dl);
    $("btn-download-2").addEventListener("click", dl);
  }

  async function init() {
    bindEvents();
    window.ResumeMatchFX.initMomentum();
    await loadHealth();
    await loadHistory();
  }

  init();
})();
