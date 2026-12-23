# Disconnected Windows patching with AAP

This demo shows how Ansible Automation Platform (AAP) patches Windows servers
in a network without Internet access. The connected side fetches Microsoft
updates and application packages and exports them. The isolated side pulls
the export in and installs from there only. Windows updates go through WSUS.
Applications go through a Chocolatey feed in Sonatype Nexus. Cold VM
snapshots after each stage let a presenter start the demo at any stage.

This repository holds only execution code (playbooks) and a browser
walkthrough. Every environment value (addresses, MACs, names, versions,
checksums) and every secret lives in the private repository
`disconnected-windows-patching-secrets`. The Active Directory part is its own
use case, `kvegh/AAP-ActiveDirectory` (2026-11-23). The old 1.x code and the
old AD code stay in the Git history (`archive/` at commit `3b60eaa`).

## Status

Current source version: **2.14.1** (authoritative [`VERSION`](VERSION)),
published on `main`. The last complete live run used **2.4.0**
(December 8–9: fresh deploy and all eight stages with snapshots). Versions
2.5.0 to 2.14.1 are not applied to any AAP and not live-tested, so nothing
since 2.8.0 (`autodeploy_no_log`, AutoDeploy VM jobs, isolated network job
templates, proof checks, `community.libvirt.virt`, rerun-safe activation NIC) has run live. Open work,
gaps and next steps are in [TODO.md](TODO.md). The history of all changes
and their test evidence is in the
[decision history](design_decisions_history.md). Before a new live run,
confirm the exact current AAP, hypervisor and VMs, and keep unrelated VMs,
networks, base images and the orchestrating AAP unchanged.

## Topology

```
  Internet
     |
  management network (libvirt NAT, "internal")
     |-- AAP VM (first NIC)
     |-- repo-ext   external repository: WSUS + Nexus, syncs from Microsoft
     |              and the Chocolatey community feed
     |-- repo-int   (second NIC, see shortcut 2)
     |
  isolated network (libvirt, no forwarding, no DNS)
     |-- AAP VM (second NIC, see shortcut 1)
     |-- repo-int   internal repository: WSUS + Nexus, import only
     |-- win2022-managed   Windows Server 2022
     |-- win2025-managed   Windows Server 2025
```

All four Windows VMs run on one KVM hypervisor. libvirt DHCP host entries give
every NIC its fixed address; Windows needs no IP configuration. The entries
come from this use case's VM list (private configuration) and are written by
AutoDeploy's shared `windows_vm` role when it creates a VM; on the management
network this use case uses .20-.29 (AutoDeploy address plan).

## Documented shortcuts

This is a functional demo, not a security reference. Two shortcuts differ from
a real disconnected site:

1. **AAP has a NIC in the isolated network.** The AAP VM gets a second NIC with
   a static address in the isolated network and manages the internal hosts
   directly ("a bit cheating"). A real site would run an AAP execution node
   inside the isolated network (see `TODO.md`).
2. **repo-int is dual-homed.** Its second NIC sits in the management network
   (DHCP, with a default gateway, so technically Internet-capable) instead of
   a DMZ behind a firewall. repo-int only pulls the export from repo-ext and
   never synchronizes from Microsoft; the managed servers stay in the
   isolated network without any route out. A router or firewall would not
   change the package transfer shown here.

## Stages and snapshots

