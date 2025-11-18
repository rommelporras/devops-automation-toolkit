#!/usr/bin/env python3
"""
AWS CUR Kubernetes Parser
Parse AWS Cost and Usage Reports for EKS namespace-level cost allocation.

This tool leverages the October 2025 AWS feature that adds Kubernetes labels
to the CUR, enabling native cost allocation without in-cluster agents.

Usage:
    python parse_cur_k8s.py --bucket my-cur-bucket --prefix cur-reports/
    python parse_cur_k8s.py --bucket my-cur-bucket --month 2025-01
    python parse_cur_k8s.py --bucket my-cur-bucket --export csv
"""

import argparse
import sys
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import json

try:
    import boto3
    from botocore.exceptions import ClientError, NoCredentialsError
except ImportError:
    print("Error: boto3 is required. Install with: pip install boto3")
    sys.exit(1)

try:
    import pandas as pd
except ImportError:
    print("Error: pandas is required. Install with: pip install pandas")
    sys.exit(1)


class Colors:
    """ANSI color codes for terminal output"""
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    END = '\033[0m'


class CURParser:
    """Parser for AWS Cost and Usage Reports with Kubernetes labels"""

    def __init__(self, bucket: str, prefix: str, region: str = 'us-east-1'):
        self.bucket = bucket
        self.prefix = prefix.rstrip('/')
        self.region = region
        self.s3_client = boto3.client('s3', region_name=region)

    def find_latest_cur_file(self, month: Optional[str] = None) -> Optional[str]:
        """Find the latest CUR file in S3"""
        print(f"\n{Colors.BOLD}🔍 Searching for CUR files...{Colors.END}")
        print(f"Bucket: {self.bucket}")
        print(f"Prefix: {self.prefix}\n")

        try:
            # List objects in the CUR bucket
            paginator = self.s3_client.get_paginator('list_objects_v2')

            # If month specified, filter by that month's partition
            if month:
                # Format: YYYY-MM -> year=YYYY/month=MM
                year, mon = month.split('-')
                search_prefix = f"{self.prefix}/year={year}/month={mon}/"
            else:
                search_prefix = self.prefix

            pages = paginator.paginate(Bucket=self.bucket, Prefix=search_prefix)

            # Find Parquet or CSV files
            cur_files = []
            for page in pages:
                if 'Contents' not in page:
                    continue

                for obj in page['Contents']:
                    key = obj['Key']
                    # Look for .parquet or .csv.gz files
                    if key.endswith('.parquet') or key.endswith('.csv.gz'):
                        cur_files.append({
                            'key': key,
                            'last_modified': obj['LastModified'],
                            'size': obj['Size']
                        })

            if not cur_files:
                print(f"{Colors.RED}✖ No CUR files found in {self.bucket}/{search_prefix}{Colors.END}")
                return None

            # Sort by last modified (newest first)
            cur_files.sort(key=lambda x: x['last_modified'], reverse=True)

            latest = cur_files[0]
            print(f"{Colors.GREEN}✓ Found {len(cur_files)} CUR file(s){Colors.END}")
            print(f"{Colors.CYAN}Latest: {latest['key']}{Colors.END}")
            print(f"Modified: {latest['last_modified']}")
            print(f"Size: {latest['size'] / (1024*1024):.2f} MB\n")

            return latest['key']

        except ClientError as e:
            print(f"{Colors.RED}✖ Error accessing S3: {e}{Colors.END}")
            return None
        except NoCredentialsError:
            print(f"{Colors.RED}✖ AWS credentials not found. Configure with 'aws configure'{Colors.END}")
            return None

    def download_and_parse(self, s3_key: str) -> Optional[pd.DataFrame]:
        """Download CUR file from S3 and parse for EKS costs"""
        print(f"{Colors.BOLD}📥 Downloading CUR file...{Colors.END}")

        # Create temp directory
        temp_dir = '/tmp/cur-parser'
        os.makedirs(temp_dir, exist_ok=True)

        # Download file
        local_file = os.path.join(temp_dir, os.path.basename(s3_key))

        try:
            self.s3_client.download_file(self.bucket, s3_key, local_file)
            print(f"{Colors.GREEN}✓ Downloaded to {local_file}{Colors.END}\n")
        except Exception as e:
            print(f"{Colors.RED}✖ Download failed: {e}{Colors.END}")
            return None

        # Parse file
        print(f"{Colors.BOLD}📊 Parsing CUR data...{Colors.END}")

        try:
            if s3_key.endswith('.parquet'):
                # Read Parquet file
                df = pd.read_parquet(local_file)
            elif s3_key.endswith('.csv.gz'):
                # Read compressed CSV
                df = pd.read_csv(local_file, compression='gzip')
            else:
                print(f"{Colors.RED}✖ Unsupported file format{Colors.END}")
                return None

            print(f"{Colors.GREEN}✓ Loaded {len(df):,} rows{Colors.END}\n")

            # Filter for EKS costs only
            print(f"{Colors.BOLD}🔍 Filtering for Amazon EKS costs...{Colors.END}")

            # Common CUR column names (may vary)
            product_code_col = None
            for col in df.columns:
                if 'product_code' in col.lower() or 'product/productname' in col.lower():
                    product_code_col = col
                    break

            if product_code_col is None:
                print(f"{Colors.YELLOW}⚠ Could not find product code column{Colors.END}")
                print(f"Available columns: {', '.join(df.columns[:10])}...")
                return None

            eks_df = df[df[product_code_col] == 'AmazonEKS'].copy()
            print(f"{Colors.GREEN}✓ Found {len(eks_df):,} EKS cost records{Colors.END}\n")

            if len(eks_df) == 0:
                print(f"{Colors.YELLOW}⚠ No EKS costs found in this CUR file{Colors.END}")
                return None

            return eks_df

        except Exception as e:
            print(f"{Colors.RED}✖ Parsing failed: {e}{Colors.END}")
            return None

    def aggregate_by_namespace(self, df: pd.DataFrame) -> pd.DataFrame:
        """Aggregate EKS costs by namespace"""
        print(f"{Colors.BOLD}📈 Aggregating costs by namespace...{Colors.END}")

        # Find namespace column (added in Oct 2025 AWS update)
        namespace_col = None
        cost_col = None

        for col in df.columns:
            if 'eks:namespace' in col.lower() or 'eks_namespace' in col.lower():
                namespace_col = col
            if 'unblended_cost' in col.lower() or 'lineitem/unblendedcost' in col.lower():
                cost_col = col

        if namespace_col is None:
            print(f"{Colors.YELLOW}⚠ Namespace column not found{Colors.END}")
            print(f"{Colors.YELLOW}  Make sure your CUR includes SPLIT_COST_ALLOCATION_DATA{Colors.END}")
            print(f"{Colors.YELLOW}  See: aws cur modify-report-definition --additional-schema-elements SPLIT_COST_ALLOCATION_DATA{Colors.END}")
            return pd.DataFrame()

        if cost_col is None:
            print(f"{Colors.RED}✖ Cost column not found{Colors.END}")
            return pd.DataFrame()

        # Aggregate
        df[namespace_col] = df[namespace_col].fillna('untagged')

        result = df.groupby(namespace_col)[cost_col].sum().reset_index()
        result.columns = ['namespace', 'total_cost']
        result = result.sort_values('total_cost', ascending=False)

        print(f"{Colors.GREEN}✓ Aggregated into {len(result)} namespace(s){Colors.END}\n")

        return result

    def print_report(self, df: pd.DataFrame):
        """Print formatted cost report"""
        if df.empty:
            print(f"{Colors.YELLOW}No data to display{Colors.END}")
            return

        print(f"{Colors.BOLD}{'='*70}{Colors.END}")
        print(f"{Colors.BOLD}{Colors.CYAN}💰 EKS Cost Report by Namespace{Colors.END}\n")

        total_cost = df['total_cost'].sum()

        print(f"{Colors.BOLD}{'Namespace':<40} {'Cost':>20}{Colors.END}")
        print(f"{'-'*70}")

        for _, row in df.iterrows():
            namespace = row['namespace']
            cost = row['total_cost']
            percentage = (cost / total_cost * 100) if total_cost > 0 else 0

            # Color code by cost magnitude
            if cost > 1000:
                color = Colors.RED
            elif cost > 100:
                color = Colors.YELLOW
            else:
                color = Colors.GREEN

            print(f"{namespace:<40} {color}${cost:>18,.2f}{Colors.END} ({percentage:>5.1f}%)")

        print(f"{'-'*70}")
        print(f"{Colors.BOLD}{'TOTAL':<40} ${total_cost:>18,.2f}{Colors.END}\n")
        print(f"{Colors.BOLD}{'='*70}{Colors.END}\n")

    def export_report(self, df: pd.DataFrame, format: str, output: str):
        """Export report to file"""
        if df.empty:
            print(f"{Colors.YELLOW}No data to export{Colors.END}")
            return

        try:
            if format == 'csv':
                df.to_csv(output, index=False)
            elif format == 'json':
                df.to_json(output, orient='records', indent=2)

            print(f"{Colors.GREEN}✓ Exported to {output}{Colors.END}\n")
        except Exception as e:
            print(f"{Colors.RED}✖ Export failed: {e}{Colors.END}")


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description='Parse AWS Cost and Usage Reports for EKS namespace-level costs',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Parse latest CUR file
  python parse_cur_k8s.py --bucket my-cur-bucket --prefix cur-reports/

  # Parse specific month
  python parse_cur_k8s.py --bucket my-cur-bucket --month 2025-01

  # Export to CSV
  python parse_cur_k8s.py --bucket my-cur-bucket --export csv --output eks-costs.csv

