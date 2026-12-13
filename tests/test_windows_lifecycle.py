"""Pure receipt/reversal regressions; no host, API, credential or VM access."""

import copy
import importlib.util
import json
import os
import subprocess
import shutil
import tempfile
from pathlib import Path
import unittest

from ansible.errors import AnsibleFilterError
import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("windows_lifecycle", ROOT / "playbooks/filter_plugins/windows_lifecycle.py")
LIFECYCLE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LIFECYCLE)
PROVIDER_UUID = "99999999-1111-4222-8333-444444444444"
CAPABILITIES = "<capabilities><host><uuid>" + PROVIDER_UUID + "</uuid></host></capabilities>"
AAP_UUID = "11111111-2222-3333-4444-555555555555"
GUEST_UUID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
MAC = "52:54:00:11:22:33"
GUEST_MAC = "52:54:00:44:55:66"


def domain(name, identifier, connected=False, guest=False):
    interfaces = ("<interface type='network'><mac address='" +
                  (GUEST_MAC if guest else MAC) + "'/><source network='isolated'/>"
                  "<model type='virtio'/></interface>") if connected else ""
    return ("<domain><name>" + name + "</name><uuid>" + identifier +
            "</uuid><devices><disk type='file' device='disk'><source file='/opt/vms/" +
            name + ".qcow2'/></disk>" + interfaces + "</devices></domain>")


def network(hosts=False):
    row = "<host mac='" + GUEST_MAC + "' ip='192.0.2.10'/>" if hosts else ""
    return "<network><name>isolated</name><uuid>network-id</uuid><ip><dhcp>" + row + "</dhcp></ip></network>"


def snapshot(applied=False, preexisting=False, provider_uuid=PROVIDER_UUID):
    return LIFECYCLE.normalize({"capabilities_xml": CAPABILITIES.replace(PROVIDER_UUID, provider_uuid), "aap_name": "example-aap", "isolated_mac": MAC, "connection_name": "demo",
        "aap_live_xml": domain("example-aap", AAP_UUID, applied or preexisting),
        "aap_config_xml": domain("example-aap", AAP_UUID, applied or preexisting),
        "guest_xml": {"worker": domain("worker", GUEST_UUID, True, True)} if applied else {},
        "disk_exists": {"worker": applied},
        "disk_stats": {"worker": {"exists": applied, "isreg": applied, "islnk": False}},
        "nvram_stats": {"worker": {"exists": False}},
        "nic_network_xml": {"isolated": network(applied) if applied or preexisting else ""},
        "nic_network_live_xml": {"isolated": network(applied) if applied or preexisting else ""},
        "network": {"name": "isolated", "exists": applied or preexisting,
                    "active": applied or preexisting, "autostart": applied or preexisting,
                    "xml": network(applied) if applied or preexisting else "",
                    "live_xml": network(applied) if applied or preexisting else ""},
        "profile": {"exists": True, "uuid": "profile-id", "path": "/etc/NetworkManager/system-connections/demo.nmconnection",
                    "content": "cHJvZmlsZQ==", "mode": "0600", "uid": 0, "gid": 0,
                    "active": True} if applied or preexisting else {"exists": False}})


def definitions():
    return [{"name": "worker", "nics": [{"network": "isolated", "mac": GUEST_MAC, "ip": "192.0.2.10"}]}]


def receipt(before=None, applied=None):
    return LIFECYCLE.make_receipt({}, before or snapshot(), applied or snapshot(True),
                                  ["worker"], definitions(), "/opt/vms",
                                  {"playbook": "playbooks/windows-infra-lifecycle.yml", "sha256": "0" * 64})


