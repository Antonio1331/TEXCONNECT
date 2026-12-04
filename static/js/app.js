document.addEventListener("DOMContentLoaded", () => {
  // 1. Тема (Светлая / Тёмная)
  const savedTheme = localStorage.getItem("tex_theme") || "light";
  document.documentElement.setAttribute("data-theme", savedTheme);
  updateThemeButtons(savedTheme);

  document.querySelectorAll("[data-set-theme]").forEach(btn => {
    btn.addEventListener("click", () => {
      const theme = btn.getAttribute("data-set-theme");
      document.documentElement.setAttribute("data-theme", theme);
      localStorage.setItem("tex_theme", theme);
      updateThemeButtons(theme);
    });
  });

  // 2. Язык (UZ / RU / EN)
  const savedLang = localStorage.getItem("tex_lang") || "ru";
  applyLanguage(savedLang);

  document.querySelectorAll("[data-set-lang]").forEach(btn => {
    btn.addEventListener("click", () => {
      const lang = btn.getAttribute("data-set-lang");
      localStorage.setItem("tex_lang", lang);
      applyLanguage(lang);
      if (typeof runCalculation === "function") runCalculation();
    });
  });

  // 3. Автозапуск расчёта, если на странице есть форма калькулятора
  if (document.getElementById("calc-form")) {
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get("demo") === "1") {
      loadDemoPreset();
    } else {
      runCalculation();
    }
  }
});

function updateThemeButtons(theme) {
  document.querySelectorAll("[data-set-theme]").forEach(b => {
    b.classList.toggle("active", b.getAttribute("data-set-theme") === theme);
  });
}

function applyLanguage(lang) {
  const dict = I18N[lang] || I18N.ru;
  document.querySelectorAll("[data-set-lang]").forEach(b => {
    b.classList.toggle("active", b.getAttribute("data-set-lang") === lang);
  });
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const key = el.getAttribute("data-i18n");
    if (dict[key]) el.textContent = dict[key];
  });
}

function loadDemoPreset() {
  const f = document.getElementById("inp-factory");
  const g = document.getElementById("inp-garment");
  const q = document.getElementById("inp-qty");
  const d = document.getElementById("inp-days");
  const e = document.getElementById("inp-eff");
  if (f) f.value = "1";
  if (g) g.value = "tshirt";
  if (q) q.value = "20000";
  if (d) d.value = "21";
  if (e) e.value = "0.70";
  runCalculation();
}

