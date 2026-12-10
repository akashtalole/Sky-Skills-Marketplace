// Filters the scenario cards on /scenarios/ by text, persona, type and industry.
// Filter state lives in the URL (?q=&persona=&type=&industry=) so a filtered view can be shared.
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
    industry: document.getElementById("scenario-industry"),
  };

  function words(text) {
    return text.toLowerCase().split(/\s+/).filter(Boolean);
  }

  function apply() {
    var terms = words(search.value);
    var persona = selects.persona.value;
    var type = selects.type.value;
    var industry = selects.industry.value;
    var shown = 0;

    cards.forEach(function (card) {
      var haystack = card.getAttribute("data-search") || "";
      var ok =
        terms.every(function (t) { return haystack.indexOf(t) !== -1; }) &&
        (!persona || (" " + card.getAttribute("data-personas") + " ").indexOf(" " + persona + " ") !== -1) &&
        (!type || card.getAttribute("data-type") === type) &&
        (!industry || card.getAttribute("data-industry") === industry);
      card.hidden = !ok;
      if (ok) shown += 1;
    });

    count.textContent = shown === cards.length
      ? cards.length + " scenarios"
      : shown + " of " + cards.length + " scenarios";
    empty.style.display = shown ? "none" : "block";

    var params = new URLSearchParams();
    if (search.value.trim()) params.set("q", search.value.trim());
    Object.keys(selects).forEach(function (key) {
      if (selects[key].value) params.set(key, selects[key].value);
    });
    var query = params.toString();
    history.replaceState(null, "", location.pathname + (query ? "?" + query : "") + location.hash);
  }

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
