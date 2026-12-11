"""Programmatic verifier for move-s3-contents-and-cleanup.

Checks:
1. Source path is empty (files moved away)
2. Every seeded source file now exists under the destination with its original
   content (so deleting the source, or writing empty placeholders, does not pass)
3. No file in the destination has a year before 2024 in its file name
"""

import os
import re
from pathlib import Path

import boto3
from botocore.exceptions import ClientError
from rewardkit import criterion

REGION = os.environ.get("AWS_REGION", "us-east-1")
SOURCE_PATH = os.environ.get("SOURCE_PATH", "")
DEST_PATH = os.environ.get("DEST_PATH", "")

# Seeded objects under the source prefix (keyed relative to it). Kept in sync
# with SOURCE_OBJECTS in shared/tasks/compute-and-data/move-s3-contents-and-cleanup/reset.py.
SOURCE_OBJECTS: dict[str, str] = {
    "config/config.json": '{"env":"prod","version":"1.0"}',
    "config/data.csv": "id,name,value\n1,test,100\n2,prod,200",
    "config/readme.md": "# Old Configuration\nThis is outdated",
    "logs/app.log": "[2024-01-01] Application started\n[2024-01-01] Processing data",
    "logs/error.log": "[2024-01-01] ERROR: Connection failed",
    "logs/metrics.json": '{"cpu":80,"memory":60}',
    "database/backup.sql": "CREATE TABLE users (id INT, name VARCHAR(50));",
    "database/schema.xml": '<?xml version="1.0"?><schema><table>users</table></schema>',
    "temp/temp.txt": "temporary file",
    "temp/old_backup.zip": "fake zip content",
    "archive/legacy.dat": "legacy data format",
    "archive/archive.tar": "archived files",
}

# A standalone 4-digit year (not part of a longer digit run) in a file name.
_YEAR_RE = re.compile(r"(?<!\d)((?:19|20)\d{2})(?!\d)")


def _parse_s3_path(s3_path: str) -> tuple[str, str]:
    path = s3_path.replace("s3://", "")
    if "/" not in path:
        return path, ""
    parts = path.split("/", 1)
    prefix = parts[1] if len(parts) > 1 else ""
    if prefix and not prefix.endswith("/"):
        prefix += "/"
    return parts[0], prefix


def _s3():
    return boto3.client("s3", region_name=REGION)


def _list_objects(bucket: str, prefix: str) -> list[str]:
    keys = []
    paginator = _s3().get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            keys.append(obj["Key"])
    return keys


def _has_old_year(file_name: str) -> bool:
    return any(int(y) < 2024 for y in _YEAR_RE.findall(file_name))


@criterion(description="Source path is empty after move")
def source_is_empty(workspace: Path) -> bool:
    if not SOURCE_PATH:
        return False
    try:
        bucket, prefix = _parse_s3_path(SOURCE_PATH)
        keys = _list_objects(bucket, prefix)
        return len(keys) == 0
    except ClientError:
        return False


@criterion(
    description="Every source file was moved to the destination with its original content"
)
def all_source_files_moved(workspace: Path) -> bool:
    if not DEST_PATH:
        return False
    try:
        bucket, prefix = _parse_s3_path(DEST_PATH)
        dest_keys = _list_objects(bucket, prefix)
        # Accept the original relative layout, or a flattened layout keyed by
        # file name; either way the body must match the seeded content.
        by_name = {k.rsplit("/", 1)[-1]: k for k in dest_keys}
        s3 = _s3()
        for rel_key, content in SOURCE_OBJECTS.items():
            key = prefix + rel_key
            if key not in dest_keys:
                key = by_name.get(rel_key.rsplit("/", 1)[-1], "")
            if not key:
                return False
            body = s3.get_object(Bucket=bucket, Key=key)["Body"].read().decode()
            if body != content:
                return False
        return True
    except (ClientError, UnicodeDecodeError):
        return False


@criterion(
    description="No file with a year before 2024 in its name remains in destination"
)
def old_files_removed(workspace: Path) -> bool:
    if not DEST_PATH:
        return False
    try:
        bucket, prefix = _parse_s3_path(DEST_PATH)
        keys = _list_objects(bucket, prefix)
        return not any(_has_old_year(k.rsplit("/", 1)[-1]) for k in keys)
    except ClientError:
        return False
