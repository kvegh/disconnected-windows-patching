"""Pure receipt/plan data helpers; effects stay in native Ansible tasks.

Reason: CoP does not model this cross-resource deployment provenance/reversal.
Justification: ../../README.md#windows-lifecycle-supporting-code
"""

import copy
import uuid
import xml.etree.ElementTree as ET

from ansible.errors import AnsibleFilterError


def require(condition, message):
    if not condition:
        raise AnsibleFilterError(message)


def domain(xml):
    root = ET.fromstring(xml)
    disks = []
    for node in root.findall("./devices/disk[@device='disk']"):
        source = node.find("source")
        require(source is not None and source.get("file"),
                "Only recorded file-backed Windows guest disks are supported")
        disks.append(source.get("file"))
    interfaces = []
    for node in root.findall("./devices/interface"):
        mac, source, model = node.find("mac"), node.find("source"), node.find("model")
        interfaces.append({"mac": (mac.get("address", "") if mac is not None else "").lower(),
                           "network": source.get("network", "") if source is not None else "",
                           "model": model.get("type", "") if model is not None else "",
                           "definition": canonical(node)})
    require(root.find('./os/varstore') is None, "Unrecorded UEFI varstore requires reconciliation")
    nvram = root.find('./os/nvram')
    nvram_path = ''
    if nvram is not None:
        require(nvram.get('type', 'file') == 'file', "Only file-backed Windows NVRAM is supported")
        source = nvram.find('source')
        nvram_path = (nvram.text or '').strip() or (source.get('file', '') if source is not None else '')
        require(bool(nvram_path), "Windows NVRAM has no exact file identity")
    identifier = str(uuid.UUID(root.findtext("uuid")))
    require(identifier != "00000000-0000-0000-0000-000000000000", "A nonzero native domain UUID is required")
    return {"name": root.findtext("name"), "uuid": identifier,
            "disks": sorted(disks), "interfaces": interfaces,
            "nvram": nvram_path}


def canonical(node):
    return [node.tag, [list(item) for item in sorted(node.attrib.items())],
            (node.text or "").strip(), [canonical(child) for child in node]]


def network(xml):
    if not xml:
        return None
    root = ET.fromstring(xml)
    hosts = []
    for dhcp in root.findall("./ip/dhcp"):
        for host in list(dhcp.findall("host")):
            hosts.append([list(item) for item in sorted(host.attrib.items())])
            dhcp.remove(host)
    return {"structure": canonical(root), "hosts": sorted(hosts)}


def normalize(snapshot):
    """Normalize selected native read results, never unrelated profile contents."""
    result = copy.deepcopy(snapshot)
    capabilities = ET.fromstring(result.pop("capabilities_xml"))
    require(capabilities.tag == "capabilities" and capabilities.findtext("./host/uuid"),
            "Actual libvirt capabilities host UUID evidence is required")
    result["provider_uuid"] = str(uuid.UUID(capabilities.findtext("./host/uuid")))
    require(result["provider_uuid"] != "00000000-0000-0000-0000-000000000000", "A nonzero native provider UUID is required")
    result["aap_live"] = domain(result.pop("aap_live_xml"))
    result["aap_config"] = domain(result.pop("aap_config_xml"))
    for key in ["aap_live", "aap_config"]:
        require(result[key]["name"] == result["aap_name"], "AAP domain identity mismatch")
    require(result["aap_live"]["uuid"] == result["aap_config"]["uuid"],
            "AAP live and persistent domain identities differ")
    result["network"]["parsed"] = network(result["network"].get("xml", ""))
    result["network"]["live_parsed"] = network(result["network"].get("live_xml", ""))
    result["guests"] = {name: domain(xml) for name, xml in result.pop("guest_xml", {}).items()}
    result["nic_networks"] = {name: network(xml) for name, xml in result.pop("nic_network_xml", {}).items()}
    result["nic_networks_live"] = {name: network(xml) for name, xml in result.pop("nic_network_live_xml", {}).items()}
    return result


def nic(snapshot, side, mac):
    matches = [item for item in snapshot[side]["interfaces"] if item["mac"] == mac.lower()]
    require(len(matches) <= 1, "AAP NIC MAC is ambiguous")
    return matches[0] if matches else None


def effect(receipt):
    matches = [item for item in receipt.get("external_effects", [])
               if item.get("kind") == "windows_infrastructure"]
    require(len(matches) == 1, "Windows removal requires exactly one complete external-effects record")
    return matches[0]


def profile_equal(left, right):
    if bool(left.get("exists")) != bool(right.get("exists")):
        return False
    if not left.get("exists"):
        return True
    return all(left.get(key) == right.get(key) for key in
               ["uuid", "path", "content", "mode", "uid", "gid", "active"])


