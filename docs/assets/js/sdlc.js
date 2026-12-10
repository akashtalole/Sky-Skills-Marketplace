// App lifecycle explorer: lifecycle wheel, stage panel with exit checklist, coverage
// heatmaps and a kit builder. Data comes from the #sdlc-data element, which
// scripts/catalog.py generates from sdlc.yml and scenarios.yml.
(function () {
  "use strict";

  var app = document.getElementById("sdlc-app");
  var dataEl = document.getElementById("sdlc-data");
  if (!app || !dataEl) return;
  var data;
  try { data = JSON.parse(dataEl.textContent); } catch (e) { return; }
  if (!data || !data.stages || !data.stages.length) return;

  var base = (app.getAttribute("data-base") || "").replace(/\/$/, "");
  var stages = data.stages;
  var tracks = data.tracks;
  var stageById = {};
  stages.forEach(function (s) { stageById[s.id] = s; });
  var trackById = {};
  tracks.forEach(function (t) { trackById[t.id] = t; });
  var approaches = data.approaches || [];
  var approachById = {};
  approaches.forEach(function (a) { approachById[a.id] = a; });

  var KIT_KEY = "sky-sdlc-kit";
  var CHECK_KEY = "sky-sdlc-checklist";

  var state = { stage: stages[0].id, track: "all", approach: "", kit: [], cell: {} };

  // ---------------------------------------------------------------- helpers
  function esc(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function url(path) { return base + path; }
  function plural(n, word, many) { return n + " " + (n === 1 ? word : (many || word + "s")); }
  function load(key, fallback) {
    try { var v = localStorage.getItem(key); return v ? JSON.parse(v) : fallback; } catch (e) { return fallback; }
  }
  function save(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* storage may be off */ }
  }
  function shortName(name) { return name.split(" ")[0]; }
  function tierLabel(s) {
    if (s.tier === "first-party") return "";
    var cls = s.tier === "community" ? "label-yellow" : "label-blue";
    return ' <span class="label ' + cls + '">' + esc(s.tier_label) + "</span>";
  }
  function inTrack(skill) { return state.track === "all" || skill.track === state.track; }
  function stageSkills(stage) { return stage.skills.filter(inTrack); }
  function heat(n, max) {
    if (!n) return 0;
    if (!max) return 1;
    return Math.min(4, Math.max(1, Math.ceil((n / max) * 4)));
  }
  function copy(text, button) {
    function done(ok) {
      if (!button) return;
      var old = button.getAttribute("data-label") || button.textContent;
      button.setAttribute("data-label", old);
      button.textContent = ok ? "Copied" : "Press Ctrl+C";
      setTimeout(function () { button.textContent = old; }, 1600);
    }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); });
    } else {
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "absolute";
      area.style.left = "-9999px";
      document.body.appendChild(area);
      area.select();
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
      document.body.removeChild(area);
      done(ok);
    }
  }

  // ------------------------------------------------------------------- URL
  function readUrl() {
    var params = new URLSearchParams(window.location.search);
    var s = params.get("stage");
    var t = params.get("track");
    if (s && stageById[s]) state.stage = s;
    if (t && (t === "all" || trackById[t])) state.track = t;
    var a = params.get("approach");
    if (a && approachById[a]) state.approach = a;
    var known = {};
    stages.forEach(function (st) { st.skills.forEach(function (k) { known[k.ref] = true; }); });
    var kit = params.get("kit");
    var list = kit ? kit.split(",") : load(KIT_KEY, []);
    state.kit = (list || []).filter(function (ref, i, all) { return known[ref] && all.indexOf(ref) === i; });
    if (kit) save(KIT_KEY, state.kit);
  }
  function writeUrl() {
    var params = new URLSearchParams(window.location.search);
    params.set("stage", state.stage);
    if (state.track === "all") params.delete("track"); else params.set("track", state.track);
    if (state.approach) params.set("approach", state.approach); else params.delete("approach");
    params.delete("kit");
    var query = params.toString();
    history.replaceState(null, "", window.location.pathname + (query ? "?" + query : "") + window.location.hash);
  }

  // ---------------------------------------------------------------- tracks
  var tracksEl = document.getElementById("sdlc-tracks");
  function renderTracks() {
    var total = 0;
    stages.forEach(function (s) { total += s.skills.length; });
    var buttons = [{ id: "all", name: "All tracks", icon: "🗺️", count: total }].concat(
      tracks.map(function (t) { return { id: t.id, name: t.name, icon: t.icon, count: t.skill_count, description: t.description }; })
    );
    tracksEl.innerHTML = buttons.map(function (b) {
      var on = state.track === b.id;
      return '<button type="button" class="sdlc-track-btn' + (on ? " is-active" : "") + '" data-track="' + b.id +
        '" aria-pressed="' + on + '"' + (b.description ? ' title="' + esc(b.description) + '"' : "") + ">" +
        '<span aria-hidden="true">' + b.icon + "</span> " + esc(b.name) +
        ' <span class="sdlc-track-count">' + b.count + "</span></button>";
    }).join("");
  }
  tracksEl.addEventListener("click", function (e) {
    var btn = e.target.closest("[data-track]");
    if (!btn) return;
    state.track = btn.getAttribute("data-track");
    renderAll();
  });

  // ----------------------------------------------------------------- wheel
  var wheel = document.getElementById("sdlc-wheel");
  var C = 180, R = 172, r = 104;
  function polar(radius, deg) {
    var rad = (deg * Math.PI) / 180;
    return [C + radius * Math.cos(rad), C + radius * Math.sin(rad)];
  }
  function sector(a0, a1) {
    var p1 = polar(R, a0), p2 = polar(R, a1), p3 = polar(r, a1), p4 = polar(r, a0);
    var large = a1 - a0 > 180 ? 1 : 0;
    return "M" + p1.join(" ") + " A" + R + " " + R + " 0 " + large + " 1 " + p2.join(" ") +
      " L" + p3.join(" ") + " A" + r + " " + r + " 0 " + large + " 0 " + p4.join(" ") + "Z";
  }
  function renderWheel() {
    var n = stages.length, step = 360 / n, gap = 1.6;
    var counts = stages.map(function (s) { return stageSkills(s).length; });
    var max = Math.max.apply(null, counts);
    var parts = [];
    stages.forEach(function (s, i) {
      var mid = -90 + i * step;
      var on = s.id === state.stage;
      var count = counts[i];
      var label = polar((R + r) / 2, mid);
      var x = label[0].toFixed(1), y = label[1].toFixed(1);
      parts.push(
        '<g class="sdlc-seg heat-' + heat(count, max) + (on ? " is-active" : "") + '" data-stage="' + s.id +
        '" tabindex="0" role="button" aria-pressed="' + on + '" aria-label="' + esc(s.name + ", stage " + s.number +
        " of " + n + ", " + plural(count, "skill")) + '">' +
        "<title>" + esc(s.name + ": " + s.question) + "</title>" +
        '<path d="' + sector(mid - step / 2 + gap, mid + step / 2 - gap) + '"></path>' +
        '<text x="' + x + '" y="' + (label[1] - 12).toFixed(1) + '" class="seg-icon" aria-hidden="true">' + s.icon + "</text>" +
        '<text x="' + x + '" y="' + (label[1] + 6).toFixed(1) + '" class="seg-name">' + esc(shortName(s.name)) + "</text>" +
        '<text x="' + x + '" y="' + (label[1] + 21).toFixed(1) + '" class="seg-count">' + plural(count, "skill") + "</text>" +
        "</g>"
      );
      // Arrow at the boundary to the next stage, pointing clockwise.
      var b = mid + step / 2, at = polar((R + r) / 2, b);
      parts.push('<path class="sdlc-arrow" aria-hidden="true" d="M -4 -5 L 4 0 L -4 5 Z" transform="translate(' +
        at[0].toFixed(1) + " " + at[1].toFixed(1) + ") rotate(" + (b + 90).toFixed(1) + ')"></path>');
    });
    var cur = stageById[state.stage];
    var curCount = counts[stages.indexOf(cur)];
    parts.push(
      '<g class="sdlc-center" aria-hidden="true">' +
      '<circle cx="' + C + '" cy="' + C + '" r="' + (r - 8) + '"></circle>' +
      '<text x="' + C + '" y="' + (C - 30) + '" class="center-num">Stage ' + cur.number + " of " + n + "</text>" +
      '<text x="' + C + '" y="' + (C + 2) + '" class="center-icon">' + cur.icon + "</text>" +
      '<text x="' + C + '" y="' + (C + 30) + '" class="center-name">' + esc(cur.name) + "</text>" +
      '<text x="' + C + '" y="' + (C + 50) + '" class="center-count">' + plural(curCount, "skill") +
      (state.track === "all" ? "" : " · " + esc(shortName(trackById[state.track].name))) + "</text></g>"
    );
    wheel.innerHTML = parts.join("");
  }
  function selectStage(id, focus) {
    state.stage = id;
    renderAll();
    if (focus) {
      var seg = wheel.querySelector('[data-stage="' + id + '"]');
      if (seg) seg.focus({ preventScroll: true });
    }
  }
  wheel.addEventListener("click", function (e) {
    var seg = e.target.closest("[data-stage]");
    if (seg) selectStage(seg.getAttribute("data-stage"), true);
  });
  wheel.addEventListener("keydown", function (e) {
    var seg = e.target.closest("[data-stage]");
    if (!seg) return;
    var i = stages.indexOf(stageById[seg.getAttribute("data-stage")]);
    var next = null;
    if (e.key === "Enter" || e.key === " ") next = i;
    else if (e.key === "ArrowRight" || e.key === "ArrowDown") next = (i + 1) % stages.length;
    else if (e.key === "ArrowLeft" || e.key === "ArrowUp") next = (i - 1 + stages.length) % stages.length;
    else if (e.key === "Home") next = 0;
    else if (e.key === "End") next = stages.length - 1;
    if (next === null) return;
    e.preventDefault();
    selectStage(stages[next].id, true);
  });

  // ----------------------------------------------------------------- panel
  var panel = document.getElementById("sdlc-panel");
  var intro = document.getElementById("sdlc-intro");
  function skillItem(s) {
    var inKit = state.kit.indexOf(s.ref) !== -1;
    var examples = "";
    if (s.examples && s.examples.length) {
      examples = '<details class="sdlc-examples"><summary>Used in ' + plural(s.examples.length, "scenario") + "</summary><ul>" +
        s.examples.map(function (x, i) {
          return '<li><a href="' + esc(url(x.url)) + '"><span aria-hidden="true">' + x.icon + "</span> " + esc(x.scenario) +
            " › " + esc(x.phase) + '</a><blockquote>“' + esc(x.prompt) + '”</blockquote>' +
            '<button type="button" class="sdlc-mini-btn" data-copy-prompt="' + esc(s.ref) + '" data-example="' + i + '">Copy prompt</button></li>';
        }).join("") + "</ul></details>";
    }
    return '<li class="sdlc-skill">' +
      '<div class="sdlc-skill-head"><a href="' + esc(url(s.url)) + '"><code>' + esc(s.ref) + "</code></a>" + tierLabel(s) +
      (s.mcp ? ' <span class="label label-green" title="This plugin brings an MCP server">MCP</span>' : "") +
      '<button type="button" class="kit-toggle' + (inKit ? " is-in" : "") + '" data-kit="' + esc(s.ref) + '" aria-pressed="' + inKit + '">' +
      (inKit ? "✓ In kit" : "+ Add to kit") + "</button></div>" +
      '<p class="sdlc-skill-use">' + esc(s.use) + "</p>" + examples + "</li>";
  }
  function renderPanel() {
    var s = stageById[state.stage];
    var i = stages.indexOf(s);
    var prev = stages[(i - 1 + stages.length) % stages.length];
    var next = stages[(i + 1) % stages.length];
    var list = stageSkills(s);
    var groups;
    if (state.track === "all") {
      groups = tracks.map(function (t) {
        var items = list.filter(function (k) { return k.track === t.id; });
        if (!items.length) return "";
        return '<h4 class="sdlc-group"><span aria-hidden="true">' + t.icon + "</span> " + esc(t.name) + "</h4>" +
          '<ul class="sdlc-skills">' + items.map(function (k) { return skillItem(k); }).join("") + "</ul>";
      }).join("");
    } else {
      groups = list.length
        ? '<ul class="sdlc-skills">' + list.map(function (k) { return skillItem(k); }).join("") + "</ul>"
        : '<p class="sdlc-empty">No skills are mapped to this stage for this track yet.</p>';
    }
    var checks = load(CHECK_KEY, {})[s.id] || [];
    var done = s.checklist.filter(function (_, n) { return checks[n]; }).length;
    var pct = Math.round((done / s.checklist.length) * 100);
    var phases = s.phases.length
      ? '<ul class="sdlc-phases">' + s.phases.map(function (p) {
          return '<li><a href="' + esc(url(p.url)) + '" title="Led by ' + esc(p.lead) + '"><span aria-hidden="true">' + p.icon + "</span> " +
            esc(p.scenario) + ' <span class="sdlc-phase-name">› ' + esc(p.phase) + "</span></a></li>";
        }).join("") + "</ul>"
      : '<p class="sdlc-empty">No scenario phase sits in this stage yet.</p>';
    var trackName = state.track === "all" ? "all tracks" : trackById[state.track].name;

    var nav = '<div class="sdlc-nav">' +
      '<button type="button" class="sdlc-mini-btn" data-goto="' + prev.id + '">← ' + esc(prev.name) + "</button>" +
      '<button type="button" class="sdlc-mini-btn" data-goto="' + next.id + '">' + esc(next.name) + " →</button></div>";

    intro.innerHTML =
      '<span class="sdlc-stage-num">Stage ' + s.number + " of " + stages.length + "</span>" +
      '<h3 class="sdlc-stage-title"><span aria-hidden="true">' + s.icon + "</span> " + esc(s.name) + "</h3>" +
      '<p class="sdlc-question">' + esc(s.question) + "</p>" +
      '<p class="sdlc-summary">' + esc(s.summary) + "</p>" +
      '<div class="sdlc-meta"><div><span class="step-k">Leads</span> ' +
      s.personas.map(function (p) { return '<a class="sdlc-persona" href="' + esc(url(p.url)) + '"><span aria-hidden="true">' + p.icon + "</span> " + esc(p.title) + "</a>"; }).join(" ") +
      "</div>" + (s.mcp.length ? '<div><span class="step-k">MCP</span> ' +
      s.mcp.map(function (m) { return '<a href="' + esc(url(m.url)) + '">' + esc(m.display_name) + "</a>"; }).join(", ") + "</div>" : "") +
      '<div><span class="step-k">Exit</span> <span class="sdlc-exit">' + done + " of " + s.checklist.length + ' checklist items done</span></div>' +
      "</div>" + nav;

    panel.innerHTML =
      '<div class="sdlc-section-head"><h4>Skills for ' + esc(trackName) + ' <span class="sdlc-count">' + list.length + "</span></h4>" +
      (list.length ? '<button type="button" class="sdlc-mini-btn" data-add-stage>Add all ' + list.length + " to kit</button>" : "") +
      "</div>" + groups +
      '<div class="sdlc-two">' +
      '<div><h4>What this stage produces</h4><ul class="sdlc-artifacts">' +
      s.artifacts.map(function (a) { return "<li>" + esc(a) + "</li>"; }).join("") + "</ul></div>" +
      '<div><h4>Exit checklist <span class="sdlc-count">' + done + "/" + s.checklist.length + "</span></h4>" +
      '<div class="sdlc-progress" role="progressbar" aria-label="Checklist progress" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + pct +
      '"><span style="width:' + pct + '%"></span></div>' +
      '<ul class="sdlc-checklist">' + s.checklist.map(function (c, n) {
        var id = "chk-" + s.id + "-" + n;
        return '<li><input type="checkbox" id="' + id + '" data-check="' + n + '"' + (checks[n] ? " checked" : "") + '><label for="' + id + '">' + esc(c) + "</label></li>";
      }).join("") + "</ul>" +
      '<p class="phase-gate"><span class="step-k">Gate</span> <span>' + esc(s.gate) + "</span></p></div></div>" +
      '<h4>Scenario phases in this stage <span class="sdlc-count">' + s.phases.length + "</span></h4>" + phases + nav;
  }
  intro.addEventListener("click", function (e) {
    var go = e.target.closest("[data-goto]");
    if (go) selectStage(go.getAttribute("data-goto"), true);
  });
  panel.addEventListener("click", function (e) {
    var t = e.target;
    var kitBtn = t.closest("[data-kit]");
    if (kitBtn) { toggleKit(kitBtn.getAttribute("data-kit")); return; }
    if (t.closest("[data-add-stage]")) {
      stageSkills(stageById[state.stage]).forEach(function (k) { if (state.kit.indexOf(k.ref) === -1) state.kit.push(k.ref); });
      saveKit();
      return;
    }
    var go = t.closest("[data-goto]");
    if (go) { selectStage(go.getAttribute("data-goto"), true); return; }
    var cp = t.closest("[data-copy-prompt]");
    if (cp) {
      var ref = cp.getAttribute("data-copy-prompt");
      var skill = stageById[state.stage].skills.filter(function (k) { return k.ref === ref; })[0];
      if (skill) copy(skill.examples[+cp.getAttribute("data-example")].prompt, cp);
    }
  });
  panel.addEventListener("change", function (e) {
    var box = e.target.closest("[data-check]");
    if (!box) return;
    var all = load(CHECK_KEY, {});
    var list = all[state.stage] || [];
    list[+box.getAttribute("data-check")] = box.checked;
    all[state.stage] = list;
    save(CHECK_KEY, all);
    renderPanel();
    var again = panel.querySelector('[data-check="' + box.getAttribute("data-check") + '"]');
    if (again) again.focus({ preventScroll: true });
  });

  // -------------------------------------------------------------- heatmaps
  function matrix(el, key, opts) {
    var max = 0;
    opts.rows.forEach(function (row) {
      stages.forEach(function (s) { max = Math.max(max, opts.value(row, s)); });
    });
    var head = '<tr><th scope="col" class="matrix-corner">' + esc(opts.corner) + "</th>" + stages.map(function (s) {
      return '<th scope="col" class="' + (s.id === state.stage ? "is-col-active" : "") + '"><button type="button" class="matrix-col" data-col="' +
        s.id + '" title="Open ' + esc(s.name) + ' in the explorer"><span aria-hidden="true">' + s.icon + "</span><span>" +
        esc(shortName(s.name)) + "</span></button></th>";
    }).join("") + (opts.extra ? '<th scope="col" class="matrix-extra">' + esc(opts.extra.label) + "</th>" : "") + "</tr>";
    var body = opts.rows.map(function (row, ri) {
      return "<tr><th scope=\"row\"><a href=\"" + esc(url(row.url)) + "\"><span aria-hidden=\"true\">" + row.icon + "</span> " + esc(row.title) + "</a>" +
        (opts.tag ? opts.tag(row) : "") + "</th>" +
        stages.map(function (s) {
          var v = opts.value(row, s);
          var sel = state.cell[key] && state.cell[key].row === ri && state.cell[key].stage === s.id;
          var cls = "heat-" + heat(v, max) + (s.id === state.stage ? " is-col-active" : "") + (sel ? " is-selected" : "");
          if (!v) return '<td class="' + cls + '"><span class="matrix-zero" aria-label="none">·</span></td>';
          return '<td class="' + cls + '"><button type="button" class="matrix-cell" data-row="' + ri + '" data-stage="' + s.id +
            '" aria-pressed="' + !!sel + '" aria-label="' + esc(row.title + ", " + s.name + ": " + opts.describe(row, s)) + '">' + v + "</button></td>";
        }).join("") +
        (opts.extra ? '<td class="matrix-extra">' + (opts.extra.value(row) || "") + "</td>" : "") + "</tr>";
    }).join("");
    var foot = "";
    if (opts.total) {
      foot = '<tfoot><tr><th scope="row">' + esc(opts.total) + "</th>" + stages.map(function (s) {
        var sum = 0;
        opts.rows.forEach(function (row) { sum += opts.value(row, s); });
        return "<td>" + sum + "</td>";
      }).join("") + (opts.extra ? "<td></td>" : "") + "</tr></tfoot>";
    }
    var detail = "";
    var c = state.cell[key];
    if (c && opts.rows[c.row]) {
      var row = opts.rows[c.row], st = stageById[c.stage];
      detail = '<div class="matrix-detail"><strong><span aria-hidden="true">' + row.icon + "</span> " + esc(row.title) + " · " + st.icon + " " +
        esc(st.name) + '</strong><button type="button" class="sdlc-mini-btn" data-close>Close</button><ul>' +
        opts.items(row, st).map(function (it) { return '<li><a href="' + esc(url(it.url)) + '">' + esc(it.label) + "</a>" + (it.note ? ' <span class="matrix-note">' + esc(it.note) + "</span>" : "") + "</li>"; }).join("") +
        "</ul></div>";
    }
    el.innerHTML = '<div class="matrix-wrap"><table class="matrix"><thead>' + head + "</thead><tbody>" + body + "</tbody>" + foot + "</table></div>" + detail;
  }
  function bindMatrix(el, key) {
    el.addEventListener("click", function (e) {
      var col = e.target.closest("[data-col]");
      if (col) {
        state.stage = col.getAttribute("data-col");
        renderAll();
        document.getElementById("explore").scrollIntoView({ behavior: "smooth", block: "start" });
        return;
      }
      if (e.target.closest("[data-close]")) { delete state.cell[key]; renderMatrices(); return; }
      var cell = e.target.closest(".matrix-cell");
      if (!cell) return;
      var pick = { row: +cell.getAttribute("data-row"), stage: cell.getAttribute("data-stage") };
      var cur = state.cell[key];
      state.cell[key] = cur && cur.row === pick.row && cur.stage === pick.stage ? null : pick;
      if (!state.cell[key]) delete state.cell[key];
      renderMatrices();
      var again = el.querySelector('.matrix-cell[data-row="' + pick.row + '"][data-stage="' + pick.stage + '"]');
      if (again) again.focus({ preventScroll: true });
    });
  }
  var coverageEl = document.getElementById("sdlc-coverage");
  var leadsEl = document.getElementById("sdlc-leads");
  var approachEl = document.getElementById("sdlc-approach");
  function steps(cells) { var n = 0; cells.forEach(function (c) { n += c.steps; }); return n; }
  function inApproach(item) { return !state.approach || item.approach === state.approach; }
  function ledPhases(row, s) { return (row.cells[s.id] || []).filter(inApproach); }

  // Build-approach filter for both heatmaps.
  function renderApproach() {
    if (!approachEl || !approaches.length) return;
    var total = data.coverage.length;
    approachEl.innerHTML = '<span class="sdlc-approach-label">Approach</span>' +
      '<button type="button" class="sdlc-track-btn' + (state.approach ? "" : " is-active") + '" data-approach="" aria-pressed="' + !state.approach +
      '">All scenarios <span class="sdlc-track-count">' + total + "</span></button>" +
      approaches.map(function (a) {
        var on = state.approach === a.id;
        return '<button type="button" class="sdlc-track-btn approach-btn approach-' + a.id + (on ? " is-active" : "") + '" data-approach="' + a.id +
          '" aria-pressed="' + on + '"><span aria-hidden="true">' + a.icon + "</span> " + esc(a.label) +
          ' <span class="sdlc-track-count">' + a.scenarios + "</span></button>";
      }).join("");
  }
  if (approachEl) {
    approachEl.addEventListener("click", function (e) {
      var btn = e.target.closest("[data-approach]");
      if (!btn) return;
      var value = btn.getAttribute("data-approach");
      state.approach = state.approach === value ? "" : value;
      state.cell = {};
      renderApproach();
      renderMatrices();
      writeUrl();
      var again = approachEl.querySelector('[data-approach="' + state.approach + '"]');
      if (again) again.focus({ preventScroll: true });
    });
  }

  function renderMatrices() {
    matrix(coverageEl, "coverage", {
      corner: "Scenario",
      rows: data.coverage.filter(inApproach),
      tag: function (row) {
        return row.approach ? ' <span class="approach-dot approach-' + esc(row.approach) + '" title="' + esc(row.approach_label) + '">' +
          esc(row.approach_label) + "</span>" : "";
      },
      value: function (row, s) { return steps(row.cells[s.id] || []); },
      describe: function (row, s) {
        var cells = row.cells[s.id] || [];
        return plural(cells.length, "phase") + ", " + plural(steps(cells), "step");
      },
      items: function (row, s) {
        return (row.cells[s.id] || []).map(function (c) {
          return { url: c.url, label: "Phase " + c.number + ": " + c.name, note: plural(c.steps, "step") };
        });
      },
      extra: { label: "Business phases", value: function (row) { return row.business_phases || ""; } },
      total: "Steps per stage"
    });
    matrix(leadsEl, "leads", {
      corner: "Persona",
      rows: data.leads,
      value: function (row, s) { return ledPhases(row, s).length; },
      describe: function (row, s) { return "leads " + plural(ledPhases(row, s).length, "phase"); },
      items: function (row, s) {
        return ledPhases(row, s).map(function (p) {
          return { url: p.url, label: p.icon + " " + p.scenario + " › " + p.phase, note: plural(p.steps, "step") };
        });
      }
    });
  }
  bindMatrix(coverageEl, "coverage");
  bindMatrix(leadsEl, "leads");

  // ------------------------------------------------------------------- kit
  var kitEl = document.getElementById("sdlc-kit");
  function allEntries() {
    var out = [];
    stages.forEach(function (s) { s.skills.forEach(function (k) { out.push({ stage: s.id, track: k.track, skill: k }); }); });
    return out;
  }
  function saveKit() { save(KIT_KEY, state.kit); renderPanel(); renderKit(); }
  function toggleKit(ref) {
    var i = state.kit.indexOf(ref);
    if (i === -1) state.kit.push(ref); else state.kit.splice(i, 1);
    saveKit();
  }
  function sameSet(a, b) {
    if (a.length !== b.length) return false;
    var seen = {};
    a.forEach(function (x) { seen[x] = true; });
    return b.every(function (x) { return seen[x]; });
  }
  // The shortest install-skills.sh arguments that select exactly the kit. --stage and
  // --track select the cells (stage x track) of the map; a cell counts only when every
  // skill in it is in the kit, because a skill can sit in more than one cell.
  function skillArgs() {
    var entries = allEntries();
    var kitSet = {};
    state.kit.forEach(function (r) { kitSet[r] = true; });
    var full = {};
    entries.forEach(function (e) {
      var key = e.stage + "|" + e.track;
      if (!(key in full)) full[key] = true;
      if (!kitSet[e.skill.ref]) full[key] = false;
    });
    var st = {}, tr = {};
    Object.keys(full).forEach(function (key) {
      if (!full[key]) return;
      var parts = key.split("|");
      st[parts[0]] = true;
      tr[parts[1]] = true;
    });
    var stageIds = stages.map(function (s) { return s.id; }).filter(function (id) { return st[id]; });
    var trackIds = tracks.map(function (t) { return t.id; }).filter(function (id) { return tr[id]; });
    var covered = {};
    entries.forEach(function (e) { if (st[e.stage] && tr[e.track]) covered[e.skill.ref] = true; });
    if (sameSet(Object.keys(covered), state.kit)) {
      var args = [];
      if (stageIds.length < stages.length) stageIds.forEach(function (id) { args.push("--stage " + id); });
      if (trackIds.length < tracks.length) trackIds.forEach(function (id) { args.push("--track " + id); });
      if (!args.length) args = ["--stage all"];
      return args;
    }
    return state.kit.map(function (ref) { return "--skill " + ref; });
  }
  function codeBlock(id, title, text) {
    return '<div class="sdlc-code"><div class="sdlc-code-head"><strong>' + esc(title) + '</strong><button type="button" class="sdlc-mini-btn" data-copy="' +
      id + '">Copy</button></div><pre class="highlight"><code id="' + id + '">' + esc(text) + "</code></pre></div>";
  }
  function renderKit() {
    var byRef = {};
    allEntries().forEach(function (e) { if (!byRef[e.skill.ref]) byRef[e.skill.ref] = e; });
    var presets = '<div class="sdlc-presets"><span class="step-k">Start from</span> ' +
      tracks.map(function (t) {
        return '<button type="button" class="sdlc-mini-btn" data-preset="' + t.id + '"><span aria-hidden="true">' + t.icon + "</span> " +
          esc(t.name) + " (" + t.skill_count + ")</button>";
      }).join(" ") + ' <button type="button" class="sdlc-mini-btn" data-preset="all">🗺️ Everything</button></div>';
    var count = state.kit.length;
    var head = '<div class="sdlc-kit-head"><strong><span class="sdlc-kit-count">' + count + "</span> " + (count === 1 ? "skill" : "skills") +
      " in your kit</strong>" + (count ? ' <button type="button" class="sdlc-mini-btn" data-share>Copy share link</button>' +
      ' <button type="button" class="sdlc-mini-btn" data-clear>Clear</button>' : "") + "</div>";
    if (!count) {
      kitEl.innerHTML = head + presets + '<p class="sdlc-empty">Your kit is empty. Select “+ Add to kit” on any skill in the explorer.</p>';
      return;
    }
    var groups = stages.map(function (s) {
      var refs = state.kit.filter(function (r) { return byRef[r] && byRef[r].stage === s.id; });
      if (!refs.length) return "";
      return '<li><span class="sdlc-kit-stage"><span aria-hidden="true">' + s.icon + "</span> " + esc(s.name) + "</span>" +
        refs.map(function (r) {
          return '<span class="sdlc-chip"><code>' + esc(r) + '</code><button type="button" data-kit="' + esc(r) +
            '" aria-label="Remove ' + esc(r) + ' from kit">×</button></span>';
        }).join("") + "</li>";
    }).join("");
    var plugins = [];
    state.kit.forEach(function (r) { var p = r.split(":")[0]; if (plugins.indexOf(p) === -1) plugins.push(p); });
    var repo = data.repository, market = data.marketplace;
    var claude = "claude plugin marketplace add " + repo + "\nfor p in " + plugins.join(" ") + '; do claude plugin install "$p@' + market + '"; done';
    var copilot = "copilot plugin marketplace add " + repo + "\nfor p in " + plugins.join(" ") + '; do copilot plugin install "$p@' + market + '"; done';
    var skillsOnly = "./scripts/install-skills.sh --target copilot " + skillArgs().join(" ");
    var community = state.kit.filter(function (r) { return byRef[r] && byRef[r].skill.tier === "community"; }).length;
    kitEl.innerHTML = head + presets + '<ol class="sdlc-kit-list">' + groups + "</ol>" +
      (community ? '<p class="sdlc-warn">' + plural(community, "skill") + " in your kit " + (community === 1 ? "is" : "are") +
        ' community tier. Review them before enabling, or see <a href="' + esc(url("/enterprise/")) + '">Enterprise rollout</a>.</p>' : "") +
      "<p>" + plural(plugins.length, "plugin") + " · plugins also bring their MCP servers where they have them.</p>" +
      codeBlock("kit-claude", "Claude Code", claude) +
      codeBlock("kit-copilot", "GitHub Copilot CLI", copilot) +
      codeBlock("kit-skills", "Skills only (any agent that reads skill folders)", skillsOnly);
  }
  kitEl.addEventListener("click", function (e) {
    var t = e.target;
    var rm = t.closest("[data-kit]");
    if (rm) { toggleKit(rm.getAttribute("data-kit")); return; }
    var preset = t.closest("[data-preset]");
    if (preset) {
      var id = preset.getAttribute("data-preset");
      allEntries().forEach(function (en) {
        if ((id === "all" || en.track === id) && state.kit.indexOf(en.skill.ref) === -1) state.kit.push(en.skill.ref);
      });
      saveKit();
      return;
    }
    if (t.closest("[data-clear]")) { state.kit = []; saveKit(); return; }
    var cp = t.closest("[data-copy]");
    if (cp) { copy(document.getElementById(cp.getAttribute("data-copy")).textContent, cp); return; }
    var share = t.closest("[data-share]");
    if (share) {
      var params = new URLSearchParams(window.location.search);
      params.set("kit", state.kit.join(","));
      copy(window.location.origin + window.location.pathname + "?" + params.toString() + "#kit", share);
    }
  });

  // ------------------------------------------------------------------ boot
  function renderAll() {
    renderTracks();
    renderApproach();
    renderWheel();
    renderPanel();
    renderMatrices();
    writeUrl();
  }
  readUrl();
  app.hidden = false;
  renderAll();
  renderKit();
  if (window.location.hash) {
    var target = document.getElementById(window.location.hash.slice(1));
    if (target) target.scrollIntoView();
  }
})();
