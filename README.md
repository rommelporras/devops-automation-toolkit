# DevOps Automation Toolkit

Production-ready Python automation scripts for common DevOps tasks. Built from real-world needs, battle-tested in production environments.

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

## 📦 Tools Included

| Tool | Description | AWS Required |
|------|-------------|--------------|
| **[Next.js Docker Linter](#nextjs-docker-linter)** | Lint Next.js 16+ Dockerfiles for production best practices and security | ❌ No |
| **[AWS CUR K8s Parser](#aws-cur-k8s-parser)** | Parse AWS Cost and Usage Reports for EKS namespace-level cost allocation | ✅ Yes |
| **[AWS Cleanup](#aws-cleanup)** | Find and remove unused AWS resources (EBS volumes, Elastic IPs, RDS instances) | ✅ Yes |
| **[Log Analyzer](#log-analyzer)** | Analyze application logs for errors, patterns, and anomalies | ❌ No |
| **[GitHub Backup](#github-backup)** | Backup all repositories from GitHub account or organization | ❌ No |
| **[Env Manager](#env-manager)** | Manage environment variables across dev/staging/prod environments | ❌ No |

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- AWS CLI configured (for AWS Cleanup tool only)

### Installation

```bash
# Clone the repository
git clone https://github.com/rommelporras/devops-automation-toolkit.git
cd devops-automation-toolkit

# Install dependencies for all tools
pip install -r requirements.txt

# Or install dependencies for specific tools
pip install -r next-docker-linter/requirements.txt
pip install -r aws-cur-k8s-parser/requirements.txt
pip install -r aws-cleanup/requirements.txt
pip install -r log-analyzer/requirements.txt
pip install -r github-backup/requirements.txt
pip install -r env-manager/requirements.txt
```

## 🛠️ Tools Documentation

### Next.js Docker Linter

Lint Next.js 16+ Docker configurations for production best practices and security.

**Features:**
- ✅ Validates `output: 'standalone'` in Next.js config
- 🏗️ Checks multi-stage Docker builds (deps → builder → runner)
- 🐳 Ensures minimal base images (node:alpine vs node:20)
- 🔒 Verifies non-root user execution (security)
- ⚡ Zero dependencies (Python stdlib only)
- 🎯 Color-coded output with actionable recommendations

**Usage:**

```bash
cd next-docker-linter

# Lint a Next.js project
python lint_nextjs_docker.py /path/to/nextjs-app

# Strict mode (treat warnings as errors)
python lint_nextjs_docker.py /path/to/nextjs-app --strict

# Get help
python lint_nextjs_docker.py --help
```

**What it checks:**
- Next.js config has `output: 'standalone'` enabled
- Dockerfile uses multi-stage builds (not single-stage)
- Final stage uses minimal Alpine images
- Standalone build and static assets are properly copied
- Container runs as non-root user

**[Full Next.js Docker Linter Documentation →](next-docker-linter/README.md)**

---

### AWS CUR K8s Parser

Parse AWS Cost and Usage Reports for EKS namespace-level cost allocation.

**Features:**
- 💰 Leverages Oct 2025 AWS feature (native K8s labels in CUR)
- 📦 Finds and downloads latest CUR from S3 automatically
- 🔍 Filters for Amazon EKS costs only (from millions of rows)
- 📊 Aggregates by Kubernetes namespace
- 🎨 Color-coded terminal output
- 📤 Export to CSV or JSON for dashboards

**Usage:**

```bash
cd aws-cur-k8s-parser

# Parse latest CUR file
python parse_cur_k8s.py --bucket my-cur-bucket --prefix cur-reports/

# Filter by specific month
python parse_cur_k8s.py --bucket my-cur-bucket --month 2025-01

# Export to CSV
python parse_cur_k8s.py --bucket my-cur-bucket --output costs.csv

# Get help
python parse_cur_k8s.py --help
```

**Prerequisites:**
- AWS CUR enabled with Kubernetes resource tags (Oct 2025+ feature)
- boto3, pandas, and pyarrow installed
- AWS credentials with S3 read access to CUR bucket

**[Full AWS CUR K8s Parser Documentation →](aws-cur-k8s-parser/README.md)**

---

### AWS Cleanup

Find and optionally delete unused AWS resources to reduce costs.

**Features:**
- 🔍 Find unattached EBS volumes
- 🌐 Identify unused Elastic IPs
- 💾 Detect idle RDS instances
- 📸 Find orphaned snapshots
- 🛡️ Safe dry-run mode by default

**Usage:**

```bash
cd aws-cleanup

# List unused resources (dry-run mode)
python cleanup.py --profile myprofile --region us-east-1

# Delete specific resource types
python cleanup.py --profile myprofile --region us-west-2 --delete --resource-type ebs

# Delete all unused resources (use with caution!)
python cleanup.py --profile myprofile --delete --resource-type all

# Get help
python cleanup.py --help
```

**Parameters:**
- `--profile` - AWS CLI profile name (optional, uses default if not specified)
- `--region` - AWS region (default: us-east-1)
- `--dry-run` - Only list resources without deleting (default: true)
- `--delete` - Actually delete resources (use with caution!)
- `--resource-type` - Type of resources to check: `ebs`, `eip`, `rds`, `all` (default: all)

**[Full AWS Cleanup Documentation →](aws-cleanup/README.md)**

---

### Log Analyzer

Analyze application logs to identify patterns, errors, and anomalies.

**Features:**
- 📝 Parse multiple log formats (JSON, Apache, Nginx, syslog)
- 📊 Error rate analysis
- ⏱️ Response time statistics
- 🔝 Top error messages
- 🌍 IP address analysis
- 📈 Time-based patterns

**Usage:**

```bash
cd log-analyzer

# Analyze JSON logs
python analyze.py --file /var/log/app.log --format json

# Analyze nginx access logs
python analyze.py --file /var/log/nginx/access.log --format nginx --top 20

# Generate HTML report
python analyze.py --file app.log --format json --output report.html

# Get help
python analyze.py --help
```

**Parameters:**
- `--file` - Path to log file (required)
- `--format` - Log format: `json`, `nginx`, `apache`, `syslog` (default: json)
- `--top` - Number of top items to show (default: 10)
- `--output` - Output file for HTML report (optional)
- `--start-date` - Filter logs from this date (YYYY-MM-DD)
- `--end-date` - Filter logs until this date (YYYY-MM-DD)

**[Full Log Analyzer Documentation →](log-analyzer/README.md)**

---

### GitHub Backup

Backup all repositories from a GitHub account or organization.

**Features:**
- 📦 Clone or update all repositories
- 📝 Backup repository metadata (issues, PRs, releases)
- 👥 Support for personal and organization repos
- ♻️ Incremental backups
- ⚡ Multi-threaded for faster backups

**Usage:**

```bash
cd github-backup

# Backup personal repositories
python backup.py --username myuser --token ghp_xxxxx --output ./backups

# Backup organization repositories
python backup.py --org myorg --token ghp_xxxxx --output ./backups --threads 4

# Backup with metadata
python backup.py --username myuser --token ghp_xxxxx --output ./backups --metadata

# Get help
python backup.py --help
```

**Parameters:**
- `--username` - GitHub username (for personal repos)
- `--org` - GitHub organization name (for org repos)
- `--token` - GitHub personal access token (required)
- `--output` - Output directory for backups (default: ./backups)
- `--threads` - Number of parallel download threads (default: 2)
- `--metadata` - Backup issues, PRs, and releases (default: false)

**[Full GitHub Backup Documentation →](github-backup/README.md)**

---

### Env Manager

Manage environment variables across different environments (dev, staging, prod).

**Features:**
- 🔐 Store environment variables securely
- 🔄 Switch between environments easily
- 📄 Generate .env files
- ✅ Validate required variables
- 📤 Export to different formats (env, json, yaml)

**Usage:**

```bash
cd env-manager

# Initialize configuration
python manager.py init

# Set environment variable
python manager.py set dev DATABASE_URL "postgresql://localhost/mydb"
python manager.py set prod API_KEY "secret-key-here"

# Export to .env file
python manager.py export dev --output .env.dev
python manager.py export prod --output .env.prod --format env

# Validate required variables
python manager.py validate prod --required-vars config/required.txt

# List all environments
python manager.py list

# Get help
python manager.py --help
```

**Parameters:**
- `init` - Initialize configuration directory
- `set <env> <key> <value>` - Set environment variable
- `get <env> <key>` - Get environment variable value
- `export <env>` - Export environment to file
- `--output` - Output file path (default: .env)
- `--format` - Export format: `env`, `json`, `yaml` (default: env)
- `validate <env>` - Validate required variables
- `--required-vars` - File with required variable names (one per line)
- `list` - List all environments

**[Full Env Manager Documentation →](env-manager/README.md)**

---

## 📋 Common CLI Patterns

All tools follow consistent CLI patterns:

**Help:**
```bash
python <tool>.py --help
```

**Dry-run mode (where applicable):**
```bash
python cleanup.py --dry-run  # See what would be deleted
```

**Verbose output:**
```bash
python <tool>.py --verbose  # Show detailed logs
```

## 🔒 Security Best Practices

### AWS Credentials

- **Never commit AWS credentials** to version control
- Use AWS CLI profiles (`aws configure --profile myprofile`)
- Use IAM roles when running on EC2/ECS
- Grant least-privilege permissions

**Recommended IAM policy for AWS Cleanup:**

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ec2:DescribeVolumes",
        "ec2:DeleteVolume",
        "ec2:DescribeAddresses",
        "ec2:ReleaseAddress",
        "rds:DescribeDBInstances"
      ],
      "Resource": "*"
    }
  ]
}
```

### GitHub Tokens

- Use **fine-grained personal access tokens** with minimum scopes
- Required scopes for GitHub Backup: `repo` (full control)
- Store tokens in environment variables, not in code
- Rotate tokens regularly

### Environment Variables

- Use Env Manager to keep secrets out of version control
- Never commit `.env` files with real credentials
- Use different credentials for dev/staging/prod

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 👤 Author

**Rommel Porras**
- Website: [rommelporras.com](https://rommelporras.com)
- GitHub: [@rommelporras](https://github.com/rommelporras)
- LinkedIn: [linkedin.com/in/rommelporras](https://linkedin.com/in/rommelporras)

## ⭐ Show your support

Give a ⭐️ if these tools helped you!

## 📚 Related Projects

- [portfolio-infrastructure](https://github.com/rommelporras/portfolio-infrastructure) - Production homelab infrastructure with Docker, Cloudflare Tunnel, and automated deployment
- [rommelporras.com](https://rommelporras.com) - Personal portfolio website with DevOps blog

---

**Built with ❤️ for the DevOps community**