async function runCalculation() {
  const form = document.getElementById("calc-form");
  if (!form) return;

  const lang = localStorage.getItem("tex_lang") || "ru";
  const dict = I18N[lang] || I18N.ru;

  const payload = {
    factory_id: document.getElementById("inp-factory")?.value || 1,
    garment: document.getElementById("inp-garment")?.value || "tshirt",
    quantity: document.getElementById("inp-qty")?.value || 20000,
    days: document.getElementById("inp-days")?.value || 21,
    efficiency: document.getElementById("inp-eff")?.value || 0.70,
  };

  const res = await fetch("/api/calculate/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();

  // Обновляем сводку формулы
  const metaEl = document.getElementById("calc-meta");
  if (metaEl) {
    metaEl.textContent = `D = ${data.work_days} work days | h = ${data.shift_hours}h | E = ${data.efficiency} | 1 worker = ${data.eff_hours_per_worker} eff.h`;
  }

  // Рендер таблицы этапов (для кабинета фабрики)
  const tbody = document.getElementById("calc-tbody");
  if (tbody) {
    const stages = [
      { key: "cutting", label: dict.stage_cutting },
      { key: "sewing", label: dict.stage_sewing },
      { key: "finishing", label: dict.stage_finishing },
    ];
    tbody.innerHTML = stages.map(st => {
      const row = data.breakdown[st.key];
      const badgeClass = row.final_deficit > 0 ? "badge-err" : (row.raw_deficit > 0 ? "badge-warn" : "badge-ok");
      return `
        <tr>
          <td><strong>${st.label}</strong></td>
          <td class="num">${row.smv.toFixed(1)}</td>
          <td class="num">${row.hours_needed.toLocaleString("ru-RU")}</td>
          <td class="num">${row.workers_needed}</td>
          <td class="num">${row.workers_have}</td>
          <td class="num">+${row.pool_available}</td>
          <td class="num"><span class="badge ${badgeClass}">${row.final_deficit}</span></td>
        </tr>
      `;
    }).join("");
  }

  // Рендер 3 решений
  const solEl = document.getElementById("solutions-box");
  if (solEl) {
    const allCandidates = [
      ...data.breakdown.cutting.candidates,
      ...data.breakdown.sewing.candidates,
      ...data.breakdown.finishing.candidates,
    ];
    solEl.innerHTML = `
      <div class="panel">
        <div class="panel-header"><span class="panel-title">${dict.sol_1_title}</span></div>
        ${allCandidates.length ? allCandidates.map(c => `
          <div style="display:flex; justify-content:space-between; align-items:center; padding:6px 0; border-bottom:1px solid var(--border);">
            <div>
              <strong>${c.name}</strong><br>
              <span class="mono" style="font-size:11px; color:var(--text-muted);">${c.skill} · Score ${c.score}%</span>
            </div>
            <button class="btn" onclick="this.textContent='${dict.booked}'; this.classList.add('badge-ok');">${dict.btn_book}</button>
          </div>
        `).join("") : `<p style="color:var(--text-muted)">Дефицита нет / No deficit</p>`}
      </div>
      <div class="panel">
        <div class="panel-header"><span class="panel-title">${dict.sol_2_title}</span></div>
        <div class="kpi-val">+${data.solutions.shift_extra_days} d.</div>
        <p style="color:var(--text-muted); font-size:13px;">
          Новый срок: <strong class="mono">${data.solutions.new_cal_days}</strong> календ. дней (${data.solutions.new_work_days} раб. дней) без найма доп. людей.
        </p>
      </div>
      <div class="panel">
        <div class="panel-header"><span class="panel-title">${dict.sol_3_title}</span></div>
        <div class="kpi-val">${data.solutions.subcontract_qty.toLocaleString("ru-RU")} pcs</div>
        <p style="color:var(--text-muted); font-size:13px;">
          Передать избыток объёма партнёру: <strong>${data.solutions.partner_factory}</strong> для сдачи точно в срок.
        </p>
      </div>
    `;
  }

  // Рендер рейтинга фабрик (для страницы заказчика)
  const rankEl = document.getElementById("buyers-ranking");
  if (rankEl && data.ranking) {
    rankEl.innerHTML = data.ranking.map(f => {
      const statusBadge = f.total_deficit === 0
        ? `<span class="badge badge-ok">READY IN TIME</span>`
        : `<span class="badge badge-warn">DEFICIT: ${f.total_deficit} STAFF (+${f.new_cal_days - data.cal_days}d)</span>`;
      return `
        <div class="panel" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
          <div>
            <div style="display:flex; align-items:center; gap:8px;">
              <strong style="font-size:16px;">${f.name}</strong>
              <span class="badge">${f.district}</span>
              ${statusBadge}
            </div>
            <div class="mono" style="font-size:12px; color:var(--text-muted); margin-top:6px;">
              Free lines: ${f.lines_free} | Completed orders: ${f.verified_orders} | TG Sync: ${f.last_sync_days}d ago
            </div>
          </div>
          <div style="display:flex; gap:8px;">
            <a href="/factories/?demo=1" class="btn">Открыть расчёт цеха</a>
            <button class="btn btn-primary" onclick="alert('Заявка отправлена на ${f.name}')">Отправить заявку</button>
          </div>
        </div>
      `;
    }).join("");
  }
}

function showToast(message) {
  const container = document.getElementById("toast-container");
  if (!container) return;
  const el = document.createElement("div");
  el.className = "toast";
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => el.remove(), 3500);
}

function openDrawer(id) {
  document.getElementById("drawer-backdrop")?.classList.add("open");
  document.getElementById(id)?.classList.add("open");
}

function closeDrawer() {
  document.getElementById("drawer-backdrop")?.classList.remove("open");
  document.querySelectorAll(".drawer").forEach(d => d.classList.remove("open"));
}

function confirmTgSync() {
  const res = document.getElementById("tg-sync-result");
  if (res) {
    res.textContent = "✓ Статус мощностей обновлён в базе (актуальность: 0 дн. назад)";
  }
  showToast("Telegram Sync: свободные линии фабрики подтверждены");
}