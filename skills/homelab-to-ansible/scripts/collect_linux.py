#!/usr/bin/env python3
"""Collect selected Linux metadata locally or over an existing SSH connection."""

import argparse
import json
import os
from pathlib import Path
import platform
import re
import shutil
import socket
import subprocess
import sys
from datetime import datetime, timezone


PROBE_TIMEOUT = 15
MAX_OUTPUT = 2_000_000
SCHEMA_VERSION = 1


def lines(output):
    return output.splitlines()


def unit_fields(output):
    units = []
    for line in output.splitlines():
        fields = line.split()
        if fields and fields[0].endswith((".service", ".timer")):
            units.append(fields[:4])
    return units


def unit_file_fields(output):
    return [line.split()[:3] for line in output.splitlines()
            if line.split() and line.split()[0].endswith((".service", ".timer"))]


def installed_deb_packages(output):
    packages = []
    for line in output.splitlines():
        fields = line.split("\t")
        if len(fields) == 3 and fields[2].startswith("ii"):
            packages.append({"name": fields[0], "version": fields[1]})
    return packages


def os_release():
    fields = {}
    wanted = {"ID", "ID_LIKE", "VERSION_ID", "PRETTY_NAME"}
    for path in (Path("/etc/os-release"), Path("/usr/lib/os-release")):
        try:
            for line in path.read_text(encoding="utf-8").splitlines():
                key, separator, value = line.partition("=")
                if separator and key in wanted:
                    fields[key] = value.strip().strip('"').strip("'")
            return fields
        except (OSError, UnicodeError):
            continue
    return fields


def probe(command, parser=lines):
    if not shutil.which(command[0]):
        return {"status": "unavailable", "reason": "command_missing"}

    environment = dict(os.environ, LC_ALL="C", PAGER="cat", SYSTEMD_PAGER="cat",
                       SYSTEMD_COLORS="0")
    try:
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                timeout=PROBE_TIMEOUT, env=environment, check=False)
    except subprocess.TimeoutExpired:
        return {"status": "timeout"}
    except OSError:
        return {"status": "failed", "reason": "execution_error"}

    if result.returncode != 0:
        # Error streams can include authentication or configuration material.
        return {"status": "failed", "exit_code": result.returncode}
    if len(result.stdout) > MAX_OUTPUT:
        return {"status": "incomplete", "reason": "output_limit"}
    try:
        return {"status": "ok", "data": parser(result.stdout.decode("utf-8", errors="replace"))}
    except (ValueError, TypeError):
        return {"status": "failed", "reason": "unexpected_output"}


def collect_linux():
    result = {
        "schema_version": SCHEMA_VERSION,
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "hostname": socket.gethostname(),
        "platform": platform.system(),
        "kernel": platform.release(),
        "architecture": platform.machine(),
    }
    if platform.system() != "Linux":
        result.update(status="unsupported", reason="linux_required")
        return result

    result.update(status="ok", os_release=os_release(), probes={})
    probes = result["probes"]
    commands = {
        "cpu": (["lscpu", "--json"], json.loads),
        "memory": (["free", "-b"], lines),
        "pci_devices": (["lspci", "-mm"], lines),
        "usb_devices": (["lsusb"], lines),
        "interfaces": (["ip", "-j", "address", "show"], json.loads),
        "ipv4_routes": (["ip", "-j", "-4", "route", "show"], json.loads),
        "ipv6_routes": (["ip", "-j", "-6", "route", "show"], json.loads),
        "listening_sockets": (["ss", "-H", "-lntu"], lines),
        "block_devices": (["lsblk", "--json", "--output", "NAME,TYPE,SIZE,FSTYPE,MOUNTPOINT"], json.loads),
        "mounted_filesystems": (["findmnt", "--json", "--output", "TARGET,FSTYPE"], json.loads),
        "systemd_units": (["systemctl", "list-units", "--all", "--type=service,timer",
                           "--no-legend", "--no-pager", "--plain"], unit_fields),
        "systemd_unit_files": (["systemctl", "list-unit-files", "--type=service,timer",
                                "--no-legend", "--no-pager"], unit_file_fields),
        "systemd_timers": (["systemctl", "list-timers", "--all", "--no-legend",
                            "--no-pager"], lines),
        "deb_packages": (["dpkg-query", "-W", "-f=${binary:Package}\\t${Version}\\t${db:Status-Abbrev}\\n"], installed_deb_packages),
        "apt_manual_packages": (["apt-mark", "showmanual"], lines),
        "rpm_packages": (["rpm", "-qa", "--qf", "%{NAME}\t%{VERSION}-%{RELEASE}.%{ARCH}\n"], lines),
        "arch_packages": (["pacman", "-Q"], lines),
        "arch_explicit_packages": (["pacman", "-Qe"], lines),
        "alpine_packages": (["apk", "info", "-v"], lines),
        "zfs_pools": (["zpool", "list", "-H", "-o", "name,size,health"], lines),
        "zfs_datasets": (["zfs", "list", "-H", "-o", "name,mountpoint,used,available"], lines),
        "proxmox_vms": (["qm", "list"], lines),
        "proxmox_containers": (["pct", "list"], lines),
    }
    for name, (command, parser) in commands.items():
        probes[name] = probe(command, parser)

    # Select only local Docker sockets. An active CLI context may point to
    # another machine. Do not query it implicitly.
    docker_sockets = {
        "system": Path("/var/run/docker.sock"),
        "user": Path("/run/user") / str(os.getuid()) / "docker.sock",
    }
    for scope, path in docker_sockets.items():
        prefix = "docker_" + scope
        try:
            socket_exists = path.is_socket()
        except OSError:
            probes[prefix] = {"status": "failed", "reason": "socket_access_error"}
            continue
        if not socket_exists:
            probes[prefix] = {"status": "unavailable", "reason": "local_socket_missing"}
            continue
        docker = ["docker", "--host", "unix://" + str(path)]
        probes[prefix + "_containers"] = probe(
            docker + ["ps", "--all", "--format", "{{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"]
        )
        probes[prefix + "_networks"] = probe(
            docker + ["network", "ls", "--format", "{{.Name}}\t{{.Driver}}\t{{.Scope}}"]
        )
        probes[prefix + "_volumes"] = probe(
            docker + ["volume", "ls", "--format", "{{.Name}}\t{{.Driver}}"]
        )
    return result


