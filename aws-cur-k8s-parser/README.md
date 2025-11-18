# AWS CUR Kubernetes Parser

**Parse AWS Cost and Usage Reports for EKS namespace-level cost allocation using the October 2025 native AWS feature.**

In October 2025, AWS released a game-changing feature: **native Kubernetes labels in the Cost and Usage Report (CUR)**. This tool makes it easy to extract and analyze EKS costs by namespace without installing any in-cluster agents.

## 🎯 What It Does

- ✅ **Finds** the latest CUR file in your S3 bucket
- ✅ **Downloads** and parses Parquet or CSV.gz formats
- ✅ **Filters** for Amazon EKS costs only
- ✅ **Aggregates** costs by Kubernetes namespace
- ✅ **Displays** beautiful terminal reports with color-coding
- ✅ **Exports** to CSV or JSON for further analysis

## 🚀 Quick Start

### Prerequisites

1. **AWS CUR configured** with `SPLIT_COST_ALLOCATION_DATA`:
   ```bash
   aws cur modify-report-definition \
     --report-name my-cur \
     --additional-schema-elements RESOURCES SPLIT_COST_ALLOCATION_DATA
   ```

2. **Cost allocation tags enabled**:
   ```bash
   aws ce update-cost-allocation-tags-status \
     --cost-allocation-tags-status \
       TagKey=aws:eks:cluster-name,Status=Active \
       TagKey=aws:eks:namespace,Status=Active
   ```

3. **AWS credentials configured**:
   ```bash
   aws configure
   ```

### Installation

```bash
# Clone repository
git clone https://github.com/rommelporras/rommelporras.github.io.git
cd rommelporras.github.io/scripts/aws-cur-k8s-parser

# Install dependencies
pip install -r requirements.txt
```

### Usage

```bash
# Parse latest CUR file
python parse_cur_k8s.py --bucket my-cur-bucket --prefix cur-reports/

# Parse specific month
python parse_cur_k8s.py --bucket my-cur-bucket --month 2025-01

# Export to CSV
python parse_cur_k8s.py --bucket my-cur-bucket --export csv --output eks-costs.csv

# Export to JSON
python parse_cur_k8s.py --bucket my-cur-bucket --export json --output eks-costs.json
```

## 📊 Example Output

```
🔍 Searching for CUR files...
Bucket: my-cur-bucket
Prefix: cur-reports

✓ Found 3 CUR file(s)
Latest: cur-reports/year=2025/month=01/my-cur-00001.parquet
Modified: 2025-01-19 08:15:32+00:00
Size: 127.34 MB

📥 Downloading CUR file...
✓ Downloaded to /tmp/cur-parser/my-cur-00001.parquet

📊 Parsing CUR data...
✓ Loaded 1,234,567 rows

🔍 Filtering for Amazon EKS costs...
✓ Found 45,231 EKS cost records

📈 Aggregating costs by namespace...
✓ Aggregated into 12 namespace(s)

======================================================================
💰 EKS Cost Report by Namespace

Namespace                                             Cost
----------------------------------------------------------------------
production-api                                    $45,234.21 (35.6%)
production-database                               $32,112.45 (25.3%)
production-cache                                  $18,443.12 (14.5%)
staging-api                                       $12,443.12  (9.8%)
production-worker                                  $8,221.33  (6.5%)
dev-playground                                     $5,112.88  (4.0%)
staging-database                                   $3,002.45  (2.4%)
monitoring                                         $1,445.67  (1.1%)
ci-cd                                                $892.34  (0.7%)
untagged                                             $112.43  (0.1%)
----------------------------------------------------------------------
TOTAL                                           $127,020.00

======================================================================

✅ Done!
```

## 🛠️ How It Works

### Step 1: Find Latest CUR File

The tool connects to your S3 bucket and searches for the latest CUR file (Parquet or CSV.gz format). You can optionally specify a month to analyze historical data.

### Step 2: Download and Parse

Downloads the CUR file to `/tmp/cur-parser/` and loads it using pandas. Supports both Parquet (faster) and compressed CSV formats.

### Step 3: Filter for EKS

Filters the massive CUR data (millions of rows) for only Amazon EKS costs using the `line_item_product_code` column.

