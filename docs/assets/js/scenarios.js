// Filters the scenario cards on /scenarios/ by text, persona, type, approach and industry.
// Filter state lives in the URL (?q=&persona=&type=&approach=&industry=) so a filtered view can be shared.
// The approach split bar and column headings set the approach filter and scroll to the results.
(function () {
  "use strict";

  var grid = document.getElementById("scenario-grid");
  if (!grid) return;

  var cards = Array.prototype.slice.call(grid.querySelectorAll(".scenario-card"));
  var search = document.getElementById("scenario-search");
  var count = document.getElementById("scenario-count");
  var empty = document.getElementById("scenario-empty");
  var selects = {
    persona: document.getElementById("scenario-persona"),
    type: document.getElementById("scenario-type"),
    approach: document.getElementById("scenario-approach"),
    industry: document.getElementById("scenario-industry"),
  };

  function words(text) {
    return text.toLowerCase().split(/\s+/).filter(Boolean);
  }

  function apply() {
    var terms = words(search.value);
    var persona = selects.persona.value;
    var type = selects.type.value;
    var approach = selects.approach.value;
    var industry = selects.industry.value;
    var shown = 0;

    cards.forEach(function (card) {
      var haystack = card.getAttribute("data-search") || "";
      var ok =
        terms.every(function (t) { return haystack.indexOf(t) !== -1; }) &&
        (!persona || (" " + card.getAttribute("data-personas") + " ").indexOf(" " + persona + " ") !== -1) &&
        (!type || card.getAttribute("data-type") === type) &&
        (!approach || card.getAttribute("data-approach") === approach) &&
        (!industry || card.getAttribute("data-industry") === industry);
      card.hidden = !ok;
      if (ok) shown += 1;
    });

    count.textContent = shown === cards.length
      ? cards.length + " scenarios"
      : shown + " of " + cards.length + " scenarios";
    empty.style.display = shown ? "none" : "block";

    picks.forEach(function (btn) {
      var on = btn.getAttribute("data-approach-pick") === approach;
      btn.setAttribute("aria-pressed", on ? "true" : "false");
      btn.classList.toggle("is-active", on);
      btn.classList.toggle("is-dimmed", Boolean(approach) && !on);
    });

    var params = new URLSearchParams();
    if (search.value.trim()) params.set("q", search.value.trim());
    Object.keys(selects).forEach(function (key) {
      if (selects[key].value) params.set(key, selects[key].value);
    });
    var query = params.toString();
    history.replaceState(null, "", location.pathname + (query ? "?" + query : "") + location.hash);
  }

  // Approach buttons toggle the approach filter; selecting the active one clears it.
  var picks = Array.prototype.slice.call(document.querySelectorAll("[data-approach-pick]"));
  picks.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var value = btn.getAttribute("data-approach-pick");
      selects.approach.value = selects.approach.value === value ? "" : value;
      apply();
      var target = document.getElementById("find-a-scenario") || grid;
      target.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  var initial = new URLSearchParams(location.search);
  search.value = initial.get("q") || "";
  Object.keys(selects).forEach(function (key) {
    var value = initial.get(key);
    if (value && selects[key].querySelector('option[value="' + CSS.escape(value) + '"]')) {
      selects[key].value = value;
    }
    selects[key].addEventListener("change", apply);
  });
  search.addEventListener("input", apply);
  apply();
})();
