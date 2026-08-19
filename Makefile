# Makefile for SLO/SLI Framework
# Usage: make <target>

# Colors
RED := \033[0;31m
GREEN := \033[0;32m
YELLOW := \033[1;33m
BLUE := \033[0;34m
NC := \033[0m

.PHONY: help validate-rules lint-yaml test-rules deploy-rules deploy-dashboards deploy-alertmanager generate-slos calculate-burn-rate track-error-budget test-unit test-integration clean

help:
	@echo "$(BLUE)SLO/SLI Framework$(NC)"
	@echo "=================="
	@echo ""
	@echo "$(GREEN)Validation:$(NC)"
	@echo "  validate-rules     - Validate Prometheus rules with promtool"
	@echo "  lint-yaml          - Lint all YAML files"
	@echo "  test-rules         - Run unit tests for rules"
	@echo ""
	@echo "$(GREEN)Deployment:$(NC)"
	@echo "  deploy-rules       - Apply recording & alerting rules to cluster"
	@echo "  deploy-dashboards  - Import Grafana dashboards"
	@echo "  deploy-alertmanager - Update Alertmanager config"
	@echo ""
	@echo "$(GREEN)Development:$(NC)"
	@echo "  generate-slos      - Generate SLO configs from definitions"
	@echo "  calculate-burn-rate - Calculate current burn rates"
	@echo "  track-error-budget - Track error budget consumption"
	@echo ""
	@echo "$(GREEN)Testing:$(NC)"
	@echo "  test-unit          - Run unit tests"
	@echo "  test-integration   - Run integration tests"
	@echo ""
	@echo "$(GREEN)Maintenance:$(NC)"
	@echo "  clean              - Clean temporary files"

# =============================================================================
# VALIDATION
# =============================================================================

validate-rules: ## Validate Prometheus rules with promtool
	@echo "$(BLUE)🔍 Validating Prometheus recording rules...$(NC)"
	@for file in prometheus/recording-rules/*.yaml; do \
		echo "Validating $$file"; \
		promtool check rules "$$file" || exit 1; \
	done
	@echo "$(BLUE)🔍 Validating Prometheus alerting rules...$(NC)"
	@for file in prometheus/alerting-rules/*.yaml; do \
		echo "Validating $$file"; \
		promtool check rules "$$file" || exit 1; \
	done
	@echo "$(GREEN)✅ All rules valid$(NC)"

lint-yaml: ## Lint all YAML files
	@echo "$(BLUE)🎨 Linting YAML files...$(NC)"
	@yamllint -c .yamllint.yaml prometheus/ alertmanager/ kubernetes/ examples/ tools/ || true
	@echo "$(GREEN)✅ YAML linting complete$(NC)"

test-rules: ## Run unit tests for rules using promtool
	@echo "$(BLUE)🧪 Running rule tests...$(NC)"
	@promtool test rules tests/unit/test_recording_rules.yml
	@promtool test rules tests/unit/test_alerting_rules.yml
	@echo "$(GREEN)✅ Rule tests passed$(NC)"

# =============================================================================
# DEPLOYMENT
# =============================================================================

deploy-rules: validate-rules ## Apply recording & alerting rules to cluster
	@echo "$(BLUE)🚀 Deploying recording rules...$(NC)"
	@kubectl apply -f prometheus/recording-rules/
	@echo "$(BLUE)🚀 Deploying alerting rules...$(NC)"
	@kubectl apply -f prometheus/alerting-rules/
	@echo "$(BLUE)🚀 Deploying ServiceMonitors...$(NC)"
	@kubectl apply -f prometheus/service-monitors/
	@echo "$(GREEN)✅ Rules deployed$(NC)"

deploy-dashboards: ## Import Grafana dashboards
	@echo "$(BLUE)📊 Deploying Grafana dashboards...$(NC)"
	@for file in prometheus/dashboards/*.json; do \
		echo "Importing $$file"; \
		kubectl create configmap grafana-dashboard-$$(basename $$file .json) \
			--from-file=$$file \
			-n monitoring \
			--dry-run=client -o yaml | kubectl apply -f -; \
	done
	@echo "$(GREEN)✅ Dashboards deployed$(NC)"

deploy-alertmanager: ## Update Alertmanager config
	@echo "$(BLUE)📢 Deploying Alertmanager config...$(NC)"
	@kubectl create secret generic alertmanager-config \
		--from-file=alertmanager/config.yaml \
		--from-file=alertmanager/templates/ \
		--from-file=alertmanager/routes.yaml \
		-n monitoring \
		--dry-run=client -o yaml | kubectl apply -f -
	@echo "$(GREEN)✅ Alertmanager config deployed$(NC)"

deploy-all: deploy-rules deploy-dashboards deploy-alertmanager ## Deploy everything

# =============================================================================
# DEVELOPMENT
# =============================================================================

generate-slos: ## Generate SLO configs from definitions
	@echo "$(BLUE)⚙️  Generating SLO configs...$(NC)"
	@cd tools/slo-generator && python generate.py --config config.yaml --output ../../prometheus/recording-rules/generated-slos.yaml
	@echo "$(GREEN)✅ SLO configs generated$(NC)"

calculate-burn-rate: ## Calculate current burn rates from Prometheus
	@echo "$(BLUE)📈 Calculating burn rates...$(NC)"
	@cd tools/burn-rate-calculator && python calculator.py --prometheus-url http://prometheus.monitoring:9090
	@echo "$(GREEN)✅ Burn rate calculation complete$(NC)"

track-error-budget: ## Track error budget consumption
	@echo "$(BLUE)💰 Tracking error budget consumption...$(NC)"
	@cd tools/error-budget-tracker && python tracker.py --prometheus-url http://prometheus.monitoring:9090
	@echo "$(GREEN)✅ Error budget tracking complete$(NC)"

# =============================================================================
# TESTING
# =============================================================================

test-unit: ## Run unit tests
	@echo "$(BLUE)🧪 Running unit tests...$(NC)"
	@python -m pytest tests/unit/ -v
	@echo "$(GREEN)✅ Unit tests passed$(NC)"

test-integration: ## Run integration tests
	@echo "$(BLUE)🧪 Running integration tests...$(NC)"
	@bash tests/integration/test_prometheus_rules.sh
	@echo "$(GREEN)✅ Integration tests passed$(NC)"

# =============================================================================
# MAINTENANCE
# =============================================================================

clean: ## Clean temporary files
	@echo "$(BLUE)🧹 Cleaning temporary files...$(NC)"
	@find . -name "*.pyc" -delete
	@find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
	@find . -name ".pytest_cache" -type d -exec rm -rf {} + 2>/dev/null || true
	@echo "$(GREEN)✅ Clean complete$(NC)"