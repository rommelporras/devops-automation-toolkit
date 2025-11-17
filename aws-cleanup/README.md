# AWS Unused Resources Cleanup

Automatically identify and clean up unused AWS resources to reduce costs.

## Features

- 🔍 Find unattached EBS volumes
- 🌐 Identify unused Elastic IPs
- 💾 Detect idle RDS instances
- 🛡️ Safe dry-run mode by default
- 📊 Detailed reporting

## Installation

```bash
pip install boto3
```

## Usage

### Dry Run (Safe Mode)
```bash
# Scan all resources
python cleanup_unused_resources.py --profile myprofile

# Scan specific resource type
python cleanup_unused_resources.py --profile myprofile --resource-type ebs
```

### Delete Mode
```bash
# Delete unattached EBS volumes
python cleanup_unused_resources.py --profile myprofile --delete --resource-type ebs

# Delete unused Elastic IPs
python cleanup_unused_resources.py --profile myprofile --delete --resource-type eip
```

## AWS Permissions Required

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ec2:DescribeVolumes",
        "ec2:DescribeAddresses",
        "ec2:DeleteVolume",
        "ec2:ReleaseAddress",
        "rds:DescribeDBInstances"
      ],
      "Resource": "*"
    }
  ]
}
```

## Safety

- Always run in `--dry-run` mode first
- Review all resources before deletion
- Test in non-production environment first
- Consider backing up data before deletion