class WindowsLifecycleTests(unittest.TestCase):
    def test_created_guests_and_explicit_hooks_are_recorded(self):
        result = receipt()
        self.assertTrue(result["complete"])
        self.assertTrue(result["effects_complete"])
        self.assertEqual(set(result["hooks"]), {"preflight", "before_retire", "after_retire", "verify"})
        self.assertEqual(result["created_vms"][0], {
            "created_by_deploy_usecase": True, "provider_uuid": PROVIDER_UUID, "name": "worker", "uuid": GUEST_UUID,
            "os": "windows", "ip": "192.0.2.10", "disks": ["/opt/vms/worker.qcow2"],
            "nics": [{"network": "isolated", "mac": GUEST_MAC, "ip": "192.0.2.10"}], "inventory_hosts": []})

    def test_created_and_reused_references_share_actual_provider_but_not_creation_authority(self):
        created = receipt()
        self.assertEqual(created["provider_uuid"], PROVIDER_UUID)
        self.assertEqual(created["referenced_vms"][0]["provider_uuid"], PROVIDER_UUID)
        self.assertTrue(created["referenced_vms"][0]["created_by_deploy_usecase"])
        before, applied = snapshot(), snapshot(True)
        before["guests"] = copy.deepcopy(applied["guests"])
        reused = LIFECYCLE.make_receipt({}, before, applied, [], definitions(), "/opt/vms", created["hooks"]["verify"])
        self.assertEqual(reused["created_vms"], [])
        self.assertEqual(reused["referenced_vms"][0]["uuid"], GUEST_UUID)
        self.assertFalse(reused["referenced_vms"][0]["created_by_deploy_usecase"])

    def test_nil_provider_and_domain_uuid_cannot_be_committed_as_identity(self):
        nil = "00000000-0000-0000-0000-000000000000"
        with self.assertRaisesRegex(AnsibleFilterError, "nonzero"):
            snapshot(provider_uuid=nil)
        with self.assertRaisesRegex(AnsibleFilterError, "nonzero"):
            LIFECYCLE.domain(domain("worker", nil, True, True))

    def test_provider_change_blocks_repeat_apply_and_reversal(self):
        old, current = receipt(), snapshot(True)
        current["provider_uuid"] = "88888888-1111-4222-8333-444444444444"
        with self.assertRaisesRegex(AnsibleFilterError, "provider"):
            LIFECYCLE.validate_reapply(old, current)
        with self.assertRaisesRegex(AnsibleFilterError, "provider"):
            LIFECYCLE.plan(old, current, "preflight", ["worker", "example-aap"])
        with self.assertRaisesRegex(AnsibleFilterError, "provider"):
            LIFECYCLE.make_receipt({}, snapshot(), current, ["worker"], definitions(), "/opt/vms", old["hooks"]["verify"])

    def test_preexisting_guest_cannot_be_claimed_as_created(self):
        before = snapshot()
        before["guests"] = snapshot(True)["guests"]
        with self.assertRaisesRegex(AnsibleFilterError, "pre-existing VM"):
            receipt(before=before)

    def test_repeat_preserves_earliest_baseline_and_original_created_ids(self):
        old = json.loads(json.dumps(receipt()))
        current = snapshot(True)
        self.assertTrue(LIFECYCLE.validate_reapply(old, current))
        new = LIFECYCLE.make_receipt(old, current, current, [], definitions(), "/opt/vms", old["hooks"]["verify"])
        self.assertEqual(new["external_effects"][0]["before"], old["external_effects"][0]["before"])
        self.assertEqual(new["created_vms"], old["created_vms"])

    def test_partial_vm_proof_does_not_invent_external_applied_profile_state(self):
        applied = snapshot(True)
        applied.pop("profile")
        partial = LIFECYCLE.partial_receipt({}, snapshot(), applied, ["worker"], definitions(), "/opt/vms")
        self.assertFalse(partial["complete"] or partial["effects_complete"])
        self.assertEqual(partial["created_vms"][0]["provider_uuid"], PROVIDER_UUID)
        self.assertEqual(partial["created_vms"][0]["uuid"], GUEST_UUID)
        self.assertEqual(partial["referenced_vms"][0]["uuid"], GUEST_UUID)
        self.assertIsNone(partial["external_effects"][0]["applied"])

    def test_native_failure_after_successful_creation_facts_preserves_incomplete_uuid_proof(self):
        runner = shutil.which("ansible-playbook")
        if not runner:
            self.skipTest("Existing native ansible-playbook is required")
        source = yaml.safe_load((ROOT / "playbooks/aap-infra.yml").read_text())
        create_play = next(play for play in source if play.get("name") == "Create the AAP VM's NIC and the Windows VMs")
        wrapper = copy.deepcopy(next(task for task in create_play["tasks"]
                                    if task.get("name") == "Create Windows VMs and preserve immediate partial creation evidence"))
        applied = snapshot(True)
        raw = {"capabilities_xml": CAPABILITIES, "aap_name": "example-aap", "isolated_mac": MAC, "connection_name": "demo",
               "aap_live_xml": domain("example-aap", AAP_UUID, True),
               "aap_config_xml": domain("example-aap", AAP_UUID, True),
               "guest_xml": {"worker": domain("worker", GUEST_UUID, True, True)},
               "disk_exists": {"worker": True}, "disk_stats": applied["disk_stats"],
               "nvram_stats": applied["nvram_stats"],
               "nic_network_xml": {"isolated": network(True)}, "nic_network_live_xml": {"isolated": network(True)},
               "network": {"name": "isolated", "exists": True, "active": True, "autostart": True,
                           "xml": network(True), "live_xml": network(True)}}
        canary = "windows-partial-secret-canary"
        with tempfile.TemporaryDirectory(prefix="windows-partial-fixture-") as temporary:
            directory = Path(temporary)
            tasks = directory / "tasks"
            tasks.mkdir()
            shutil.copyfile(ROOT / "playbooks/tasks/windows-infra-receipt-partial.yml", tasks / "windows-infra-receipt-partial.yml")
            (tasks / "windows-infra-capture-hypervisor.yml").write_text(yaml.safe_dump([
                {"ansible.builtin.set_fact": {"windows_lifecycle_hyper_snapshot": raw}, "no_log": True}]))
            role = directory / "roles/windows_vm/tasks"
            role.mkdir(parents=True)
            (role / "main.yml").write_text(yaml.safe_dump([
                {"ansible.builtin.set_fact": {"windows_vm_created": ["worker"]}, "no_log": True},
                {"name": "Fixture failure after successful creation facts", "ansible.builtin.fail": {"msg": "Fixture internal login failure"}},
            ]))
            output_file = directory / "receipt.json"
            output_file.write_text("{}");output_file.chmod(0o600)
            variables = {"windows_lifecycle_previous": {}, "windows_lifecycle_before": snapshot(),
                         "windows_infra_vms": definitions(), "windows_infra_vm_dir": "/opt/vms",
                         "windows_infra_wait_timeout": 3, "usecase_infra_receipt_file": str(output_file),
                         "fixture_private_input": canary}
            play = [{"hosts": "localhost", "connection": "local", "gather_facts": False,
                     "any_errors_fatal": True, "tasks": [
                         {"ansible.builtin.set_fact": variables, "no_log": True}, wrapper,
                         {"ansible.builtin.debug": {"msg": "GUEST_CHECKS_REACHED"}}]}]
            path = directory / "play.yml";path.write_text(yaml.safe_dump(play, sort_keys=False))
            environment = dict(os.environ, ANSIBLE_ROLES_PATH=str(directory / "roles"),
                               ANSIBLE_FILTER_PLUGINS=str(ROOT / "playbooks/filter_plugins"),
                               ANSIBLE_LOCAL_TEMP=str(directory / "local"), ANSIBLE_REMOTE_TEMP=str(directory / "remote"),
                               ANSIBLE_NOCOLOR="1")
            result = subprocess.run([runner, "-i", "localhost,", str(path)],env=environment,
                                    capture_output=True,text=True,timeout=45)
            output = result.stdout + result.stderr
            self.assertNotEqual(result.returncode,0,output)
            self.assertNotIn(canary,output)
            self.assertNotIn("GUEST_CHECKS_REACHED",output)
            receipt = json.loads(output_file.read_text())
            self.assertFalse(receipt["complete"] or receipt["effects_complete"])
            self.assertEqual(receipt["created_vms"][0]["provider_uuid"],PROVIDER_UUID)
            self.assertEqual(receipt["created_vms"][0]["uuid"],GUEST_UUID)
            self.assertIsNone(receipt["external_effects"][0]["applied"])

    def test_native_shared_role_wait_default_and_explicit_skip(self):
        runner = shutil.which("ansible-playbook")
        selected = os.environ.get("AUTODEPLOY_SOURCE_DIR")
        role = Path(selected or "/not-selected") / "playbooks/roles/windows_vm"
        if not runner or not (role / "tasks/main.yml").is_file():
            self.skipTest("Existing Ansible and matching AUTODEPLOY_SOURCE_DIR are required")
        defaults = yaml.safe_load((role / "defaults/main.yml").read_text())
        self.assertIs(defaults["windows_vm_wait_for_login"], True)
        tasks = yaml.safe_load((role / "tasks/main.yml").read_text())
        wait = next(task for task in tasks if task["name"] == "Wait until the new VMs accept the WinRM login")
        for explicit_skip in (False,True):
            with self.subTest(explicit_skip=explicit_skip), tempfile.TemporaryDirectory(prefix="windows-wait-fixture-") as temporary:
                current = copy.deepcopy(wait);current["register"]="fixture_login_result"
                variables={"windows_vm_created":["localhost"],"windows_vm_wait_timeout":3,
                           "expected_skip":explicit_skip}
                if explicit_skip: variables["windows_vm_wait_for_login"]=False
                play=[{"hosts":"localhost","connection":"local","gather_facts":False,"vars":variables,"tasks":[current,
                       {"ansible.builtin.assert":{"that":["fixture_login_result.results | length == 1",
                        "fixture_login_result.results[0].skipped | default(false) == expected_skip"]}}]}]
                path=Path(temporary)/"play.yml";path.write_text(yaml.safe_dump(play,sort_keys=False))
                environment=dict(os.environ,ANSIBLE_LOCAL_TEMP=temporary+"/local",ANSIBLE_REMOTE_TEMP=temporary+"/remote",ANSIBLE_NOCOLOR="1")
                result=subprocess.run([runner,"-i","localhost,",str(path)],env=environment,capture_output=True,text=True,timeout=30)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_partial_receipt_is_not_claimed_complete_or_resumed_blindly(self):
        partial = LIFECYCLE.start_receipt({}, snapshot(), definitions())
        self.assertFalse(partial["complete"])
        self.assertFalse(partial["effects_complete"])
        with self.assertRaisesRegex(AnsibleFilterError, "partial"):
            LIFECYCLE.validate_reapply(partial, snapshot(True))

    def test_later_profile_edit_blocks_reversal(self):
        current = snapshot(True)
        current["profile"]["content"] = "bGF0ZXItZWRpdA=="
        with self.assertRaisesRegex(AnsibleFilterError, "profile changed"):
            LIFECYCLE.plan(receipt(), current, "preflight", ["worker", "example-aap"])

    def test_changed_profile_selection_cannot_hide_applied_profile(self):
        current = snapshot(True)
        current["connection_name"] = "different-profile"
        current["profile"] = {"exists": False}
        with self.assertRaisesRegex(AnsibleFilterError, "Current CaC"):
            LIFECYCLE.plan(receipt(), current, "preflight", ["worker", "example-aap"])

    def test_new_network_with_retained_guest_is_preserved(self):
        with self.assertRaisesRegex(AnsibleFilterError, "Retained guests"):
            LIFECYCLE.plan(receipt(), snapshot(True), "preflight", ["worker", "example-aap", "foreign-guest"])

    def test_only_new_aap_nic_attachments_are_detached(self):
        result = LIFECYCLE.plan(receipt(), snapshot(True), "before_retire", ["worker", "example-aap"])
        self.assertEqual(result["detach"], ["aap_live", "aap_config"])
        before = snapshot(preexisting=True)
        applied = snapshot(True, preexisting=True)
        result = LIFECYCLE.plan(receipt(before, applied), applied, "before_retire", ["worker", "example-aap"])
        self.assertEqual(result["detach"], [])
        self.assertFalse(result["restore_profile"])

    def test_changed_network_definition_and_aap_uuid_are_refused(self):
        current = snapshot(True)
        current["network"]["parsed"]["structure"][1].append(["changed", "true"])
        with self.assertRaisesRegex(AnsibleFilterError, "network definition changed"):
            LIFECYCLE.plan(receipt(), current, "preflight", ["worker", "example-aap"])
        current = snapshot(True)
        current["aap_live"]["uuid"] = GUEST_UUID
        with self.assertRaisesRegex(AnsibleFilterError, "AAP domain UUID"):
            LIFECYCLE.plan(receipt(), current, "preflight", ["worker", "example-aap"])

    def test_after_retirement_requires_no_unrecorded_dhcp_rows(self):
        current = snapshot(True)
        current["aap_live"]["interfaces"] = []
        current["aap_config"]["interfaces"] = []
        current["profile"] = {"exists": False}
        with self.assertRaisesRegex(AnsibleFilterError, "Unrecorded DHCP"):
            LIFECYCLE.plan(receipt(), current, "after_retire", [])
        current["network"]["xml"] = network(False)
        current["network"]["parsed"] = LIFECYCLE.network(network(False))
        current["network"]["live_parsed"] = LIFECYCLE.network(network(False))
        self.assertTrue(LIFECYCLE.plan(receipt(), current, "after_retire", [])["network_remove"])

    def test_final_verification_requires_exact_prior_selected_state(self):
        result = LIFECYCLE.plan(receipt(), snapshot(), "verify", [])
        self.assertFalse(result["detach"])
        self.assertFalse(result["restore_profile"])
        self.assertFalse(result["network_remove"])

    def test_orphan_disk_and_preexisting_dhcp_fail_before_effects(self):
        before = snapshot()
        before["disk_exists"]["worker"] = True
        with self.assertRaisesRegex(AnsibleFilterError, "orphan VM disk"):
            LIFECYCLE.start_receipt({}, before, definitions())
        for attribute in ["mac", "ip"]:
            before = snapshot()
            row = {"mac": "52:54:00:aa:bb:cc", "ip": "192.0.2.90"}
            row[attribute] = definitions()[0]["nics"][0][attribute]
            before["nic_networks"]["isolated"] = {"hosts": [list(map(list, row.items()))]}
            with self.assertRaisesRegex(AnsibleFilterError, "pre-existing DHCP"):
                LIFECYCLE.start_receipt({}, before, definitions())
        before = snapshot()
        del before["disk_exists"]
        with self.assertRaisesRegex(AnsibleFilterError, "disk evidence"):
            LIFECYCLE.start_receipt({}, before, definitions())

    def test_uefi_requires_unambiguous_creation_provenance(self):
        vms = definitions()
        vms[0]["uefi"] = True
        with self.assertRaisesRegex(AnsibleFilterError, "explicit NVRAM path"):
            LIFECYCLE.start_receipt({}, snapshot(), vms)
        vms[0]["nvram_path"] = "/opt/vms/worker.nvram"
        before, applied = snapshot(), snapshot(True)
        before["nvram_stats"]["worker"]["exists"] = True
        with self.assertRaisesRegex(AnsibleFilterError, "NVRAM file"):
            LIFECYCLE.start_receipt({}, before, vms)
        before["nvram_stats"]["worker"]["exists"] = False
        applied["nvram_stats"]["worker"] = {"exists": True, "isreg": True, "islnk": False}
        applied["guests"]["worker"]["nvram"] = "/opt/vms/worker.nvram"
        result = LIFECYCLE.make_receipt({}, before, applied, ["worker"], vms, "/opt/vms", {})
        self.assertEqual(result["created_vms"][0]["nvram"], "/opt/vms/worker.nvram")
        applied["guests"]["worker"]["nvram"] = "/opt/vms/other.nvram"
        with self.assertRaisesRegex(AnsibleFilterError, "NVRAM differs"):
            LIFECYCLE.make_receipt({}, before, applied, ["worker"], vms, "/opt/vms", {})

    def test_other_aap_nic_and_reused_guest_name_block_network_removal(self):
        current = snapshot(True)
        current["aap_config"]["interfaces"].append({"network": "isolated", "mac": "52:54:00:aa:bb:cc"})
        with self.assertRaisesRegex(AnsibleFilterError, "Retained guests"):
            LIFECYCLE.plan(receipt(), current, "preflight", ["worker", "example-aap"])
        current = snapshot(True)
        current["guests"]["worker"]["uuid"] = AAP_UUID
        with self.assertRaisesRegex(AnsibleFilterError, "replacement UUID"):
            LIFECYCLE.plan(receipt(), current, "preflight", ["worker", "example-aap"])

    def test_preexisting_shared_network_preserves_foreign_dhcp_rows(self):
        before, applied = snapshot(preexisting=True), snapshot(True, preexisting=True)
        recorded = receipt(before, applied)
        current = copy.deepcopy(before)
        foreign = [["ip", "192.0.2.99"], ["mac", "52:54:00:aa:bb:cc"]]
        current["network"]["parsed"]["hosts"].append(foreign)
        self.assertFalse(LIFECYCLE.plan(recorded, current, "verify", ["foreign-guest", "example-aap"])["network_remove"])
        before["network"]["parsed"]["hosts"].append(foreign)
        recorded = receipt(before, applied)
        with self.assertRaisesRegex(AnsibleFilterError, "reservation disappeared"):
            LIFECYCLE.plan(recorded, snapshot(preexisting=True), "verify", ["example-aap"])

    def test_native_capture_expressions_and_filter_dispatch(self):
        """Evaluate actual capture expressions with native facts, without reads/effects."""
        capture = yaml.safe_load((ROOT / "playbooks/tasks/windows-infra-capture-hypervisor.yml").read_text())[-4:]
        play = [{"hosts": "localhost", "connection": "local", "gather_facts": False,
            "vars": {"windows_infra_vms": definitions(), "isolated_network": {"name": "isolated"},
                "windows_infra_aap_vm_name": "example-aap", "windows_infra_vm_dir": "/opt/vms",
                "windows_infra_aap_vm": {"isolated_nic": {"mac": MAC, "connection_name": "demo"}},
                "windows_lifecycle_capabilities": {"stdout": CAPABILITIES},
                "windows_lifecycle_aap_live": {"stdout": domain("example-aap", AAP_UUID)},
                "windows_lifecycle_aap_config": {"stdout": domain("example-aap", AAP_UUID)},
                "windows_lifecycle_network_names": {"stdout_lines": []},
                "windows_lifecycle_guest_xml": {"results": []},
                "windows_lifecycle_disk_stats": {"results": [{"item": {"name": "worker"}, "stat": {"exists": False}}]},
                "windows_lifecycle_nvram_stats": {"results": [{"item": {"name": "worker"}, "stat": {"exists": False}}]},
                "windows_lifecycle_nic_network_xml": {"results": [{"item": "isolated", "skipped": True}]},
                "windows_lifecycle_nic_network_live_xml": {"results": [{"item": "isolated", "skipped": True}]}},
            "tasks": capture + [
                {"ansible.builtin.set_fact": {"observed": "{{ windows_lifecycle_hyper_snapshot | combine({'profile': {'exists': false}}) | windows_infra_normalize }}"}},
                {"ansible.builtin.set_fact": {"partial": "{{ {} | windows_infra_start_receipt(observed, windows_infra_vms) }}"}},
                {"ansible.builtin.assert": {"that": ["observed.nic_networks is mapping", "observed.nic_networks_live is mapping", "observed.disk_exists.worker is sameas false", "partial.complete is sameas false"]}}]}]
        initial = play[0].pop("vars")
        initial["windows_infra_vms"][0]["uefi"] = True
        with tempfile.TemporaryDirectory() as directory:
            prior = Path(directory) / "prior.json"
            prior.write_text(json.dumps(receipt()))
            initial["usecase_infra_previous_receipt_file"] = str(prior)
            initial["usecase_infra_receipt_file"] = str(Path(directory) / "output.json")
            first_play = yaml.safe_load((ROOT / "playbooks/aap-infra.yml").read_text())[0]
            prior_tasks = [task for task in first_play["tasks"] if task["name"] in [
                "Load the previous infrastructure receipt when passed",
                "Select the loaded prior receipt without fact-precedence shadowing",
                "Initialize tracked Windows VM specifications",
                "Bind each tracked UEFI guest to its exact new NVRAM file",
                "Use the tracked VM specifications without changing ordinary callers"]]
            play[0]["tasks"] = [{"ansible.builtin.set_fact": initial}] + prior_tasks + play[0]["tasks"]
            play[0]["tasks"][-1]["ansible.builtin.assert"]["that"] += [
                "windows_lifecycle_previous.created_vms[0].uuid == '" + GUEST_UUID + "'",
                "windows_infra_vms[0].nvram_path == '/opt/vms/worker.nvram'"]
            path = Path(directory) / "capture.yml"
            path.write_text(yaml.safe_dump(play, sort_keys=False))
            environment = dict(os.environ, ANSIBLE_FILTER_PLUGINS=str(ROOT / "playbooks/filter_plugins"),
                               ANSIBLE_LOCAL_TEMP=directory, ANSIBLE_NOCOLOR="1")
            result = subprocess.run(["ansible-playbook", "-i", "localhost,", str(path)],
                                    env=environment, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_new_hook_mutations_are_phase_gated(self):
        plays = yaml.safe_load((ROOT / "playbooks/windows-infra-lifecycle.yml").read_text())
        effect_plays = [play for play in plays if any(
            word in play["name"] for word in ["Deactivate", "Detach", "Restore only", "Restore or remove"])]
        self.assertEqual(len(effect_plays), 4)
        for play in effect_plays:
            for task in play["tasks"]:
                self.assertIn("usecase_infra_hook_phase", str(task.get("when", "")))


if __name__ == "__main__":
    unittest.main()
