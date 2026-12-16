/* WasteLess AI — User-Friendly Web Dashboard */
(function () {
  "use strict";

  const TODAY = (() => {
    const d = new Date();
    const off = d.getTimezoneOffset();
    const local = new Date(d.getTime() - off * 60000);
    return local.toISOString().slice(0, 10);
  })();

  const FEATURE_LABELS = {
    same_dow_mean_28: "Rata-rata Hari Sama (4 Mgg)",
    rolling_mean_7: "Rata-rata Bergerak 7 Hari",
    lag_7: "Penjualan 7 Hari Lalu",
    lag_14: "Penjualan 14 Hari Lalu",
    lag_1: "Penjualan Kemarin",
    menu_code: "Karakteristik Menu",
    day_of_week: "Hari dalam Minggu",
    weather_code: "Kondisi Cuaca",
    has_promo: "Promo / Diskon",
    is_weekend: "Akhir Pekan",
    rolling_std_7: "Volatilitas 7 Hari",
    day_of_month: "Tanggal dalam Bulan",
    month: "Bulan / Musim",
    is_payday: "Periode Gajian (25–29)",
    is_holiday: "Hari Libur",
    local_event: "Acara Lokal",
  };

  const STAGE_LABELS = {
    unsold_food: "Makanan Tidak Terjual",
    spoilage: "Bahan Rusak / Kadaluwarsa",
    prep_waste: "Sisa Persiapan Dapur",
  };

  const state = {
    restaurants: [],
    menus: [],
    restaurantId: "REST001",
    targetDate: TODAY,
    activeTab: "overview",
    showGuide: true,
    forecastCtx: {
      weather: "Sunny",
      has_promo: false,
      is_holiday: false,
      local_event: false,
      preset: "normal",
    },
    forecastSearch: "",
    forecastCategory: "ALL",
    wasteFormTab: "waste",
    wasteDraft: {
      menu_id: "",
      waste_stage: "unsold_food",
      unit: "portion",
      quantity: 2,
      reason: "not_sold",
      disposal_method: "compost",
      staff_notes: "",
    },
    salesDraft: {
      menu_id: "",
      units_produced: 40,
      units_sold: 36,
      auto_retrain: false,
    },
    planEdits: {},
    trainCfg: {
      rf_n_estimators: 32,
      rf_max_depth: 6,
      gb_n_estimators: 40,
      gb_learning_rate: 0.08,
      gb_max_depth: 3,
      test_days: 28,
      model_override: "auto",
    },
    aiRunning: false,
    lastTuneResult: null,
    data: {
      summary: null,
      forecast: null,
      weekly: null,
      ingredients: null,
      waste: null,
      evaluation: null,
    },
  };

  function esc(val) {
    return String(val ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function fmtNum(n) {
    return Number(n || 0).toLocaleString("id-ID");
  }

  function fmtRp(n) {
    return "Rp " + Math.round(Number(n || 0)).toLocaleString("id-ID");
  }

  function showToast(msg, type = "success") {
    const box = document.getElementById("toast-container");
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.textContent = msg;
    box.appendChild(el);
    setTimeout(() => {
      el.remove();
    }, 3600);
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
      ...opts,
    });
    if (!res.ok) {
      let detail = `HTTP ${res.status}`;
      try {
        const err = await res.json();
        detail = err.detail || detail;
      } catch (_e) {}
      throw new Error(detail);
    }
    return res.json();
  }

  function riskBadge(risk) {
    if (risk === "high") return '<span class="pill pill-rose">Risiko Sisa Tinggi</span>';
    if (risk === "medium") return '<span class="pill pill-amber">Risiko Sedang</span>';
    return '<span class="pill pill-emerald">Risiko Rendah</span>';
  }

  function statusBadge(status) {
    if (status === "approved") return '<span class="pill pill-emerald">Disetujui</span>';
    if (status === "adjusted") return '<span class="pill pill-sky">Disesuaikan</span>';
    return '<span class="pill pill-amber">Menunggu Review</span>';
  }

  function ingStatusBadge(status) {
    if (status === "expiring_soon") return '<span class="pill pill-amber">Segera Kadaluwarsa (FEFO)</span>';
    if (status === "shortage") return '<span class="pill pill-rose">Stok Kurang</span>';
    if (status === "low_stock") return '<span class="pill pill-amber">Stok Menipis</span>';
    return '<span class="pill pill-emerald">Aman</span>';
  }

  function setTab(tab) {
    state.activeTab = tab;
    document.querySelectorAll(".nav-btn, .mnav-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === tab);
    });
    loadAndRenderTab();
  }

  async function initApp() {
    try {
      const [restRes, menuRes] = await Promise.all([
        api("/api/restaurants"),
        api(`/api/menus?restaurant_id=${encodeURIComponent(state.restaurantId)}`),
      ]);
      state.restaurants = restRes.restaurants || [];
      state.menus = menuRes.menus || [];
      if (state.menus.length) {
        state.wasteDraft.menu_id = state.menus[0].menu_id;
        state.salesDraft.menu_id = state.menus[0].menu_id;
      }
      populateBranchSelectors();
      document.getElementById("sidebar-date-input").value = state.targetDate;
      bindGlobalEvents();
      await loadAndRenderTab();
    } catch (err) {
      document.getElementById("app-content").innerHTML = `
        <div class="card">
          <h1>Gagal Terhubung ke Backend</h1>
          <p class="page-sub">${esc(err.message)}. Pastikan server FastAPI berjalan di port 8000.</p>
          <button class="btn btn-primary" onclick="location.reload()" style="margin-top:12px">Coba Lagi</button>
        </div>
      `;
    }
  }

  function populateBranchSelectors() {
    const opts = state.restaurants
      .map((r) => `<option value="${esc(r.restaurant_id)}">${esc(r.name)}</option>`)
      .join("");
    ["sidebar-branch-select", "mobile-branch-select"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) {
        el.innerHTML = opts;
        el.value = state.restaurantId;
      }
    });
  }

  function bindGlobalEvents() {
    const onBranchChange = async (e) => {
      state.restaurantId = e.target.value;
      state.planEdits = {};
      populateBranchSelectors();
      const menuRes = await api(`/api/menus?restaurant_id=${encodeURIComponent(state.restaurantId)}`);
      state.menus = menuRes.menus || [];
      if (state.menus.length) {
        state.wasteDraft.menu_id = state.menus[0].menu_id;
        state.salesDraft.menu_id = state.menus[0].menu_id;
      }
      await loadAndRenderTab();
    };

    document.getElementById("sidebar-branch-select").addEventListener("change", onBranchChange);
    document.getElementById("mobile-branch-select").addEventListener("change", onBranchChange);
    document.getElementById("sidebar-date-input").addEventListener("change", async (e) => {
      if (e.target.value) {
        state.targetDate = e.target.value;
        state.planEdits = {};
        await loadAndRenderTab();
      }
    });

    document.querySelectorAll(".nav-btn, .mnav-btn").forEach((btn) => {
      btn.addEventListener("click", () => setTab(btn.dataset.tab));
    });

    document.getElementById("btn-show-guide").addEventListener("click", () => {
      state.showGuide = !state.showGuide;
      if (state.activeTab !== "overview") {
        state.showGuide = true;
        setTab("overview");
      } else {
        renderActiveTab();
      }
    });

    document.getElementById("btn-refresh-all").addEventListener("click", () => loadAndRenderTab());
    document.getElementById("modal-backdrop").addEventListener("click", (e) => {
      if (e.target.id === "modal-backdrop") closeModal();
    });
  }

  async function loadAndRenderTab() {
    const content = document.getElementById("app-content");
    content.innerHTML = `<div class="loading-box"><div class="spinner"></div><p>Memuat data ${esc(state.restaurantId)}...</p></div>`;

    try {
      const rid = encodeURIComponent(state.restaurantId);
      const tdate = encodeURIComponent(state.targetDate);
      const ctx = state.forecastCtx;
      const fcQuery = `restaurant_id=${rid}&target_date=${tdate}&weather=${encodeURIComponent(ctx.weather)}&has_promo=${ctx.has_promo}&is_holiday=${ctx.is_holiday}&local_event=${ctx.local_event}`;

      // Always keep summary light or tab-specific fresh
      if (state.activeTab === "overview") {
        const [summary, ingPlan] = await Promise.all([
          api(`/api/dashboard/summary?restaurant_id=${rid}&target_date=${tdate}&days=30`),
          api(`/api/recommendations/ingredients?restaurant_id=${rid}&target_date=${tdate}`),
        ]);
        state.data.summary = summary;
        state.data.ingredients = ingPlan;
        updateChromeMeta(summary);
      } else if (state.activeTab === "forecast") {
        const [fc, weekly, summary] = await Promise.all([
          api(`/api/recommendations/daily?${fcQuery}`),
          api(`/api/forecast/weekly?restaurant_id=${rid}&start_date=${tdate}&weather=${encodeURIComponent(ctx.weather)}&has_promo=${ctx.has_promo}&is_holiday=${ctx.is_holiday}&local_event=${ctx.local_event}`),
          state.data.summary ? Promise.resolve(state.data.summary) : api(`/api/dashboard/summary?restaurant_id=${rid}&target_date=${tdate}&days=30`),
        ]);
        state.data.forecast = fc;
        state.data.weekly = weekly;
        state.data.summary = summary;
        updateChromeMeta(summary);
      } else if (state.activeTab === "production") {
        const [fc, ingPlan, summary] = await Promise.all([
          api(`/api/recommendations/daily?${fcQuery}`),
          api(`/api/recommendations/ingredients?restaurant_id=${rid}&target_date=${tdate}`),
          api(`/api/dashboard/summary?restaurant_id=${rid}&target_date=${tdate}&days=30`),
        ]);
        state.data.forecast = fc;
        state.data.ingredients = ingPlan;
        state.data.summary = summary;
        updateChromeMeta(summary);
      } else if (state.activeTab === "waste") {
        const [waste, fc, summary] = await Promise.all([
          api(`/api/waste?restaurant_id=${rid}&days=30`),
          api(`/api/recommendations/daily?${fcQuery}`),
          state.data.summary ? Promise.resolve(state.data.summary) : api(`/api/dashboard/summary?restaurant_id=${rid}&target_date=${tdate}&days=30`),
        ]);
        state.data.waste = waste;
        state.data.forecast = fc;
        state.data.summary = summary;
        updateChromeMeta(summary);
      } else if (state.activeTab === "ai") {
        const [evalData, summary] = await Promise.all([
          api(`/api/reports/evaluation?restaurant_id=${rid}`),
          api(`/api/dashboard/summary?restaurant_id=${rid}&target_date=${tdate}&days=30`),
        ]);
        state.data.evaluation = evalData;
        state.data.summary = summary;
        if (evalData.config) {
          state.trainCfg = { ...state.trainCfg, ...evalData.config };
        }
        updateChromeMeta(summary);
      }
      renderActiveTab();
    } catch (err) {
      content.innerHTML = `
        <div class="card">
          <h1>Terjadi Kendala Memuat Data</h1>
          <p class="page-sub">${esc(err.message)}</p>
          <button class="btn btn-primary" onclick="location.reload()" style="margin-top:12px">Muat Ulang</button>
        </div>
      `;
    }
  }

  function updateChromeMeta(summary) {
    if (!summary || !summary.has_data) return;
    const freshEl = document.getElementById("data-freshness-text");
    if (freshEl) freshEl.textContent = `Diperbarui: ${summary.data_freshness}`;

    const metaEl = document.getElementById("sidebar-model-meta");
    if (metaEl && summary.active_model) {
      const m = summary.active_model;
      const wape = m.metrics ? `${m.metrics.wape}% WAPE` : "";
      metaEl.innerHTML = `<strong>${esc(m.name)}</strong><br/>Engine: ${esc(summary.engine)} · ${esc(wape)}`;
    }

    const badgeEl = document.getElementById("nav-pending-badge");
    if (badgeEl && summary.kpis) {
      const pending = Math.max(0, (summary.kpis.next_day_total_menus || 0) - (summary.kpis.next_day_approved_menus || 0));
      badgeEl.textContent = pending;
      badgeEl.style.display = pending > 0 ? "inline-flex" : "none";
    }
  }

  function renderActiveTab() {
    if (state.activeTab === "overview") renderOverview();
    else if (state.activeTab === "forecast") renderForecast();
    else if (state.activeTab === "production") renderProduction();
    else if (state.activeTab === "waste") renderWaste();
    else if (state.activeTab === "ai") renderAiStudio();
  }

  // -------------------------------------------------------------------------
  // SVG Interactive Charts
  // -------------------------------------------------------------------------
  function buildDualLineSvg(containerId, series, opts) {
    const el = document.getElementById(containerId);
    if (!el || !series || !series.length) return;
    const w = 720;
    const h = 240;
    const padL = 44;
    const padR = 16;
    const padT = 18;
    const padB = 34;
    const innerW = w - padL - padR;
    const innerH = h - padT - padB;

    let maxY = 10;
    series.forEach((d) => {
      maxY = Math.max(maxY, Number(d[opts.k1] || 0), Number(d[opts.k2] || 0));
    });
    maxY = Math.ceil(maxY * 1.12);

    const xFor = (i) => padL + (series.length === 1 ? innerW / 2 : (i / (series.length - 1)) * innerW);
    const yFor = (v) => padT + innerH - (v / maxY) * innerH;

    const pts1 = series.map((d, i) => `${xFor(i).toFixed(1)},${yFor(Number(d[opts.k1] || 0)).toFixed(1)}`).join(" ");
    const pts2 = series.map((d, i) => `${xFor(i).toFixed(1)},${yFor(Number(d[opts.k2] || 0)).toFixed(1)}`).join(" ");

    const areaPts = `${xFor(0).toFixed(1)},${(padT + innerH).toFixed(1)} ${pts2} ${xFor(series.length - 1).toFixed(1)},${(padT + innerH).toFixed(1)}`;

    let gridLines = "";
    for (let g = 0; g <= 4; g++) {
      const val = Math.round((maxY * g) / 4);
      const y = yFor(val).toFixed(1);
      gridLines += `<line x1="${padL}" y1="${y}" x2="${w - padR}" y2="${y}" stroke="#E5E2D9" stroke-dasharray="3,3" />`;
      gridLines += `<text x="${padL - 8}" y="${Number(y) + 4}" text-anchor="end" fill="#78716C" font-size="10">${val}</text>`;
    }

    const step = Math.max(1, Math.floor(series.length / 6));
    let xLabels = "";
    series.forEach((d, i) => {
      if (i % step === 0 || i === series.length - 1) {
        xLabels += `<text x="${xFor(i).toFixed(1)}" y="${h - 10}" text-anchor="middle" fill="#78716C" font-size="10">${esc(String(d.date).slice(5))}</text>`;
      }
    });

    const dots = series
      .map(
        (d, i) => `
      <circle cx="${xFor(i).toFixed(1)}" cy="${yFor(Number(d[opts.k2] || 0)).toFixed(1)}" r="3.5" fill="${opts.c2}" />
      <rect x="${(xFor(i) - innerW / Math.max(2, series.length * 2)).toFixed(1)}" y="${padT}" width="${(innerW / Math.max(1, series.length)).toFixed(1)}" height="${innerH}" fill="transparent" class="svg-hover-zone" data-idx="${i}" />
    `
      )
      .join("");

    el.innerHTML = `
      <div class="chart-box">
        <svg viewBox="0 0 ${w} ${h}" width="100%" style="display:block;overflow:visible">
          ${gridLines}
          ${xLabels}
          <polygon points="${areaPts}" fill="${opts.c2}" fill-opacity="0.09" />
          <polyline fill="none" stroke="${opts.c1}" stroke-width="2.2" stroke-dasharray="${opts.dash1 || ""}" points="${pts1}" />
          <polyline fill="none" stroke="${opts.c2}" stroke-width="2.5" points="${pts2}" />
          ${dots}
        </svg>
        <div class="chart-tooltip" id="${containerId}-tip" style="display:none"></div>
      </div>
      <div style="display:flex;gap:16px;font-size:0.78rem;color:var(--muted);margin-top:6px;flex-wrap:wrap">
        <span><span style="display:inline-block;width:12px;height:3px;background:${opts.c1};vertical-align:middle;margin-right:6px"></span>${esc(opts.l1)}</span>
        <span><span style="display:inline-block;width:12px;height:3px;background:${opts.c2};vertical-align:middle;margin-right:6px"></span>${esc(opts.l2)}</span>
      </div>
    `;

    const tip = document.getElementById(`${containerId}-tip`);
    el.querySelectorAll(".svg-hover-zone").forEach((rect) => {
      rect.addEventListener("mouseenter", () => {
        const idx = Number(rect.dataset.idx);
        const d = series[idx];
        tip.innerHTML = opts.formatTip(d);
        tip.style.display = "block";
        const pct = (idx / Math.max(1, series.length - 1)) * 80;
        tip.style.left = `${Math.min(72, Math.max(4, pct))}%`;
        tip.style.top = "8px";
      });
      rect.addEventListener("mouseleave", () => {
        tip.style.display = "none";
      });
    });
  }

  // -------------------------------------------------------------------------
  // TAB 1: OVERVIEW
  // -------------------------------------------------------------------------
  function renderOverview() {
    const s = state.data.summary;
    const ing = state.data.ingredients;
    const content = document.getElementById("app-content");
    if (!s || !s.has_data) {
      content.innerHTML = `<div class="card"><h1>Belum Ada Data</h1></div>`;
      return;
    }

    const r = s.restaurant;
    const k = s.kpis;
    const imp = s.impact_simulation;
    const safetyPct = Math.round(Number(r.safety_stock_pct || 0.1) * 100);

    const guideHtml = state.showGuide
      ? `
      <section class="guide-banner" aria-label="Alur Kerja Harian">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:10px">
          <div>
            <strong style="color:var(--forest);font-size:0.95rem">Alur Kerja Harian WasteLess (4 Langkah Mudah)</strong>
            <span style="font-size:0.82rem;color:var(--muted);margin-left:8px">Klik langkah di bawah untuk langsung menuju halamannya.</span>
          </div>
          <button class="btn btn-ghost btn-sm" id="btn-dismiss-guide" type="button">Sembunyikan</button>
        </div>
        <div class="guide-steps">
          <button class="guide-step" data-jump="forecast" type="button">
            <div class="guide-step-num">Langkah 1</div>
            <div class="guide-step-title">Cek Prediksi Besok</div>
            <div class="guide-step-desc">Simulasikan cuaca, promo, atau acara sekitar restoran.</div>
          </button>
          <button class="guide-step" data-jump="production" type="button">
            <div class="guide-step-num">Langkah 2</div>
            <div class="guide-step-title">Setujui Rencana Masak</div>
            <div class="guide-step-desc">${k.next_day_approved_menus}/${k.next_day_total_menus} menu disetujui untuk ${esc(state.targetDate)}.</div>
          </button>
          <button class="guide-step" data-jump="waste" type="button">
            <div class="guide-step-num">Langkah 3</div>
            <div class="guide-step-title">Catat Penjualan &amp; Sisa</div>
            <div class="guide-step-desc">Input aktual akhir hari sebagai feedback loop AI.</div>
          </button>
          <button class="guide-step" data-jump="ai" type="button">
            <div class="guide-step-num">Langkah 4</div>
            <div class="guide-step-title">Evaluasi &amp; Latih AI</div>
            <div class="guide-step-desc">Auto-Tune hyperparameter &amp; cek akurasi prediksi model AI.</div>
          </button>
        </div>
      </section>`
      : "";

    const riskRows = (s.top_risk_menus || [])
      .map(
        (m) => `
      <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px 0;border-bottom:1px solid var(--border)">
        <div>
          <div style="font-weight:600;font-size:0.9rem">${esc(m.menu_name)}</div>
          <div style="font-size:0.78rem;color:var(--muted)">Prediksi: <strong class="num">${m.predicted_portions}</strong> porsi · Sisa historis <span class="num">${m.historical_overproduction_pct}%</span></div>
        </div>
        <div style="display:flex;align-items:center;gap:8px">
          ${riskBadge(m.overproduction_risk)}
        </div>
      </div>`
      )
      .join("");

    const alertList = (ing?.ingredients || []).filter((x) => x.status !== "healthy").slice(0, 5);
    const alertHtml = alertList.length
      ? alertList
          .map(
            (a) => `
        <div style="padding:10px 0;border-bottom:1px solid var(--border);display:flex;align-items:flex-start;justify-content:space-between;gap:10px">
          <div>
            <div style="font-weight:600;font-size:0.88rem">${esc(a.name)}</div>
            <div style="font-size:0.78rem;color:var(--muted)">${esc(a.priority_note)}</div>
          </div>
          ${ingStatusBadge(a.status)}
        </div>`
          )
          .join("")
      : `<p class="card-desc">Semua bahan baku dalam kondisi aman dan mencukupi.</p>`;

    const wasteTrendPill =
      k.waste_delta_pct <= 0
        ? `<span class="pill pill-emerald">${k.waste_delta_pct}% vs 30h lalu</span>`
        : `<span class="pill pill-rose">+${k.waste_delta_pct}% vs 30h lalu</span>`;

    content.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Ringkasan Operasional — ${esc(r.name)}</h1>
          <p class="page-sub">${esc(r.location)} · Kapasitas dapur ${fmtNum(r.kitchen_capacity)} porsi/hari · Model aktif: <strong>${esc(s.active_model.name)}</strong> (${esc(s.engine)})</p>
        </div>
        <div class="head-actions">
          <div class="seg-tabs" aria-label="Mode Safety Stock">
            <button class="seg-btn ${safetyPct <= 6 ? "active" : ""}" data-safety="0.06" data-pref="low_waste" type="button" title="Prioritaskan minimalisir food waste">Hemat Limbah (6%)</button>
            <button class="seg-btn ${safetyPct > 6 && safetyPct <= 11 ? "active" : ""}" data-safety="0.10" data-pref="balanced" type="button" title="Seimbang antara waste dan ketersediaan">Seimbang (10%)</button>
            <button class="seg-btn ${safetyPct > 11 ? "active" : ""}" data-safety="0.15" data-pref="no_stockout" type="button" title="Prioritaskan agar menu jarang habis">Anti Habis (15%)</button>
          </div>
        </div>
      </div>

      ${guideHtml}

      <section class="grid-4" aria-label="Indikator Utama">
        <div class="kpi-card">
          <div class="kpi-label">
            <span>Penjualan 30 Hari</span>
            <span class="help-tip" title="Total porsi terjual dan omzet dalam 30 hari terakhir">?</span>
          </div>
          <div class="kpi-val num">${fmtNum(k.total_sold)} porsi</div>
          <div class="kpi-sub">Omzet ${fmtRp(k.total_revenue)} · Stockout ${k.stockout_rate_pct}%</div>
        </div>

        <div class="kpi-card">
          <div class="kpi-label">
            <span>Prediksi &amp; Rencana (${esc(state.targetDate)})</span>
            <span class="help-tip" title="Total porsi yang diperkirakan terjual dan saran produksi tambahan">?</span>
          </div>
          <div class="kpi-val num" style="color:var(--forest)">${fmtNum(k.next_day_forecast_portions)} porsi</div>
          <div class="kpi-sub">Saran masak: <strong>${fmtNum(k.next_day_recommended_prep)} porsi</strong> (${k.next_day_approved_menus}/${k.next_day_total_menus} disetujui)</div>
        </div>

        <div class="kpi-card">
          <div class="kpi-label">
            <span>Food Waste 30 Hari</span>
            ${wasteTrendPill}
          </div>
          <div class="kpi-val num" style="color:var(--rose)">${k.total_waste_kg} kg</div>
          <div class="kpi-sub">Nilai terbuang ${fmtRp(k.total_waste_cost)} · Overprod ${k.overproduction_rate_pct}%</div>
        </div>

        <div class="kpi-card">
          <div class="kpi-label">
            <span>Potensi Hemat AI (SDG #12 &amp; #13)</span>
            <span class="help-tip" title="Perbandingan produksi manual vs rekomendasi AI pada evaluasi 28 hari terakhir">?</span>
          </div>
          <div class="kpi-val num" style="color:var(--emerald)">-${imp.waste_reduction_pct}% limbah</div>
          <div class="kpi-sub">Hemat ${imp.waste_saved_kg} kg (${fmtRp(imp.cost_saved_idr)}) · ${imp.estimated_co2e_saved_kg} kg CO₂e</div>
        </div>
      </section>

      <section class="grid-main-side">
        <div class="card">
          <div class="card-head">
            <div>
              <h2 class="card-title">Produksi vs Penjualan Aktual (30 Hari Terakhir)</h2>
              <p class="card-desc">Selisih antara garis produksi dan area hijau adalah makanan berlebih yang berpotensi menjadi food waste.</p>
            </div>
            <button class="btn btn-outline btn-sm" data-jump="forecast" type="button">Buka Simulator Prediksi</button>
          </div>
          <div id="overview-sales-chart"></div>
        </div>

        <div style="display:flex;flex-direction:column;gap:16px">
          <div class="card">
            <div class="card-head" style="margin-bottom:6px">
              <h2 class="card-title">Menu Berisiko Sisa Tinggi</h2>
              <button class="btn btn-ghost btn-sm" data-jump="production" type="button">Tinjau Rencana</button>
            </div>
            ${riskRows}
          </div>

          <div class="card">
            <div class="card-head" style="margin-bottom:6px">
              <h2 class="card-title">Prioritas Bahan Baku (FEFO)</h2>
              <span class="help-tip" title="First-Expired First-Out: bahan mendekati kadaluwarsa diprioritaskan untuk dihabiskan">?</span>
            </div>
            ${alertHtml}
          </div>
        </div>
      </section>
    `;

    buildDualLineSvg("overview-sales-chart", s.daily_series || [], {
      k1: "units_produced",
      k2: "units_sold",
      l1: "Total Diproduksi Dapur (porsi)",
      l2: "Aktual Terjual (porsi)",
      c1: "#D97706",
      c2: "#059669",
      dash1: "5,4",
      formatTip: (d) =>
        `<strong>${esc(d.date)}</strong><br/>Diproduksi: ${d.units_produced} porsi<br/>Terjual: ${d.units_sold} porsi<br/>Sisa: ${d.unsold_units} porsi (${d.waste_kg} kg)`,
    });

    const disBtn = document.getElementById("btn-dismiss-guide");
    if (disBtn) {
      disBtn.addEventListener("click", () => {
        state.showGuide = false;
        renderOverview();
      });
    }

    content.querySelectorAll("[data-jump]").forEach((el) => {
      el.addEventListener("click", () => setTab(el.dataset.jump));
    });

    content.querySelectorAll("[data-safety]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await api(`/api/restaurants/${encodeURIComponent(state.restaurantId)}/settings`, {
            method: "PATCH",
            body: JSON.stringify({
              safety_stock_pct: Number(btn.dataset.safety),
              stockout_risk_preference: btn.dataset.pref,
            }),
          });
          showToast(`Mode Safety Stock diperbarui ke ${Math.round(Number(btn.dataset.safety) * 100)}%.`);
          await loadAndRenderTab();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
  }

  // -------------------------------------------------------------------------
  // TAB 2: DEMAND FORECAST
  // -------------------------------------------------------------------------
  function renderForecast() {
    const fc = state.data.forecast;
    const weekly = state.data.weekly;
    const content = document.getElementById("app-content");
    if (!fc) return;

    const ctx = state.forecastCtx;
    const items = fc.forecasts || [];
    const cats = ["ALL", ...Array.from(new Set(items.map((x) => x.category)))];

    const filtered = items.filter((item) => {
      const okCat = state.forecastCategory === "ALL" || item.category === state.forecastCategory;
      const okSearch =
        !state.forecastSearch ||
        item.menu_name.toLowerCase().includes(state.forecastSearch.toLowerCase());
      return okCat && okSearch;
    });

    const totalPred = filtered.reduce((a, b) => a + b.predicted_portions, 0);
    const totalPrep = filtered.reduce((a, b) => a + b.recommended_additional_production, 0);

    const presets = [
      { id: "normal", label: "Hari Kerja Normal", weather: "Sunny", has_promo: false, is_holiday: false, local_event: false },
      { id: "rain", label: "Hari Hujan Deras", weather: "Rain", has_promo: false, is_holiday: false, local_event: false },
      { id: "promo", label: "Diskon / Promo Aktif", weather: "Cloudy", has_promo: true, is_holiday: false, local_event: false },
      { id: "event", label: "Libur & Acara Lokal", weather: "Sunny", has_promo: true, is_holiday: true, local_event: true },
    ];

    const outlookHtml = (weekly?.days || [])
      .map(
        (d) => `
      <button class="outlook-day ${d.date === state.targetDate ? "selected" : ""}" data-pick-date="${esc(d.date)}" type="button">
        <div style="font-size:0.74rem;font-weight:700;color:var(--muted)">${esc(d.day_short)} · ${esc(d.date.slice(5))}</div>
        <div class="num" style="font-size:1.08rem;font-weight:800;color:var(--forest);margin:3px 0">${d.predicted_portions} porsi</div>
        <div style="font-size:0.72rem;color:var(--muted)">Masak ${d.recommended_prep}</div>
      </button>`
      )
      .join("");

    const cardsHtml = filtered
      .map((m) => {
        const maxRange = Math.max(80, m.upper_bound + 15);
        const leftPct = Math.min(90, (m.lower_bound / maxRange) * 100);
        const widthPct = Math.max(6, ((m.upper_bound - m.lower_bound) / maxRange) * 100);
        const deltaSign = m.delta_vs_typical >= 0 ? "+" : "";
        const deltaPill =
          m.delta_vs_typical >= 2
            ? `<span class="pill pill-emerald">${deltaSign}${m.delta_vs_typical} porsi (${deltaSign}${m.delta_pct}%) vs biasa</span>`
            : m.delta_vs_typical <= -2
            ? `<span class="pill pill-amber">${m.delta_vs_typical} porsi (${m.delta_pct}%) vs biasa</span>`
            : `<span class="pill pill-neutral">Stabil (~rata-rata)</span>`;

        const factorTags = (m.factors || [])
          .map((f) => `<li style="margin:2px 0;font-size:0.8rem;color:var(--muted)">${esc(f)}</li>`)
          .join("");

        return `
      <div class="card">
        <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:12px;flex-wrap:wrap">
          <div>
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
              <h3 style="font-size:1.02rem;font-weight:700">${esc(m.menu_name)}</h3>
              <span class="pill pill-neutral">${esc(m.category)}</span>
              ${m.is_preliminary ? '<span class="pill pill-sky">Estimasi Awal (Data &lt;21 hari)</span>' : ""}
            </div>
            <div style="margin-top:6px;display:flex;gap:8px;align-items:center;flex-wrap:wrap">
              ${deltaPill}
              ${riskBadge(m.overproduction_risk)}
              <span style="font-size:0.78rem;color:var(--muted)">Keyakinan: <strong>${esc(m.confidence)}</strong></span>
            </div>
          </div>
          <div style="text-align:right">
            <div style="font-size:0.75rem;color:var(--muted)">Prediksi Permintaan</div>
            <div class="num" style="font-size:1.55rem;font-weight:800;color:var(--forest)">${m.predicted_portions} <span style="font-size:0.85rem;font-weight:600">porsi</span></div>
            <div style="font-size:0.78rem;color:var(--muted)">Saran masak: <strong>${m.recommended_additional_production} porsi</strong></div>
          </div>
        </div>

        <div class="range-wrap" style="margin-top:12px">
          <div style="display:flex;justify-content:space-between;font-size:0.76rem;color:var(--muted)">
            <span>Rentang Kemungkinan AI</span>
            <span class="num"><strong>${m.lower_bound} – ${m.upper_bound} porsi</strong> (stok awal ${m.available_portions})</span>
          </div>
          <div class="range-bar">
            <div class="range-fill" style="left:${leftPct.toFixed(1)}%;width:${widthPct.toFixed(1)}%"></div>
          </div>
        </div>

        <div style="margin-top:10px;background:var(--surface-soft);border:1px solid var(--border);border-radius:10px;padding:10px 12px">
          <div style="font-size:0.76rem;font-weight:700;color:var(--ink);margin-bottom:3px">Kenapa AI memprediksi angka ini?</div>
          <ul style="margin:0;padding-left:18px">${factorTags}</ul>
        </div>
      </div>`;
      })
      .join("");

    content.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Prediksi Permintaan &amp; Simulator Skenario</h1>
          <p class="page-sub">Hari <strong>${esc(fc.day_name)}</strong> (${esc(fc.day_type)}), ${esc(fc.target_date)} · Model aktif: <strong>${esc(fc.model_name)}</strong></p>
        </div>
        <div class="head-actions">
          <button class="btn btn-outline" id="btn-open-new-menu" type="button">+ Tambah Menu Baru</button>
          <button class="btn btn-primary" id="btn-go-plan" type="button">Lanjut ke Rencana Masak</button>
        </div>
      </div>

      <section class="card">
        <div class="card-head" style="margin-bottom:10px">
          <div>
            <h2 class="card-title">Simulator Faktor Kontekstual (What-If)</h2>
            <p class="card-desc">Pilih skenario cepat atau atur kondisi secara manual untuk melihat perubahan prediksi dapur.</p>
          </div>
          <div style="font-size:0.86rem">Total Prediksi: <strong class="num" style="color:var(--forest)">${fmtNum(totalPred)} porsi</strong> · Saran Masak: <strong class="num">${fmtNum(totalPrep)} porsi</strong></div>
        </div>

        <div class="chip-group" style="margin-bottom:14px">
          ${presets
            .map(
              (p) =>
                `<button class="chip ${ctx.preset === p.id ? "active" : ""}" data-preset="${p.id}" type="button">${esc(p.label)}</button>`
            )
            .join("")}
        </div>

        <div class="grid-4">
          <div class="form-field">
            <label for="sim-weather">Perkiraan Cuaca</label>
            <select id="sim-weather" class="select-input">
              <option value="Sunny" ${ctx.weather === "Sunny" ? "selected" : ""}>Cerah (Sunny)</option>
              <option value="Cloudy" ${ctx.weather === "Cloudy" ? "selected" : ""}>Berawan (Cloudy)</option>
              <option value="Rain" ${ctx.weather === "Rain" ? "selected" : ""}>Hujan (Rain)</option>
              <option value="Storm" ${ctx.weather === "Storm" ? "selected" : ""}>Hujan Badai (Storm)</option>
            </select>
          </div>
          <div class="form-field">
            <label>Promo / Diskon Restoran</label>
            <button id="sim-promo" class="chip ${ctx.has_promo ? "active" : ""}" type="button" style="text-align:center">
              ${ctx.has_promo ? "Promo Aktif (ON)" : "Tidak Ada Promo (OFF)"}
            </button>
          </div>
          <div class="form-field">
            <label>Hari Libur Nasional</label>
            <button id="sim-holiday" class="chip ${ctx.is_holiday ? "active" : ""}" type="button" style="text-align:center">
              ${ctx.is_holiday ? "Hari Libur (ON)" : "Hari Biasa (OFF)"}
            </button>
          </div>
          <div class="form-field">
            <label>Acara Lokal Sekitar</label>
            <button id="sim-event" class="chip ${ctx.local_event ? "active" : ""}" type="button" style="text-align:center">
              ${ctx.local_event ? "Ada Acara Lokal (ON)" : "Tidak Ada Acara (OFF)"}
            </button>
          </div>
        </div>
      </section>

      <section class="card">
        <div class="card-head" style="margin-bottom:10px">
          <h2 class="card-title">Proyeksi 7 Hari ke Depan (Klik Hari untuk Membuka)</h2>
        </div>
        <div class="outlook-grid">${outlookHtml}</div>
      </section>

      <section class="card-soft" style="display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap">
        <input id="fc-search" class="text-input" placeholder="Cari nama menu..." value="${esc(state.forecastSearch)}" style="max-width:280px" />
        <div class="chip-group">
          ${cats
            .map(
              (c) =>
                `<button class="chip ${state.forecastCategory === c ? "active" : ""}" data-cat="${esc(c)}" type="button">${c === "ALL" ? "Semua Kategori" : esc(c)}</button>`
            )
            .join("")}
        </div>
      </section>

      <section class="grid-2">${cardsHtml}</section>
    `;

    content.querySelectorAll("[data-preset]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const p = presets.find((x) => x.id === btn.dataset.preset);
        if (p) {
          state.forecastCtx = {
            weather: p.weather,
            has_promo: p.has_promo,
            is_holiday: p.is_holiday,
            local_event: p.local_event,
            preset: p.id,
          };
          loadAndRenderTab();
        }
      });
    });

    document.getElementById("sim-weather").addEventListener("change", (e) => {
      state.forecastCtx.weather = e.target.value;
      state.forecastCtx.preset = "custom";
      loadAndRenderTab();
    });
    document.getElementById("sim-promo").addEventListener("click", () => {
      state.forecastCtx.has_promo = !state.forecastCtx.has_promo;
      state.forecastCtx.preset = "custom";
      loadAndRenderTab();
    });
    document.getElementById("sim-holiday").addEventListener("click", () => {
      state.forecastCtx.is_holiday = !state.forecastCtx.is_holiday;
      state.forecastCtx.preset = "custom";
      loadAndRenderTab();
    });
    document.getElementById("sim-event").addEventListener("click", () => {
      state.forecastCtx.local_event = !state.forecastCtx.local_event;
      state.forecastCtx.preset = "custom";
      loadAndRenderTab();
    });

    content.querySelectorAll("[data-pick-date]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.targetDate = btn.dataset.pickDate;
        document.getElementById("sidebar-date-input").value = state.targetDate;
        loadAndRenderTab();
      });
    });

    document.getElementById("fc-search").addEventListener("input", (e) => {
      state.forecastSearch = e.target.value;
      renderForecast();
    });
    content.querySelectorAll("[data-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.forecastCategory = btn.dataset.cat;
        renderForecast();
      });
    });

    document.getElementById("btn-go-plan").addEventListener("click", () => setTab("production"));
    document.getElementById("btn-open-new-menu").addEventListener("click", openNewMenuModal);
  }

  function openNewMenuModal() {
    const modal = document.getElementById("modal-card");
    modal.innerHTML = `
      <div class="card-head">
        <h2>Tambah Menu Baru (Uji Cold-Start AI)</h2>
        <button class="btn btn-ghost btn-sm" id="modal-close-btn" type="button">Tutup</button>
      </div>
      <p class="card-desc" style="margin-bottom:14px">Menu baru tanpa riwayat 21 hari otomatis ditandai <strong>Estimasi Awal (Data Terbatas)</strong> agar staf tetap berhati-hati.</p>
      <form id="new-menu-form" style="display:flex;flex-direction:column;gap:12px">
        <div class="form-field">
          <label for="nm-name">Nama Menu</label>
          <input id="nm-name" class="text-input" required placeholder="Contoh: Bebek Sambal Matah" />
        </div>
        <div class="form-grid">
          <div class="form-field">
            <label for="nm-cat">Kategori</label>
            <select id="nm-cat" class="select-input">
              <option value="Main Course">Main Course</option>
              <option value="Soup">Soup</option>
              <option value="Healthy">Healthy</option>
              <option value="Noodles">Noodles</option>
              <option value="Light Bites">Light Bites</option>
            </select>
          </div>
          <div class="form-field">
            <label for="nm-cap">Kapasitas Maks/Hari</label>
            <input id="nm-cap" type="number" class="text-input" value="55" min="5" required />
          </div>
          <div class="form-field">
            <label for="nm-price">Harga Jual (Rp)</label>
            <input id="nm-price" type="number" class="text-input" value="42000" min="1000" required />
          </div>
          <div class="form-field">
            <label for="nm-cost">Modal Bahan/Porsi (Rp)</label>
            <input id="nm-cost" type="number" class="text-input" value="19000" min="500" required />
          </div>
        </div>
        <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:6px">
          <button class="btn btn-outline" id="modal-cancel-btn" type="button">Batal</button>
          <button class="btn btn-primary" type="submit">Simpan Menu</button>
        </div>
      </form>
    `;
    document.getElementById("modal-backdrop").classList.remove("hidden");
    document.getElementById("modal-close-btn").onclick = closeModal;
    document.getElementById("modal-cancel-btn").onclick = closeModal;
    document.getElementById("new-menu-form").onsubmit = async (e) => {
      e.preventDefault();
      try {
        const res = await api("/api/menus", {
          method: "POST",
          body: JSON.stringify({
            restaurant_id: state.restaurantId,
            name: document.getElementById("nm-name").value,
            category: document.getElementById("nm-cat").value,
            max_daily_capacity: Number(document.getElementById("nm-cap").value),
            selling_price: Number(document.getElementById("nm-price").value),
            unit_cost: Number(document.getElementById("nm-cost").value),
          }),
        });
        closeModal();
        showToast(`Menu "${res.menu.name}" ditambahkan!`);
        const menuRes = await api(`/api/menus?restaurant_id=${encodeURIComponent(state.restaurantId)}`);
        state.menus = menuRes.menus || [];
        await loadAndRenderTab();
      } catch (err) {
        showToast(err.message, "error");
      }
    };
  }

  function closeModal() {
    document.getElementById("modal-backdrop").classList.add("hidden");
  }

  // -------------------------------------------------------------------------
  // TAB 3: PRODUCTION PLAN (HUMAN-IN-THE-LOOP)
  // -------------------------------------------------------------------------
  function renderProduction() {
    const fc = state.data.forecast;
    const ing = state.data.ingredients;
    const content = document.getElementById("app-content");
    if (!fc) return;

    const items = fc.forecasts || [];
    const approvedCnt = items.filter((i) => i.status !== "pending").length;
    const pctDone = items.length ? Math.round((approvedCnt / items.length) * 100) : 0;

    items.forEach((m) => {
      if (!state.planEdits[m.menu_id]) {
        state.planEdits[m.menu_id] = {
          qty: m.approved_production !== null && m.approved_production !== undefined
            ? m.approved_production
            : m.recommended_additional_production,
          note: m.manager_note || "",
        };
      }
    });

    const cardsHtml = items
      .map((m) => {
        const ed = state.planEdits[m.menu_id];
        const isAdjusted = Number(ed.qty) !== Number(m.recommended_additional_production);
        const btnLabel = isAdjusted
          ? `Simpan Penyesuaian (${ed.qty})`
          : m.status === "pending"
          ? `Setujui (${ed.qty})`
          : "Perbarui Approval";

        return `
      <div class="prod-card ${m.status !== "pending" ? "approved" : ""}">
        <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:10px;flex-wrap:wrap">
          <div>
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
              <h3 style="font-size:1.02rem;font-weight:700">${esc(m.menu_name)}</h3>
              ${statusBadge(m.status)}
              ${riskBadge(m.overproduction_risk)}
            </div>
            <div style="font-size:0.78rem;color:var(--muted);margin-top:4px">${esc(m.explanation)}</div>
          </div>
        </div>

        <div class="prod-body-bottom">
          <div class="formula-strip">
            <div class="formula-box">
              <span class="formula-lbl">Prediksi AI</span>
              <span class="formula-val num">${m.predicted_portions}</span>
            </div>
            <span class="formula-op" aria-hidden="true">+</span>
            <div class="formula-box">
              <span class="formula-lbl">Safety (${Math.round(Number(m.safety_stock_pct || 0))}%)</span>
              <span class="formula-val num">${m.safety_stock}</span>
            </div>
            <span class="formula-op" aria-hidden="true">−</span>
            <div class="formula-box">
              <span class="formula-lbl">Stok Awal</span>
              <span class="formula-val num">${m.available_portions}</span>
            </div>
            <span class="formula-op" aria-hidden="true">=</span>
            <div class="formula-box result">
              <span class="formula-lbl">Saran Masak</span>
              <span class="formula-val num">${m.recommended_additional_production} porsi</span>
            </div>
          </div>

          ${m.capped_reason ? `<div class="prod-cap-note">${esc(m.capped_reason)}</div>` : ""}

          <div class="prod-actions-row">
            <div class="stepper-wrap">
              <button class="stepper-btn" data-step="-1" data-mid="${esc(m.menu_id)}" type="button" aria-label="Kurangi 1 porsi">−</button>
              <input class="stepper-input num" type="number" min="0" data-qty-input="${esc(m.menu_id)}" value="${ed.qty}" />
              <button class="stepper-btn" data-step="1" data-mid="${esc(m.menu_id)}" type="button" aria-label="Tambah 1 porsi">+</button>
            </div>
            <button class="btn ${m.status === "pending" ? "btn-primary" : "btn-emerald"}" data-approve-mid="${esc(m.menu_id)}" type="button">${esc(btnLabel)}</button>
          </div>

          <input class="text-input prod-note-input" placeholder="Catatan dapur (opsional)..." data-note-input="${esc(m.menu_id)}" value="${esc(ed.note)}" />
        </div>
      </div>`;
      })
      .join("");

    const ingRows = (ing?.ingredients || [])
      .map(
        (i) => `
      <tr>
        <td>
          <strong>${esc(i.name)}</strong>
          <div style="font-size:0.75rem;color:var(--muted)">${esc(i.priority_note)}</div>
        </td>
        <td class="num"><strong>${i.required_qty} ${esc(i.unit)}</strong></td>
        <td class="num">${i.current_stock} ${esc(i.unit)}</td>
        <td class="num">${i.expiry_days_left} hari</td>
        <td>${ingStatusBadge(i.status)}</td>
      </tr>`
      )
      .join("");

    content.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Rencana Masak Dapur — ${esc(fc.target_date)}</h1>
          <p class="page-sub">AI memberikan saran transparan, manajer/chef tetap memegang keputusan akhir sebelum dapur mulai memasak.</p>
        </div>
        <div class="head-actions">
          <button class="btn btn-outline" id="btn-copy-wa" type="button">Salin Checklist Dapur</button>
          <button class="btn btn-outline" id="btn-print-plan" type="button">Cetak</button>
          <button class="btn btn-primary" id="btn-approve-all" type="button" ${approvedCnt === items.length ? "disabled" : ""}>
            Setujui Semua Saran AI
          </button>
        </div>
      </div>

      <section class="card">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:8px">
          <strong style="font-size:0.9rem">Progres Persetujuan Manajer</strong>
          <span class="num" style="font-size:0.88rem;font-weight:700;color:var(--forest)">${approvedCnt} / ${items.length} menu selesai (${pctDone}%)</span>
        </div>
        <div class="progress-track">
          <div class="progress-fill" style="width:${pctDone}%"></div>
        </div>
      </section>

      <section class="grid-2">${cardsHtml}</section>

      <section class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Kebutuhan Total Bahan Baku &amp; Prioritas FEFO</h2>
            <p class="card-desc">Dihitung otomatis dari resep seluruh porsi rencana masak di atas. Shortage: ${ing?.shortage_count || 0} · Segera kadaluwarsa: ${ing?.expiring_count || 0}</p>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Bahan Baku</th>
                <th>Butuh Masak</th>
                <th>Stok Gudang</th>
                <th>Sisa Umur</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>${ingRows}</tbody>
          </table>
        </div>
      </section>
    `;

    content.querySelectorAll("[data-step]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const mid = btn.dataset.mid;
        const delta = Number(btn.dataset.step);
        state.planEdits[mid].qty = Math.max(0, Number(state.planEdits[mid].qty || 0) + delta);
        renderProduction();
      });
    });

    content.querySelectorAll("[data-qty-input]").forEach((inp) => {
      inp.addEventListener("change", () => {
        const mid = inp.dataset.qtyInput;
        state.planEdits[mid].qty = Math.max(0, parseInt(inp.value || "0", 10));
        renderProduction();
      });
    });

    content.querySelectorAll("[data-note-input]").forEach((inp) => {
      inp.addEventListener("input", () => {
        state.planEdits[inp.dataset.noteInput].note = inp.value;
      });
    });

    content.querySelectorAll("[data-approve-mid]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const mid = btn.dataset.approveMid;
        const ed = state.planEdits[mid];
        try {
          await api("/api/recommendations/approve", {
            method: "POST",
            body: JSON.stringify({
              restaurant_id: state.restaurantId,
              target_date: state.targetDate,
              menu_id: mid,
              approved_production: Number(ed.qty),
              manager_note: ed.note || "",
            }),
          });
          showToast(`Rencana ${mid} (${ed.qty} porsi) tersimpan.`);
          await loadAndRenderTab();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });

    document.getElementById("btn-approve-all").addEventListener("click", async () => {
      try {
        const res = await api("/api/recommendations/approve-all", {
          method: "POST",
          body: JSON.stringify({
            restaurant_id: state.restaurantId,
            target_date: state.targetDate,
            manager_note: "Disetujui massal sesuai saran AI",
          }),
        });
        state.planEdits = {};
        showToast(`${res.approved_now} menu disetujui massal!`);
        await loadAndRenderTab();
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.getElementById("btn-print-plan").addEventListener("click", () => window.print());

    document.getElementById("btn-copy-wa").addEventListener("click", async () => {
      const restName = state.data.summary?.restaurant?.name || state.restaurantId;
      const lines = [
        `*CHECKLIST PREP DAPUR — ${restName}*`,
        `Tanggal: ${state.targetDate} (${fc.day_name})`,
        "",
        ...items.map((m) => {
          const qty = state.planEdits[m.menu_id]?.qty ?? m.recommended_additional_production;
          return `- ${m.menu_name}: *${qty} porsi* (${m.status === "pending" ? "Saran AI" : "Disetujui"})`;
        }),
      ];
      const text = lines.join("\n");
      try {
        await navigator.clipboard.writeText(text);
        showToast("Checklist dapur berhasil disalin ke clipboard!");
      } catch (_e) {
        showChecklistModal(text);
      }
    });
  }

  function showChecklistModal(text) {
    const modal = document.getElementById("modal-card");
    modal.innerHTML = `
      <div class="card-head">
        <h2>Checklist Dapur (Siap Kirim WhatsApp)</h2>
        <button class="btn btn-ghost btn-sm" id="modal-close-btn" type="button">Tutup</button>
      </div>
      <textarea class="textarea-input mono" rows="12" readonly>${esc(text)}</textarea>
    `;
    document.getElementById("modal-backdrop").classList.remove("hidden");
    document.getElementById("modal-close-btn").onclick = closeModal;
  }

  // -------------------------------------------------------------------------
  // TAB 4: WASTE MONITORING & DAILY INPUT
  // -------------------------------------------------------------------------
  function renderWaste() {
    const w = state.data.waste;
    const fc = state.data.forecast;
    const content = document.getElementById("app-content");
    if (!w) return;

    const sum = w.summary || {};
    const wd = state.wasteDraft;
    const sd = state.salesDraft;
    const selectedMenu = state.menus.find((m) => m.menu_id === wd.menu_id) || state.menus[0];

    let estKg = Number(wd.quantity || 0);
    if (selectedMenu) {
      if (wd.unit === "portion") estKg = estKg * Number(selectedMenu.portion_weight_kg);
      else if (wd.unit === "gram") estKg = estKg / 1000.0;
    }
    const estCost = selectedMenu
      ? Math.round((estKg / Number(selectedMenu.portion_weight_kg || 0.4)) * Number(selectedMenu.unit_cost || 15000))
      : 0;
    const estCo2 = (estKg * 2.5).toFixed(2);

    const salesMenu = state.menus.find((m) => m.menu_id === sd.menu_id) || state.menus[0];
    const unsoldPreview = Math.max(0, Number(sd.units_produced || 0) - Number(sd.units_sold || 0));
    const revPreview = salesMenu ? Number(sd.units_sold || 0) * Number(salesMenu.selling_price || 0) : 0;
    const wasteKgPreview = salesMenu ? (unsoldPreview * Number(salesMenu.portion_weight_kg || 0.4)).toFixed(2) : "0.00";

    const menuOptions = (list, activeId) =>
      list.map((m) => `<option value="${esc(m.menu_id)}" ${m.menu_id === activeId ? "selected" : ""}>${esc(m.name)}</option>`).join("");

    const maxStageKg = Math.max(1, ...(w.by_stage || []).map((x) => Number(x.total_kg || 0)));
    const stageBars = (w.by_stage || [])
      .map((st) => {
        const pct = Math.min(100, (Number(st.total_kg || 0) / maxStageKg) * 100);
        return `
      <div style="margin-bottom:11px">
        <div style="display:flex;justify-content:space-between;font-size:0.84rem;margin-bottom:4px">
          <span><strong>${esc(STAGE_LABELS[st.waste_stage] || st.waste_stage)}</strong></span>
          <span class="num">${st.total_kg} kg · ${fmtRp(st.total_cost)}</span>
        </div>
        <div class="progress-track">
          <div class="progress-fill" style="width:${pct.toFixed(1)}%;background:${st.waste_stage === "unsold_food" ? "var(--rose)" : st.waste_stage === "spoilage" ? "var(--amber)" : "var(--sky)"}"></div>
        </div>
      </div>`;
      })
      .join("");

    const logsHtml = (w.recent_logs || [])
      .slice(0, 12)
      .map(
        (l) => `
      <tr>
        <td class="num">${esc(l.date)}</td>
        <td><strong>${esc(l.menu_name)}</strong></td>
        <td><span class="pill ${l.waste_stage === "unsold_food" ? "pill-rose" : "pill-amber"}">${esc(STAGE_LABELS[l.waste_stage] || l.waste_stage)}</span></td>
        <td class="num">${l.quantity} kg</td>
        <td class="num">${fmtRp(l.estimated_cost)}</td>
        <td style="font-size:0.78rem;color:var(--muted)">${esc(l.staff_notes || l.reason)}</td>
      </tr>`
      )
      .join("");

    const formBody =
      state.wasteFormTab === "waste"
        ? `
      <form id="waste-entry-form" style="display:flex;flex-direction:column;gap:12px">
        <div class="form-field">
          <label for="w-menu">Pilih Menu</label>
          <select id="w-menu" class="select-input">${menuOptions(state.menus, wd.menu_id)}</select>
        </div>

        <div class="form-field">
          <label>Tahap Limbah (Stage)</label>
          <div class="chip-group">
            <button type="button" class="chip ${wd.waste_stage === "unsold_food" ? "active" : ""}" data-wstage="unsold_food">Tidak Terjual</button>
            <button type="button" class="chip ${wd.waste_stage === "spoilage" ? "active" : ""}" data-wstage="spoilage">Bahan Rusak / Expired</button>
            <button type="button" class="chip ${wd.waste_stage === "prep_waste" ? "active" : ""}" data-wstage="prep_waste">Sisa Persiapan</button>
          </div>
        </div>

        <div class="form-field">
          <label>Isi Cepat (Quick Tap)</label>
          <div class="chip-group">
            <button type="button" class="chip" data-wquick="1:portion">1 porsi</button>
            <button type="button" class="chip" data-wquick="2:portion">2 porsi</button>
            <button type="button" class="chip" data-wquick="5:portion">5 porsi</button>
            <button type="button" class="chip" data-wquick="0.5:kg">0.5 kg</button>
            <button type="button" class="chip" data-wquick="1:kg">1 kg</button>
          </div>
        </div>

        <div class="form-grid">
          <div class="form-field">
            <label for="w-qty">Jumlah</label>
            <input id="w-qty" type="number" step="0.1" min="0.1" class="text-input num" value="${wd.quantity}" required />
          </div>
          <div class="form-field">
            <label for="w-unit">Satuan</label>
            <select id="w-unit" class="select-input">
              <option value="portion" ${wd.unit === "portion" ? "selected" : ""}>Porsi</option>
              <option value="kg" ${wd.unit === "kg" ? "selected" : ""}>Kilogram (kg)</option>
              <option value="gram" ${wd.unit === "gram" ? "selected" : ""}>Gram</option>
            </select>
          </div>
        </div>

        <div class="form-field">
          <label for="w-notes">Catatan Staf (Opsional)</label>
          <input id="w-notes" class="text-input" value="${esc(wd.staff_notes)}" placeholder="Contoh: Hujan deras sore hari" />
        </div>

        <div class="card-soft" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;padding:10px 12px">
          <span style="font-size:0.82rem;color:var(--muted)">Estimasi dampak catatan ini:</span>
          <strong class="num" style="font-size:0.86rem;color:var(--rose)">${estKg.toFixed(2)} kg · ${fmtRp(estCost)} · ${estCo2} kg CO₂e</strong>
        </div>

        <button class="btn btn-primary" type="submit">Simpan Catatan Limbah</button>
      </form>`
        : `
      <form id="sales-entry-form" style="display:flex;flex-direction:column;gap:12px">
        <div class="form-field">
          <label for="s-menu">Pilih Menu</label>
          <select id="s-menu" class="select-input">${menuOptions(state.menus, sd.menu_id)}</select>
        </div>
        <div class="form-grid">
          <div class="form-field">
            <label for="s-prod">Total Diproduksi (porsi)</label>
            <input id="s-prod" type="number" min="0" class="text-input num" value="${sd.units_produced}" required />
          </div>
          <div class="form-field">
            <label for="s-sold">Aktual Terjual (porsi)</label>
            <input id="s-sold" type="number" min="0" class="text-input num" value="${sd.units_sold}" required />
          </div>
        </div>
        <div class="card-soft" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;padding:10px 12px">
          <span style="font-size:0.82rem">Omzet: <strong>${fmtRp(revPreview)}</strong></span>
          <span style="font-size:0.82rem">Sisa: <strong style="color:var(--rose)">${unsoldPreview} porsi (${wasteKgPreview} kg)</strong></span>
        </div>
        <label style="display:flex;align-items:center;gap:8px;font-size:0.84rem;cursor:pointer">
          <input id="s-retrain" type="checkbox" ${sd.auto_retrain ? "checked" : ""} />
          <span>Latih ulang model AI otomatis setelah menyimpan data aktual</span>
        </label>
        <button class="btn btn-primary" type="submit">Simpan Penjualan Aktual</button>
      </form>`;

    content.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Pantau Limbah &amp; Input Penjualan Harian</h1>
          <p class="page-sub">Catat makanan tersisa, bahan rusak, atau penjualan aktual agar AI terus belajar dari kondisi nyata restoran.</p>
        </div>
        <div class="head-actions">
          <a class="btn btn-outline" href="/api/export/sales.csv?restaurant_id=${encodeURIComponent(state.restaurantId)}" download>Unduh CSV Penjualan</a>
          <a class="btn btn-outline" href="/api/export/waste.csv?restaurant_id=${encodeURIComponent(state.restaurantId)}" download>Unduh CSV Limbah</a>
        </div>
      </div>

      <section class="grid-4">
        <div class="kpi-card">
          <div class="kpi-label">Total Limbah (30 Hari)</div>
          <div class="kpi-val num" style="color:var(--rose)">${sum.total_kg || 0} kg</div>
          <div class="kpi-sub">${fmtNum(sum.total_portions || 0)} porsi tercatat</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Estimasi Kerugian Biaya</div>
          <div class="kpi-val num">${fmtRp(sum.total_cost || 0)}</div>
          <div class="kpi-sub">${fmtNum(sum.record_count || 0)} kejadian limbah</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Jejak Emisi (SDG #13)</div>
          <div class="kpi-val num">${sum.co2e_kg || 0} kg CO₂e</div>
          <div class="kpi-sub">Estimasi 2.5 kg CO₂e / kg food waste</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Menu Penyumbang Terbesar</div>
          <div class="kpi-val" style="font-size:1.1rem">${esc(w.by_menu?.[0]?.menu_name || "-")}</div>
          <div class="kpi-sub">${w.by_menu?.[0] ? `${w.by_menu[0].total_kg} kg · ${fmtRp(w.by_menu[0].total_cost)}` : ""}</div>
        </div>
      </section>

      <section class="grid-main-side">
        <div class="card">
          <div class="card-head">
            <h2 class="card-title">Tren Food Waste Harian (kg)</h2>
          </div>
          <div id="waste-trend-chart"></div>
          <div style="margin-top:18px">
            <h3 style="font-size:0.92rem;margin-bottom:10px">Sebaran Limbah per Tahap</h3>
            ${stageBars}
          </div>
        </div>

        <div class="card">
          <div class="card-head">
            <div class="seg-tabs">
              <button class="seg-btn ${state.wasteFormTab === "waste" ? "active" : ""}" data-wtab="waste" type="button">Catat Limbah</button>
              <button class="seg-btn ${state.wasteFormTab === "sales" ? "active" : ""}" data-wtab="sales" type="button">Input Penjualan</button>
            </div>
          </div>
          ${formBody}
        </div>
      </section>

      <section class="card">
        <div class="card-head">
          <h2 class="card-title">Log Limbah Terbaru</h2>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Tanggal</th>
                <th>Menu</th>
                <th>Tahap</th>
                <th>Berat</th>
                <th>Biaya</th>
                <th>Catatan</th>
              </tr>
            </thead>
            <tbody>${logsHtml}</tbody>
          </table>
        </div>
      </section>
    `;

    buildDualLineSvg("waste-trend-chart", w.trend || [], {
      k1: "unsold_kg",
      k2: "waste_kg",
      l1: "Limbah Tidak Terjual (kg)",
      l2: "Total Semua Limbah (kg)",
      c1: "#D97706",
      c2: "#DC2626",
      dash1: "4,3",
      formatTip: (d) =>
        `<strong>${esc(d.date)}</strong><br/>Total Limbah: ${d.waste_kg} kg<br/>Tidak Terjual: ${d.unsold_kg} kg<br/>Biaya: ${fmtRp(d.waste_cost)}`,
    });

    content.querySelectorAll("[data-wtab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.wasteFormTab = btn.dataset.wtab;
        if (state.wasteFormTab === "sales" && fc?.forecasts) {
          const match = fc.forecasts.find((x) => x.menu_id === state.salesDraft.menu_id);
          if (match) {
            state.salesDraft.units_produced = match.approved_production ?? match.recommended_additional_production;
          }
        }
        renderWaste();
      });
    });

    if (state.wasteFormTab === "waste") {
      document.getElementById("w-menu").addEventListener("change", (e) => {
        state.wasteDraft.menu_id = e.target.value;
        renderWaste();
      });
      content.querySelectorAll("[data-wstage]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.wasteDraft.waste_stage = btn.dataset.wstage;
          renderWaste();
        });
      });
      content.querySelectorAll("[data-wquick]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const [q, u] = btn.dataset.wquick.split(":");
          state.wasteDraft.quantity = Number(q);
          state.wasteDraft.unit = u;
          renderWaste();
        });
      });
      document.getElementById("w-qty").addEventListener("input", (e) => {
        state.wasteDraft.quantity = Number(e.target.value || 0);
        renderWaste();
      });
      document.getElementById("w-unit").addEventListener("change", (e) => {
        state.wasteDraft.unit = e.target.value;
        renderWaste();
      });
      document.getElementById("w-notes").addEventListener("input", (e) => {
        state.wasteDraft.staff_notes = e.target.value;
      });
      document.getElementById("waste-entry-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          const res = await api("/api/waste", {
            method: "POST",
            body: JSON.stringify({
              restaurant_id: state.restaurantId,
              date: state.targetDate,
              menu_id: state.wasteDraft.menu_id,
              quantity: Number(state.wasteDraft.quantity),
              unit: state.wasteDraft.unit,
              waste_stage: state.wasteDraft.waste_stage,
              reason: state.wasteDraft.waste_stage === "spoilage" ? "ingredient_expired" : "not_sold",
              disposal_method: "compost",
              staff_notes: state.wasteDraft.staff_notes || "Dicatat dari dashboard",
            }),
          });
          showToast(`Limbah tercatat (${res.quantity_kg} kg · ${fmtRp(res.estimated_cost)}).`);
          state.wasteDraft.staff_notes = "";
          await loadAndRenderTab();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    } else {
      document.getElementById("s-menu").addEventListener("change", (e) => {
        state.salesDraft.menu_id = e.target.value;
        const match = fc?.forecasts?.find((x) => x.menu_id === e.target.value);
        if (match) {
          state.salesDraft.units_produced = match.approved_production ?? match.recommended_additional_production;
        }
        renderWaste();
      });
      document.getElementById("s-prod").addEventListener("input", (e) => {
        state.salesDraft.units_produced = Number(e.target.value || 0);
        renderWaste();
      });
      document.getElementById("s-sold").addEventListener("input", (e) => {
        state.salesDraft.units_sold = Number(e.target.value || 0);
        renderWaste();
      });
      document.getElementById("s-retrain").addEventListener("change", (e) => {
        state.salesDraft.auto_retrain = e.target.checked;
      });
      document.getElementById("sales-entry-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          const res = await api("/api/sales", {
            method: "POST",
            body: JSON.stringify({
              restaurant_id: state.restaurantId,
              date: state.targetDate,
              menu_id: state.salesDraft.menu_id,
              units_sold: Number(state.salesDraft.units_sold),
              units_produced: Number(state.salesDraft.units_produced),
              weather: state.forecastCtx.weather,
              has_promo: state.forecastCtx.has_promo,
              is_holiday: state.forecastCtx.is_holiday,
              local_event: state.forecastCtx.local_event,
            }),
          });
          if (state.salesDraft.auto_retrain) {
            await api(`/api/models/retrain?restaurant_id=${encodeURIComponent(state.restaurantId)}`, { method: "POST" });
            showToast(`Penjualan tersimpan (${fmtRp(res.revenue)}) & AI dilatih ulang!`);
          } else {
            showToast(`Penjualan tersimpan (Omzet ${fmtRp(res.revenue)}, sisa ${res.unsold_units} porsi).`);
          }
          await loadAndRenderTab();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    }
  }

  // -------------------------------------------------------------------------
  // TAB 5: STUDIO MODEL AI
  // -------------------------------------------------------------------------
  function renderAiStudio() {
    const ev = state.data.evaluation;
    const content = document.getElementById("app-content");
    if (!ev) return;

    const cfg = state.trainCfg;
    const imp = ev.impact_simulation || {};
    const tuneRes =
      state.lastTuneResult && state.lastTuneResult.restaurant_id === state.restaurantId
        ? state.lastTuneResult
        : null;

    const modelRows = (ev.models || [])
      .map((m) => {
        const isActive = m.model_version === ev.active_model_version;
        return `
      <tr class="${isActive ? "row-highlight" : ""}">
        <td>
          <strong>${esc(m.model_name)}</strong>
          ${isActive ? '<span class="pill pill-emerald" style="margin-left:6px">AKTIF</span>' : ""}
          <div style="font-size:0.75rem;color:var(--muted)">${esc(m.model_version)}</div>
        </td>
        <td class="num">${m.mae}</td>
        <td class="num">${m.rmse}</td>
        <td class="num"><strong>${m.wape}%</strong></td>
        <td class="num">${m.overproduction_rate}%</td>
        <td class="num">${m.stockout_rate}%</td>
      </tr>`;
      })
      .join("");

    const maxImp = Math.max(1, ...(ev.feature_importance || []).map((x) => Number(x.importance || 0)));
    const fiHtml = (ev.feature_importance || [])
      .map((f) => {
        const wPct = Math.min(100, (Number(f.importance) / maxImp) * 100);
        return `
      <div style="margin-bottom:9px">
        <div style="display:flex;justify-content:space-between;font-size:0.82rem;margin-bottom:3px">
          <span>${esc(FEATURE_LABELS[f.feature] || f.feature)}</span>
          <strong class="num">${f.importance}%</strong>
        </div>
        <div class="progress-track">
          <div class="progress-fill" style="width:${wPct.toFixed(1)}%"></div>
        </div>
      </div>`;
      })
      .join("");

    const runsHtml = (ev.training_history || [])
      .slice(0, 6)
      .map((r) => {
        const src = String(r.trigger_source || "api");
        const isHighlight = src === "auto_tune" || src === "ui";
        return `
      <tr>
        <td class="num" style="font-size:0.78rem">${esc(r.created_at)}</td>
        <td><span class="pill ${isHighlight ? "pill-emerald" : "pill-neutral"}">${esc(src.toUpperCase())}</span></td>
        <td><strong>${esc(r.active_model_name)}</strong></td>
        <td class="num">${r.best_wape}%</td>
        <td class="num">${r.best_mae}</td>
        <td style="font-size:0.76rem;color:var(--muted)">${esc(r.notes)}</td>
      </tr>`;
      })
      .join("");

    const tuneTrialsCard = tuneRes?.trials?.length
      ? `
      <section class="card" style="border-color:#A7F3D0">
        <div class="card-head">
          <div>
            <h2 class="card-title">Hasil Auto-Tune Hyperparameter (Validasi Internal Bebas Leakage)</h2>
            <p class="card-desc">
              Profil terpilih: <strong>${esc(tuneRes.selected_profile)}</strong> · Model aktif: <strong>${esc(tuneRes.active_model_name)}</strong> (WAPE ${tuneRes.after_metrics?.wape ?? "-"}%)
            </p>
          </div>
          <span class="pill pill-emerald">Validasi Internal ${tuneRes.inner_val_days} Hari</span>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr><th>Profil</th><th>Model</th><th>Inner-Val WAPE</th><th>Inner-Val MAE</th><th>Inner-Val RMSE</th></tr>
            </thead>
            <tbody>
              ${tuneRes.trials
                .map(
                  (t, idx) => `
                <tr class="${idx === 0 ? "row-highlight" : ""}">
                  <td><strong>${esc(t.profile)}</strong> ${idx === 0 ? '<span class="pill pill-emerald">TERPILIH</span>' : ""}</td>
                  <td>${esc(t.model_name)}</td>
                  <td class="num">${t.inner_val_wape}%</td>
                  <td class="num">${t.inner_val_mae}</td>
                  <td class="num">${t.inner_val_rmse}</td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </section>`
      : "";

    content.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Studio Model AI</h1>
          <p class="page-sub">Latih, evaluasi, dan optimalkan model prediksi permintaan AI secara kronologis tanpa data leakage.</p>
        </div>
        <div class="head-actions">
          <span class="pill pill-emerald" style="align-self:center">Engine: ${esc(ev.engine)}</span>
          <button class="btn btn-primary" id="btn-ai-autotune" type="button" ${state.aiRunning ? "disabled" : ""}>
            ${state.aiRunning ? "Sedang Auto-Tune..." : "Auto-Tune & Latih Model AI"}
          </button>
        </div>
      </div>

      ${tuneTrialsCard}

      <section class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Pelatihan AI Kustom</h2>
            <p class="card-desc">Ubah parameter Random Forest &amp; Gradient Boosting lalu latih ulang model prediksi cabang ini.</p>
          </div>
        </div>
        <div class="grid-4" style="margin-bottom:14px">
          <div class="form-field">
            <label for="tr-rf-n">Random Forest Trees (<span id="lbl-rf-n">${cfg.rf_n_estimators}</span>)</label>
            <input id="tr-rf-n" type="range" min="16" max="80" step="4" value="${cfg.rf_n_estimators}" />
          </div>
          <div class="form-field">
            <label for="tr-rf-d">RF Max Depth (<span id="lbl-rf-d">${cfg.rf_max_depth}</span>)</label>
            <input id="tr-rf-d" type="range" min="3" max="10" step="1" value="${cfg.rf_max_depth}" />
          </div>
          <div class="form-field">
            <label for="tr-gb-n">Gradient Boosting Trees (<span id="lbl-gb-n">${cfg.gb_n_estimators}</span>)</label>
            <input id="tr-gb-n" type="range" min="16" max="80" step="4" value="${cfg.gb_n_estimators}" />
          </div>
          <div class="form-field">
            <label for="tr-model">Pilihan Model</label>
            <select id="tr-model" class="select-input">
              <option value="auto" ${cfg.model_override === "auto" ? "selected" : ""}>Otomatis (WAPE Terendah)</option>
              <option value="ensemble-context-v1" ${cfg.model_override === "ensemble-context-v1" ? "selected" : ""}>Hybrid Ensemble (RF + GB)</option>
              <option value="rf-context-v1" ${cfg.model_override === "rf-context-v1" ? "selected" : ""}>Random Forest Regressor</option>
              <option value="gb-context-v1" ${cfg.model_override === "gb-context-v1" ? "selected" : ""}>Gradient Boosting Regressor</option>
            </select>
          </div>
        </div>
        <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
          <button class="btn btn-emerald" id="btn-ai-custom-train" type="button" ${state.aiRunning ? "disabled" : ""}>
            ${state.aiRunning ? "Sedang Melatih..." : "Latih Model Sekarang"}
          </button>
          <span style="font-size:0.8rem;color:var(--muted)">Terakhir dilatih: <strong>${esc(ev.trained_at)}</strong> (${ev.train_duration_ms || 0} ms)</span>
        </div>
      </section>

      <section class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Perbandingan Evaluasi Model (Holdout Kronologis 28 Hari)</h2>
            <p class="card-desc">WAPE = persentase rata-rata kesalahan total porsi (semakin kecil semakin akurat).</p>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Model</th>
                <th>MAE (porsi) <span class="help-tip" title="Mean Absolute Error: rata-rata selisih porsi prediksi vs aktual">?</span></th>
                <th>RMSE</th>
                <th>WAPE (%) <span class="help-tip" title="Weighted Absolute Percentage Error: error persentase utama">?</span></th>
                <th>Overproduction</th>
                <th>Stockout Rate</th>
              </tr>
            </thead>
            <tbody>${modelRows}</tbody>
          </table>
        </div>
      </section>

      <section class="grid-main-side">
        <div class="card">
          <div class="card-head">
            <h2 class="card-title">Backtest 28 Hari: Aktual Terjual vs Prediksi AI</h2>
          </div>
          <div id="ai-backtest-chart"></div>
        </div>
        <div class="card">
          <div class="card-head">
            <h2 class="card-title">Faktor Paling Berpengaruh (Feature Importance)</h2>
          </div>
          ${fiHtml}
        </div>
      </section>

      <section class="grid-3">
        <div class="kpi-card">
          <div class="kpi-label">Pengurangan Food Waste (SDG #12)</div>
          <div class="kpi-val num" style="color:var(--emerald)">-${imp.waste_reduction_pct}% (${imp.waste_saved_kg} kg)</div>
          <div class="kpi-sub">Manual ${imp.manual_waste_kg} kg → AI ${imp.ai_simulated_waste_kg} kg (28 hari uji)</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Penghematan Biaya Bahan</div>
          <div class="kpi-val num">${fmtRp(imp.cost_saved_idr)}</div>
          <div class="kpi-sub">${esc(imp.methodology_note)}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Emisi Gas Rumah Kaca Dicegah (SDG #13)</div>
          <div class="kpi-val num" style="color:var(--forest)">${imp.estimated_co2e_saved_kg} kg CO₂e</div>
          <div class="kpi-sub">Estimasi berbasis faktor emisi 2.5 kg CO₂e / kg food waste</div>
        </div>
      </section>

      <section class="card">
        <div class="card-head">
          <h2 class="card-title">Riwayat Pelatihan Model</h2>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Waktu</th>
                <th>Sumber</th>
                <th>Model Aktif</th>
                <th>WAPE</th>
                <th>MAE</th>
                <th>Catatan</th>
              </tr>
            </thead>
            <tbody>${runsHtml}</tbody>
          </table>
        </div>
      </section>
    `;

    buildDualLineSvg("ai-backtest-chart", ev.daily_backtest || [], {
      k1: "baseline_forecast",
      k2: "ai_forecast",
      l1: "Baseline (Same-DOW)",
      l2: `Prediksi AI (${ev.active_model_version})`,
      c1: "#78716C",
      c2: "#059669",
      dash1: "5,4",
      formatTip: (d) =>
        `<strong>${esc(d.date)}</strong><br/>Aktual Terjual: ${d.actual_sold} porsi<br/>Prediksi AI: ${d.ai_forecast} porsi<br/>Baseline: ${d.baseline_forecast} porsi`,
    });

    document.getElementById("tr-rf-n").addEventListener("input", (e) => {
      state.trainCfg.rf_n_estimators = Number(e.target.value);
      document.getElementById("lbl-rf-n").textContent = e.target.value;
    });
    document.getElementById("tr-rf-d").addEventListener("input", (e) => {
      state.trainCfg.rf_max_depth = Number(e.target.value);
      document.getElementById("lbl-rf-d").textContent = e.target.value;
    });
    document.getElementById("tr-gb-n").addEventListener("input", (e) => {
      state.trainCfg.gb_n_estimators = Number(e.target.value);
      document.getElementById("lbl-gb-n").textContent = e.target.value;
    });
    document.getElementById("tr-model").addEventListener("change", (e) => {
      state.trainCfg.model_override = e.target.value;
    });

    document.getElementById("btn-ai-autotune").addEventListener("click", runAutoTune);
    document.getElementById("btn-ai-custom-train").addEventListener("click", runCustomTrain);
  }

  async function runAutoTune() {
    state.aiRunning = true;
    renderAiStudio();
    try {
      const res = await api(`/api/models/tune?restaurant_id=${encodeURIComponent(state.restaurantId)}`, {
        method: "POST",
      });
      state.lastTuneResult = res;
      const wape = res.after_metrics?.wape;
      showToast(`Auto-Tune selesai! Model: ${res.active_model_name}${wape !== undefined ? ` (WAPE ${wape}%)` : ""}`);
      await loadAndRenderTab();
    } catch (err) {
      showToast(`Auto-Tune gagal: ${err.message}`, "error");
    } finally {
      state.aiRunning = false;
      renderAiStudio();
    }
  }

  async function runCustomTrain() {
    state.aiRunning = true;
    renderAiStudio();
    try {
      const res = await api("/api/models/train", {
        method: "POST",
        body: JSON.stringify({
          restaurant_id: state.restaurantId,
          rf_n_estimators: state.trainCfg.rf_n_estimators,
          rf_max_depth: state.trainCfg.rf_max_depth,
          gb_n_estimators: state.trainCfg.gb_n_estimators,
          gb_learning_rate: state.trainCfg.gb_learning_rate,
          gb_max_depth: state.trainCfg.gb_max_depth,
          test_days: state.trainCfg.test_days,
          model_override: state.trainCfg.model_override,
          trigger_source: "ui",
        }),
      });
      const activeVer = res.active_model_version || "";
      const wape = res.models?.find((m) => m.model_version === activeVer)?.wape;
      showToast(`Pelatihan AI selesai! Model: ${res.active_model_name}${wape !== undefined ? ` (WAPE ${wape}%)` : ""}`);
      await loadAndRenderTab();
    } catch (err) {
      showToast(`Pelatihan gagal: ${err.message}`, "error");
    } finally {
      state.aiRunning = false;
      renderAiStudio();
    }
  }

  document.addEventListener("DOMContentLoaded", initApp);
})();
