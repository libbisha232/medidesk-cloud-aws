"""MediDesk Cloud — Phase 4 EC2 Simulation & Deployment Evidence (LocalStack).

Idempotently creates/verifies a VPC security group, EC2 key pair, IAM instance
profile linked to medidesk-ec2-api-role, and a simulated EC2 instance tagged
Name=medidesk-api-server. Writes full evidence to ec2_simulation_output.txt.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import boto3
from botocore.exceptions import ClientError

ROOT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_FILE = ROOT_DIR / "ec2_simulation_output.txt"

ENDPOINT = os.getenv("LOCALSTACK_ENDPOINT", "http://localhost:4566")
REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
BUCKET = os.getenv("S3_BUCKET_NAME", "medidesk-clinic-files-local")

SG_NAME = "medidesk-api-sg"
KEY_NAME = "medidesk-ec2-key"
PROFILE_NAME = "medidesk-ec2-api-profile"
ROLE_NAME = "medidesk-ec2-api-role"

COMMON = dict(
    region_name=REGION,
    endpoint_url=ENDPOINT,
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "test"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "test"),
)


def main():
    ec2 = boto3.client("ec2", **COMMON)
    iam = boto3.client("iam", **COMMON)
    s3 = boto3.client("s3", **COMMON)
    lam = boto3.client("lambda", **COMMON)
    logs = boto3.client("logs", **COMMON)

    lines: list[str] = [
        "==========================================",
        "MediDesk Cloud - EC2 Simulation & Evidence",
        f"Timestamp: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}",
        f"Endpoint:  {ENDPOINT}",
        f"Region:    {REGION}",
        "==========================================",
    ]

    # 1. Default VPC
    vpcs = ec2.describe_vpcs(Filters=[{"Name": "isDefault", "Values": ["true"]}])["Vpcs"]
    if not vpcs:
        vpcs = ec2.describe_vpcs()["Vpcs"]
    vpc_id = vpcs[0]["VpcId"]
    lines += ["", f"[1/6] Default VPC: {vpc_id}"]

    # 2. Security Group
    sgs = ec2.describe_security_groups(Filters=[{"Name": "group-name", "Values": [SG_NAME]}])["SecurityGroups"]
    if sgs:
        sg_id = sgs[0]["GroupId"]
    else:
        sg_id = ec2.create_security_group(
            GroupName=SG_NAME,
            Description="MediDesk FastAPI backend security group",
            VpcId=vpc_id,
        )["GroupId"]
        ec2.authorize_security_group_ingress(
            GroupId=sg_id,
            IpPermissions=[
                {
                    "IpProtocol": "tcp",
                    "FromPort": 80,
                    "ToPort": 80,
                    "IpRanges": [{"CidrIp": "0.0.0.0/0", "Description": "HTTP web/API"}],
                },
                {
                    "IpProtocol": "tcp",
                    "FromPort": 443,
                    "ToPort": 443,
                    "IpRanges": [{"CidrIp": "0.0.0.0/0", "Description": "HTTPS web/API"}],
                },
                {
                    "IpProtocol": "tcp",
                    "FromPort": 8000,
                    "ToPort": 8000,
                    "IpRanges": [{"CidrIp": "0.0.0.0/0", "Description": "FastAPI API"}],
                },
                {
                    "IpProtocol": "tcp",
                    "FromPort": 22,
                    "ToPort": 22,
                    "IpRanges": [{"CidrIp": "10.0.0.0/16", "Description": "Internal SSH only"}],
                },
            ],
        )
    sg_perms = ec2.describe_security_groups(GroupIds=[sg_id])["SecurityGroups"][0]["IpPermissions"]
    existing_ports = {
        (permission["FromPort"], permission["ToPort"])
        for permission in sg_perms
        if "FromPort" in permission and "ToPort" in permission
    }
    missing_permissions = []
    for port, description in (
        (80, "HTTP web/API"),
        (443, "HTTPS web/API"),
        (8000, "FastAPI API"),
    ):
        if (port, port) not in existing_ports:
            missing_permissions.append(
                {
                    "IpProtocol": "tcp",
                    "FromPort": port,
                    "ToPort": port,
                    "IpRanges": [{"CidrIp": "0.0.0.0/0", "Description": description}],
                }
            )
    if missing_permissions:
        ec2.authorize_security_group_ingress(GroupId=sg_id, IpPermissions=missing_permissions)
        sg_perms = ec2.describe_security_groups(GroupIds=[sg_id])["SecurityGroups"][0]["IpPermissions"]
    lines += ["", f"[2/6] Security Group '{SG_NAME}' ({sg_id}):", json.dumps(sg_perms, indent=2)]

    # 3. Key pair (never saves private key material to repo)
    try:
        ec2.describe_key_pairs(KeyNames=[KEY_NAME])
        lines += ["", f"[3/6] EC2 key pair already exists: {KEY_NAME}"]
    except ClientError:
        ec2.create_key_pair(KeyName=KEY_NAME)
        lines += ["", f"[3/6] Created EC2 key pair: {KEY_NAME} (private key material not saved to repo)"]

    # 4. IAM Instance Profile -> medidesk-ec2-api-role
    try:
        profile = iam.get_instance_profile(InstanceProfileName=PROFILE_NAME)["InstanceProfile"]
        lines += ["", f"[4/6] IAM instance profile already exists: {profile['Arn']}"]
    except ClientError:
        profile = iam.create_instance_profile(InstanceProfileName=PROFILE_NAME)["InstanceProfile"]
        try:
            iam.add_role_to_instance_profile(InstanceProfileName=PROFILE_NAME, RoleName=ROLE_NAME)
        except ClientError:
            pass
        lines += ["", f"[4/6] Created IAM instance profile '{PROFILE_NAME}' -> '{ROLE_NAME}' ({profile['Arn']})"]

    # 5. Simulated EC2 instance (idempotent by Name tag)
    reservations = ec2.describe_instances(
        Filters=[
            {"Name": "tag:Name", "Values": ["medidesk-api-server"]},
            {"Name": "instance-state-name", "Values": ["pending", "running"]},
        ]
    )["Reservations"]
    if reservations and reservations[0]["Instances"]:
        inst = reservations[0]["Instances"][0]
        instance_id = inst["InstanceId"]
        lines += ["", f"[5/6] EC2 instance already running: {instance_id}"]
    else:
        user_data = (
            "#!/bin/bash\n"
            f"# MediDesk Cloud API bootstrap (S3 bucket: {BUCKET})\n"
            "uvicorn app.main:app --host 0.0.0.0 --port 8000\n"
        )
        images = ec2.describe_images()["Images"]
        ami_id = images[0]["ImageId"]
        run_res = ec2.run_instances(
            ImageId=ami_id,
            InstanceType="t3.small",
            MinCount=1,
            MaxCount=1,
            KeyName=KEY_NAME,
            SecurityGroupIds=[sg_id],
            IamInstanceProfile={"Name": PROFILE_NAME},
            UserData=user_data,
            TagSpecifications=[
                {
                    "ResourceType": "instance",
                    "Tags": [
                        {"Key": "Name", "Value": "medidesk-api-server"},
                        {"Key": "Project", "Value": "MediDesk"},
                    ],
                }
            ],
        )
        inst = run_res["Instances"][0]
        instance_id = inst["InstanceId"]
        lines += ["", f"[5/6] Launched EC2 instance: {instance_id}"]

    summary = {
        "InstanceId": inst["InstanceId"],
        "State": inst["State"]["Name"],
        "InstanceType": inst["InstanceType"],
        "PrivateIpAddress": inst.get("PrivateIpAddress"),
        "PublicIpAddress": inst.get("PublicIpAddress"),
        "IamInstanceProfile": inst.get("IamInstanceProfile", {}).get("Arn"),
        "SecurityGroups": inst.get("SecurityGroups"),
    }
    lines += ["", "EC2 Instance Summary:", json.dumps(summary, indent=2)]

    # 6. Simulated EBS volume and snapshot
    availability_zone = inst.get("Placement", {}).get("AvailabilityZone")
    if not availability_zone:
        availability_zone = ec2.describe_availability_zones()["AvailabilityZones"][0]["ZoneName"]

    existing_volumes = ec2.describe_volumes(
        Filters=[{"Name": "tag:Name", "Values": ["medidesk-api-ebs"]}]
    )["Volumes"]
    if existing_volumes:
        volume = existing_volumes[0]
    else:
        volume = ec2.create_volume(
            AvailabilityZone=availability_zone,
            Size=8,
            VolumeType="gp3",
            TagSpecifications=[
                {
                    "ResourceType": "volume",
                    "Tags": [
                        {"Key": "Name", "Value": "medidesk-api-ebs"},
                        {"Key": "Project", "Value": "MediDesk"},
                    ],
                }
            ],
        )
        try:
            ec2.attach_volume(
                VolumeId=volume["VolumeId"],
                InstanceId=instance_id,
                Device="/dev/sdf",
            )
        except ClientError:
            pass

    snapshots = ec2.describe_snapshots(
        Filters=[
            {"Name": "volume-id", "Values": [volume["VolumeId"]]},
            {"Name": "tag:Name", "Values": ["medidesk-api-ebs-snapshot"]},
        ]
    )["Snapshots"]
    if snapshots:
        snapshot = snapshots[0]
    else:
        snapshot = ec2.create_snapshot(
            VolumeId=volume["VolumeId"],
            Description="MediDesk EC2 system disk simulation snapshot",
            TagSpecifications=[
                {
                    "ResourceType": "snapshot",
                    "Tags": [
                        {"Key": "Name", "Value": "medidesk-api-ebs-snapshot"},
                        {"Key": "Project", "Value": "MediDesk"},
                    ],
                }
            ],
        )

    lines += [
        "",
        "[6/6] Simulated EBS:",
        json.dumps(
            {
                "VolumeId": volume["VolumeId"],
                "SizeGiB": volume["Size"],
                "VolumeType": volume["VolumeType"],
                "State": volume["State"],
                "AvailabilityZone": volume["AvailabilityZone"],
                "SnapshotId": snapshot["SnapshotId"],
                "SnapshotState": snapshot["State"],
                "SnapshotDescription": snapshot["Description"],
            },
            indent=2,
        ),
    ]

    roles = [r["RoleName"] for r in iam.list_roles()["Roles"]]
    buckets = [b["Name"] for b in s3.list_buckets()["Buckets"]]
    funcs = [
        {"Name": f["FunctionName"], "Runtime": f.get("Runtime"), "Handler": f.get("Handler")}
        for f in lam.list_functions()["Functions"]
    ]
    log_groups = [g["logGroupName"] for g in logs.describe_log_groups()["logGroups"]]

    lines += [
        "",
        "IAM Roles:",
        *[f"  - {r}" for r in roles],
        "",
        "S3 Buckets:",
        *[f"  - {b}" for b in buckets],
        "",
        "Lambda Functions:",
        json.dumps(funcs, indent=2),
        "",
        "CloudWatch Log Groups:",
        *[f"  - {g}" for g in log_groups],
    ]

    output = "\n".join(lines) + "\n"
    OUTPUT_FILE.write_text(output, encoding="utf-8")
    print(output)
    print(f"Evidence saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