The workflow runs the stages in order. After each stage all four VMs are shut
down and get a cold, disk-only snapshot with the same name; a demo starts by
reverting to one of them. Every snapshot is cold; there is no run without
snapshots. In front of each snapshot node the workflow runs AutoDeploy's
generic **Shutdown VMs** (`vm_names` set to the four VMs: guest shutdown
over WinRM, then ACPI, then power off). The snapshot
playbook itself shuts nothing down: a VM still running fails the run before
any snapshot is taken ("Shut the VMs down first with the job template
Shutdown VMs."). The standalone job template **Disconnected
Windows - Snapshot VMs** with `create` needs the same shutdown first.
A VM whose libvirt snapshot list already has the stage is skipped (its NVRAM
is not copied again), so create is rerunnable, also after a revert: the
revert deletes the overlay file the VM ran on, the snapshot itself stays.

| Stage | Work | Playbooks | Snapshot |
|---|---|---|---|
| 1 | Isolated network and AAP NIC; four VMs (AutoDeploy "Deploy defined VMs"); evaluation rearm, OS check, host names and KB record (AutoDeploy "Configure Windows OS") | `isolated-network-setup.yml` | `stage-1-OS-install` |
| 2 | Update policy (WSUS prerequirements), evaluation activation (temporary NIC), repository setup (features, Chocolatey CLI, one reboot, WSUS, Nexus, client sources) | `wsus-prerequirements.yml`, `activation-nic.yml`, `windows-activate.yml`, `repositories-setup.yml` | `stage-2-basics-repos` |
| 3 | repo-ext: WSUS sync, download of the patch month, metadata export; community packages into the external feed, export archive | `wsus-external-fill.yml`, `applications-external-fill.yml` | `stage-3-external-repo-fill` |
| 4 | repo-int pulls and imports the WSUS export and the package archive | `wsus-internal-import.yml`, `applications-internal-import.yml` | `stage-4-internal-repo-import` |
| 5 | repo-int approves only the patch month; proof report `before-patching` | `patch-level-cutoff.yml`, `proof-report.yml` | `stage-5-patch-level-cutoff-set` |
| 6 | Managed servers install the approved updates; proof `os-patched` | `windows-patch.yml`, `proof-report.yml` | `stage-6-OS-patched` |
| 7 | Baseline application versions; proof `apps-baseline` | `applications-deploy.yml` (`app_track: baseline`), `proof-report.yml` | `stage-7-apps-baseline` |
| 8 | Upgrade to the newer versions; proof `apps-upgraded` | `applications-deploy.yml` (`app_track: upgrade`), `proof-report.yml` | `stage-8-apps-upgraded` |

The patch month is fixed in the configuration (for example `2026-04`): stage 3
downloads only that month and the updates it requires, stage 5 approves only
that month.

The evaluation licenses are activated once, in stage 2, so reverted snapshots
keep running (an unactivated evaluation shuts down after 10 days). The
managed servers get a live-only NIC on the management network for the
activation; it is detached right after.

Applications are the public Chocolatey community packages as published
(7-Zip and Git, two pinned versions each, plus their dependency), checked
against pinned SHA512 values, uploaded to repo-ext's feed, exported as one
archive, pulled by repo-int and imported into its feed. The managed servers
install from repo-int only. Both Nexus servers allow anonymous read; writing needs
the admin login.

## Using the demo

In AAP (all objects come from the -secrets repository):

1. Run **Disconnected Windows - switch patching stage** with the stage to start from,
   for example `stage-5-patch-level-cutoff-set`.
2. Run the job templates of the following stages by hand, or show their
   earlier job output.
3. Run **Disconnected Windows - Proof Report** (any `proof_stage` text) to show
   the history; on a managed server the desktop shortcut "Patch and
   application proof" shows the same file in colour.

**Disconnected Windows - switch patching stage** runs `playbooks/windows-vm-snapshot.yml`
with `snapshot_action: revert` (fixed in the job template) and the survey's
`snapshot_stage`: power off all four VMs, revert them to the stage snapshot,
restore the UEFI VM's NVRAM copy, start, wait for WinRM. It never creates a
snapshot. libvirt (9.9 or newer) reverts an external snapshot by putting a
new, empty overlay on the image that was read-only at the snapshot, and
deletes the overlay the VM ran on until then (if no later snapshot builds on
it); the snapshot images stay unchanged, so every revert starts from the
same state.

A stage snapshot holds the state after that stage:

| Snapshot | State of the VMs | Next live step (job templates) |
|---|---|---|
| `stage-1-OS-install` | Cloned Windows VMs (Deploy defined VMs), rearmed, with host names (Configure Windows OS); isolated network, AAP NIC | WSUS prerequirements, Activation NIC (attach), Activate Windows, Activation NIC (detach), Setup Repositories |
| `stage-2-basics-repos` | Host names, update policy, activated; WSUS, Nexus and Chocolatey set up, clients pointed at repo-int; repositories empty | Fill External WSUS, Fill External Applications |
| `stage-3-external-repo-fill` | repo-ext holds the patch month and the packages, both exported | Import Internal WSUS, Import Internal Applications |
| `stage-4-internal-repo-import` | repo-int holds the imported WSUS content and packages; nothing approved | Set Patch Level, Proof Report (`before-patching`) |
| `stage-5-patch-level-cutoff-set` | repo-int approves only the patch month; proof `before-patching` | Patch Managed Windows, Proof Report (`os-patched`) |
| `stage-6-OS-patched` | Managed servers on the patch month's CU; proof `os-patched` | Deploy Baseline Applications, Proof Report (`apps-baseline`) |
| `stage-7-apps-baseline` | Baseline 7-Zip and Git installed; proof `apps-baseline` | Upgrade Applications, Proof Report (`apps-upgraded`) |
| `stage-8-apps-upgraded` | Newer 7-Zip and Git installed; proof `apps-upgraded` | none (end state; Proof Report shows the full history) |

The proof report appends one line per run to
`C:\ProgramData\WindowsDemoProof\proof-log.csv` on each managed server: UTC
time, host, stage, OS build (`CurrentBuild.UBR`), installed cumulative update
(KB, from the installed `Package_for_RollupFix` servicing package; the Windows
Update history stays empty on Server 2022), installed version of each
application. Because the file is on the
VM disk, a reverted snapshot shows exactly the history up to its stage.

### Switching between this demo and the AD demo

The hypervisor (62 GiB RAM) cannot run this demo's four Windows VMs and the
AAP Active Directory demo's domain controller at once. Two workflows switch
between them (user decision 2026-12-12):

- **Disconnected Windows - switch demo to AD-AAP**: "Shutdown VMs"
  (`vm_names` set to this demo's four VMs), then the job template
  "Disconnected Windows - start AD-AAP VMs" (`demo: ad`);
- **Disconnected Windows - switch demo to Windows Patching**: "Shutdown VMs"
  (`vm_names` set to the AD demo VM), then "Disconnected Windows - start
  Windows Patching VMs" (`demo: patching`), which also waits for WinRM.

The shutdown is AutoDeploy's generic, escalating one (from inside the guest
over WinRM, then ACPI, then power off, at most one minute per step). Its job
template comes from AutoDeploy's base content on every AAP. It takes
`vm_names`: exact AutoDeploy inventory host names, separated by commas. The
AD direction needs the AD demo VM as an AutoDeploy inventory VM. The start job
(`playbooks/demo-switch.yml`) runs only after a successful shutdown. The VMs
start with their last state: plain start, never a snapshot revert or a
recreation. Running VMs are skipped; a VM that is not defined on the
hypervisor fails the run. The AAP running this use case stays on. The AD demo
VM names to start are the inventory variable `demo_switch_ad_vms` of the
-secrets repository.

### Shutting down and retiring VMs

The use case has no shutdown or destroy job templates of its own (removed in
2.5.4 / private 1.9.0). AutoDeploy's base content provides "Shutdown VMs"
(guest shutdown over WinRM or SSH, then ACPI, then power off) and "Retire
VMs" (power off, remove disks, NVRAM, stage snapshot files `<name>-*` and
DHCP entries). Both take `vm_names`, the exact AutoDeploy inventory host
names of the VMs, separated by commas.

