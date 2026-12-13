// Live GitHub contribution & repository analytics dashboard
const USERNAME = "Itsme-Debapriya";
const EXTRA_REPOS = ["TeamAurevia6/Aurevia"];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// Live sync with URL theme param (from GitHub) or system/browser color scheme
const lightMedia = window.matchMedia && window.matchMedia("(prefers-color-scheme: light)");
const urlTheme = new URLSearchParams(window.location.search).get("theme");
const syncSystemTheme = (matches) => {
  document.documentElement.setAttribute("data-theme", matches ? "light" : "dark");
};
if (urlTheme === "light" || urlTheme === "dark") {
  document.documentElement.setAttribute("data-theme", urlTheme);
} else if (lightMedia) {
  syncSystemTheme(lightMedia.matches);
}
if (lightMedia) {
  if (lightMedia.addEventListener) {
    lightMedia.addEventListener("change", (e) => syncSystemTheme(e.matches));
  } else if (lightMedia.addListener) {
    lightMedia.addListener((e) => syncSystemTheme(e.matches));
  }
}

const state = {
  byYear: {},
  years: [],
  repos: [],
  selectedYear: null,
  selectedMonth: null,
  selectedDate: null
};

const tooltip = document.getElementById("tooltip");
const showTip = (e, text) => {
  tooltip.textContent = text;
  tooltip.style.left = `${e.clientX}px`;
  tooltip.style.top = `${e.clientY}px`;
  tooltip.classList.add("visible");
};
const hideTip = () => tooltip.classList.remove("visible");

async function loadLiveData() {
  const [contribRes, reposRes, aureviaRes] = await Promise.all([
    fetch(`https://github-contributions-api.jogruber.de/v4/${USERNAME}`),
    fetch(`https://api.github.com/users/${USERNAME}/repos?per_page=100`),
    fetch(`https://api.github.com/repos/${EXTRA_REPOS[0]}`).catch(() => null)
  ]);

  const contribJson = await contribRes.json();
  let repos = reposRes.ok ? await reposRes.json() : [];
  if (aureviaRes && aureviaRes.ok) {
    const extra = await aureviaRes.json();
    if (!repos.some((r) => r.full_name === extra.full_name)) repos.push(extra);
  }

  const byYear = {};
  for (const item of contribJson.contributions || []) {
    const yr = item.date.slice(0, 4);
    if (!byYear[yr]) byYear[yr] = { days: {}, total: 0 };
    byYear[yr].days[item.date] = item;
    byYear[yr].total += item.count;
  }

  // Ensure totals match official yearly totals if provided
  for (const [yr, tot] of Object.entries(contribJson.total || {})) {
    if (byYear[yr]) byYear[yr].total = tot;
  }

  state.byYear = byYear;
  state.years = Object.keys(byYear).sort((a, b) => Number(b) - Number(a));
  state.repos = repos;
  state.selectedYear = state.years[0] || String(new Date().getFullYear());

  renderAll();
}

function getYearRepos(yr) {
  return state.repos.filter(
    (r) => (r.created_at || "").startsWith(yr) || (r.pushed_at || "").startsWith(yr)
  );
}

function renderYearSelector() {
  const primaryEl = document.getElementById("primaryYears");
  const olderWrap = document.getElementById("olderWrap");
  const olderEl = document.getElementById("olderYears");
  const olderSummary = document.getElementById("olderSummary");

  primaryEl.innerHTML = "";
  olderEl.innerHTML = "";

  const recent = state.years.slice(0, 3);
  const older = state.years.slice(3);

  const makeBtn = (yr) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "year-btn" + (yr === state.selectedYear ? " active" : "");
    btn.innerHTML = `<span>${yr}</span><span class="cnt">${state.byYear[yr].total} contribs</span>`;
    btn.addEventListener("click", () => {
      state.selectedYear = yr;
      state.selectedMonth = null;
      state.selectedDate = null;
      renderAll();
    });
    return btn;
  };

  recent.forEach((yr) => primaryEl.appendChild(makeBtn(yr)));

  if (older.length > 0) {
    olderWrap.style.display = "block";
    olderSummary.textContent = `Older Years (${older.join(", ")})`;
    if (older.includes(state.selectedYear)) olderWrap.open = true;
    older.forEach((yr) => olderEl.appendChild(makeBtn(yr)));
  } else {
    olderWrap.style.display = "none";
  }
}

