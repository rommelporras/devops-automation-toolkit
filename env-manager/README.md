# Environment Variables Manager

Securely manage environment variables across different environments (dev, staging, production).

## Features

- 🔐 Secure variable storage
- 🔄 Switch between environments easily
- 📝 Export to .env or YAML format
- ✅ Validate required variables
- 📋 Mask sensitive values in output
- 📦 Copy environments

## Installation

```bash
pip install cryptography pyyaml
```

## Quick Start

### Initialize
```bash
python env_manager.py init
```

### Set Variables
```bash
# Development
python env_manager.py set development DATABASE_URL "postgresql://localhost/mydb"
python env_manager.py set development API_KEY "dev_key_123"

# Production
python env_manager.py set production DATABASE_URL "postgresql://prod.server/mydb"
python env_manager.py set production API_KEY "prod_key_xyz"
```

### List Variables
```bash
python env_manager.py list development
```

### Export to .env File
```bash
# Export for development
python env_manager.py export development --output .env

# Export for production
python env_manager.py export production --output .env.prod
```

### Validate Environment
```bash
# Create required vars file
echo "DATABASE_URL\nAPI_KEY\nSECRET_KEY" > required.txt

# Validate
python env_manager.py validate production --required-vars required.txt
```

## Commands

### `init`
Initialize the environment manager
```bash
python env_manager.py init
```

### `set`
Set an environment variable
```bash
python env_manager.py set <env> <KEY> <value>
```

### `get`
Get a specific variable
```bash
python env_manager.py get production API_KEY
```

### `delete`
Delete a variable
```bash
python env_manager.py delete development OLD_KEY
```

### `list`
List all variables in an environment
```bash
python env_manager.py list production
```

### `export`
Export to file
```bash
# Export as .env
python env_manager.py export production --output .env --format dotenv

# Export as YAML
python env_manager.py export production --output config.yml --format yaml
```

### `copy`
Copy all variables from one environment to another
```bash
python env_manager.py copy development staging
```

## Example Workflow

```bash
# 1. Initialize
python env_manager.py init

# 2. Set up development environment
python env_manager.py set development DATABASE_URL "postgresql://localhost/myapp"
python env_manager.py set development REDIS_URL "redis://localhost:6379"
python env_manager.py set development SECRET_KEY "dev_secret"

# 3. Copy to staging and update URLs
python env_manager.py copy development staging
python env_manager.py set staging DATABASE_URL "postgresql://staging.example.com/myapp"

# 4. Export for use
python env_manager.py export development --output .env

# 5. Validate production
python env_manager.py validate production --required-vars required.txt
```

## Security Features

- Sensitive values (containing PASSWORD, SECRET, KEY, TOKEN) are masked in output
- Configuration stored locally in `.envconfig` directory
- Easy to exclude from version control

## .gitignore

Add these to your `.gitignore`:
```
.envconfig/
.env
.env.*
```

## Use Cases

- Manage multiple environments (dev, staging, prod)
- Team onboarding (share required vars list)
- CI/CD pipelines (validate required vars)
- Local development setup
- Environment configuration documentation
