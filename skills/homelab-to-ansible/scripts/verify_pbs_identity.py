#!/usr/bin/env python3
"""Compare a PVE guest config with a PBS snapshot config without exposing values."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import sys
from uuid import UUID


def property_fields(value):
    fields = {}
    for part in value.split(","):
        key, separator, item = part.partition("=")
        if separator:
            if key in fields:
                raise ValueError("duplicate property")
            fields[key] = item
    return fields


def read_identity(config, guest_type):
    name_key = "hostname" if guest_type == "ct" else "name"
    fields = {}
    for raw_line in config.splitlines():
        line = raw_line.strip()
        if line.startswith("["):
            # Saved snapshots and pending sections are not the active config.
            break
        key, separator, value = line.partition(":")
        if separator and (key in (name_key, "meta", "smbios1") or re.fullmatch(r"net[0-9]+", key)):
            if key in fields:
                raise ValueError("duplicate config field")
            fields[key] = value.strip()
    meta = property_fields(fields.get("meta", ""))
    uid = meta.get("uid")
    if uid is not None and not re.fullmatch(r"[a-z0-9]{20}", uid):
        raise ValueError("invalid guest UID")
    macs = set()
    for key, value in fields.items():
        if re.fullmatch(r"net[0-9]+", key):
            for match in re.findall(r"(?:^|,)[A-Za-z0-9_-]+=((?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2})(?:,|$)", value):
                macs.add(match.lower())
    smbios_uuid = property_fields(fields.get("smbios1", "")).get("uuid") if guest_type == "vm" else None
    return {
        "uid": uid,
        "name": fields.get(name_key),
        "ctime": meta.get("ctime") if (meta.get("ctime") or "").isdigit() else None,
        "rtime": meta.get("rtime") if (meta.get("rtime") or "").isdigit() else None,
        "smbios_uuid": str(UUID(smbios_uuid)) if smbios_uuid else None,
        "macs": macs,
    }


def compare(left, right):
    if not left or not right:
        return "missing"
    return "match" if left == right else "different"


def verify_identity(guest_type, vmid, snapshot, live_config, backup_config, source_confirmed):
    match = re.fullmatch(r"(ct|vm)/([1-9][0-9]{2,8})/(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)", snapshot)
    if not match:
        raise ValueError("invalid snapshot identifier")
    datetime.strptime(match.group(3), "%Y-%m-%dT%H:%M:%SZ")
    checks = {
        "guest_type": compare(guest_type, match.group(1)),
        "vmid": compare(vmid, int(match.group(2))),
        "source_provenance": "confirmed" if source_confirmed else "unverified",
    }
    if checks["guest_type"] != "match" or checks["vmid"] != "match":
        return {"identity_status": "mismatch", "checks": checks}

    live = read_identity(live_config, guest_type)
    backup = read_identity(backup_config, guest_type)
    for field in ("uid", "name", "ctime", "rtime", "smbios_uuid", "macs"):
        checks[field] = compare(live[field], backup[field])

    if checks["uid"] == "different":
        status = "mismatch"
    elif checks["uid"] == "match" and source_confirmed and checks["ctime"] != "different":
        status = "matched"
    elif checks["uid"] == "missing" and checks["name"] == "match" and any(
        checks[field] == "match" for field in ("ctime", "smbios_uuid", "macs")
    ):
        status = "legacy_candidate"
    else:
        status = "unverified"
    return {"identity_status": status, "checks": checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guest-type", choices=("ct", "vm"), required=True)
    parser.add_argument("--vmid", type=int, required=True)
    parser.add_argument("--snapshot", required=True, help="PBS type/ID/timestamp")
    parser.add_argument("--live-config", type=Path, required=True)
    parser.add_argument("--backup-config", type=Path, required=True)
    parser.add_argument("--source-confirmed", action="store_true",
                        help="Assert independently verified PVE domain and PBS repository/namespace provenance")
    args = parser.parse_args()
    if not 100 <= args.vmid <= 999999999:
        parser.error("VMID must be between 100 and 999999999")

    try:
        result = verify_identity(args.guest_type, args.vmid, args.snapshot,
                                 args.live_config.read_text(encoding="utf-8"),
                                 args.backup_config.read_text(encoding="utf-8"),
                                 args.source_confirmed)
    except (OSError, UnicodeError, ValueError):
        result = {"identity_status": "unverified", "reason": "invalid_or_unreadable_evidence"}
    print(json.dumps(result, indent=2))
    return {"matched": 0, "mismatch": 1}.get(result["identity_status"], 2)


if __name__ == "__main__":
    sys.exit(main())