function renderSummary() {
  const yr = state.selectedYear;
  const yrObj = state.byYear[yr] || { days: {}, total: 0 };
  const activeDays = Object.values(yrObj.days).filter((d) => d.count > 0);

  const monthlyTotals = Array(12).fill(0);
  Object.values(yrObj.days).forEach((d) => {
    const m = parseInt(d.date.slice(5, 7), 10) - 1;
    monthlyTotals[m] += d.count;
  });
  const maxVal = Math.max(...monthlyTotals, 0);
  const peakIdx = monthlyTotals.indexOf(maxVal);

  const allTimeTotal = state.years.reduce((sum, y) => sum + state.byYear[y].total, 0);
  const yrRepos = getYearRepos(yr);

  document.getElementById("statYear").textContent = yr;
  document.getElementById("statYearSub").textContent = `${yrRepos.length} active repositories`;
  document.getElementById("statYearContribs").textContent = yrObj.total;
  document.getElementById("statActiveDays").textContent = `${activeDays.length} active days`;
  document.getElementById("statPeakMonth").textContent = maxVal > 0 ? `${MONTHS[peakIdx]} (${maxVal})` : "None";
  document.getElementById("statPeakSub").textContent = `Highest activity month in ${yr}`;
  document.getElementById("statAllTime").textContent = allTimeTotal;
  document.getElementById("statRepoCount").textContent = `${state.repos.length} public repos tracked`;
  document.getElementById("graphTitle").textContent = `${yr} Contribution Graph & Activity`;
}

function renderHeatmap() {
  const yr = Number(state.selectedYear);
  const yrObj = state.byYear[String(yr)] || { days: {} };
  const monthsRow = document.getElementById("monthsRow");
  const weeksGrid = document.getElementById("weeksGrid");
  monthsRow.innerHTML = "<span></span>";
  weeksGrid.innerHTML = "";

  const jan1 = new Date(Date.UTC(yr, 0, 1));
  const dec31 = new Date(Date.UTC(yr, 11, 31));
  const startDate = new Date(jan1);
  startDate.setUTCDate(jan1.getUTCDate() - jan1.getUTCDay());

  const cur = new Date(startDate);
  const placedMonths = new Set();

  for (let w = 0; w < 53; w++) {
    const col = document.createElement("div");
    col.className = "week-col";
    let monthLabel = "";

    for (let r = 0; r < 7; r++) {
      const iso = cur.toISOString().slice(0, 10);
      const inYear = cur >= jan1 && cur <= dec31;
      const entry = yrObj.days[iso] || { date: iso, count: 0, level: 0 };

      if (inYear && r === 0 && cur.getUTCDate() <= 7 && !placedMonths.has(cur.getUTCMonth())) {
        placedMonths.add(cur.getUTCMonth());
        monthLabel = MONTHS[cur.getUTCMonth()];
      }

      const cell = document.createElement("button");
      cell.type = "button";
      const isSelected = state.selectedDate === iso;
      const mIdx = cur.getUTCMonth();
      const dimmedByMonth = state.selectedMonth !== null && mIdx !== state.selectedMonth;
      cell.className = `day-cell level-${entry.level}${inYear ? "" : " out-of-year"}${isSelected ? " selected" : ""}`;
      if (dimmedByMonth && inYear) cell.style.opacity = "0.22";

      if (inYear) {
        const label = entry.count > 0
          ? `${iso}: ${entry.count} contribution${entry.count === 1 ? "" : "s"}`
          : `${iso}: No contributions`;
        cell.addEventListener("mousemove", (e) => showTip(e, label));
        cell.addEventListener("mouseleave", hideTip);
        cell.addEventListener("click", () => {
          state.selectedDate = iso;
          inspectDate(iso, entry);
          renderHeatmap();
        });
      }

      col.appendChild(cell);
      cur.setUTCDate(cur.getUTCDate() + 1);
    }

    const mSpan = document.createElement("span");
    mSpan.textContent = monthLabel;
    monthsRow.appendChild(mSpan);
    weeksGrid.appendChild(col);
  }
}

function renderMonthlyBars() {
  const yr = state.selectedYear;
  const yrObj = state.byYear[yr] || { days: {} };
  const monthly = Array(12).fill(0);
  Object.values(yrObj.days).forEach((d) => {
    const idx = parseInt(d.date.slice(5, 7), 10) - 1;
    monthly[idx] += d.count;
  });

  const maxM = Math.max(...monthly, 1);
  const wrap = document.getElementById("monthlyBars");
  const clearBtn = document.getElementById("clearMonthBtn");
  wrap.innerHTML = "";
  clearBtn.style.display = state.selectedMonth !== null ? "inline-flex" : "none";
  clearBtn.onclick = () => {
    state.selectedMonth = null;
    renderAll();
  };

  monthly.forEach((cnt, idx) => {
    const col = document.createElement("div");
    col.className = "m-col" + (state.selectedMonth === idx ? " active" : "");
    const h = cnt > 0 ? Math.max(10, Math.round((cnt / maxM) * 68)) : 5;
    col.innerHTML = `
      <div class="m-count">${cnt > 0 ? cnt : ""}</div>
      <div class="m-bar ${cnt === 0 ? "empty" : ""}" style="height:${h}px"></div>
      <div class="m-label">${MONTHS[idx]}</div>
    `;
    col.addEventListener("mousemove", (e) => showTip(e, `${MONTHS[idx]} ${yr}: ${cnt} contributions`));
    col.addEventListener("mouseleave", hideTip);
    col.addEventListener("click", () => {
      state.selectedMonth = state.selectedMonth === idx ? null : idx;
      state.selectedDate = null;
      inspectMonth(yr, idx, cnt);
      renderHeatmap();
      renderMonthlyBars();
    });
    wrap.appendChild(col);
  });
}