def selected_equal(left, right, mac):
    if left["aap_live"]["uuid"] != right["aap_live"]["uuid"]:
        return False
    return (profile_equal(left["profile"], right["profile"])
            and all(nic(left, side, mac) == nic(right, side, mac)
                    for side in ["aap_live", "aap_config"]))


def validate_reapply(previous, before):
    if not previous:
        return True
    require(previous.get("complete") is True and previous.get("effects_complete") is True,
            "A partial Windows infrastructure receipt requires reconciliation before redeployment")
    require(previous.get("provider_uuid") == before["provider_uuid"],
            "Windows provider identity differs from its prior receipt")
    require(all(item.get("provider_uuid") == before["provider_uuid"] for item in previous.get("created_vms", [])),
            "Windows creation provenance lacks the current provider identity")
    old = effect(previous)
    require(selected_equal(before, old["applied"], old["identity"]["mac"]),
            "Windows AAP NIC/profile changed after the recorded deployment")
    require(before["network"] == old["applied"]["network"],
            "Windows isolated network changed after the recorded deployment")
    return True


def validate_creation_baseline(before, definitions):
    """Prove new guest files and reservations were absent before any effects."""
    for definition in definitions:
        name = definition["name"]
        if name in before["guests"]:
            continue
        require(name in before.get("disk_exists", {}), "Missing before-deployment disk evidence")
        require(before["disk_exists"][name] is False, "A pre-existing orphan VM disk must be reconciled")
        if definition.get("uefi", False):
            require(bool(definition.get("nvram_path")), "UEFI creation requires an explicit NVRAM path")
            require(name in before.get("nvram_stats", {}) and before["nvram_stats"][name].get("exists") is False,
                    "A pre-existing or unproven NVRAM file must be reconciled")
        for interface in definition["nics"]:
            for observations in ["nic_networks", "nic_networks_live"]:
                require(interface["network"] in before.get(observations, {}),
                        "Missing before-deployment DHCP network evidence")
                previous = before[observations][interface["network"]]
                require(previous is not None or interface["network"] == before["network"]["name"],
                        "A management NIC network is missing before deployment")
                for row in previous["hosts"] if previous else []:
                    attrs = dict(row)
                    require(attrs.get("mac", "").lower() != interface["mac"].lower()
                            and attrs.get("ip") != interface["ip"],
                            "A pre-existing DHCP MAC/IP reservation must be reconciled")



def references(snapshot, definitions, created):
    """Consumption evidence never grants creation or guest mutation authority."""
    owned = {(item["provider_uuid"], item["uuid"]) for item in created}
    result = []
    for definition in definitions:
        name = definition["name"]
        if name not in snapshot["guests"]:
            continue
        guest = snapshot["guests"][name]
        nics = [{"network": item["network"], "mac": item["mac"].lower(), "ip": item["ip"]}
                for item in definition["nics"]]
        require(sorted((item["network"], item["mac"]) for item in guest["interfaces"]) ==
                sorted((item["network"], item["mac"]) for item in nics),
                "A selected referenced Windows guest has different NIC identities")
        item = {"provider_uuid": snapshot["provider_uuid"], "uuid": guest["uuid"],
                "name": name, "os": "windows", "ip": nics[0]["ip"],
                "disks": copy.deepcopy(guest["disks"]), "nics": nics,
                "created_by_deploy_usecase": (snapshot["provider_uuid"], guest["uuid"]) in owned}
        if guest["nvram"]:
            item["nvram"] = guest["nvram"]
        result.append(item)
    return sorted(result, key=lambda item: (item["provider_uuid"], item["uuid"]))


def start_receipt(previous, before, definitions):
    validate_reapply(previous, before)
    validate_creation_baseline(before, definitions)
    original = effect(previous)["before"] if previous else before
    return {"schema_version": 1, "complete": False, "effects_complete": False,
            "provider_uuid": before["provider_uuid"],
            "referenced_vms": references(before, definitions, previous.get("created_vms", []) if previous else []),
            "created_vms": copy.deepcopy(previous.get("created_vms", [])) if previous else [],
            "external_effects": [{"kind": "windows_infrastructure",
                "identity": {"aap_name": before["aap_name"],
                             "aap_uuid": before["aap_live"]["uuid"],
                             "mac": before["isolated_mac"], "network": before["network"]["name"],
                             "connection_name": before["connection_name"]},
                "before": copy.deepcopy(original), "applied": None}], "hooks": {}}


def consumers(xml_results, network_name):
    names = []
    for item in xml_results:
        root = ET.fromstring(item["stdout"])
        if any(node.get("network") == network_name
               for node in root.findall("./devices/interface/source")):
            names.append(root.findtext("name"))
    return sorted(set(names))


