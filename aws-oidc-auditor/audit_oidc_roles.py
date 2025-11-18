#!/usr/bin/env python3
"""
AWS OIDC Auditor
================

Audits AWS IAM roles with OIDC trust policies for security misconfigurations.

This tool helps identify weak OIDC trust policies that could allow unauthorized
access from GitHub Actions workflows.

Author: Rommel Porras
License: MIT
Repository: https://github.com/rommelporras/devops-automation-toolkit
"""

import argparse
import boto3
import json
import sys
import csv
from datetime import datetime
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse


# ANSI color codes for terminal output
class Colors:
    RED = '\033[91m'
    YELLOW = '\033[93m'
    GREEN = '\033[92m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    RESET = '\033[0m'


class OIDCFinding:
    """Represents a security finding for an OIDC trust policy."""

    SEVERITY_CRITICAL = "CRITICAL"
    SEVERITY_HIGH = "HIGH"
    SEVERITY_MEDIUM = "MEDIUM"
    SEVERITY_LOW = "LOW"
    SEVERITY_INFO = "INFO"

    def __init__(self, role_name: str, role_arn: str, severity: str,
                 issue: str, recommendation: str, details: Optional[Dict] = None):
        self.role_name = role_name
        self.role_arn = role_arn
        self.severity = severity
        self.issue = issue
        self.recommendation = recommendation
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        """Convert finding to dictionary for export."""
        return {
            'role_name': self.role_name,
            'role_arn': self.role_arn,
            'severity': self.severity,
            'issue': self.issue,
            'recommendation': self.recommendation,
            'details': self.details
        }

    def get_severity_color(self) -> str:
        """Get ANSI color code for severity level."""
        severity_colors = {
            self.SEVERITY_CRITICAL: Colors.RED,
            self.SEVERITY_HIGH: Colors.RED,
            self.SEVERITY_MEDIUM: Colors.YELLOW,
            self.SEVERITY_LOW: Colors.YELLOW,
            self.SEVERITY_INFO: Colors.GREEN
        }
        return severity_colors.get(self.severity, Colors.RESET)


class OIDCAuditor:
    """Audits IAM roles for OIDC trust policy misconfigurations."""

    # Known OIDC providers
    GITHUB_OIDC_PROVIDER = "token.actions.githubusercontent.com"
    GITLAB_OIDC_PROVIDER = "gitlab.com"

    def __init__(self, profile: Optional[str] = None, region: str = "us-east-1"):
        """
        Initialize the OIDC auditor.

        Args:
            profile: AWS profile name (optional)
            region: AWS region (default: us-east-1)
        """
        session = boto3.Session(profile_name=profile, region_name=region)
        self.iam_client = session.client('iam')
        self.findings: List[OIDCFinding] = []

    def scan_all_roles(self) -> List[Dict[str, Any]]:
        """
        Scan all IAM roles and return those with OIDC trust policies.

        Returns:
            List of roles with OIDC trust policies
        """
        print(f"{Colors.BLUE}[*] Scanning IAM roles for OIDC trust policies...{Colors.RESET}")

        oidc_roles = []
        paginator = self.iam_client.get_paginator('list_roles')

        for page in paginator.paginate():
            for role in page['Roles']:
                role_name = role['RoleName']
                assume_role_policy = role['AssumeRolePolicyDocument']

                # Check if role has OIDC trust policy
                if self._has_oidc_trust_policy(assume_role_policy):
                    oidc_roles.append({
                        'role_name': role_name,
                        'role_arn': role['Arn'],
                        'assume_role_policy': assume_role_policy
                    })

        print(f"{Colors.GREEN}[✓] Found {len(oidc_roles)} roles with OIDC trust policies{Colors.RESET}")
        return oidc_roles

    def _has_oidc_trust_policy(self, policy: Dict[str, Any]) -> bool:
        """Check if policy contains OIDC trust (AssumeRoleWithWebIdentity)."""
        statements = policy.get('Statement', [])
        for statement in statements:
            action = statement.get('Action', '')
            # Handle both string and list formats
            actions = [action] if isinstance(action, str) else action
            if 'sts:AssumeRoleWithWebIdentity' in actions:
                return True
        return False

    def audit_role(self, role_data: Dict[str, Any]) -> None:
        """
        Audit a single role's OIDC trust policy for security issues.

        Args:
            role_data: Dictionary containing role information
        """
        role_name = role_data['role_name']
        role_arn = role_data['role_arn']
        policy = role_data['assume_role_policy']

        statements = policy.get('Statement', [])

        for statement in statements:
            # Only audit AssumeRoleWithWebIdentity actions
            action = statement.get('Action', '')
            actions = [action] if isinstance(action, str) else action

            if 'sts:AssumeRoleWithWebIdentity' not in actions:
                continue

            # Check for OIDC provider
            principal = statement.get('Principal', {})
            federated = principal.get('Federated', '')

            # Determine OIDC provider type
            provider_type = self._identify_provider(federated)

            if not provider_type:
                continue

            # Audit conditions
            condition = statement.get('Condition', {})

            # Check for missing conditions (CRITICAL)
            if not condition:
                self.findings.append(OIDCFinding(
                    role_name=role_name,
                    role_arn=role_arn,
                    severity=OIDCFinding.SEVERITY_CRITICAL,
                    issue="No conditions in OIDC trust policy (allows ANY token from provider)",
                    recommendation="Add StringEquals or StringLike conditions to restrict which repositories/projects can assume this role",
                    details={'federated_provider': federated}
                ))
                continue

            # Audit GitHub OIDC
            if provider_type == 'github':
                self._audit_github_conditions(role_name, role_arn, federated, condition)

            # Audit GitLab OIDC
            elif provider_type == 'gitlab':
                self._audit_gitlab_conditions(role_name, role_arn, federated, condition)

    def _identify_provider(self, federated: str) -> Optional[str]:
        """Identify OIDC provider from federated ARN."""
        if self.GITHUB_OIDC_PROVIDER in federated:
            return 'github'
        elif self.GITLAB_OIDC_PROVIDER in federated:
            return 'gitlab'
        return None

    def _audit_github_conditions(self, role_name: str, role_arn: str,
                                 federated: str, condition: Dict[str, Any]) -> None:
        """Audit GitHub OIDC conditions for security issues."""

        # Check for audience claim
        aud_conditions = condition.get('StringEquals', {}).get(f'{self.GITHUB_OIDC_PROVIDER}:aud', [])
        if not aud_conditions:
            aud_conditions = condition.get('StringLike', {}).get(f'{self.GITHUB_OIDC_PROVIDER}:aud', [])

        if not aud_conditions:
            self.findings.append(OIDCFinding(
                role_name=role_name,
                role_arn=role_arn,
                severity=OIDCFinding.SEVERITY_HIGH,
                issue="Missing audience ('aud') claim check",
                recommendation="Add condition: 'token.actions.githubusercontent.com:aud' = 'sts.amazonaws.com'",
                details={'provider': 'GitHub Actions'}
            ))
        elif aud_conditions != 'sts.amazonaws.com' and 'sts.amazonaws.com' not in aud_conditions:
            self.findings.append(OIDCFinding(
                role_name=role_name,
                role_arn=role_arn,
                severity=OIDCFinding.SEVERITY_MEDIUM,
                issue=f"Non-standard audience claim: {aud_conditions}",
                recommendation="Use standard audience: 'sts.amazonaws.com'",
                details={'current_aud': aud_conditions}
            ))

        # Check for subject claim (most important)
        sub_equals = condition.get('StringEquals', {}).get(f'{self.GITHUB_OIDC_PROVIDER}:sub')
        sub_like = condition.get('StringLike', {}).get(f'{self.GITHUB_OIDC_PROVIDER}:sub')

        if not sub_equals and not sub_like:
            self.findings.append(OIDCFinding(
                role_name=role_name,
                role_arn=role_arn,
                severity=OIDCFinding.SEVERITY_CRITICAL,
                issue="Missing subject ('sub') claim check (allows ANY GitHub repository)",
                recommendation="Add condition to restrict to specific repository: 'token.actions.githubusercontent.com:sub' = 'repo:org/repo:ref:refs/heads/main'",
                details={'provider': 'GitHub Actions'}
            ))
        else:
            # Analyze subject claim patterns
            sub_claims = sub_equals if sub_equals else sub_like
            sub_claims = [sub_claims] if isinstance(sub_claims, str) else sub_claims

            for sub_claim in sub_claims:
                # Check for overly broad wildcards
                if ':*:*' in sub_claim:
                    self.findings.append(OIDCFinding(
                        role_name=role_name,
                        role_arn=role_arn,
                        severity=OIDCFinding.SEVERITY_HIGH,
                        issue=f"Overly broad subject claim: {sub_claim} (allows any branch/tag in organization)",
                        recommendation="Restrict to specific branch: 'repo:org/repo:ref:refs/heads/main' or specific tag pattern: 'repo:org/repo:ref:refs/tags/v*'",
                        details={'current_sub': sub_claim}
                    ))

                # Check for wildcard repos
                elif 'repo:*' in sub_claim or sub_claim.endswith('/*'):
                    self.findings.append(OIDCFinding(
                        role_name=role_name,
                        role_arn=role_arn,
                        severity=OIDCFinding.SEVERITY_CRITICAL,
                        issue=f"Wildcard repository in subject claim: {sub_claim} (allows any repository)",
                        recommendation="Specify exact repository: 'repo:org/specific-repo:ref:refs/heads/main'",
                        details={'current_sub': sub_claim}
                    ))

                # Check for missing branch restrictions
                elif ':ref:' not in sub_claim:
                    self.findings.append(OIDCFinding(
                        role_name=role_name,
                        role_arn=role_arn,
                        severity=OIDCFinding.SEVERITY_MEDIUM,
                        issue=f"Subject claim missing branch restriction: {sub_claim}",
                        recommendation="Add branch restriction: 'repo:org/repo:ref:refs/heads/main'",
                        details={'current_sub': sub_claim}
                    ))

                # Check for pull_request events (can be dangerous)
                elif 'pull_request' in sub_claim:
                    self.findings.append(OIDCFinding(
                        role_name=role_name,
                        role_arn=role_arn,
                        severity=OIDCFinding.SEVERITY_HIGH,
                        issue=f"Subject claim allows pull requests: {sub_claim} (can be triggered by forks)",
                        recommendation="Use 'pull_request_target' with environment protection or restrict to specific branch",
                        details={'current_sub': sub_claim}
                    ))

    def _audit_gitlab_conditions(self, role_name: str, role_arn: str,
                                 federated: str, condition: Dict[str, Any]) -> None:
        """Audit GitLab OIDC conditions for security issues."""

        # Check for audience claim
        aud_conditions = condition.get('StringEquals', {}).get(f'{self.GITLAB_OIDC_PROVIDER}:aud')

        if not aud_conditions:
            self.findings.append(OIDCFinding(
                role_name=role_name,
                role_arn=role_arn,
                severity=OIDCFinding.SEVERITY_HIGH,
                issue="Missing audience ('aud') claim check",
                recommendation="Add condition: 'gitlab.com:aud' = 'https://gitlab.com'",
                details={'provider': 'GitLab CI'}
            ))

        # Check for subject claim
        sub_equals = condition.get('StringEquals', {}).get(f'{self.GITLAB_OIDC_PROVIDER}:sub')
        sub_like = condition.get('StringLike', {}).get(f'{self.GITLAB_OIDC_PROVIDER}:sub')

        if not sub_equals and not sub_like:
            self.findings.append(OIDCFinding(
                role_name=role_name,
                role_arn=role_arn,
                severity=OIDCFinding.SEVERITY_CRITICAL,
                issue="Missing subject ('sub') claim check (allows ANY GitLab project)",
                recommendation="Add condition to restrict to specific project: 'gitlab.com:sub' = 'project_path:group/project:ref_type:branch:ref:main'",
                details={'provider': 'GitLab CI'}
            ))

    def generate_report(self, output_format: str = 'terminal', output_file: Optional[str] = None) -> None:
        """
        Generate audit report.

        Args:
            output_format: Output format ('terminal', 'json', 'csv')
            output_file: Output file path (for json/csv)
        """
        if output_format == 'terminal':
            self._print_terminal_report()
        elif output_format == 'json':
            self._export_json_report(output_file)
        elif output_format == 'csv':
            self._export_csv_report(output_file)

    def _print_terminal_report(self) -> None:
        """Print colored report to terminal."""
        print(f"\n{Colors.BOLD}=== OIDC Trust Policy Audit Report ==={Colors.RESET}\n")

        if not self.findings:
            print(f"{Colors.GREEN}[✓] No security issues found! All OIDC roles have secure trust policies.{Colors.RESET}\n")
            return

        # Group findings by severity
        findings_by_severity = {
            OIDCFinding.SEVERITY_CRITICAL: [],
            OIDCFinding.SEVERITY_HIGH: [],
            OIDCFinding.SEVERITY_MEDIUM: [],
            OIDCFinding.SEVERITY_LOW: [],
            OIDCFinding.SEVERITY_INFO: []
        }

        for finding in self.findings:
            findings_by_severity[finding.severity].append(finding)

        # Print summary
        total_findings = len(self.findings)
        critical_count = len(findings_by_severity[OIDCFinding.SEVERITY_CRITICAL])
        high_count = len(findings_by_severity[OIDCFinding.SEVERITY_HIGH])
        medium_count = len(findings_by_severity[OIDCFinding.SEVERITY_MEDIUM])

        print(f"{Colors.BOLD}Summary:{Colors.RESET}")
        print(f"  Total findings: {total_findings}")
        print(f"  {Colors.RED}Critical: {critical_count}{Colors.RESET}")
        print(f"  {Colors.RED}High: {high_count}{Colors.RESET}")
        print(f"  {Colors.YELLOW}Medium: {medium_count}{Colors.RESET}\n")

        # Print findings by severity
        for severity in [OIDCFinding.SEVERITY_CRITICAL, OIDCFinding.SEVERITY_HIGH,
                        OIDCFinding.SEVERITY_MEDIUM, OIDCFinding.SEVERITY_LOW]:
            findings = findings_by_severity[severity]
            if not findings:
                continue

            color = findings[0].get_severity_color()
            print(f"{color}{Colors.BOLD}[{severity}] Findings:{Colors.RESET}")

            for i, finding in enumerate(findings, 1):
                print(f"\n{color}Finding #{i}:{Colors.RESET}")
                print(f"  Role: {Colors.BOLD}{finding.role_name}{Colors.RESET}")
                print(f"  ARN: {finding.role_arn}")
                print(f"  Issue: {finding.issue}")
                print(f"  Recommendation: {Colors.GREEN}{finding.recommendation}{Colors.RESET}")
                if finding.details:
                    print(f"  Details: {json.dumps(finding.details, indent=4)}")

            print()

    def _export_json_report(self, output_file: Optional[str]) -> None:
        """Export report to JSON file."""
        if not output_file:
            output_file = f"oidc-audit-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"

        report = {
            'timestamp': datetime.now().isoformat(),
            'total_findings': len(self.findings),
            'findings': [f.to_dict() for f in self.findings]
        }

        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2)

        print(f"{Colors.GREEN}[✓] Report exported to {output_file}{Colors.RESET}")

    def _export_csv_report(self, output_file: Optional[str]) -> None:
        """Export report to CSV file."""
        if not output_file:
            output_file = f"oidc-audit-{datetime.now().strftime('%Y%m%d-%H%M%S')}.csv"

        with open(output_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Role Name', 'Role ARN', 'Severity', 'Issue', 'Recommendation', 'Details'])

            for finding in self.findings:
                writer.writerow([
                    finding.role_name,
                    finding.role_arn,
                    finding.severity,
                    finding.issue,
                    finding.recommendation,
                    json.dumps(finding.details)
                ])

        print(f"{Colors.GREEN}[✓] Report exported to {output_file}{Colors.RESET}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Audit AWS IAM roles with OIDC trust policies for security misconfigurations',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  # Audit all OIDC roles in default AWS profile
  python audit_oidc_roles.py

  # Audit using specific AWS profile
  python audit_oidc_roles.py --profile production

  # Export findings to JSON
  python audit_oidc_roles.py --format json --output audit-report.json

  # Export findings to CSV
  python audit_oidc_roles.py --format csv --output audit-report.csv

Security Checks:
  - Missing conditions (allows ANY token)
  - Missing audience (aud) claim
  - Missing subject (sub) claim
  - Overly broad wildcards (repo:org/*:*)
  - Missing branch restrictions
  - Pull request events (can be exploited via forks)
  - Non-standard audience claims

Author: Rommel Porras
Repository: https://github.com/rommelporras/devops-automation-toolkit
        '''
    )

    parser.add_argument('--profile',
                       help='AWS profile name (optional)')
    parser.add_argument('--region',
                       default='us-east-1',
                       help='AWS region (default: us-east-1)')
    parser.add_argument('--format',
                       choices=['terminal', 'json', 'csv'],
                       default='terminal',
                       help='Output format (default: terminal)')
    parser.add_argument('--output',
                       help='Output file path (for json/csv formats)')

    args = parser.parse_args()

    try:
        # Initialize auditor
        auditor = OIDCAuditor(profile=args.profile, region=args.region)

        # Scan all roles
        oidc_roles = auditor.scan_all_roles()

        if not oidc_roles:
            print(f"{Colors.YELLOW}[!] No IAM roles with OIDC trust policies found{Colors.RESET}")
            return 0

        # Audit each role
        print(f"{Colors.BLUE}[*] Auditing {len(oidc_roles)} OIDC roles...{Colors.RESET}")
        for role_data in oidc_roles:
            auditor.audit_role(role_data)

        # Generate report
        auditor.generate_report(output_format=args.format, output_file=args.output)

        # Exit with error code if critical/high findings
        critical_findings = [f for f in auditor.findings if f.severity in [OIDCFinding.SEVERITY_CRITICAL, OIDCFinding.SEVERITY_HIGH]]
        if critical_findings:
            print(f"\n{Colors.RED}[!] Found {len(critical_findings)} critical/high severity issues{Colors.RESET}")
            return 1

        return 0

    except Exception as e:
        print(f"{Colors.RED}[ERROR] {str(e)}{Colors.RESET}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
