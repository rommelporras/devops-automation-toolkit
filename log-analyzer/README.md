# Log Analyzer

Analyze application and web server logs to identify patterns, errors, and performance issues.

## Features

- 📊 Error rate analysis
- ⏱️ Response time statistics (mean, median, P95, P99)
- 🔥 Top error messages
- 🌐 IP address analysis
- 📈 HTTP status code distribution
- 🎯 Multiple format support (JSON, Nginx, Apache)

## Installation

```bash
pip install python-dateutil
```

## Usage

### Analyze JSON logs
```bash
python analyze_logs.py --file app.log --format json
```

### Analyze Nginx access logs
```bash
python analyze_logs.py --file access.log --format nginx --top 20
```

### Analyze Apache logs
```bash
python analyze_logs.py --file apache_access.log --format apache
```

## Example Output

```
📋 LOG ANALYSIS REPORT
============================================================
File: app.log
Format: json
Generated: 2025-01-15 10:30:45

📊 Error Rate Analysis
============================================================
  Total Requests: 10000
  Total Errors: 250
  Error Rate: 2.50%

⏱️  Response Time Statistics
============================================================
  Mean: 0.234s
  Median: 0.156s
  P95: 0.789s
  P99: 1.234s

🔥 Top 10 Error Messages
============================================================
  1. [45x] Database connection timeout
  2. [32x] Invalid authentication token
  3. [28x] Rate limit exceeded
```

## Log Formats

### JSON Format
```json
{"timestamp": "2025-01-15T10:30:45", "level": "ERROR", "message": "Connection failed", "response_time": 0.234}
```

### Nginx Format
```
192.168.1.1 - - [15/Jan/2025:10:30:45 +0000] "GET /api/users HTTP/1.1" 200 1234
```

## Use Cases

- Debug production issues
- Monitor application health
- Identify performance bottlenecks
- Detect unusual traffic patterns
- Track error trends over time