`demo-with-aap/` is a browser walkthrough of the stages
([published page](https://kvegh.github.io/disconnected-windows-patching/demo-with-aap/)).

## Deployment

### Prerequisites

- One instance per hypervisor: several AAPs may run on the hypervisor (for
  example for AD or other tests), but only one of them deploys and runs this
  use case at a time. VM names, the isolated network and the AAP VM's second
  NIC are fixed (user decision 2026-11-23).
- KVM hypervisor with libvirt 9.9 or newer (revert of external snapshots),
  the management network, the base images of Windows Server 2022 (BIOS) and
  2025 (UEFI), downloaded and checked by the hypervisor build.
- Base images with the local Administrator password
  `vaulted_windows_base_image_admin_password` of the AutoDeploy vault and
  WinRM over HTTPS (port 5986, self-signed certificate) allowed from the AAP
  VM's addresses in both networks (manual image preparation).
- An AAP deployed by AutoDeploy, with the use case deployer.

### Runtime baseline

- AAP 2.7, as AutoDeploy installs it.
- All job templates use the execution environment (EE) `ee-proj-aap-cac`
  2.0.0. AutoDeploy Base owns it. The AutoDeploy private CaC pins the image
  by digest; AutoDeploy loads the image from a stored tar archive into the
  target AAP's automation hub.
- The EE contains ansible-core 2.20.10 (AutoDeploy decision history).
- Collections are pinned in
  [`collections/requirements.yml`](collections/requirements.yml). The AAP
  project sync installs them through the target AAP's private automation hub.
- WinRM needs the Python package `pywinrm` in the EE.

Gaps: nobody has verified that `pywinrm` is in the EE. No EE build
definition exists in this repository, the private repository or the
AutoDeploy repositories that were checked.

### Infra: isolated network and VMs

Two parts, in this order:

1. **Disconnected Windows - Setup Isolated Network**
   (`playbooks/isolated-network-setup.yml`, survey `windows_aap_vm_name`,
   the libvirt name of the AAP VM that runs this use case): on the
   hypervisor the isolated libvirt network (`community.libvirt.virt_net`;
   no forwarding, no DNS, DHCP range), on the AAP VM a static
   NetworkManager profile (`redhat.rhel_system_roles.network`), then the
   AAP VM's NIC in the isolated network (`virsh attach-interface`, live and
   persistent; community.libvirt has no interface attach). The AAP VM's
   address comes from its DHCP lease on the hypervisor. Rerun-safe.
2. **AutoDeploy "Deploy defined VMs"** (AutoDeploy base content) creates the
   four VMs from their definitions in the AutoDeploy private CaC inventory
   (`inventory/vms/`, group `windows_vms`) with the shared `windows_vm`
   role: DHCP host entries for every NIC (management and isolated network),
   a full copy of the base image to `/opt/vms/<name>.qcow2`, virt-install,
   a wait for the WinRM login, and the CMDB record. Run it on the AAP that
   got the isolated NIC: the WinRM wait reaches the isolated VMs through it.
3. **AutoDeploy "Configure Windows OS"** (AutoDeploy base content,
   `vm_names` = the four VMs) waits for WinRM, checks the Windows Server
   version of each VM's image, sets the host name and rearms the evaluation
   once (with one reboot). For win2022-managed and win2025-managed
   (`vm_track_kb: true` in the AutoDeploy inventory) it records the installed
   cumulative update (KB and release date) in their AutoDeploy CMDB records.

The paired removal is **Disconnected Windows - Remove Isolated Network**
(`playbooks/isolated-network-remove.yml`): detach the AAP VM's NIC (by
MAC), remove its profile, remove the network. It touches nothing else.

