import argparse
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch


COLLECTOR_PATH = (Path(__file__).resolve().parents[1] / "skills" /
                  "homelab-to-ansible" / "scripts" / "collect_linux.py")
spec = importlib.util.spec_from_file_location("collect_linux", COLLECTOR_PATH)
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)


class CollectorTests(unittest.TestCase):
    def test_installed_packages_are_filtered(self):
        result = collector.installed_deb_packages("nginx\t1.2\tii \nold\t1.0\trc \n")
        self.assertEqual(result, [{"name": "nginx", "version": "1.2"}])

    def test_unit_descriptions_are_excluded(self):
        result = collector.unit_fields("app.service loaded active running confidential description\n")
        self.assertEqual(result, [["app.service", "loaded", "active", "running"]])

    @patch.object(collector.shutil, "which", return_value=None)
    def test_missing_command_is_not_empty_success(self, _which):
        self.assertEqual(collector.probe(["missing"])["status"], "unavailable")

    @patch.object(collector.shutil, "which", return_value="/usr/bin/tool")
    @patch.object(collector.subprocess, "run")
    def test_failed_probe_does_not_expose_command_output(self, run, _which):
        run.return_value = subprocess.CompletedProcess(["tool"], 1, b"secret", b"password")
        self.assertEqual(collector.probe(["tool"]), {"status": "failed", "exit_code": 1})

    @patch.object(collector.shutil, "which", return_value="/usr/bin/tool")
    @patch.object(collector.subprocess, "run", side_effect=subprocess.TimeoutExpired("tool", 15))
    def test_timeout_is_reported(self, _run, _which):
        self.assertEqual(collector.probe(["tool"]), {"status": "timeout"})

    @patch.object(collector.shutil, "which", return_value="/usr/bin/tool")
    @patch.object(collector.subprocess, "run")
    def test_invalid_json_is_reported(self, run, _which):
        run.return_value = subprocess.CompletedProcess(["tool"], 0, b"invalid", b"")
        self.assertEqual(collector.probe(["tool"], json.loads)["status"], "failed")

    def test_destination_rejects_options_and_shell_syntax(self):
        for destination in ("-oProxyCommand=evil", "host name", "host;echo", "host\nname"):
            with self.subTest(destination=destination):
                with self.assertRaises(argparse.ArgumentTypeError):
                    collector.ssh_destination(destination)
        self.assertEqual(collector.ssh_destination("admin@lab-host"), "admin@lab-host")
        self.assertEqual(collector.ssh_destination("fd00::123"), "fd00::123")

    @patch.object(collector.subprocess, "run")
    def test_ssh_streams_the_collector_and_preserves_host_key_verification(self, run):
        payload = {"schema_version": 1, "status": "ok", "probes": {}}
        run.return_value = subprocess.CompletedProcess([], 0, json.dumps(payload).encode(), b"")
        response = collector.collect_ssh("lab-host", 2222)
        self.assertEqual(response["target"], "lab-host")
        command = run.call_args.args[0]
        self.assertIn("BatchMode=yes", command)
        self.assertIn("StrictHostKeyChecking=yes", command)
        self.assertEqual(command[-4:], ["-p", "2222", "lab-host", "python3 - --local"])
        self.assertEqual(run.call_args.kwargs["input"], COLLECTOR_PATH.read_bytes())

    @patch.object(collector.subprocess, "run")
    def test_ssh_authentication_failure_reports_reason_without_stderr(self, run):
        run.return_value = subprocess.CompletedProcess([], 255, b"", b"Permission denied (publickey). secret")
        result = collector.collect_ssh("lab-host", None)
        self.assertEqual(result["reason"], "ssh_authentication_failed")
        self.assertNotIn("secret", json.dumps(result))

    @patch.object(collector.subprocess, "run")
    def test_pct_remote_runs_only_explicit_guest_without_host_environment(self, run):
        payload = {"schema_version": 1, "status": "ok", "hostname": "guest"}
        run.return_value = subprocess.CompletedProcess([], 0, json.dumps(payload).encode(), b"")
        response = collector.collect_ssh("pve-node", None, 105)
        self.assertEqual(response["guest_vmid"], 105)
        self.assertEqual(response["target"], "pve-node")
        self.assertEqual(response["transport"], "proxmox_pct")
        command = run.call_args.args[0]
        self.assertEqual(command[-2:], ["pve-node", "pct exec 105 --keep-env 0 -- python3 - --local"])
        self.assertEqual(run.call_args.kwargs["input"], COLLECTOR_PATH.read_bytes())

    @patch.object(collector.subprocess, "run")
    def test_pct_stopped_guest_is_recorded_without_starting(self, run):
        run.return_value = subprocess.CompletedProcess([], 1, b"", b"container '105' not running!")
        result = collector.collect_pct(105)
        self.assertEqual(result["reason"], "container_not_running")
        self.assertEqual(result["guest_vmid"], 105)
        self.assertEqual(run.call_count, 1)
        self.assertEqual(run.call_args.args[0], ["pct", "exec", "105", "--keep-env", "0", "--", "python3", "-", "--local"])

    @patch.object(collector.subprocess, "run")
    def test_pct_no_fallback_when_environment_isolation_is_unavailable(self, run):
        run.return_value = subprocess.CompletedProcess([], 1, b"", b"Unknown option: keep-env")
        result = collector.collect_pct(105)
        self.assertEqual(result["reason"], "pct_environment_isolation_unavailable")
        self.assertEqual(run.call_count, 1)

    def test_pct_vmid_validation(self):
        self.assertEqual(collector.pct_vmid("105"), 105)
        for value in ("99", "-105", "105;id", "1000000000"):
            with self.subTest(value=value):
                with self.assertRaises(argparse.ArgumentTypeError):
                    collector.pct_vmid(value)

    def test_private_report_does_not_overwrite_existing_data(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            payload = {"status": "ok", "probes": {"example": {"status": "ok"}}}
            collector.write_report(path, payload)
            self.assertEqual(json.loads(path.read_text()), payload)
            if os.name == "posix":
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            with self.assertRaises(FileExistsError):
                collector.write_report(path, {"status": "failed"})
            self.assertEqual(json.loads(path.read_text()), payload)

    def test_output_option_keeps_collected_data_out_of_stdout(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            payload = {"status": "ok", "hostname": "private-metadata"}
            with patch.object(collector, "collect_linux", return_value=payload):
                with patch.object(collector.sys, "argv", ["collector", "--local", "--output", str(path)]):
                    output = io.StringIO()
                    with redirect_stdout(output):
                        self.assertEqual(collector.main(), 0)
            self.assertNotIn("private-metadata", output.getvalue())
            self.assertEqual(json.loads(path.read_text()), payload)


if __name__ == "__main__":
    unittest.main()
