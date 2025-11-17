# GitHub Repository Backup

Automatically backup all your GitHub repositories, including metadata, issues, and pull requests.

## Features

- 📥 Clone or update all repositories
- 📝 Backup repository metadata
- 🐛 Backup issues and pull requests
- ⚡ Multi-threaded for faster backups
- 🔄 Incremental updates
- 🏢 Support for personal and organization repos

## Installation

```bash
pip install requests
```

## Setup

1. Create a GitHub Personal Access Token:
   - Go to GitHub Settings > Developer settings > Personal access tokens
   - Generate new token with `repo` scope
   - Copy the token

## Usage

### Backup personal repositories
```bash
python backup_repos.py --username myuser --token YOUR_TOKEN --output ./backups
```

### Backup organization repositories
```bash
python backup_repos.py --org myorg --token YOUR_TOKEN --output ./backups
```

### With multi-threading and issue backup
```bash
python backup_repos.py --username myuser --token YOUR_TOKEN --output ./backups --threads 4 --backup-issues
```

## Features Explained

### Repository Cloning
- First run: Clones all repositories
- Subsequent runs: Updates existing repos with `git pull`

### Metadata Backup
Each repository gets a `.backup-metadata` directory containing:
- `repo_metadata.json`: Repository info, stars, forks, topics
- `issues.json`: All issues and pull requests (if enabled)

### Incremental Backups
- Repositories are updated, not re-cloned
- Only new issues are added
- Efficient for regular backups

## Scheduling Backups

### Linux/Mac (cron)
```bash
# Daily backup at 2 AM
0 2 * * * /usr/bin/python3 /path/to/backup_repos.py --username myuser --token TOKEN --output /backups
```

### Windows (Task Scheduler)
Create a scheduled task to run the script daily.

## Security

⚠️ **Important**: Keep your GitHub token secure!
- Don't commit tokens to Git
- Use environment variables
- Restrict token permissions to only what's needed

```bash
# Use environment variable
export GITHUB_TOKEN="your_token_here"
python backup_repos.py --username myuser --token $GITHUB_TOKEN --output ./backups
```

## Example Output

```
🔐 GitHub Repository Backup
============================================================
🔍 Fetching repositories for user: myuser
✅ Found 25 repositories

🚀 Starting backup of 25 repositories (using 4 threads)...

📦 Backing up: myuser/project1
  📥 Cloning project1...
  📝 Backing up issues for project1...
  ✅ Backed up 45 issues

📦 Backing up: myuser/project2
  🔄 Updating project2...

✨ Backup complete!
📁 Backups saved to: /home/user/backups
```
