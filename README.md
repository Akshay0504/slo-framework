# SLO/SLI Framework with Error Budgets

> **Production-ready SRE observability framework** implementing Google-style Service Level Objectives (SLOs), Service Level Indicators (SLIs), Error Budgets, and Multi-Window Burn Rate Alerting — designed for Kubernetes workloads on AWS.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Prometheus](https://img.shields.io/badge/Prometheus-2.45+-E6522C?logo=prometheus)](https://prometheus.io/)
[![Grafana](https://img.shields.io/badge/Grafana-10.0+-F46800?logo=grafana)](https://grafana.com/)
[![Alertmanager](https://img.shields.io/badge/Alertmanager-0.26+-E6522C?logo=prometheus)](https://prometheus.io/docs/alerting/latest/alertmanager/)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-1.28+-326CE5?logo=kubernetes)](https://kubernetes.io/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI%2FCD-2671E5?logo=githubactions)](https://github.com/features/actions)

---

## 🏗️ Architecture

```mermaid
graph TB
    subgraph "SLI Collection"
        APP[Applications<br/>/metrics endpoint] -->|HTTP metrics| PROM[Prometheus]
        K8S[Kubernetes<br/>kube-state-metrics] -->|Cluster metrics| PROM
        NODE[Node Exporter] -->|Node metrics| PROM
    end

    subgraph "SLO Evaluation"
        PROM -->|Recording Rules| SLO_RULES[SLO Recording Rules<br/>sli:*, error_budget:*]
        SLO_RULES -->|Derived Metrics| PROM
    end

    subgraph "Alerting"
        PROM -->|Burn Rate Alerts| AM[Alertmanager]
        AM -->|Route| PAGER[PagerDuty]
        AM -->|Route| SLACK[Slack]
        AM -->|Route| EMAIL[Email]
    end

    subgraph "Visualization"
        PROM -->|Query| GRAF[Grafana<br/>SLO Dashboards]
        GRAF -->|Error Budget| EB[Error Budget Panel]
        GRAF -->|Burn Rate| BR[Burn Rate Panel]
        GRAF -->|SLO Compliance| SL[SLO Compliance Panel]
    end

    style PROM fill:#E6522C,color:#fff
    style AM fill:#E6522C,color:#fff
    style GRAF fill:#F46800,color:#fff
```

---

## 🎯 Key Concepts

### Service Level Indicator (SLI)
**A quantifiable measure of service behavior**
- **Latency**: Request duration < threshold (e.g., 99th percentile < 200ms)
- **Availability**: Successful requests / Total requests (e.g., 99.9% success rate)
- **Throughput**: Requests per second > threshold
- **Quality**: Error-free responses / Total responses

### Service Level Objective (SLO)
**A target value for an SLI over a time window**
```
SLO: 99.9% of requests < 200ms over 30 days
     ↑        ↑           ↑         ↑
    Target   SLI      Threshold  Window
```

### Error Budget
**The inverse of SLO — how much failure you can tolerate**
```
Error Budget = 1 - SLO
             = 1 - 0.999
             = 0.001 (0.1%)

For 30 days: 30 * 24 * 60 * 60 * 0.001 = 2,592 seconds = 43.2 minutes of downtime allowed
```

### Multi-Window Burn Rate
**Alerting based on how fast you're consuming error budget**

| Window | Burn Rate Threshold | Alert Severity |
|--------|---------------------|----------------|
| 1h | 14.4x (2% budget in 1h) | **Critical** (Page) |
| 6h | 6x (5% budget in 6h) | **Critical** (Page) |
| 1d | 3x (10% budget in 1d) | **Warning** (Ticket) |
| 3d | 1x (100% budget in 3d) | **Info** (Log) |

> **Formula**: `Burn Rate = (Error Rate * Window Duration) / Error Budget`

---

## 📁 Repository Structure

```text
slo-framework/
├── .github/
│   ├── workflows/
│   │   ├── validate.yml       # Lint, test, security scan
│   │   ├── deploy.yml         # Deploy to clusters
│   │   └── test-slos.yml      # SLO validation tests
│   └── dependabot.yml
├── prometheus/
│   ├── recording-rules/       # SLO/SLI recording rules
│   │   ├── latency-slos.yaml
│   │   ├── availability-slos.yaml
│   │   ├── throughput-slos.yaml
│   │   └── error-budget.yaml
│   ├── alerting-rules/        # Burn rate alerting rules
│   │   ├── burn-rate-critical.yaml
│   │   ├── burn-rate-warning.yaml
│   │   └── slo-breach.yaml
│   ├── dashboards/            # Grafana dashboard JSON
│   │   ├── slo-overview.json
│   │   ├── service-slo-detail.json
│   │   ├── error-budget.json
│   │   └── burn-rate.json
│   └── service-monitors/      # ServiceMonitor CRDs
│       ├── frontend.yaml
│       ├── backend.yaml
│       └── database.yaml
├── alertmanager/
│   ├── config.yaml            # Alertmanager configuration
│   ├── templates/             # Notification templates
│   │   ├── slack.tmpl
│   │   ├── pagerduty.tmpl
│   │   └── email.tmpl
│   └── routes.yaml            # Routing tree
├── kubernetes/
│   ├── namespace.yaml
│   ├── prometheus-operator.yaml
│   ├── servicemonitor-crds.yaml
│   └── prometheus-rules.yaml
├── examples/
│   ├── frontend-slo.yaml      # Example SLO definition
│   ├── backend-slo.yaml
│   └── database-slo.yaml
├── tools/
│   ├── slo-generator/         # Python tool to generate SLO configs
│   │   ├── generate.py
│   │   ├── templates/
│   │   └── config.yaml
│   ├── burn-rate-calculator/  # Calculate burn rates
│   │   └── calculator.py
│   └── error-budget-tracker/  # Track error budget consumption
│       └── tracker.py
├── docs/
│   ├── adr/
│   │   ├── 001-slo-framework-choice.md
│   │   ├── 002-burn-rate-alerting.md
│   │   └── 003-sli-definitions.md
│   ├── runbooks/
│   │   ├── alert-response.md
│   │   ├── error-budget-exhausted.md
│   │   └── slo-review.md
│   └── guides/
│       ├── defining-slos.md
│       ├── interpreting-burn-rate.md
│       └── dashboard-guide.md
├── tests/
│   ├── unit/
│   │   ├── test_recording_rules.py
│   │   └── test_alerting_rules.py
│   ├── integration/
│   │   └── test_prometheus_rules.sh
│   └── fixtures/
│       └── sample-metrics.json
├── Makefile
├── .pre-commit-config.yaml
├── .promtool-check.yml
├── REQUIREMENTS.md
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Prometheus | >= 2.45 | Metrics collection & rule evaluation |
| Grafana | >= 10.0 | Dashboards & visualization |
| Alertmanager | >= 0.26 | Alert routing & notification |
| kubectl | >= 1.28 | Kubernetes management |
| promtool | >= 2.45 | Rule validation |
| Python | >= 3.11 | SLO generator tool |

### 1. Deploy Prometheus Stack

```bash
# Using kube-prometheus-stack Helm chart (recommended)
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --set prometheus.prometheusSpec.ruleSelectorNilUsesHelmValues=false \
  --set prometheus.prometheusSpec.podMonitorSelectorNilUsesHelmValues=false \
  --set prometheus.prometheusSpec.serviceMonitorSelectorNilUsesHelmValues=false

# Apply our SLO rules
kubectl apply -f prometheus/recording-rules/
kubectl apply -f prometheus/alerting-rules/
kubectl apply -f prometheus/service-monitors/
```

### 2. Deploy Alertmanager Config

```bash
# Create secret with Alertmanager config
kubectl create secret generic alertmanager-config \
  --from-file=alertmanager/config.yaml \
  --from-file=alertmanager/templates/ \
  --from-file=alertmanager/routes.yaml \
  -n monitoring \
  --dry-run=client -o yaml | kubectl apply -f -
```

### 3. Import Grafana Dashboards

```bash
# Dashboards are auto-discovered via ConfigMap label
# Or import manually via Grafana UI:
# Dashboards → New → Import → Upload JSON files from prometheus/dashboards/
```

### 4. Define Your SLOs

```bash
# Use the SLO generator tool
cd tools/slo-generator
python generate.py --config config.yaml --output ../prometheus/recording-rules/custom-slos.yaml
```

---

## 📊 SLO Definitions

### Standard SLI Templates

#### Request Latency (HTTP)
```yaml
# SLI: Proportion of HTTP requests faster than threshold
sli_latency_ratio: |
  sum(rate(http_request_duration_seconds_bucket{le="0.2"}[5m]))
  /
  sum(rate(http_request_duration_seconds_count[5m]))
```

#### Request Availability (HTTP)
```yaml
# SLI: Proportion of non-5xx HTTP requests
sli_availability_ratio: |
  sum(rate(http_requests_total{code!~"5.."}[5m]))
  /
  sum(rate(http_requests_total[5m]))
```

#### gRPC Latency
```yaml
# SLI: Proportion of gRPC requests faster than threshold
sli_grpc_latency_ratio: |
  sum(rate(grpc_server_handled_total{grpc_code="OK",le="0.1"}[5m]))
  /
  sum(rate(grpc_server_handled_total[5m]))
```

#### Kubernetes Pod Availability
```yaml
# SLI: Proportion of desired pods that are ready
sli_pod_availability_ratio: |
  sum(kube_pod_status_ready{condition="true",namespace=~"production|staging"})
  /
  sum(kube_pod_status_phase{phase="Running",namespace=~"production|staging"})
```

---

## 🔥 Burn Rate Alerting

### Multi-Window Burn Rate Rules

```promql
# Critical: 2% error budget consumed in 1h (14.4x burn rate)
- alert: SLOBurnRateCritical1h
  expr: |
    (
      (1 - sli_latency_ratio_5m) / (1 - slo_latency_target)
    ) > 14.4
  for: 2m
  labels:
    severity: critical
    slo: latency
  annotations:
    summary: "SLO burn rate critical (1h window): {{ $labels.service }}"
    description: "Error budget burning at {{ $value | humanizePercentage }}x rate. {{ $value | humanize }}% consumed in 1h."
    runbook: "https://runbooks.example.com/slo-burn-rate-critical"

# Critical: 5% error budget consumed in 6h (6x burn rate)
- alert: SLOBurnRateCritical6h
  expr: |
    (
      (1 - sli_latency_ratio_30m) / (1 - slo_latency_target)
    ) > 6
  for: 15m
  labels:
    severity: critical
    slo: latency
  annotations:
    summary: "SLO burn rate critical (6h window): {{ $labels.service }}"
    description: "Error budget burning at {{ $value | humanizePercentage }}x rate. {{ $value | humanize }}% consumed in 6h."

# Warning: 10% error budget consumed in 1d (3x burn rate)
- alert: SLOBurnRateWarning1d
  expr: |
    (
      (1 - sli_latency_ratio_1h) / (1 - slo_latency_target)
    ) > 3
  for: 1h
  labels:
    severity: warning
    slo: latency
  annotations:
    summary: "SLO burn rate warning (1d window): {{ $labels.service }}"
    description: "Error budget burning at {{ $value | humanizePercentage }}x rate. {{ $value | humanize }}% consumed in 1d."
```

---

## 📈 Grafana Dashboards

### SLO Overview Dashboard
- **Global SLO Compliance**: All services at a glance
- **Error Budget Remaining**: Visual budget bars per service
- **Burn Rate Heatmap**: Services × Time windows
- **Top Burners**: Services consuming budget fastest

### Service SLO Detail Dashboard
- **SLI Trend**: SLI value over time (1h, 6h, 1d, 30d)
- **Error Budget Consumption**: Cumulative burn chart
- **Burn Rate Timeline**: Multi-window burn rate over time
- **Error Budget Projection**: When will budget exhaust at current rate?

### Error Budget Dashboard
- **Budget Remaining**: Time & percentage
- **Budget Burndown**: Daily consumption
- **Reset Calendar**: When budgets reset (monthly/quarterly)

---

## 🛠️ Makefile Targets

```bash
make help                    # Show all targets

# Validation
make validate-rules          # Validate Prometheus rules with promtool
make lint-yaml               # Lint all YAML files
make test-rules              # Run unit tests for rules

# Deployment
make deploy-rules            # Apply recording & alerting rules to cluster
make deploy-dashboards       # Import Grafana dashboards
make deploy-alertmanager     # Update Alertmanager config

# Development
make generate-slos           # Generate SLO configs from definitions
make calculate-burn-rate     # Calculate current burn rates
make track-error-budget      # Track error budget consumption

# Testing
make test-unit               # Run unit tests
make test-integration        # Run integration tests
```

---

## 🔧 Configuration

### SLO Generator Config (`tools/slo-generator/config.yaml`)

```yaml
services:
  frontend:
    name: "Frontend"
    namespace: "production"
    slos:
      - name: "latency"
        type: "latency"
        target: 0.999        # 99.9%
        threshold: "0.2"     # 200ms
        window: "30d"
        sli_query: |
          sum(rate(http_request_duration_seconds_bucket{le="0.2",job="frontend"}[5m]))
          /
          sum(rate(http_request_duration_seconds_count{job="frontend"}[5m]))

      - name: "availability"
        type: "availability"
        target: 0.9995       # 99.95%
        window: "30d"
        sli_query: |
          sum(rate(http_requests_total{job="frontend",code!~"5.."}[5m]))
          /
          sum(rate(http_requests_total{job="frontend"}[5m]))

  backend:
    name: "Backend API"
    namespace: "production"
    slos:
      - name: "latency"
        type: "latency"
        target: 0.99
        threshold: "0.5"     # 500ms
        window: "30d"
        sli_query: |
          sum(rate(http_request_duration_seconds_bucket{le="0.5",job="backend"}[5m]))
          /
          sum(rate(http_request_duration_seconds_count{job="backend"}[5m]))

      - name: "availability"
        type: "availability"
        target: 0.999
        window: "30d"
        sli_query: |
          sum(rate(http_requests_total{job="backend",code!~"5.."}[5m]))
          /
          sum(rate(http_requests_total{job="backend"}[5m]))

  database:
    name: "PostgreSQL"
    namespace: "production"
    slos:
      - name: "latency"
        type: "latency"
        target: 0.999
        threshold: "0.1"     # 100ms
        window: "30d"
        sli_query: |
          sum(rate(pg_query_duration_seconds_bucket{le="0.1"}[5m]))
          /
          sum(rate(pg_query_duration_seconds_count[5m]))

      - name: "availability"
        type: "availability"
        target: 0.9999       # 99.99%
        window: "30d"
        sli_query: |
          sum(rate(pg_up{job="postgres"}[5m]))
          /
          count(pg_up{job="postgres"})
```

---

## 🧪 Testing

### Unit Tests (promtool)
```bash
# Test recording rules
promtool test rules tests/unit/test_recording_rules.yml

# Test alerting rules
promtool test rules tests/unit/test_alerting_rules.yml
```

### Integration Tests
```bash
# Start test Prometheus instance
make test-prometheus-up

# Load test rules
make test-load-rules

# Verify rule evaluation
make test-verify-evaluation

# Cleanup
make test-prometheus-down
```

---

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [Defining SLOs](docs/guides/defining-slos.md) | How to write good SLOs |
| [Interpreting Burn Rate](docs/guides/interpreting-burn-rate.md) | Understanding burn rate alerts |
| [Dashboard Guide](docs/guides/dashboard-guide.md) | Using Grafana SLO dashboards |
| [Alert Response](docs/runbooks/alert-response.md) | Responding to SLO alerts |
| [Error Budget Exhausted](docs/runbooks/error-budget-exhausted.md) | When budget runs out |
| [SLO Review Process](docs/runbooks/slo-review.md) | Quarterly SLO review |

---

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/new-slo`
3. Add SLO definitions to `tools/slo-generator/config.yaml`
4. Run `make generate-slos` to generate Prometheus rules
5. Run `make validate-rules` to validate
6. Run `make test-unit` to test
7. Submit PR with description of new SLOs

---

## 📋 Roadmap

- [ ] **v1.1**: Add SLI validation (check SLI queries return data)
- [ ] **v1.2**: Implement SLO-based deployment gates (ArgoCD integration)
- [ ] **v1.3**: Add cost-aware SLOs (cost per error budget unit)
- [ ] **v1.4**: Multi-cluster SLO aggregation
- [ ] **v1.5**: SLO-as-Code GitOps sync (ArgoCD ApplicationSet)

---

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

- [Google SRE Workbook](https://sre.google/workbook/table-of-contents/) - Chapter 4: Service Level Objectives
- [Prometheus Recording Rules Best Practices](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/)
- [Alertmanager Configuration](https://prometheus.io/docs/alerting/latest/configuration/)
- [Grafana SLO Dashboard](https://grafana.com/grafana/dashboards/15355-kubernetes-slo/)

---

> **Built with ❤️ by [Akshay Budake](https://github.com/Akshay0504)** — Senior DevOps Engineer | SRE | Platform Engineering