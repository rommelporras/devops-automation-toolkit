#!/usr/bin/env python3
"""
Next.js Docker Linter
A linter to check Next.js 16+ Dockerfiles for best practices.

This tool validates:
- next.config.js has output: 'standalone'
- Dockerfile uses multi-stage build
- Final stage uses minimal base image (alpine)
- Final stage doesn't include unnecessary npm operations

Usage:
    python lint_nextjs_docker.py /path/to/nextjs-app
    python lint_nextjs_docker.py . --strict
"""

import argparse
import os
import re
import sys
from pathlib import Path
from typing import List, Tuple


class Colors:
    """ANSI color codes for terminal output"""
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'


class LintResult:
    """Container for lint check results"""
    def __init__(self, passed: bool, message: str, severity: str = 'error'):
        self.passed = passed
        self.message = message
        self.severity = severity  # 'error', 'warning', 'info'


class NextDockerLinter:
    """Linter for Next.js Docker configurations"""

    def __init__(self, app_path: str, strict: bool = False):
        self.app_path = Path(app_path).resolve()
        self.strict = strict
        self.results: List[LintResult] = []

    def run(self) -> bool:
        """Run all lint checks"""
        print(f"\n{Colors.BOLD}🔍 Next.js Docker Linter{Colors.END}")
        print(f"Checking: {self.app_path}\n")

        # Check if directory exists
        if not self.app_path.exists():
            print(f"{Colors.RED}✖ Error: Directory not found: {self.app_path}{Colors.END}")
            return False

        # Run all checks
        self.check_next_config()
        self.check_dockerfile()

        # Print summary
        self.print_summary()

        # Determine if linting passed
        errors = [r for r in self.results if not r.passed and r.severity == 'error']
        return len(errors) == 0

    def check_next_config(self):
        """Check if next.config.js/mjs/ts has output: 'standalone'"""
        print(f"{Colors.BOLD}📄 Checking Next.js Configuration...{Colors.END}")

        # Try different config file extensions
        config_files = [
            'next.config.js',
            'next.config.mjs',
            'next.config.ts'
        ]

        config_path = None
        for filename in config_files:
            potential_path = self.app_path / filename
            if potential_path.exists():
                config_path = potential_path
                break

        if not config_path:
            self.results.append(LintResult(
                False,
                f"No next.config.js/mjs/ts found in {self.app_path}",
                'error'
            ))
            return

        # Read config file
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config_content = f.read()
        except Exception as e:
            self.results.append(LintResult(
                False,
                f"Failed to read {config_path}: {e}",
                'error'
            ))
            return

        # Check for output: 'standalone'
        # Matches: output: 'standalone', output: "standalone", output:'standalone'
        standalone_pattern = r"output\s*:\s*['\"]standalone['\"]"

        if re.search(standalone_pattern, config_content):
            self.results.append(LintResult(
                True,
                f"✓ {config_path.name} contains 'output: standalone'",
                'info'
            ))
        else:
            self.results.append(LintResult(
                False,
                f"✖ {config_path.name} missing 'output: standalone'.\n   Add this to your Next.js config:\n   module.exports = {{ output: 'standalone', ... }}",
                'error'
            ))

    def check_dockerfile(self):
        """Check Dockerfile for best practices"""
        print(f"\n{Colors.BOLD}🐳 Checking Dockerfile...{Colors.END}")

        dockerfile_path = self.app_path / 'Dockerfile'

        if not dockerfile_path.exists():
            self.results.append(LintResult(
                False,
                "No Dockerfile found",
                'error'
            ))
            return

        # Read Dockerfile
        try:
            with open(dockerfile_path, 'r', encoding='utf-8') as f:
                dockerfile_content = f.read()
        except Exception as e:
            self.results.append(LintResult(
                False,
                f"Failed to read Dockerfile: {e}",
                'error'
            ))
            return

        # Check 1: Multi-stage build
        from_statements = re.findall(r'^FROM\s+(\S+)\s+(?:AS\s+)?(\S+)?', dockerfile_content, re.MULTILINE)

        if len(from_statements) < 2:
            self.results.append(LintResult(
                False,
                f"✖ Dockerfile should use multi-stage build (found {len(from_statements)} stage(s)).\n   Best practice: Use separate stages for deps, builder, and runner.",
                'error'
            ))
        else:
            self.results.append(LintResult(
                True,
                f"✓ Multi-stage build detected ({len(from_statements)} stages)",
                'info'
            ))

        # Check 2: Final stage uses minimal image (alpine)
        if from_statements:
            final_stage_image = from_statements[-1][0]

            if 'alpine' in final_stage_image.lower():
                self.results.append(LintResult(
                    True,
                    f"✓ Final stage uses minimal image: {final_stage_image}",
                    'info'
                ))
            else:
                severity = 'error' if self.strict else 'warning'
                self.results.append(LintResult(
                    False if self.strict else True,
                    f"{'✖' if self.strict else '⚠'} Final stage uses: {final_stage_image}.\n   Recommended: Use 'node:20-alpine' for smaller image size.",
                    severity
                ))

        # Check 3: Final stage should NOT have COPY package.json or RUN npm install
        # Extract final stage content (after last FROM)
        stages = re.split(r'^FROM\s+', dockerfile_content, flags=re.MULTILINE)
        if len(stages) > 1:
            final_stage = stages[-1]

            # Check for COPY package.json in final stage
            if re.search(r'COPY.*package.*\.json', final_stage, re.IGNORECASE):
                self.results.append(LintResult(
                    False,
                    "✖ Final stage should NOT contain 'COPY package.json'.\n   With output: 'standalone', copy only from builder: COPY --from=builder /app/.next/standalone ./",
                    'error'
                ))
            else:
                self.results.append(LintResult(
                    True,
                    "✓ Final stage doesn't copy package.json (good)",
                    'info'
                ))

            # Check for RUN npm install/ci in final stage
            if re.search(r'RUN\s+(npm|yarn|pnpm)\s+(install|ci)', final_stage, re.IGNORECASE):
                self.results.append(LintResult(
                    False,
                    "✖ Final stage should NOT run 'npm install'.\n   Dependencies are already in the standalone build from the builder stage.",
                    'error'
                ))
            else:
                self.results.append(LintResult(
                    True,
                    "✓ Final stage doesn't run npm install (good)",
                    'info'
                ))

            # Check 4: Copies standalone build
            if re.search(r'COPY.*\.next/standalone', final_stage):
                self.results.append(LintResult(
                    True,
                    "✓ Final stage copies .next/standalone",
                    'info'
                ))
            else:
                self.results.append(LintResult(
                    False,
                    "⚠ Final stage should copy .next/standalone.\n   Add: COPY --from=builder /app/.next/standalone ./",
                    'warning'
                ))

            # Check 5: Copies static assets
            if re.search(r'COPY.*\.next/static', final_stage):
                self.results.append(LintResult(
                    True,
                    "✓ Final stage copies .next/static",
                    'info'
                ))
            else:
                self.results.append(LintResult(
                    False,
                    "⚠ Final stage should copy .next/static.\n   Add: COPY --from=builder /app/.next/static ./.next/static",
                    'warning'
                ))

            # Check 6: Non-root user
            if re.search(r'USER\s+(nextjs|node|[0-9]+)', final_stage, re.IGNORECASE):
                self.results.append(LintResult(
                    True,
                    "✓ Final stage runs as non-root user (security best practice)",
                    'info'
                ))
            else:
                self.results.append(LintResult(
                    False,
                    "⚠ Final stage should run as non-root user.\n   Add: USER nextjs",
                    'warning'
                ))

    def print_summary(self):
        """Print lint results summary"""
        print(f"\n{Colors.BOLD}{'='*60}{Colors.END}")
        print(f"{Colors.BOLD}📋 Lint Results{Colors.END}\n")

        errors = []
        warnings = []
        info = []

        for result in self.results:
            color = Colors.GREEN if result.passed else (Colors.YELLOW if result.severity == 'warning' else Colors.RED)
            print(f"{color}{result.message}{Colors.END}\n")

            if not result.passed:
                if result.severity == 'error':
                    errors.append(result)
                elif result.severity == 'warning':
                    warnings.append(result)
            else:
                info.append(result)

        print(f"{Colors.BOLD}{'='*60}{Colors.END}")
        print(f"\n{Colors.BOLD}Summary:{Colors.END}")
        print(f"  ✓ Passed: {Colors.GREEN}{len(info)}{Colors.END}")
        print(f"  ⚠ Warnings: {Colors.YELLOW}{len(warnings)}{Colors.END}")
        print(f"  ✖ Errors: {Colors.RED}{len(errors)}{Colors.END}\n")

        if errors:
            print(f"{Colors.RED}{Colors.BOLD}❌ Linting FAILED{Colors.END}")
            print(f"{Colors.RED}Fix the {len(errors)} error(s) above to follow Next.js 16 best practices.{Colors.END}\n")
        elif warnings:
            print(f"{Colors.YELLOW}{Colors.BOLD}⚠️  Linting PASSED with warnings{Colors.END}")
            print(f"{Colors.YELLOW}Consider fixing {len(warnings)} warning(s) for optimal configuration.{Colors.END}\n")
        else:
            print(f"{Colors.GREEN}{Colors.BOLD}✅ Linting PASSED{Colors.END}")
            print(f"{Colors.GREEN}Your Next.js Docker setup follows 2025 best practices!{Colors.END}\n")


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description='Lint Next.js Docker configuration for best practices',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Lint current directory
  python lint_nextjs_docker.py .

  # Lint specific Next.js app
  python lint_nextjs_docker.py /path/to/my-nextjs-app

  # Strict mode (treat warnings as errors)
  python lint_nextjs_docker.py . --strict

For more information, see: https://rommelporras.com/blog/nextjs-16-devops-guide
        """
    )

    parser.add_argument(
        'path',
        nargs='?',
        default='.',
        help='Path to Next.js application directory (default: current directory)'
    )

    parser.add_argument(
        '--strict',
        action='store_true',
        help='Treat warnings as errors'
    )

    parser.add_argument(
        '--version',
        action='version',
        version='next-docker-linter 1.0.0'
    )

    args = parser.parse_args()

    # Run linter
    linter = NextDockerLinter(args.path, strict=args.strict)
    success = linter.run()

    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