Prerequisites:
  1. AWS CUR configured with SPLIT_COST_ALLOCATION_DATA
  2. AWS credentials configured (aws configure)
  3. S3 bucket with CUR files

For setup guide, see: https://rommelporras.com/blog/aws-kubernetes-finops-cost-allocation-2025
        """
    )

    parser.add_argument(
        '--bucket',
        required=True,
        help='S3 bucket containing CUR files'
    )

    parser.add_argument(
        '--prefix',
        default='cur',
        help='S3 prefix/path to CUR files (default: cur)'
    )

    parser.add_argument(
        '--month',
        help='Specific month to parse (format: YYYY-MM, e.g., 2025-01)'
    )

    parser.add_argument(
        '--region',
        default='us-east-1',
        help='AWS region (default: us-east-1)'
    )

    parser.add_argument(
        '--export',
        choices=['csv', 'json'],
        help='Export format (csv or json)'
    )

    parser.add_argument(
        '--output',
        help='Output file path (default: eks-costs-YYYY-MM-DD.{format})'
    )

    parser.add_argument(
        '--version',
        action='version',
        version='aws-cur-k8s-parser 1.0.0'
    )

    args = parser.parse_args()

    # Validate month format
    if args.month:
        try:
            datetime.strptime(args.month, '%Y-%m')
        except ValueError:
            print(f"{Colors.RED}Error: Invalid month format. Use YYYY-MM (e.g., 2025-01){Colors.END}")
            sys.exit(1)

    # Create parser
    cur_parser = CURParser(args.bucket, args.prefix, args.region)

    # Find latest CUR file
    s3_key = cur_parser.find_latest_cur_file(args.month)
    if not s3_key:
        sys.exit(1)

    # Download and parse
    df = cur_parser.download_and_parse(s3_key)
    if df is None or df.empty:
        sys.exit(1)

    # Aggregate by namespace
    result = cur_parser.aggregate_by_namespace(df)

    # Print report
    cur_parser.print_report(result)

    # Export if requested
    if args.export and not result.empty:
        if args.output:
            output_file = args.output
        else:
            timestamp = datetime.now().strftime('%Y-%m-%d')
            output_file = f'eks-costs-{timestamp}.{args.export}'

        cur_parser.export_report(result, args.export, output_file)

    print(f"{Colors.GREEN}{Colors.BOLD}✅ Done!{Colors.END}\n")


if __name__ == '__main__':
    main()
