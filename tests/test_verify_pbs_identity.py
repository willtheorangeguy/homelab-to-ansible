import importlib.util
import json
from pathlib import Path
import unittest


SCRIPT_PATH = (Path(__file__).resolve().parents[1] / "skills" /
               "homelab-to-ansible" / "scripts" / "verify_pbs_identity.py")
spec = importlib.util.spec_from_file_location("verify_pbs_identity", SCRIPT_PATH)
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)

UID = "abcdefghij1234567890"
OTHER_UID = "zyxwvutsrq0987654321"
SNAPSHOT = "ct/105/2026-12-01T00:00:00Z"
LIVE = f"hostname: media\nmeta: ctime=100,rtime=200,uid={UID}\nnet0: name=eth0,hwaddr=02:00:00:00:00:01\n"


class SnapshotIdentityTests(unittest.TestCase):
    def compare(self, backup, live=LIVE, snapshot=SNAPSHOT, source_confirmed=True):
        return verifier.verify_identity("ct", 105, snapshot, live, backup, source_confirmed)

    def test_uid_and_provenance_match_with_different_registration_time_and_name(self):
        result = self.compare(LIVE.replace("rtime=200", "rtime=300").replace("hostname: media", "hostname: old-media"))
        self.assertEqual(result["identity_status"], "matched")
        self.assertEqual(result["checks"]["rtime"], "different")
        self.assertEqual(result["checks"]["name"], "different")

    def test_reused_vmid_and_same_name_do_not_override_different_uid(self):
        result = self.compare(LIVE.replace(UID, OTHER_UID))
        self.assertEqual(result["identity_status"], "mismatch")
        self.assertEqual(result["checks"]["uid"], "different")

    def test_matching_uid_in_unconfirmed_namespace_is_unverified(self):
        self.assertEqual(self.compare(LIVE, source_confirmed=False)["identity_status"], "unverified")

    def test_wrong_vmid_or_guest_type_is_mismatch(self):
        for snapshot in ("ct/106/2026-12-01T00:00:00Z", "vm/105/2026-12-01T00:00:00Z"):
            with self.subTest(snapshot=snapshot):
                self.assertEqual(self.compare(LIVE, snapshot=snapshot)["identity_status"], "mismatch")

    def test_legacy_name_and_mac_match_is_only_candidate(self):
        backup = f"hostname: media\nnet0: name=eth0,hwaddr=02:00:00:00:00:01\n"
        self.assertEqual(self.compare(backup)["identity_status"], "legacy_candidate")

    def test_name_only_and_missing_uid_is_unverified(self):
        self.assertEqual(self.compare("hostname: media\n")["identity_status"], "unverified")

    def test_snapshot_sections_cannot_override_current_identity(self):
        backup = LIVE.replace(UID, OTHER_UID) + "[old]\nmeta: uid=" + UID
        self.assertEqual(self.compare(backup)["identity_status"], "mismatch")

    def test_creation_time_conflict_requires_review_even_with_matching_uid(self):
        self.assertEqual(self.compare(LIVE.replace("ctime=100", "ctime=101"))["identity_status"], "unverified")

    def test_output_does_not_contain_config_or_identity_values(self):
        result = self.compare(LIVE + "cipassword: very-secret\n")
        serialized = json.dumps(result)
        self.assertNotIn("very-secret", serialized)
        self.assertNotIn(UID, serialized)
        self.assertNotIn("media", serialized)

    def test_legacy_vm_uuid_is_only_candidate(self):
        config = "name: vm-test\nsmbios1: uuid=12345678-1234-1234-1234-123456789abc\n"
        result = verifier.verify_identity("vm", 105, "vm/105/2026-12-01T00:00:00Z", config, config, True)
        self.assertEqual(result["identity_status"], "legacy_candidate")

    def test_malformed_uid_is_rejected(self):
        with self.assertRaises(ValueError):
            self.compare(LIVE.replace(UID, "malformed"))

    def test_noncanonical_snapshot_group_is_rejected(self):
        with self.assertRaises(ValueError):
            self.compare(LIVE, snapshot="ct/000105/2026-12-01T00:00:00Z")


if __name__ == "__main__":
    unittest.main()
