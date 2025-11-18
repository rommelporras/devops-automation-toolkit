# Next.js Docker Linter

**A Python CLI tool to automatically validate Next.js 16+ Dockerfiles for 2025 best practices.**

When Next.js 16 was released in October 2025, it brought Turbopack as the default bundler and made `output: 'standalone'` the production-recommended mode. However, most developers are still using outdated Docker patterns that result in 2GB+ insecure images.

**This tool solves that problem.**

## 🎯 What It Checks

### Next.js Configuration
- ✅ `next.config.js` (or `.mjs`, `.ts`) contains `output: 'standalone'`

### Dockerfile Best Practices
- ✅ **Multi-stage build** (at least 2 stages for deps, builder, runner)
- ✅ **Minimal base image** (final stage uses `node:alpine`, not full `node:20`)
- ✅ **No package.json** in final stage (already in standalone build)
- ✅ **No npm install** in final stage (dependencies from builder stage)
- ✅ **Copies standalone build** (`.next/standalone` directory)
- ✅ **Copies static assets** (`.next/static` and `public/`)
- ✅ **Non-root user** (runs as `nextjs`, `node`, or numeric UID for security)

## 🚀 Quick Start

### Installation

No installation required! Just Python 3.7+ (uses only standard library).

```bash
# Clone this repository or download the script
git clone https://github.com/rommelporras/rommelporras.github.io.git
cd rommelporras.github.io/scripts/next-docker-linter

# Make executable (optional)
chmod +x lint_nextjs_docker.py
```

### Usage

```bash
# Lint current directory
python lint_nextjs_docker.py .

# Lint specific Next.js app
python lint_nextjs_docker.py /path/to/my-nextjs-app

# Strict mode (treat warnings as errors)
python lint_nextjs_docker.py . --strict

# Show help
python lint_nextjs_docker.py --help
```

## 📊 Example Output

### ✅ Passing Configuration

```
🔍 Next.js Docker Linter
Checking: /home/user/my-nextjs-app

📄 Checking Next.js Configuration...

🐳 Checking Dockerfile...

============================================================
📋 Lint Results

✓ next.config.js contains 'output: standalone'

✓ Multi-stage build detected (3 stages)

✓ Final stage uses minimal image: node:20-alpine

✓ Final stage doesn't copy package.json (good)

✓ Final stage doesn't run npm install (good)

✓ Final stage copies .next/standalone

✓ Final stage copies .next/static

✓ Final stage runs as non-root user (security best practice)

============================================================

Summary:
  ✓ Passed: 8
  ⚠ Warnings: 0
  ✖ Errors: 0

✅ Linting PASSED
Your Next.js Docker setup follows 2025 best practices!
```

### ❌ Failing Configuration

```
🔍 Next.js Docker Linter
Checking: /home/user/my-nextjs-app

📄 Checking Next.js Configuration...

🐳 Checking Dockerfile...

============================================================
📋 Lint Results

✖ next.config.js missing 'output: standalone'.
   Add this to your Next.js config:
   module.exports = { output: 'standalone', ... }

✖ Dockerfile should use multi-stage build (found 1 stage(s)).
   Best practice: Use separate stages for deps, builder, and runner.

✖ Final stage uses: node:20.
   Recommended: Use 'node:20-alpine' for smaller image size.

✖ Final stage should NOT contain 'COPY package.json'.
   With output: 'standalone', copy only from builder: COPY --from=builder /app/.next/standalone ./

✖ Final stage should NOT run 'npm install'.
   Dependencies are already in the standalone build from the builder stage.

============================================================

Summary:
  ✓ Passed: 0
  ⚠ Warnings: 0
  ✖ Errors: 5

❌ Linting FAILED
Fix the 5 error(s) above to follow Next.js 16 best practices.
```

## 🛠️ How It Works

The linter performs these checks:

1. **Finds Next.js config** - Looks for `next.config.js`, `next.config.mjs`, or `next.config.ts`
2. **Parses config** - Uses regex to find `output: 'standalone'` declaration
3. **Analyzes Dockerfile** - Parses multi-stage build structure
4. **Validates final stage** - Ensures minimal, secure production image
5. **Reports results** - Color-coded output with actionable recommendations

## 📋 Requirements

- **Python 3.7+** (uses only standard library)
- **No external dependencies** required

## 🎓 Why This Matters

### The Problem: Bloated, Insecure Docker Images

Most Next.js Dockerfiles in 2025 still look like this:

```dockerfile
FROM node:20
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build
EXPOSE 3000
CMD ["npm", "start"]
```

**Result:**
- ✖ **2GB+ image size** (includes all node_modules, devDependencies, source code)
- ✖ **Security risk** (source code exposed, running as root)
- ✖ **Slow deployments** (5+ minute Docker pulls)

### The Solution: Next.js 16 Best Practices

With `output: 'standalone'` and multi-stage builds:

```dockerfile
# Stage 1: Dependencies
FROM node:20-alpine AS deps
...

# Stage 2: Builder
FROM node:20-alpine AS builder
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

# Stage 3: Runner (Final)
FROM node:20-alpine AS runner
ENV NODE_ENV=production
RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 nextjs

COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public

USER nextjs
EXPOSE 3000
CMD ["node", "server.js"]
```

**Result:**
- ✅ **80-100MB image size** (95% smaller)
- ✅ **Secure** (no source code, non-root user)
- ✅ **Fast deployments** (18-second pulls vs 3+ minutes)

## 🔗 Related Resources

**Blog Post:** [The DevOps Guide to Next.js 16: Turbopack, Docker & CI/CD](https://rommelporras.com/blog/nextjs-16-devops-guide-turbopack-docker-cicd)

**Official Docs:** [Next.js Deployment - Docker Image](https://nextjs.org/docs/app/building-your-application/deploying#docker-image)

## 🐛 Troubleshooting

### "No next.config.js found"

Make sure you're running the linter from your Next.js project root directory where `next.config.js` exists.

### "Dockerfile should use multi-stage build"

Your Dockerfile needs at least 2 `FROM` statements (e.g., `FROM node:20-alpine AS builder` and `FROM node:20-alpine AS runner`).

See the [blog post](https://rommelporras.com/blog/nextjs-16-devops-guide-turbopack-docker-cicd) for a complete example.

### Linter passes but image is still large

Check your actual image size:

```bash
docker build -t test .
docker images test
```

If it's over 150MB, verify:
1. You're copying from `.next/standalone` (not the entire `.next/` directory)
2. Final stage uses `node:20-alpine` (not `node:20`)
3. You're not copying `node_modules` to the final stage

## 🤝 Contributing

Found a bug or have a suggestion?
- Open an issue on [GitHub](https://github.com/rommelporras/rommelporras.github.io/issues)
- Submit a pull request
- Reach out on [LinkedIn](https://linkedin.com/in/rommelporras)

## 📝 License

MIT License - feel free to use, modify, and distribute.

## 👨‍💻 Author

**Rommel Porras**
- DevOps Consultant & 4x AWS Certified
- 🌐 [rommelporras.com](https://rommelporras.com)
- 💼 [LinkedIn](https://linkedin.com/in/rommelporras)
- 🐙 [GitHub](https://github.com/rommelporras)

---

**Built with ❤️ to help the DevOps community optimize Next.js 16 deployments**
