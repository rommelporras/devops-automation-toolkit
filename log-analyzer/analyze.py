#!/usr/bin/env python3
"""
Log Analyzer Script
-------------------
Analyze application logs to identify patterns, errors, and anomalies.

Features:
- Parse multiple log formats (JSON, Apache, Nginx)
- Error rate analysis
- Response time statistics
- Top error messages
- IP address analysis
- Time-based patterns

Usage:
    python analyze_logs.py --file app.log --format json
    python analyze_logs.py --file access.log --format nginx --top 20

Requirements:
    pip install python-dateutil
"""

import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple
import statistics


class LogAnalyzer:
    def __init__(self, log_file: str, format_type: str = 'json'):
        """Initialize log analyzer."""
        self.log_file = Path(log_file)
        self.format_type = format_type
        self.logs = []
        self.errors = []
        self.response_times = []

        # Regex patterns for different log formats
        self.patterns = {
            'nginx': r'(?P<ip>[\d.]+) - - \[(?P<timestamp>[^\]]+)\] "(?P<method>\w+) (?P<path>[^\s]+) [^"]+" (?P<status>\d+) (?P<bytes>\d+)',
            'apache': r'(?P<ip>[\d.]+) - - \[(?P<timestamp>[^\]]+)\] "(?P<method>\w+) (?P<path>[^\s]+) [^"]+" (?P<status>\d+) (?P<bytes>\d+)',
        }

    def parse_logs(self) -> None:
        """Parse log file based on format type."""
        print(f"\n📖 Parsing {self.log_file.name}...")

        with open(self.log_file, 'r') as f:
            for line_num, line in enumerate(f, 1):
                try:
                    if self.format_type == 'json':
                        log_entry = json.loads(line)
                        self.logs.append(log_entry)

                        # Extract error info
                        if log_entry.get('level') in ['ERROR', 'error', 'ERROR']:
                            self.errors.append(log_entry)

                        # Extract response times
                        if 'response_time' in log_entry:
                            self.response_times.append(float(log_entry['response_time']))

                    elif self.format_type in ['nginx', 'apache']:
                        match = re.match(self.patterns[self.format_type], line)
                        if match:
                            log_entry = match.groupdict()
                            self.logs.append(log_entry)

                            if int(log_entry['status']) >= 400:
                                self.errors.append(log_entry)

                except Exception as e:
                    print(f"  ⚠️  Warning: Failed to parse line {line_num}: {str(e)}")

        print(f"✅ Parsed {len(self.logs)} log entries, {len(self.errors)} errors found")

    def analyze_error_rate(self) -> Dict:
        """Calculate error rate over time."""
        print("\n📊 Error Rate Analysis")
        print("=" * 60)

        total_requests = len(self.logs)
        total_errors = len(self.errors)

        error_rate = (total_errors / total_requests * 100) if total_requests > 0 else 0

        print(f"  Total Requests: {total_requests}")
        print(f"  Total Errors: {total_errors}")
        print(f"  Error Rate: {error_rate:.2f}%")

        return {
            'total_requests': total_requests,
            'total_errors': total_errors,
            'error_rate': error_rate
        }

    def analyze_response_times(self) -> Dict:
        """Analyze response time statistics."""
        if not self.response_times:
            return {}

        print("\n⏱️  Response Time Statistics")
        print("=" * 60)

        mean_time = statistics.mean(self.response_times)
        median_time = statistics.median(self.response_times)
        p95 = sorted(self.response_times)[int(len(self.response_times) * 0.95)]
        p99 = sorted(self.response_times)[int(len(self.response_times) * 0.99)]

        print(f"  Mean: {mean_time:.3f}s")
        print(f"  Median: {median_time:.3f}s")
        print(f"  P95: {p95:.3f}s")
        print(f"  P99: {p99:.3f}s")

        return {
            'mean': mean_time,
            'median': median_time,
            'p95': p95,
            'p99': p99
        }

    def analyze_top_errors(self, top_n: int = 10) -> List[Tuple]:
        """Find most common error messages."""
        print(f"\n🔥 Top {top_n} Error Messages")
        print("=" * 60)

        error_messages = []
        for error in self.errors:
            if self.format_type == 'json':
                msg = error.get('message', error.get('msg', 'Unknown'))
            else:
                msg = error.get('path', 'Unknown')
            error_messages.append(msg)

        top_errors = Counter(error_messages).most_common(top_n)

        for i, (error, count) in enumerate(top_errors, 1):
            print(f"  {i}. [{count}x] {error[:80]}")

        return top_errors

    def analyze_ip_addresses(self, top_n: int = 10) -> List[Tuple]:
        """Analyze IP addresses making requests."""
        if self.format_type == 'json':
            return []

        print(f"\n🌐 Top {top_n} IP Addresses")
        print("=" * 60)

        ips = [log.get('ip') for log in self.logs if 'ip' in log]
        top_ips = Counter(ips).most_common(top_n)

        for i, (ip, count) in enumerate(top_ips, 1):
            print(f"  {i}. {ip}: {count} requests")

        return top_ips

    def analyze_status_codes(self) -> Dict:
        """Analyze HTTP status code distribution."""
        if self.format_type == 'json':
            return {}

        print("\n📈 Status Code Distribution")
        print("=" * 60)

        status_codes = [log.get('status') for log in self.logs if 'status' in log]
        status_distribution = Counter(status_codes)

        for status, count in sorted(status_distribution.items()):
            percentage = (count / len(status_codes) * 100) if status_codes else 0
            print(f"  {status}: {count} ({percentage:.1f}%)")

        return status_distribution

    def generate_report(self, top_n: int = 10) -> None:
        """Generate comprehensive analysis report."""
        print("\n" + "=" * 60)
        print("📋 LOG ANALYSIS REPORT")
        print("=" * 60)
        print(f"File: {self.log_file}")
        print(f"Format: {self.format_type}")
        print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        self.analyze_error_rate()
        self.analyze_response_times()
        self.analyze_top_errors(top_n)

        if self.format_type in ['nginx', 'apache']:
            self.analyze_ip_addresses(top_n)
            self.analyze_status_codes()

        print("\n" + "=" * 60)
        print("✨ Analysis complete!")


def main():
    parser = argparse.ArgumentParser(
        description='Analyze application logs'
    )
    parser.add_argument(
        '--file',
        required=True,
        help='Path to log file'
    )
    parser.add_argument(
        '--format',
        choices=['json', 'nginx', 'apache'],
        default='json',
        help='Log format type'
    )
    parser.add_argument(
        '--top',
        type=int,
        default=10,
        help='Number of top items to show'
    )

    args = parser.parse_args()

    analyzer = LogAnalyzer(args.file, args.format)
    analyzer.parse_logs()
    analyzer.generate_report(args.top)


if __name__ == '__main__':
    main()