The evaluation rearm, the OS version check and the host names moved to
AutoDeploy's "Configure Windows OS" (user decision 2026-12-23; before: stage 2,
`windows-basics.yml`): each VM is rearmed once (`slmgr.vbs /rearm`, reboot),
recorded by a marker file, because the rearm count is limited (6 left on the
2022 image, 1 on the 2025 image); a 2022 clone would otherwise inherit the
base image's fixed expiry (user decision 2026-11-24). The stage-1 snapshot is
now taken after the rearm, so a revert to stage 1 keeps the rearm. After
**Patch Managed Windows**, the Deploy and test workflow runs AutoDeploy's
"Record Windows KB" for the two managed VMs, which updates their CMDB KB record.

### AAP content

The deployer's content node applies `aap-content/` of the -secrets repository:
custom credential type "Nexus admin" and the credentials, two projects, the
inventory, the job templates and three workflows. The project
**Disconnected Windows Patching** syncs this public repository (playbooks).
The private project **Disconnected Windows CaC** syncs the -secrets
repository for the inventory only: the Git inventory source **Disconnected
Windows Inventory from Git** reads its `inventory/hosts.yml` before each job.
Other AAP object changes still need a manual content apply.

The workflow **Disconnected Windows - Deploy and test** (no survey) starts
with the shutdown and the snapshot `stage-1-OS-install` of the VMs that
"Deploy defined VMs" created and ends with `stage-8-apps-upgraded`; every
snapshot node is preceded by "Shutdown VMs" (AutoDeploy base content of the
AAP). The other two workflows are the demo switches above.

All owned job templates, workflows and the inventory carry the AAP label
`windows_patching`. AutoDeploy associates the inventory label in its
post-dispatch step, because the certified inventory module has no labels
option.

**Retire VMs** (AutoDeploy base content) takes `vm_names`, the four VM names.
It removes the VMs with all their snapshots and files (`<name>.qcow2`,
`<name>-<stage>.qcow2`, `<name>-<stage>.nvram`), their DHCP entries and
their CMDB records; "Deploy defined VMs" creates them again.

**Removal from AAP:** the private README lists the owned AAP objects and the
shared objects to keep. AutoDeploy has no use-case removal from AAP yet, so
removal of the AAP objects is an open gap.

**Clean redeploy order:** Retire VMs (the four VMs) → Remove
Isolated Network → Setup Isolated Network → Deploy defined VMs →
Deploy and test.

## Automated functional tests

The end-to-end test is the workflow itself, run on freshly created VMs:

1. The clean redeploy order above, up to and including Deploy defined VMs.
2. Workflow **Disconnected Windows - Deploy and test**; every run leaves the
   eight cold demo snapshots.

What it verifies:

- Deploy defined VMs: every VM answers WinRM; stage 2 checks that it runs
  the configured Windows Server version.
- Stage 2: activation succeeds (license status 1); the internal WSUS and the
  internal feed answer from both managed servers.
- Stage 3/4: every update file and package is checked against its SHA1/SHA512
  during transfer; WsusUtil export/import succeed.
