#!/usr/bin/env python3
"""
GitHub Repository Backup Script
--------------------------------
Backup all repositories from a GitHub account or organization.

Features:
- Clone or update all repositories
- Backup repository metadata (issues, PRs, releases)
- Support for personal and organization repos
- Incremental backups
- Multi-threaded for faster backups

Usage:
    python backup_repos.py --username myuser --token <token> --output ./backups
    python backup_repos.py --org myorg --token <token> --output ./backups --threads 4

Requirements:
    pip install requests
"""

import argparse
import json
import subprocess
from pathlib import Path
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor
import requests


class GitHubBackup:
    def __init__(self, token: str, output_dir: str):
        """Initialize GitHub backup."""
        self.token = token
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.headers = {
            'Authorization': f'token {token}',
            'Accept': 'application/vnd.github.v3+json'
        }
        self.base_url = 'https://api.github.com'

    def get_user_repos(self, username: str) -> List[Dict]:
        """Get all repositories for a user."""
        print(f"\n🔍 Fetching repositories for user: {username}")

        repos = []
        page = 1

        while True:
            url = f'{self.base_url}/users/{username}/repos'
            params = {'page': page, 'per_page': 100, 'type': 'all'}
            response = requests.get(url, headers=self.headers, params=params)

            if response.status_code != 200:
                print(f"❌ Error: {response.status_code} - {response.text}")
                break

            page_repos = response.json()
            if not page_repos:
                break

            repos.extend(page_repos)
            page += 1

        print(f"✅ Found {len(repos)} repositories")
        return repos

    def get_org_repos(self, org: str) -> List[Dict]:
        """Get all repositories for an organization."""
        print(f"\n🔍 Fetching repositories for organization: {org}")

        repos = []
        page = 1

        while True:
            url = f'{self.base_url}/orgs/{org}/repos'
            params = {'page': page, 'per_page': 100}
            response = requests.get(url, headers=self.headers, params=params)

            if response.status_code != 200:
                print(f"❌ Error: {response.status_code} - {response.text}")
                break

            page_repos = response.json()
            if not page_repos:
                break

            repos.extend(page_repos)
            page += 1

        print(f"✅ Found {len(repos)} repositories")
        return repos

    def clone_or_update_repo(self, repo: Dict) -> bool:
        """Clone repository or update if it already exists."""
        repo_name = repo['name']
        clone_url = repo['clone_url']
        repo_path = self.output_dir / repo_name

        try:
            if repo_path.exists():
                print(f"  🔄 Updating {repo_name}...")
                subprocess.run(
                    ['git', '-C', str(repo_path), 'pull'],
                    check=True,
                    capture_output=True
                )
            else:
                print(f"  📥 Cloning {repo_name}...")
                subprocess.run(
                    ['git', 'clone', clone_url, str(repo_path)],
                    check=True,
                    capture_output=True
                )

            return True

        except subprocess.CalledProcessError as e:
            print(f"  ❌ Failed to backup {repo_name}: {e}")
            return False

    def backup_metadata(self, repo: Dict) -> None:
        """Backup repository metadata (description, topics, etc)."""
        repo_name = repo['name']
        metadata_dir = self.output_dir / repo_name / '.backup-metadata'
        metadata_dir.mkdir(parents=True, exist_ok=True)

        # Save basic metadata
        metadata = {
            'name': repo['name'],
            'full_name': repo['full_name'],
            'description': repo['description'],
            'homepage': repo['homepage'],
            'topics': repo.get('topics', []),
            'language': repo['language'],
            'stargazers_count': repo['stargazers_count'],
            'watchers_count': repo['watchers_count'],
            'forks_count': repo['forks_count'],
            'created_at': repo['created_at'],
            'updated_at': repo['updated_at'],
            'archived': repo['archived'],
            'disabled': repo['disabled']
        }

        metadata_file = metadata_dir / 'repo_metadata.json'
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)

    def backup_issues(self, repo: Dict) -> None:
        """Backup repository issues."""
        owner = repo['owner']['login']
        repo_name = repo['name']

        print(f"    📝 Backing up issues for {repo_name}...")

        issues = []
        page = 1

        while True:
            url = f'{self.base_url}/repos/{owner}/{repo_name}/issues'
            params = {'state': 'all', 'page': page, 'per_page': 100}
            response = requests.get(url, headers=self.headers, params=params)

            if response.status_code != 200:
                break

            page_issues = response.json()
            if not page_issues:
                break

            issues.extend(page_issues)
            page += 1

        if issues:
            metadata_dir = self.output_dir / repo_name / '.backup-metadata'
            metadata_dir.mkdir(parents=True, exist_ok=True)

            issues_file = metadata_dir / 'issues.json'
            with open(issues_file, 'w') as f:
                json.dump(issues, f, indent=2)

            print(f"    ✅ Backed up {len(issues)} issues")

    def backup_repo(self, repo: Dict, backup_issues: bool = False) -> None:
        """Backup a single repository."""
        print(f"\n📦 Backing up: {repo['full_name']}")

        # Clone or update repository
        success = self.clone_or_update_repo(repo)

        if success:
            # Backup metadata
            self.backup_metadata(repo)

            # Optionally backup issues
            if backup_issues and not repo['archived']:
                self.backup_issues(repo)

    def backup_all(self, repos: List[Dict], threads: int = 2, backup_issues: bool = False) -> None:
        """Backup all repositories using thread pool."""
        print(f"\n🚀 Starting backup of {len(repos)} repositories (using {threads} threads)...")

        with ThreadPoolExecutor(max_workers=threads) as executor:
            futures = [
                executor.submit(self.backup_repo, repo, backup_issues)
                for repo in repos
            ]

            for future in futures:
                future.result()

        print("\n✨ Backup complete!")
        print(f"📁 Backups saved to: {self.output_dir.absolute()}")


def main():
    parser = argparse.ArgumentParser(
        description='Backup GitHub repositories'
    )
    parser.add_argument(
        '--token',
        required=True,
        help='GitHub personal access token'
    )
    parser.add_argument(
        '--username',
        help='GitHub username'
    )
    parser.add_argument(
        '--org',
        help='GitHub organization name'
    )
    parser.add_argument(
        '--output',
        default='./github-backups',
        help='Output directory for backups'
    )
    parser.add_argument(
        '--threads',
        type=int,
        default=2,
        help='Number of concurrent backups'
    )
    parser.add_argument(
        '--backup-issues',
        action='store_true',
        help='Also backup issues and PRs'
    )

    args = parser.parse_args()

    if not args.username and not args.org:
        parser.error('Either --username or --org must be specified')

    print("🔐 GitHub Repository Backup")
    print("=" * 60)

    backup = GitHubBackup(args.token, args.output)

    if args.username:
        repos = backup.get_user_repos(args.username)
    else:
        repos = backup.get_org_repos(args.org)

    if repos:
        backup.backup_all(repos, args.threads, args.backup_issues)
    else:
        print("❌ No repositories found")


if __name__ == '__main__':
    main()