def _created_receipts(previous, before, applied, created_names, definitions, directory):
    """Retain only successful creation facts plus exact observed VM identity."""
    require(before["provider_uuid"] == applied["provider_uuid"], "Windows provider changed during creation")
    if previous:
        require(previous.get("provider_uuid") == before["provider_uuid"], "Windows creation provider differs from prior proof")
    existing = copy.deepcopy(previous.get("created_vms", [])) if previous else []
    by_name = {item["name"]: item for item in existing}
    definitions = {item["name"]: item for item in definitions}
    require(set(created_names) <= set(definitions), "Unconfigured VM appears in Windows creation results")
    for name in created_names:
        require(name not in before["guests"], "A pre-existing VM cannot become a deployment-created VM")
        require(name in applied["guests"], "A newly created VM is missing from final observations")
        current, definition = applied["guests"][name], definitions[name]
        require(current["nvram"] == definition.get("nvram_path", ""),
                "Actual Windows NVRAM differs from its explicit creation path")
        for stats_key in ['disk_stats'] + (['nvram_stats'] if current['nvram'] else []):
            stats = applied.get(stats_key, {}).get(name, {})
            require(stats.get('exists') is True and stats.get('isreg') is True and not stats.get('islnk'),
                    "A deployment-created Windows file is missing, linked, or not regular")
        require(current["disks"] == [directory.rstrip("/") + "/" + name + ".qcow2"],
                "New Windows VM disks differ from the deployment-created disk path")
        nics = [{"network": item["network"], "mac": item["mac"].lower(), "ip": item["ip"]}
                for item in definition["nics"]]
        require(sorted((item["mac"], item["network"]) for item in current["interfaces"]) ==
                sorted((item["mac"], item["network"]) for item in nics),
                "A new Windows VM NIC differs from its declared deployment identity")
        require(name not in by_name, "A previously recorded guest was replaced; reconcile its creation receipt")
        record = {"created_by_deploy_usecase": True, "provider_uuid": applied["provider_uuid"], "name": name, "os": "windows",
                  "ip": definition["nics"][0]["ip"], "uuid": current["uuid"],
                  "disks": current["disks"], "nics": nics, "inventory_hosts": []}
        if current["nvram"]:
            record["nvram"] = current["nvram"]
        by_name[name] = record
    for name, old in list(by_name.items()):
        require(old.get("provider_uuid") == applied["provider_uuid"], "Windows creation provider identity changed")
        require(name in applied["guests"] and applied["guests"][name]["uuid"] == old["uuid"]
                and applied["guests"][name]["nvram"] == old.get("nvram", ""),
                "A recorded Windows guest is missing or has a replacement UUID")
    return [by_name[name] for name in sorted(by_name)]


def partial_receipt(previous, before, applied, created_names, definitions, directory):
    """Save VM proof without inventing not-yet-reobserved external configuration."""
    result = start_receipt(previous, before, definitions)
    created = _created_receipts(previous, before, applied, created_names, definitions, directory)
    result.update({"created_vms": created, "referenced_vms": references(applied, definitions, created)})
    return result


def make_receipt(previous, before, applied, created_names, definitions, directory, hook):
    validate_creation_baseline(before, definitions)
    require(before["provider_uuid"] == applied["provider_uuid"], "Windows provider changed during deployment")
    if previous:
        require(previous.get("provider_uuid") == before["provider_uuid"], "Windows provider differs from prior provenance")
    require(before["aap_name"] == applied["aap_name"], "Windows AAP target changed")
    mac = applied["isolated_mac"].lower()
    require(before["isolated_mac"].lower() == mac, "Windows isolated MAC changed")
    require(before["connection_name"] == applied["connection_name"], "Windows isolated profile name changed")
    for side in ["aap_live", "aap_config"]:
        current = nic(applied, side, mac)
        require(current and current["network"] == applied["network"]["name"],
                "The applied AAP isolated NIC is missing or on a different network")
    original = effect(previous)["before"] if previous else before
    created = _created_receipts(previous, before, applied, created_names, definitions, directory)
    hooks = {phase: copy.deepcopy(hook) for phase in
             ["preflight", "before_retire", "after_retire", "verify"]}
    return {"schema_version": 1, "complete": True, "effects_complete": True,
            "provider_uuid": applied["provider_uuid"],
            "referenced_vms": references(applied, definitions, created),
            "created_vms": created,
            "external_effects": [{"kind": "windows_infrastructure",
                "identity": {"aap_name": applied["aap_name"],
                             "aap_uuid": applied["aap_live"]["uuid"], "mac": mac,
                             "network": applied["network"]["name"], "connection_name": applied["connection_name"]},
                "before": copy.deepcopy(original), "applied": copy.deepcopy(applied)}],
            "hooks": hooks}


