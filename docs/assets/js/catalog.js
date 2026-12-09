// Client-side search and category filter for the catalog page.
(function () {
  var grid = document.getElementById("catalog-grid");
  if (!grid) return;
  var cards = Array.prototype.slice.call(grid.querySelectorAll(".card"));
  var search = document.getElementById("catalog-search");
  var chips = Array.prototype.slice.call(document.querySelectorAll(".chip[data-category]"));
  var count = document.getElementById("catalog-count");
  var empty = document.getElementById("catalog-empty");
  var category = "";

  var params = new URLSearchParams(window.location.search);
  if (params.get("q")) search.value = params.get("q");
  if (params.get("category")) category = params.get("category");

  function apply() {
    var terms = search.value.toLowerCase().split(/\s+/).filter(Boolean);
    var shown = 0;
    cards.forEach(function (card) {
      var text = card.getAttribute("data-search");
      var match = (!category || card.getAttribute("data-category") === category) &&
        terms.every(function (t) { return text.indexOf(t) !== -1; });
      card.style.display = match ? "" : "none";
      if (match) shown++;
    });
    chips.forEach(function (chip) {
      chip.setAttribute("aria-pressed", String(chip.getAttribute("data-category") === category));
    });
    count.textContent = shown + (shown === 1 ? " skill" : " skills");
    empty.style.display = shown ? "none" : "block";

    var url = new URL(window.location.href);
    search.value ? url.searchParams.set("q", search.value) : url.searchParams.delete("q");
    category ? url.searchParams.set("category", category) : url.searchParams.delete("category");
    window.history.replaceState(null, "", url);
  }

  search.addEventListener("input", apply);
  chips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      category = chip.getAttribute("data-category");
      apply();
    });
  });
  apply();
})();