### Step 4: Aggregate by Namespace

Groups EKS costs by the `resource_tags_aws_eks_namespace` column (added in Oct 2025 AWS update). Resources without namespace tags show as "untagged".

### Step 5: Display & Export

Prints a color-coded terminal report sorted by cost (highest first). Optionally exports to CSV or JSON for dashboards, BI tools, or further analysis.

## 📋 Requirements

- **Python 3.7+**
- **boto3** - AWS SDK for Python
- **pandas** - Data analysis library
- **pyarrow** - For reading Parquet files (optional but recommended)

Install all dependencies:
```bash
pip install -r requirements.txt
```

## 🔧 Advanced Usage

### Filter by Specific Month

```bash
# Analyze January 2025 costs
python parse_cur_k8s.py --bucket my-cur-bucket --month 2025-01
```

### Custom S3 Prefix

```bash
# If your CUR files are at a different path
python parse_cur_k8s.py --bucket my-cur-bucket --prefix my-custom-path/cur/
```

### Different AWS Region

```bash
# If your S3 bucket is in a different region
python parse_cur_k8s.py --bucket my-cur-bucket --region us-west-2
```

### Automated Monthly Reports

Create a cron job to generate monthly EKS cost reports:

```bash
# Add to crontab (runs on 2nd of each month at 9 AM)
0 9 2 * * cd /path/to/aws-cur-k8s-parser && python parse_cur_k8s.py --bucket my-cur-bucket --month $(date -d "last month" +\%Y-\%m) --export csv --output /reports/eks-costs-$(date -d "last month" +\%Y-\%m).csv
```

## 🐛 Troubleshooting

### "No CUR files found"

**Cause**: Bucket or prefix is incorrect, or CUR hasn't generated yet.

**Fix**:
1. Verify bucket name: `aws s3 ls s3://my-cur-bucket/`
2. Check CUR configuration: AWS Console → Cost Management → Cost & Usage Reports
3. Wait 24 hours after enabling CUR (first report takes time)

### "Namespace column not found"

**Cause**: Your CUR doesn't include `SPLIT_COST_ALLOCATION_DATA`.

**Fix**:
```bash
aws cur modify-report-definition \
  --report-name my-cur \
  --additional-schema-elements RESOURCES SPLIT_COST_ALLOCATION_DATA
```

Wait 24 hours for the next CUR generation.

### "AWS credentials not found"

**Cause**: boto3 can't find your AWS credentials.

**Fix**:
```bash
aws configure
# Enter: Access Key ID, Secret Access Key, Region
```

Or use environment variables:
```bash
export AWS_ACCESS_KEY_ID=your-key
export AWS_SECRET_ACCESS_KEY=your-secret
export AWS_DEFAULT_REGION=us-east-1
```

### "No EKS costs found"

**Cause**: Your account doesn't have EKS resources, or the selected month has no EKS usage.

**Fix**: Verify EKS clusters are running and check a different month.

## 💡 Why This Tool?

### The Problem

Before October 2025, getting namespace-level EKS costs required:
- Installing OpenCost or Kubecost in-cluster
- Estimating costs from metrics
- Reconciling estimates with actual AWS bills
- Accepting 5-10% variance

### The Solution (Oct 2025+)

AWS now natively tracks EKS costs by namespace in the CUR. But the CUR files are:
- **Massive** (100GB+ Parquet files)
- **Complex** (hundreds of columns)
- **Inaccessible** for quick analysis

**This tool solves that.** It's a lightweight Python script that:
- Downloads only the latest CUR
- Filters for EKS costs only
- Aggregates by namespace
- Displays results in seconds

## 🔗 Related Resources

**Blog Post**: [AWS Just Changed Kubernetes FinOps Forever (Oct 2025 Update)](https://rommelporras.com/blog/aws-kubernetes-finops-cost-allocation-2025)

**AWS Docs**: [Understanding Your AWS Cost Datasets](https://docs.aws.amazon.com/cur/latest/userguide/understanding-your-data.html)

**CNCF OpenCost**: [https://opencost.io](https://opencost.io) - Use alongside CUR for real-time operational metrics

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

**Built to solve the "last mile" problem of the October 2025 AWS CUR + K8s labels feature** 🚀
