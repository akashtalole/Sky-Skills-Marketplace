// Catalog page: filter plugin cards by search, category, persona, trust tier and MCP,
// and search every skill through the generated index (loaded on first search).
(function () {
  "use strict";
  var grid = document.getElementById("catalog-grid");
  if (!grid) return;

  var script = document.querySelector("script[data-index]");
  var indexUrl = script ? script.getAttribute("data-index") : null;
  var baseurl = script ? (script.getAttribute("data-baseurl") || "") : "";

  var cards = Array.prototype.slice.call(grid.querySelectorAll(".card"));
  var search = document.getElementById("catalog-search");
  var persona = document.getElementById("filter-persona");
  var tier = document.getElementById("filter-tier");
  var mcp = document.getElementById("filter-mcp");
  var chips = Array.prototype.slice.call(document.querySelectorAll(".chip[data-category]"));
  var count = document.getElementById("catalog-count");
  var empty = document.getElementById("catalog-empty");
  var results = document.getElementById("skill-results");
  var resultsList = document.getElementById("skill-results-list");
  var resultsHeading = document.getElementById("skill-results-heading");
  var category = "";
  var MAX_RESULTS = 50;

  // plugin name -> card attributes, so skill results honour the same filters.
  var pluginInfo = {};
  cards.forEach(function (card) {
    pluginInfo[card.getAttribute("data-name")] = {
      category: card.getAttribute("data-category"),
      tier: card.getAttribute("data-tier"),
      personas: (card.getAttribute("data-personas") || "").split(" ").filter(Boolean),
      mcp: card.getAttribute("data-mcp") === "true"
    };
  });

  var index = null;      // [{skill, description, plugin, plugin_title, url, text}]
  var loading = false;

  function loadIndex() {
    if (index || loading || !indexUrl || !window.fetch) return;
    loading = true;
    fetch(indexUrl)
      .then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
      .then(function (data) {
        var f = {};
        data.fields.forEach(function (name, i) { f[name] = i; });
        index = data.skills.map(function (row) {
          return {
            skill: row[f.skill],
            description: row[f.description],
            plugin: row[f.plugin],
            plugin_title: row[f.plugin_title],
            url: row[f.url],
            text: (row[f.skill] + " " + row[f.description] + " " + row[f.plugin] + " " + row[f.plugin_title]).toLowerCase()
          };
        });
        apply();
      })
      .catch(function () { /* skill search is an enhancement; plugin filtering still works */ })
      .then(function () { loading = false; });
  }

  function pluginPasses(name) {
    var p = pluginInfo[name];
    if (!p) return false;
    if (category && p.category !== category) return false;
    if (tier.value && p.tier !== tier.value) return false;
    if (persona.value && p.personas.indexOf(persona.value) === -1) return false;
    if (mcp.checked && !p.mcp) return false;
    return true;
  }

  function matchesAll(text, terms) {
    for (var i = 0; i < terms.length; i++) {
      if (text.indexOf(terms[i]) === -1) return false;
    }
    return true;
  }

  function renderSkills(matches) {
    resultsList.textContent = "";
    matches.slice(0, MAX_RESULTS).forEach(function (s) {
      var li = document.createElement("li");
      var a = document.createElement("a");
      a.href = baseurl + s.url;
      a.textContent = s.skill;
      var meta = document.createElement("span");
      meta.className = "skill-result-plugin";
      meta.textContent = " in " + s.plugin_title;
      var desc = document.createElement("span");
      desc.className = "skill-result-desc";
      desc.textContent = s.description.length > 220 ? s.description.slice(0, 217) + "…" : s.description;
      li.appendChild(a);
      li.appendChild(meta);
      li.appendChild(desc);
      resultsList.appendChild(li);
    });
    var n = matches.length;
    resultsHeading.textContent = n > MAX_RESULTS
      ? "Top " + MAX_RESULTS + " of " + n + " matching skills"
      : n + (n === 1 ? " matching skill" : " matching skills");
    results.hidden = n === 0;
  }

  function apply() {
    var terms = search.value.toLowerCase().split(/\s+/).filter(Boolean);
    var skillMatches = [];
    var pluginsWithSkillHits = {};

    if (terms.length) {
      loadIndex();
      if (index) {
        index.forEach(function (s) {
          if (pluginPasses(s.plugin) && matchesAll(s.text, terms)) {
            skillMatches.push(s);
            pluginsWithSkillHits[s.plugin] = true;
          }
        });
      }
    }
    if (terms.length && index) {
      renderSkills(skillMatches);
    } else {
      results.hidden = true;
    }

    var shown = 0;
    cards.forEach(function (card) {
      var name = card.getAttribute("data-name");
      var match = pluginPasses(name) &&
        (!terms.length || matchesAll(card.getAttribute("data-search"), terms) || pluginsWithSkillHits[name]);
      card.style.display = match ? "" : "none";
      if (match) shown++;
    });

    chips.forEach(function (chip) {
      chip.setAttribute("aria-pressed", String(chip.getAttribute("data-category") === category));
    });
    var label = shown + (shown === 1 ? " plugin" : " plugins");
    if (terms.length && index) label += " · " + skillMatches.length + (skillMatches.length === 1 ? " skill" : " skills");
    count.textContent = label;
    empty.style.display = shown || skillMatches.length ? "none" : "block";

    var url = new URL(window.location.href);
    var state = { q: search.value, category: category, persona: persona.value, tier: tier.value, mcp: mcp.checked ? "1" : "" };
    Object.keys(state).forEach(function (k) {
      state[k] ? url.searchParams.set(k, state[k]) : url.searchParams.delete(k);
    });
    window.history.replaceState(null, "", url);
  }

  // Restore state from the URL so filtered views can be shared.
  var params = new URLSearchParams(window.location.search);
  if (params.get("q")) search.value = params.get("q");
  if (params.get("category")) category = params.get("category");
  if (params.get("persona")) persona.value = params.get("persona");
  if (params.get("tier")) tier.value = params.get("tier");
  if (params.get("mcp")) mcp.checked = true;

  var timer = null;
  search.addEventListener("input", function () {
    clearTimeout(timer);
    timer = setTimeout(apply, 120);
  });
  search.addEventListener("focus", loadIndex, { once: true });
  [persona, tier, mcp].forEach(function (el) { el.addEventListener("change", apply); });
  chips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      category = chip.getAttribute("data-category");
      apply();
    });
  });
  apply();
})();