- Stage 5: the approved month is `Ready` on repo-int.
- Stage 6: `win_updates` ends with no update left and no reboot pending.
- Stages 7/8: Chocolatey installs exactly the pinned versions.
- Proof report (`proof-report.yml`) fails the workflow when a stage misses its
  expected level: `os-patched` needs a higher OS build and another cumulative
  update than the host's `before-patching` line; `apps-baseline` and
  `apps-upgraded` need every application at its pinned version of that track.
  The four reports in the job output show the progression.

Reverting a stage snapshot and rerunning the later job templates repeats the
demo path. Local checks without targets (configuration in `.ansible-lint` and
`.yamllint`):

```sh
ansible-galaxy collection install -r collections/requirements.yml -p <dir>
ANSIBLE_COLLECTIONS_PATH=<dir> ansible-lint --strict playbooks/*.yml playbooks/tasks/*.yml
yamllint .
ansible-playbook --syntax-check -i localhost, playbooks/<playbook>.yml
node --test demo-with-aap/tests/*.test.cjs
```

`redhat.rhel_system_roles` is only on Automation Hub; without Hub access its
`network` role is mocked by `.ansible-lint`. Last local result (2026-12-23,
2.13.0): strict `production` profile passed on 20 files, yamllint and all
syntax checks passed. Limit: ansible-lint 6.22.2 on ansible-core 2.15 (the
host has Python 3.9), not the EE's ansible-core 2.20.

## Conventions

- Playbooks: `playbooks/<object>-<action>.yml`; shared task files in
  `playbooks/tasks/`. Most playbooks back one job template. Three back two:
  `applications-deploy.yml` (Deploy Baseline Applications, Upgrade
  Applications), `demo-switch.yml` (start AD-AAP VMs, start Windows Patching
  VMs) and `windows-vm-snapshot.yml` (Snapshot VMs, switch patching stage).
  The isolated network has one playbook per job template (setup, remove).
- Variables: snake_case; configuration variables are prefixed by component
  (`windows_`, `wsus_`, `nexus_`, `chocolatey_`, `repository_`, `proof_`,
  `snapshot_`); playbook-internal variables by playbook (`fill_`, `import_`,
  `setup_`, ...).
- `no_log: "{{ autodeploy_no_log | default(false) }}"` only on tasks that
  carry or could print secrets (passwords, keys, Nexus API calls with
  credentials, vault loading); never on a play. Same switch as AutoDeploy and the AIOps
  demo. During development it stays `false`, so job output shows everything,
  including secrets (user decision 2026-12-20). For production, set
  `autodeploy_no_log: true` once as an extra variable on the job templates or
  in the private inventory, and rotate credentials used while it was off.
- Native certified modules first; inline PowerShell only where no module
  exists (WSUS server API, Windows licensing, Windows Update history, IIS MIME
  map, multipart upload from Windows), each with a comment on the gap.

## Configuration reference

Set in the -secrets repository (`inventory/hosts.yml`, read by AAP from Git);
the VM definitions are in the AutoDeploy private CaC inventory:

- Isolated network: `windows_isolated_network` (name, address, netmask,
  DHCP range), `windows_aap_isolated_nic` (profile name, MAC, address);
  host var `windows_version` (OS check).
- Windows: `windows_wait_timeout`, `windows_staging_dir`, `windows_vm_dir`,
  `windows_activation_network`, host vars `windows_activation_mac`,
  `windows_nvram_file` (group `windows_uefi`).
- WSUS: `wsus_port`, `wsus_content_dir`, `wsus_patch_month`, `wsus_products`,
  `wsus_classifications`, `wsus_languages`, `wsus_minimum_free_gb`,
  `wsus_sync_retries`, `wsus_download_retries`, `wsus_import_ready_retries`.
- Transfer: `repository_export_dir`, `repository_import_dir`,
  `repository_firewall_remote_addresses`.
- Nexus: `nexus_version`, `nexus_download_url`, `nexus_download_sha256`,
  `nexus_eula_accepted_version`, `nexus_install_dir`, `nexus_data_dir`,
  `nexus_port`, `nexus_service_name`, `nexus_feed_name`; `nexus_admin_password`
  from the "Nexus admin" credential.
- Chocolatey: `chocolatey_msi_url`, `chocolatey_msi_sha256`,
  `chocolatey_community_feed_url`, `chocolatey_source_name`,
  `chocolatey_packages` (`id`, `version`, `track` baseline | upgrade |
  dependency, `sha512`).
- Patching and proof: `windows_update_reboot_timeout`,
  `windows_update_failed_retries`, `proof_dir`.

## Agent instructions

`AGENTS.md` holds the repository's agent instructions, including the demo
mode used for live demos.