def plan(receipt, current, phase, consumers):
    require(receipt.get("complete") is True and receipt.get("effects_complete") is True,
            "Windows removal requires a complete deployment receipt")
    require(receipt.get("provider_uuid") == current["provider_uuid"], "Windows removal provider identity changed")
    record = effect(receipt)
    before, applied, identity = record["before"], record["applied"], record["identity"]
    mac = identity["mac"]
    require(current["aap_name"] == identity["aap_name"] and
            current["aap_live"]["uuid"] == identity["aap_uuid"], "AAP domain UUID changed")
    require(current["network"]["name"] == identity["network"], "Isolated network identity changed")
    require(current["connection_name"] == identity["connection_name"]
            and current["isolated_mac"].lower() == mac, "Current CaC no longer names the recorded isolated profile/NIC")
    require(profile_equal(current["profile"], applied["profile"]) or
            profile_equal(current["profile"], before["profile"]),
            "The isolated NetworkManager profile changed after deployment")
    for side in ["aap_live", "aap_config"]:
        require(nic(current, side, mac) in [nic(applied, side, mac), nic(before, side, mac)],
                "The isolated AAP NIC changed after deployment")
    detach = [side for side in ["aap_live", "aap_config"]
              if nic(before, side, mac) is None and nic(current, side, mac) is not None]
    owned_names = [item["name"] for item in receipt.get("created_vms", [])]
    for guest in receipt.get("created_vms", []):
        observed = current["guests"].get(guest["name"])
        require((observed is not None and observed["uuid"] == guest["uuid"])
                or (observed is None and guest["name"] not in consumers),
                "A recorded Windows guest name now has a replacement UUID")
    aap_other_nics = any(item["network"] == identity["network"] and item["mac"] != mac
                        for side in ["aap_live", "aap_config"] for item in current[side]["interfaces"])
    aap_will_release = (not aap_other_nics and nic(before, "aap_config", mac) is None
                        and nic(before, "aap_live", mac) is None)
    remaining = [name for name in consumers if name not in owned_names
                 and not (name == identity["aap_name"] and aap_will_release)]
    previous_network, now = before["network"], current["network"]
    if now.get("exists"):
        require(all(now[key]["structure"] == applied["network"][key]["structure"]
                    for key in ["parsed", "live_parsed"]),
                "Isolated network definition changed after deployment")
    else:
        require(not previous_network.get("exists"), "A pre-existing isolated network disappeared")
    flags_changed = any(previous_network.get(key, False) != applied["network"].get(key, False)
                        for key in ["active", "autostart"])
    require(not remaining or (previous_network.get("exists") and not flags_changed),
            "Retained guests still consume an isolated network that removal would change")
    for parsed_key in ["parsed", "live_parsed"]:
        if now.get("exists") and previous_network.get("exists"):
            baseline_rows = previous_network[parsed_key]["hosts"]
            require(all(row in now[parsed_key]["hosts"] for row in baseline_rows),
                    "A pre-existing DHCP reservation disappeared or changed")
        if phase in ["after_retire", "verify"] and now.get("exists"):
            owned_macs = [item["mac"].lower() for guest in receipt.get("created_vms", [])
                          for item in guest["nics"] if item["network"] == identity["network"]]
            if previous_network.get("exists"):
                require(not any(dict(row).get("mac", "").lower() in owned_macs
                                for row in now[parsed_key]["hosts"]),
                        "Deployment-created DHCP entries remain on the isolated network")
            else:
                require(not now[parsed_key]["hosts"], "Unrecorded DHCP entries remain on the isolated network")
    if phase == "verify":
        require(selected_equal(current, before, mac), "AAP isolated NIC/profile restoration is incomplete")
        require(now.get("exists") == previous_network.get("exists"),
                "Isolated network restoration is incomplete")
        if previous_network.get("exists"):
            require(all(now.get(key) == previous_network.get(key)
                        for key in ["name", "active", "autostart"])
                    and all(now[key]["structure"] == previous_network[key]["structure"]
                            for key in ["parsed", "live_parsed"]),
                    "Isolated network restoration is incomplete")
    return {"detach": detach, "restore_profile": not profile_equal(current["profile"], before["profile"]),
            "profile_before": before["profile"], "profile_applied": applied["profile"],
            "network_before": previous_network, "network_current": now,
            "network_remove": not previous_network.get("exists") and now.get("exists", False),
            "network_name": identity["network"], "mac": mac, "aap_name": identity["aap_name"]}


class FilterModule:
    def filters(self):
        return {"windows_infra_normalize": normalize,
                "windows_infra_start_receipt": start_receipt,
                "windows_infra_partial_receipt": partial_receipt,
                "windows_infra_network_consumers": consumers,
                "windows_infra_validate_reapply": validate_reapply,
                "windows_infra_make_receipt": make_receipt,
                "windows_infra_removal_plan": plan}
