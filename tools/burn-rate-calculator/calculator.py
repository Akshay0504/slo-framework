#!/usr/bin/env python3
"""
Burn Rate Calculator - Calculates current burn rates from Prometheus
Usage: python calculator.py --prometheus-url http://prometheus.monitoring:9090
"""

import argparse
import requests
import sys
from datetime import datetime
from typing import Dict, List, Any
import json


class BurnRateCalculator:
    def __init__(self, prometheus_url: str):
        self.prometheus_url = prometheus_url.rstrip('/')
        self.api_url = f"{self.prometheus_url}/api/v1"

    def query(self, expr: str) -> Dict[str, Any]:
        """Execute PromQL query"""
        response = requests.get(f"{self.api_url}/query", params={'query': expr})
        response.raise_for_status()
        return response.json()

    def query_range(self, expr: str, start: str, end: str, step: str) -> Dict[str, Any]:
        """Execute PromQL range query"""
        response = requests.get(f"{self.api_url}/query_range", params={
            'query': expr,
            'start': start,
            'end': end,
            'step': step
        })
        response.raise_for_status()
        return response.json()

    def get_services(self) -> List[str]:
        """Get all services with SLOs defined"""
        result = self.query('count by (service) (sli:*:latency:ratio_5m)')
        services = []
        if result['status'] == 'success':
            for item in result['data']['result']:
                service = item['metric'].get('service')
                if service:
                    services.append(service)
        return services

    def calculate_burn_rates(self, service: str) -> Dict[str, float]:
        """Calculate burn rates for a service"""
        burn_rates = {}
        windows = ['1h', '6h', '1d']

        for window in windows:
            expr = f'error_budget:{service}:*:burn_rate_{window}'
            result = self.query(expr)
            if result['status'] == 'success' and result['data']['result']:
                # Average across all SLOs for this service
                values = [float(item['value'][1]) for item in result['data']['result']]
                burn_rates[window] = sum(values) / len(values) if values else 0
            else:
                burn_rates[window] = 0

        return burn_rates

    def get_error_budget(self, service: str) -> Dict[str, float]:
        """Get error budget status for a service"""
        result = self.query(f'error_budget:{service}:total:remaining_ratio')
        if result['status'] == 'success' and result['data']['result']:
            return {'remaining_ratio': float(result['data']['result'][0]['value'][1])}
        return {'remaining_ratio': 1.0}

    def get_sli_values(self, service: str) -> Dict[str, float]:
        """Get current SLI values for a service"""
        slis = {}
        for slo_type in ['latency', 'availability']:
            result = self.query(f'sli:{service}:{slo_type}:ratio_5m')
            if result['status'] == 'success' and result['data']['result']:
                slis[slo_type] = float(result['data']['result'][0]['value'][1])
            else:
                slis[slo_type] = 0
        return slis

    def get_slo_targets(self, service: str) -> Dict[str, float]:
        """Get SLO targets for a service"""
        targets = {}
        for slo_type in ['latency', 'availability']:
            result = self.query(f'slo:{service}:{slo_type}:target')
            if result['status'] == 'success' and result['data']['result']:
                targets[slo_type] = float(result['data']['result'][0]['value'][1])
            else:
                targets[slo_type] = 0
        return targets

    def calculate_exhaustion_time(self, remaining_ratio: float, burn_rate_1h: float) -> float:
        """Calculate projected exhaustion time in hours"""
        if burn_rate_1h <= 1:
            return float('inf')  # Not burning
        return (remaining_ratio / (burn_rate_1h - 1)) * 1

    def print_report(self):
        """Print burn rate report for all services"""
        services = self.get_services()

        if not services:
            print("No services with SLOs found")
            return

        print(f"{'='*100}")
        print(f"BURN RATE REPORT - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*100}")
        print(f"{'Service':<20} {'Latency SLI':<12} {'Avail SLI':<12} {'Budget %':<10} {'1h Rate':<10} {'6h Rate':<10} {'1d Rate':<10} {'Exhaust (h)':<12} {'Status'}")
        print(f"{'-'*100}")

        for service in services:
            burn_rates = self.calculate_burn_rates(service)
            budget = self.get_error_budget(service)
            slis = self.get_sli_values(service)
            targets = self.get_slo_targets(service)

            remaining_pct = budget['remaining_ratio'] * 100
            exhaustion_h = self.calculate_exhaustion_time(budget['remaining_ratio'], burn_rates.get('1h', 0))

            # Determine status
            if burn_rates.get('1h', 0) > 14.4:
                status = "🔥 CRITICAL"
            elif burn_rates.get('6h', 0) > 6:
                status = "🔥 CRITICAL"
            elif burn_rates.get('1d', 0) > 3:
                status = "⚠️ WARNING"
            elif remaining_pct < 20:
                status = "⚠️ LOW BUDGET"
            else:
                status = "✅ HEALTHY"

            print(f"{service:<20} "
                  f"{slis.get('latency', 0)*100:>6.2f}% "
                  f"{slis.get('availability', 0)*100:>6.2f}% "
                  f"{remaining_pct:>9.1f}% "
                  f"{burn_rates.get('1h', 0):>9.1f}x "
                  f"{burn_rates.get('6h', 0):>9.1f}x "
                  f"{burn_rates.get('1d', 0):>9.1f}x "
                  f"{exhaustion_h:>11.1f} "
                  f"{status}")

        print(f"{'='*100}")

        # Summary
        critical = sum(1 for s in services if self.calculate_burn_rates(s).get('1h', 0) > 14.4)
        warning = sum(1 for s in services if self.calculate_burn_rates(s).get('1d', 0) > 3)
        healthy = len(services) - critical - warning

        print(f"\nSUMMARY: {len(services)} services | {critical} Critical | {warning} Warning | {healthy} Healthy")


def main():
    parser = argparse.ArgumentParser(description='Calculate burn rates from Prometheus')
    parser.add_argument('--prometheus-url', required=True, help='Prometheus URL (e.g., http://prometheus.monitoring:9090)')
    parser.add_argument('--service', help='Specific service to analyze')
    parser.add_argument('--json', action='store_true', help='Output as JSON')
    args = parser.parse_args()

    calculator = BurnRateCalculator(args.prometheus_url)

    try:
        if args.service:
            # Single service detailed report
            burn_rates = calculator.calculate_burn_rates(args.service)
            budget = calculator.get_error_budget(args.service)
            slis = calculator.get_sli_values(args.service)
            targets = calculator.get_slo_targets(args.service)
            exhaustion = calculator.calculate_exhaustion_time(budget['remaining_ratio'], burn_rates.get('1h', 0))

            report = {
                'service': args.service,
                'timestamp': datetime.now().isoformat(),
                'slis': slis,
                'targets': targets,
                'error_budget_remaining': budget['remaining_ratio'],
                'burn_rates': burn_rates,
                'exhaustion_hours': exhaustion if exhaustion != float('inf') else None
            }

            if args.json:
                print(json.dumps(report, indent=2))
            else:
                print(f"Service: {args.service}")
                print(f"SLIs: {slis}")
                print(f"Targets: {targets}")
                print(f"Error Budget Remaining: {budget['remaining_ratio']*100:.1f}%")
                print(f"Burn Rates: {burn_rates}")
                print(f"Exhaustion Time: {exhaustion:.1f}h" if exhaustion != float('inf') else "Exhaustion Time: Not burning")
        else:
            # All services report
            calculator.print_report()

    except requests.exceptions.RequestException as e:
        print(f"Error connecting to Prometheus: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()