function inspectDate(iso, entry) {
  const dt = new Date(iso + "T00:00:00Z");
  const nice = dt.toLocaleDateString("en-US", { weekday: "short", year: "numeric", month: "short", day: "numeric", timeZone: "UTC" });
  document.getElementById("inspDate").textContent = nice;

  const badge = document.getElementById("inspBadge");
  badge.textContent = entry.count > 0 ? `${entry.count} contribution${entry.count === 1 ? "" : "s"}` : "No contributions";
  badge.className = "badge" + (entry.count === 0 ? " zero" : "");

  const monthPrefix = iso.slice(0, 7);
  const exactRepos = state.repos.filter(
    (r) => (r.created_at || "").startsWith(iso) || (r.pushed_at || "").startsWith(iso)
  );
  const monthRepos = state.repos.filter(
    (r) => (r.created_at || "").startsWith(monthPrefix) || (r.pushed_at || "").startsWith(monthPrefix)
  );
  const shown = exactRepos.length > 0 ? exactRepos : monthRepos;

  document.getElementById("inspSummary").textContent =
    entry.count > 0
      ? (exactRepos.length > 0
          ? `Active repository activity recorded directly on ${iso}:`
          : `Recorded ${entry.count} contribution(s) on ${iso}. Repositories active during ${MONTHS[parseInt(iso.slice(5, 7), 10) - 1]} ${iso.slice(0, 4)}:`)
      : `No commits or contributions recorded on ${iso}. Click another highlighted square or month bar to inspect activity.`;

  renderRepoChips(shown);
}

function inspectMonth(yr, mIdx, cnt) {
  if (state.selectedMonth === null) {
    inspectYearOverview(yr);
    return;
  }
  const mStr = `${yr}-${String(mIdx + 1).padStart(2, "0")}`;
  const mRepos = state.repos.filter(
    (r) => (r.created_at || "").startsWith(mStr) || (r.pushed_at || "").startsWith(mStr)
  );
  document.getElementById("inspDate").textContent = `${MONTHS[mIdx]} ${yr}`;
  const badge = document.getElementById("inspBadge");
  badge.textContent = `${cnt} contributions`;
  badge.className = "badge" + (cnt === 0 ? " zero" : "");
  document.getElementById("inspSummary").textContent =
    mRepos.length > 0
      ? `Repositories created or updated in ${MONTHS[mIdx]} ${yr}:`
      : `Showing ${MONTHS[mIdx]} ${yr} activity on the calendar above.`;
  renderRepoChips(mRepos);
}

function inspectYearOverview(yr) {
  const yrObj = state.byYear[yr] || { total: 0 };
  const yrRepos = getYearRepos(yr);
  document.getElementById("inspDate").textContent = `${yr} Overview — Click any square for daily details`;
  const badge = document.getElementById("inspBadge");
  badge.textContent = `${yrObj.total} contributions`;
  badge.className = "badge";
  document.getElementById("inspSummary").textContent = `Repositories created or updated in ${yr} (hover or click any date box above):`;
  renderRepoChips(yrRepos.slice(0, 8));
}

function renderRepoChips(list) {
  const box = document.getElementById("inspRepos");
  box.innerHTML = "";
  list.forEach((r) => {
    const a = document.createElement("a");
    a.className = "repo-chip";
    a.href = r.html_url;
    a.target = "_blank";
    a.rel = "noreferrer";
    a.textContent = `${r.name}${r.language ? " • " + r.language : ""}`;
    box.appendChild(a);
  });
}

function renderAll() {
  renderYearSelector();
  renderSummary();
  renderHeatmap();
  renderMonthlyBars();
  if (!state.selectedDate && state.selectedMonth === null) {
    inspectYearOverview(state.selectedYear);
  }
}

loadLiveData().catch((err) => {
  document.getElementById("calStatus").textContent = "Could not load live API (" + err.message + ")";
});