def ssh_destination(value):
    if value.startswith("-") or not re.fullmatch(r"(?:[A-Za-z0-9_.-]+@)?[A-Za-z0-9_.:%-]+", value):
        raise argparse.ArgumentTypeError("Use a host, user@host, IP address, or SSH config alias")
    return value


def port_number(value):
    port = int(value)
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("SSH port must be between 1 and 65535")
    return port


def pct_vmid(value):
    if not re.fullmatch(r"[0-9]{3,9}", value) or not 100 <= int(value) <= 999999999:
        raise argparse.ArgumentTypeError("Use a numeric Proxmox guest ID between 100 and 999999999")
    return int(value)


def pct_command(vmid):
    # Older PVE releases can inherit the node's environment by default.
    # Never forward it into a guest.
    return ["pct", "exec", str(vmid), "--keep-env", "0", "--", "python3", "-", "--local"]


def collect_ssh(destination, port, vmid=None):
    command = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
               "-o", "ConnectTimeout=10", "-o", "ClearAllForwardings=yes",
               "-o", "ForwardAgent=no", "-o", "ForwardX11=no", "-o", "PermitLocalCommand=no",
               "-o", "UpdateHostKeys=no"]
    if port is not None:
        command.extend(["-p", str(port)])
    remote_command = "python3 - --local" if vmid is None else " ".join(pct_command(vmid))
    command.extend([destination, remote_command])
    return collect_streamed(command, destination, vmid, over_ssh=True)


def collect_pct(vmid):
    return collect_streamed(pct_command(vmid), socket.gethostname(), vmid, over_ssh=False)


def collect_streamed(command, destination, vmid, over_ssh):
    context = {"target": destination}
    if vmid is not None:
        context.update(guest_vmid=vmid, transport="proxmox_pct")
    try:
        response = subprocess.run(command, input=Path(__file__).read_bytes(),
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  timeout=240, check=False)
    except subprocess.TimeoutExpired:
        return {"status": "timeout", **context}
    except OSError:
        reason = "ssh_execution_error" if over_ssh else "pct_execution_error"
        return {"status": "failed", "reason": reason, **context}

    try:
        result = json.loads(response.stdout)
        if not isinstance(result, dict) or result.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("invalid collector response")
    except (ValueError, UnicodeError):
        error = response.stderr.lower()
        if b"host key verification failed" in error or b"remote host identification has changed" in error:
            reason = "host_key_verification_failed"
        elif vmid is not None and b"not running" in error:
            reason = "container_not_running"
        elif vmid is not None and b"keep-env" in error:
            reason = "pct_environment_isolation_unavailable"
        elif vmid is not None and (b"permission denied" in error or b"operation not permitted" in error):
            reason = "ssh_or_pct_access_denied"
        elif b"permission denied" in error:
            reason = "ssh_authentication_failed"
        elif b"python3" in error and (b"not found" in error or b"no such file" in error):
            reason = "remote_python_missing"
        elif vmid is not None and b"pct" in error and (b"not found" in error or b"no such file" in error):
            reason = "pct_unavailable"
        else:
            reason = "invalid_or_missing_collector_response"
        return {"status": "failed", "reason": reason, "exit_code": response.returncode,
                **context}

    result.update(context)
    if response.returncode and result.get("status") == "ok":
        reason = "pct_nonzero_exit" if vmid is not None else "ssh_nonzero_exit"
        result.update(status="failed", reason=reason, exit_code=response.returncode)
    return result


def write_report(path, result):
    """Create a private report file without replacing any existing file."""
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as report:
        json.dump(result, report, indent=2, ensure_ascii=True)
        report.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--local", action="store_true", help="Inspect the current Linux system")
    source.add_argument("--ssh", type=ssh_destination, metavar="DESTINATION",
                        help="Inspect one authorized SSH host using existing authentication")
    parser.add_argument("--port", type=port_number, help="Override the configured SSH port")
    parser.add_argument("--pct", type=pct_vmid, metavar="VMID",
                        help="Inspect one authorized running LXC via pct exec on the local or SSH PVE node")
    parser.add_argument("--output", type=Path, metavar="PATH",
                        help="Save JSON to a new file in a private directory instead of printing it")
    args = parser.parse_args()
    if args.local and args.port is not None:
        parser.error("--port requires --ssh")

    if args.local:
        result = collect_linux() if args.pct is None else collect_pct(args.pct)
    else:
        result = collect_ssh(args.ssh, args.port, args.pct)
    if args.output is None:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        try:
            write_report(args.output, result)
        except OSError:
            print("Could not create a new report file; use an unused path in a private directory.",
                  file=sys.stderr)
            return 1
        print("Report saved. Collection completed." if result.get("status") == "ok"
              else "Report saved. Collection incomplete or failed.")
    return 0 if result.get("status") == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
