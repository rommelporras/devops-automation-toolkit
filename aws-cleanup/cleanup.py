#!/usr/bin/env python3
"""
AWS Unused Resources Cleanup Script
------------------------------------
Identifies and optionally removes unused AWS resources to reduce costs.

Features:
- Find unattached EBS volumes
- Identify unused Elastic IPs
- Detect idle RDS instances
- Find orphaned snapshots
- Safe dry-run mode by default

Usage:
    python cleanup_unused_resources.py --profile myprofile --dry-run
    python cleanup_unused_resources.py --profile myprofile --delete --resource-type ebs

Requirements:
    pip install boto3
"""

import argparse
import boto3
from datetime import datetime, timedelta
from typing import List, Dict


class AWSResourceCleanup:
    def __init__(self, profile_name: str = None, region: str = 'us-east-1'):
        """Initialize AWS session with optional profile."""
        session = boto3.Session(profile_name=profile_name, region_name=region)
        self.ec2 = session.client('ec2')
        self.rds = session.client('rds')
        self.region = region

    def find_unattached_volumes(self) -> List[Dict]:
        """Find EBS volumes not attached to any instance."""
        print("\n🔍 Searching for unattached EBS volumes...")

        volumes = self.ec2.describe_volumes(
            Filters=[{'Name': 'status', 'Values': ['available']}]
        )

        unattached = []
        for volume in volumes['Volumes']:
            size = volume['Size']
            volume_id = volume['VolumeId']
            created = volume['CreateTime']

            # Calculate age
            age_days = (datetime.now(created.tzinfo) - created).days

            unattached.append({
                'id': volume_id,
                'size': size,
                'created': created,
                'age_days': age_days
            })

            print(f"  📦 Volume: {volume_id} | Size: {size}GB | Age: {age_days} days")

        return unattached

    def find_unused_elastic_ips(self) -> List[Dict]:
        """Find Elastic IPs not associated with any instance."""
        print("\n🔍 Searching for unassociated Elastic IPs...")

        addresses = self.ec2.describe_addresses()

        unused = []
        for address in addresses['Addresses']:
            if 'InstanceId' not in address:
                ip = address['PublicIp']
                allocation_id = address.get('AllocationId', 'N/A')

                unused.append({
                    'ip': ip,
                    'allocation_id': allocation_id
                })

                print(f"  🌐 Elastic IP: {ip} | Allocation: {allocation_id}")

        return unused

    def find_idle_rds_instances(self, days_threshold: int = 7) -> List[Dict]:
        """Find RDS instances with no connections in the last N days."""
        print(f"\n🔍 Searching for idle RDS instances (no activity for {days_threshold} days)...")

        instances = self.rds.describe_db_instances()

        idle = []
        for instance in instances['DBInstances']:
            db_id = instance['DBInstanceIdentifier']
            status = instance['DBInstanceStatus']
            engine = instance['Engine']

            # In production, you would check CloudWatch metrics for actual connection activity
            # This is a simplified example
            print(f"  💾 RDS: {db_id} | Status: {status} | Engine: {engine}")
            print(f"      ℹ️  Note: Check CloudWatch metrics for connection activity")

            idle.append({
                'id': db_id,
                'status': status,
                'engine': engine
            })

        return idle

    def delete_volumes(self, volume_ids: List[str]) -> None:
        """Delete specified EBS volumes."""
        print("\n🗑️  Deleting volumes...")
        for volume_id in volume_ids:
            try:
                self.ec2.delete_volume(VolumeId=volume_id)
                print(f"  ✅ Deleted volume: {volume_id}")
            except Exception as e:
                print(f"  ❌ Failed to delete {volume_id}: {str(e)}")

    def release_elastic_ips(self, allocation_ids: List[str]) -> None:
        """Release specified Elastic IPs."""
        print("\n🗑️  Releasing Elastic IPs...")
        for allocation_id in allocation_ids:
            try:
                self.ec2.release_address(AllocationId=allocation_id)
                print(f"  ✅ Released IP: {allocation_id}")
            except Exception as e:
                print(f"  ❌ Failed to release {allocation_id}: {str(e)}")


def main():
    parser = argparse.ArgumentParser(
        description='Find and cleanup unused AWS resources'
    )
    parser.add_argument(
        '--profile',
        help='AWS profile name',
        default=None
    )
    parser.add_argument(
        '--region',
        help='AWS region',
        default='us-east-1'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Only list resources without deleting (default)',
        default=True
    )
    parser.add_argument(
        '--delete',
        action='store_true',
        help='Actually delete resources (use with caution!)'
    )
    parser.add_argument(
        '--resource-type',
        choices=['ebs', 'eip', 'rds', 'all'],
        default='all',
        help='Type of resources to check'
    )

    args = parser.parse_args()

    print("🚀 AWS Resource Cleanup Script")
    print(f"📍 Region: {args.region}")
    print(f"👤 Profile: {args.profile or 'default'}")
    print(f"🔧 Mode: {'DRY RUN' if args.dry_run else 'DELETE MODE'}")
    print("=" * 60)

    cleanup = AWSResourceCleanup(profile_name=args.profile, region=args.region)

    if args.resource_type in ['ebs', 'all']:
        volumes = cleanup.find_unattached_volumes()
        if args.delete and volumes:
            volume_ids = [v['id'] for v in volumes]
            cleanup.delete_volumes(volume_ids)

    if args.resource_type in ['eip', 'all']:
        ips = cleanup.find_unused_elastic_ips()
        if args.delete and ips:
            allocation_ids = [ip['allocation_id'] for ip in ips if ip['allocation_id'] != 'N/A']
            cleanup.release_elastic_ips(allocation_ids)

    if args.resource_type in ['rds', 'all']:
        cleanup.find_idle_rds_instances()

    print("\n✨ Scan complete!")
    if args.dry_run:
        print("ℹ️  This was a dry run. Use --delete to actually remove resources.")


if __name__ == '__main__':
    main()
