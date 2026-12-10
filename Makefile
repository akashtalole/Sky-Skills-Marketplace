# Sky Skills Marketplace: common tasks. Run `make help`.
PYTHON ?= python3
BASE   ?= origin/main

.PHONY: help validate check-versions sync bump site serve clean

help: ## Show this help
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-16s %s\n", $$1, $$2}'

validate: ## Validate the marketplace, plugins and skills
	$(PYTHON) scripts/catalog.py validate --strict
	@if command -v claude >/dev/null 2>&1; then claude plugin validate . && \
	  for p in plugins/*/; do [ -f "$$p/.upstream.json" ] || claude plugin validate "$$p" || exit 1; done; \
	else echo "(claude CLI not found: skipped 'claude plugin validate')"; fi

check-versions: ## Require version bumps for plugins changed since BASE
	$(PYTHON) scripts/catalog.py check-versions --base $(BASE)

sync: ## Re-vendor upstream skills at the pinned commits (ONLY=<source-id> for one)
	$(PYTHON) scripts/sync_upstream.py sync $(if $(ONLY),--only $(ONLY))

bump: ## Move upstream pins to the latest commits (then run make sync)
	$(PYTHON) scripts/sync_upstream.py bump $(if $(ONLY),--only $(ONLY))

site: ## Generate catalog pages and build the site into docs/_site
	$(PYTHON) scripts/catalog.py build-site
	cd docs && bundle install --quiet && bundle exec jekyll build

serve: ## Generate catalog pages and serve the site with live reload
	$(PYTHON) scripts/catalog.py build-site
	cd docs && bundle install --quiet && bundle exec jekyll serve --livereload

clean: ## Remove generated and build files
	rm -rf docs/_site docs/.jekyll-cache docs/_data/catalog.json docs/assets/data/search-index.json
	find docs/personas docs/scenarios -type f ! -name index.md -delete
	find docs/catalog -mindepth 1 -type d -prune -exec rm -rf {} +
