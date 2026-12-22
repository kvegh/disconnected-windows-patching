# Disconnected Windows patching with AAP

Source version **2.8.0** (authoritative [`VERSION`](VERSION)) replaces every fixed
`no_log: true` with the shared switch `autodeploy_no_log` (default `false`, see
[Conventions](#conventions)); no play hides its output any more. Not yet
deployed or live-tested. Version 2.7.0 added deployment-only
removal receipts and exact shared VM consumer evidence, the coordinated
source delivery from 2.6.2. Implementation `1b0ac9b728fd9d61ad8e7c93fc9e415f9cd1f10a` was independently
verified on remote main; live deployment and cleanup remain unverified.

The coordinated **Remove UseCase from AAP** workflow plans first, cleans up
tracked infrastructure, removes AAP content, reverses AAP configuration, then
verifies the result. This repository supplies its infrastructure evidence and
owning reversal behavior; the private CaC and CoP path manage AAP objects/settings.
Only the last shared VM consumer may retire a proven deployment-created guest.
That guest is a volatile complete unit, including its later workload data and
snapshots. Pre-existing/reused VMs, separate workload-created resources and shared
backend/base images remain preserved. Unknown provenance or later conflicting
changes block cleanup rather than being guessed away.

Tracked infrastructure writes incomplete provider/UUID/disk/NIC/NVRAM creation
proof immediately after the shared role returns creation facts, and in an always
path on later role failure. It disables only that role's duplicate login wait;
the existing owning WinRM/OS checks still precede completeness. Ordinary callers
retain the shared role's default wait. Partial proof leaves external applied
profile state unknown until real readback and does not authorize removal.

## Shared VM consumers across AAP instances

Source verification: **23 native tests passed in 12.851s** on ansible-core
**2.20.10** / Python **3.12.15** after the immediate partial-proof correction.
Coverage includes created/reused consumer references, nil/provider mismatch
guards, failure after successful creation facts and the shared role's compatible
login-wait default and explicit skip.
The owning deploy, capture and reversal-hook `virsh` commands use
`qemu:///system`, matching native creation and provider evidence. Incomplete VM
proof is saved before later guest login/OS checks; external applied profile state
remains unknown until its actual complete readback.
These are isolated source fixtures, not a live provider/guest read or a deployed
removal test. Commits and fresh remote publication remain part of the
coordinated delivery. General shared-object versioning stays deferred.

The user approved one shared, whole-file Vault-encrypted VM consumer registry in
private AutoDeploy CaC, alongside its per-AAP records. Consumers are exact
AAP-instance/project pairs. A deployment-created VM is retired only after its
last consumer releases it; its original creation evidence remains provenance,
not per-project ownership. Reused/pre-existing VMs do not become deployment-created
when another use case references them.

This owning deployment emits the actual libvirt provider UUID from the
capabilities host UUID and the exact domain UUID for every selected created or
reused guest. Provider aliases, IP addresses, names and credential fields are not
provider identity. References do not authorize unknown guest bootstrap or replace
creation/file/NIC/NVRAM evidence. Existing mutation guards, protected inputs and
shared backend/base-image preservation remain in force.

The existing native libvirt collection does not expose host capabilities UUID;
a bounded read-only `virsh capabilities` supplies that missing observation. No
new helper, dependency, service, CMDB or credential source is selected. The
approved decision was recorded before producer changes. Publication and live
acceptance remain separate outcomes.

Ansible Automation Platform (AAP) patches Windows servers in a
network without Internet access: Microsoft updates and application packages
are fetched on the connected side, exported, pulled into the isolated side and
installed from there only. Windows updates go through WSUS, applications
through a Chocolatey feed in Sonatype Nexus.

This repository holds only execution code (playbooks). Every environment
value (addresses, MACs, names, versions, checksums) and every secret lives in
the private repository `disconnected-windows-patching-secrets`.

The old implementation (1.x) was in `archive/` until commit `3b60eaa` and stays in the Git history.

The Active Directory part moved to its own use case `kvegh/AAP-ActiveDirectory`
(2026-11-23); the old AD code is in the Git history (`archive/` at `3b60eaa`).

## AAP use-case label (2.6.2 / private 1.11.2)

The canonical AAP label is `windows_patching` on all active owned job templates,
workflow templates and the use-case inventory. This supersedes both
`disconnected_windows` and `webinar`; removed-template cleanup entries stay
unchanged. The private companion owns the definitions. Template labels use the
existing CoP roles; inventory `labels` metadata is associated through AutoDeploy's
maintained post-dispatch step because the certified inventory module does not
expose that relationship. No new template, schedule or workload is introduced.

The earlier 2.6.2 label patch changed classification and documentation only. Source parsing, exact
label-set checks and preservation of other object fields are verified. The
deployment owner records actual live label readback and repeat-apply acceptance
separately; this source entry does not claim either has run.


The authorized label-only rollout is limited to the selected base-configured
test AAP. Production/main AAP is excluded. This does not deploy missing use cases or launch their workloads.

## Continuation and verified state

The preceding label/source baseline was **2.6.2**, with matching private
configuration **1.11.2**. The lifecycle source came with **2.7.0**; it does not
establish a new live application or retirement result. 2.6.1 decides in the snapshot create from libvirt's
snapshot list whether a VM already has the stage, so a create after a revert
is a no-op instead of failing (user approval 2026-12-12). 2.6.0 makes every stage snapshot cold through
AutoDeploy's generic "AutoDeploy - Shutdown VMs" and removes the quick run
without snapshots (user decisions 2026-12-12). 2.5.0 changes the demo switch to AutoDeploy's
generic shutdown (see below); 2.5.4 removes the use case's own shutdown and
destroy playbooks, replaced by AutoDeploy's generic "AutoDeploy - Shutdown
VMs" and "AutoDeploy - Retire VMs". Those historical entries do not establish
live acceptance of this 2.7.0 lifecycle source. Start with this README, the
[decision history](design_decisions_history.md) and [remaining work](TODO.md).
AutoDeploy owns the common `windows_vm` role and use-case deployer; this
project owns its guest setup, patching flow and cold stage checkpoints. Keep
both repository pairs available through the existing protected access path.
Do not duplicate the shared SSH key or Windows base-image password here.

Historical functional evidence now supersedes the December 8 pre-test note:

- November 24: the full snapshot run completed all eight stages on four VMs,
  with eight snapshots per VM and eight UEFI NVRAM copies. Targeted stage-5
  and stage-8 reverts reproduced the expected proof reports; switching demos
  preserved the snapshots and used the VMs' last state.
- December 5: a fresh infrastructure rebuild completed all eight stages.
- December 8–9: **2.4.0** through AutoDeploy's shared Windows role completed
  a fresh deploy and all eight patching stages with snapshots. The proof
  changed Server 2022 from build 20348.169 to 20348.5020 (KB5082142), Server
  2025 from 26100.1742 to 26100.32690 (KB5082063), and applications from
  absent to baseline to upgrade. See the
  [published cross-project test record](https://github.com/kvegh/aap-autodeploy-configascode/blob/0a80236f32cedaf7bcfec0ab607fc4844a411457/design_decisions_history.md).

These are recorded historical outcomes, not a December 11 live check. The
latest complete run proves shared-role provisioning and stage creation; it
does not by itself prove every revert or destroy path after the disk-name
change. Older activation jobs skipped online activation because the images
were already licensed; do not treat their success as exercising that branch.

The wider repeat-run/idempotency campaign and formal after-rewrite review
remain deferred. Successful full runs and targeted reruns do not complete
either campaign. [TODO.md](TODO.md) retains their separate resume and acceptance
conditions and the execution-node alternative, with source record IDs and
2026-12-13 necessity estimates; the old Beads database is not required to
understand that future work. Generic shutdown/retire work belongs to AutoDeploy;
the demo switch uses its shutdown since 2.5.0 (code only, not yet applied or tested),
which does not mean the wider lifecycle acceptance has passed. The execution-node alternative also stays
deferred. Continue only the next explicitly authorized scope, with exact
current target identity and preservation checks. Do not extend old destructive
scopes or version-bound legal approvals beyond their recorded limits.

Repository documentation and IaC are the continuation baseline. Existing
protected inputs remain prerequisites; repository-only fresh-agent recreation
has not been verified by this documentation review.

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
generic **AutoDeploy - Shutdown VMs** (use case `Disconnected Windows`, VMs
`all`: guest shutdown over WinRM, then ACPI, then power off). The snapshot
playbook itself shuts nothing down: a VM still running fails the run before
any snapshot is taken ("Shut the VMs down first with the job template
AutoDeploy - Shutdown VMs."). The standalone job template **Disconnected
Windows - Snapshot VMs** with `create` needs the same shutdown first.
A VM whose libvirt snapshot list already has the stage is skipped (its NVRAM
is not copied again), so create is rerunnable, also after a revert: the
revert deletes the overlay file the VM ran on, the snapshot itself stays.

| Stage | Work | Playbooks | Snapshot |
|---|---|---|---|
| 1 | Network, AAP NIC, four VMs (AutoDeploy infra node) | `aap-infra.yml` | `stage-1-OS-install` |
| 2 | Host names, update policy, evaluation activation (temporary NIC), repository setup (features, Chocolatey CLI, one reboot, WSUS, Nexus, client sources) | `windows-basics.yml`, `activation-nic.yml`, `windows-activate.yml`, `repositories-setup.yml` | `stage-2-basics-repos` |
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
| `stage-1-OS-install` | Freshly cloned Windows VMs (infra node); isolated network, AAP NIC | Configure Windows Basics, Activation NIC (attach), Activate Windows, Activation NIC (detach), Setup Repositories |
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

- **Disconnected Windows - switch demo to AD-AAP**: "AutoDeploy - Shutdown
  VMs" (use case `Disconnected Windows`, VMs `all`), then the job template
  "Disconnected Windows - start AD-AAP VMs" (`demo: ad`);
- **Disconnected Windows - switch demo to Windows Patching**: "AutoDeploy -
  Shutdown VMs" (use case `Active Directory`, VMs `all`), then "Disconnected
  Windows - start Windows Patching VMs" (`demo: patching`), which also waits
  for WinRM.

The shutdown is AutoDeploy's generic, escalating one (from inside the guest
over WinRM, then ACPI, then power off, at most one minute per step); its job
template comes from AutoDeploy's base content on every AAP and reads the VM
lists from the AutoDeploy use case catalog. The start job
(`playbooks/demo-switch.yml`) runs only after a successful shutdown. The VMs
start with their last state: plain start, never a snapshot revert or a
recreation. Running VMs are skipped; a VM that is not defined on the
hypervisor fails the run. The AAP running this use case stays on. The AD demo
VM names to start are the inventory variable `demo_switch_ad_vms` of the
-secrets repository.

### Shutting down and retiring VMs

The use case has no shutdown or destroy job templates of its own (removed in
2.5.4 / private 1.9.0). AutoDeploy's base content provides "AutoDeploy -
Shutdown VMs" (guest shutdown over WinRM or SSH, then ACPI, then power off)
and "AutoDeploy - Retire VMs" (power off, remove disks, NVRAM, stage
snapshot files `<name>-*` and DHCP entries); both read the VM list of the
use case from the AutoDeploy use case catalog.

`demo-with-aap/` is a browser walkthrough of the stages
([published page](https://kvegh.github.io/disconnected-windows-patching/demo-with-aap/)).

## Deployment-only removal integration

The approved AutoDeploy removal workflow will use this project's protected
before/applied infrastructure receipts and explicit reversal hooks. It selects
only resources created or changed by Deploy UseCase, preserves pre-existing
resources and later valid changes, and checks for retained network consumers.
The existing manual VM-retirement jobs are not complete use-case removal.
Implementation and source/runtime verification are in progress; no live cleanup
acceptance is claimed. See the latest decision-history entry.

### Windows lifecycle supporting code

`playbooks/filter_plugins/windows_lifecycle.py` only normalizes selected libvirt
XML and computes protected before/applied receipts and guarded native action
plans. CoP and certified modules do not model this cross-resource deployment
provenance; a focused pure-data helper is clearer than repeated XML/Jinja
comparisons. It has no API, filesystem or subprocess effects and uses the Python
standard library plus Ansible's error type. Native Ansible, the existing RHEL
network role and existing `virsh` interfaces perform all infrastructure actions.

`aap-infra.yml` emits `usecase_infra_receipt_file` when AutoDeploy supplies it,
retaining the earliest complete baseline from
`usecase_infra_previous_receipt_file`. An incomplete run never emits complete
reversal evidence. `playbooks/windows-infra-lifecycle.yml` supplies the explicit
`preflight`, `before_retire`, `after_retire` and read-only `verify` phases.
Preflight rejects later selected-file/NIC/network edits and retained consumers.
The before hook deactivates the exact isolated connection, detaches only newly
created AAP NIC attachments, then restores/removes the exact profile file. The
after hook runs only after bounded guest retirement and restores existing network
flags or removes a created network only when unused and without foreign DHCP rows.

Existing named NetworkManager profiles must resolve to one supported keyfile or
ifcfg file by UUID; ambiguous or uncapturable profiles stop before deployment
changes. Profile bytes, ownership and activation are guarded exactly. Partial
reversal may need explicit reconciliation rather than an unsafe blind retry.
Before any tracked infrastructure changes, capture also checks exact new disk
paths and both current and persistent DHCP reservations on every declared NIC
network. Existing disks or matching MAC/IP reservations stop the deployment
rather than letting the shared role overwrite them. Other AAP NICs and retained
guest consumers keep their network protected. Unrelated new DHCP rows on a
pre-existing unchanged network remain; baseline rows must still exist.

Tracked UEFI guests bind a new VARS file to `<existing_vm_dir>/<name>.nvram`
using the shared VM role's native `boot_opts.nvram` interface. The file must be
absent before creation and must read back as the exact regular, nonlinked file
in the actual guest XML. BIOS guests omit NVRAM ownership. Existing guests stay
preserved. This supersedes the first draft's UEFI refusal; ordinary deployments
without receipt output retain their default libvirt NVRAM selection. Native
option/guard tests establish source behavior only; live creation and retirement
remain unverified.

The tracked owner sets the compatible shared-role input
`windows_vm_wait_for_login: false` only because its next existing play already
waits for WinRM and checks the OS. Ordinary role callers retain the default
`true`. An always path captures provider/UUID/disk/NIC/NVRAM proof immediately
when successful creation facts are available, including after a later role
failure. The partial record stays incomplete and leaves the external applied
profile unknown until actual readback; it does not permit automatic reversal.
Use matching coordinated AutoDeploy source exposing this input.

Shared VM retention does not authorize removal of an isolated network still used
by another AAP or retained guest. The current owning preflight blocks that case;
the shared VM registry does not transfer external-network reversal provenance.
The existing one-Windows-instance-per-hypervisor constraint remains unchanged.

Public metadata never contains the protected receipt contents.

Run the focused offline checks with the existing Ansible Python runtime and the
matching public AutoDeploy checkout (needed by the default/skip role checks):

```sh
AUTODEPLOY_SOURCE_DIR=/path/to/aap-autodeploy-configascode \
  python3 -m unittest discover -s tests -p test_windows_lifecycle.py -v
```

Missing prerequisites produce skips, not acceptance. These checks
cover receipt provenance, JSON round trips, shared-network retention, later edits,
NIC selection, native capture expression/filter evaluation and reversal
verification. Earlier 17-test/hook-syntax evidence is superseded for the current
receipt implementation by the 23-test core-2.20.10 result above. The existing
community.libvirt 2.4.0 native interfaces remain unchanged. Full original
deployment syntax could not be repeated with its pinned Windows/RHEL role
collection set locally available; no dependencies were installed. An authorized
complete deployment/removal functional run remains required; source tests do not
establish live network or NetworkManager acceptance.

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

### Infra: `playbooks/aap-infra.yml`

The AutoDeploy use case deployer (infra node, catalog keys
`infra_repository: kvegh/disconnected-windows-patching`, `infra_ref: main`,
`infra_playbook: playbooks/aap-infra.yml`) clones this repository and the
-secrets repository and runs, from this checkout:

```
ansible-playbook --vault-id cac@/dev/stdin \
  -e usecase_target_aap=<AAP VM name> \
  -e usecase_secrets_dir=<absolute path of the -secrets checkout> \
  -e autodeploy_secrets_dir=<absolute path of the AutoDeploy private checkout> \
  playbooks/aap-infra.yml
```

The AutoDeploy private repository is the shared storage for values several
use cases need (user decision 2026-11-24, don't copy); the use case keeps no
copies. From its vault (`usecases/autodeploy/env_variables.yml`, same vault
password, path in the -secrets `aap-infra/windows-infra.yml`) come the SSH
key of the automation account
(`vaulted_controller_credentials_hypervisor_ssh_key_data`) and the
base images' local Administrator password
(`vaulted_windows_base_image_admin_password`): the infra playbook reads them
from the checkout `autodeploy_secrets_dir` (AutoDeploy v0.5.0 or later), the
AAP credentials "Disconnected Windows Hypervisor SSH" and "Disconnected
Windows Managed Hosts" reference them by name (the deployer's config and
content nodes load the AutoDeploy vault before the use case tree).

Localhost is the only inventory; the playbook loads `aap-infra/*.yml` and
`env_variables.yml` from the -secrets checkout and adds the hypervisor, the
AAP VM (through the hypervisor as jump host) and the four Windows VMs itself.
The AAP VM's address is not configured: AutoDeploy gives its AAP VMs DHCP
addresses (several AAPs can share the hypervisor), so the playbook reads it
from the VM's DHCP lease on the hypervisor (`community.libvirt.virt`,
`get_ifaddresses`) by the name `usecase_target_aap`.

The four VMs are created by the shared role `windows_vm` of AutoDeploy
(`aap-autodeploy-configascode`, `playbooks/roles/windows_vm/`; user decision
2026-12-08), called on the hypervisor with the private VM list
`windows_infra_vms`: for every VM that is not defined yet a DHCP host entry for
each NIC (management and isolated network), a full sparse copy of the base
image to `<vm_dir>/<name>.qcow2`, virt-install (q35, SATA, e1000e, VNC on
127.0.0.1, UEFI for the 2025 image, not autostarted) and a wait for the WinRM
login. The playbook creates the isolated network (DHCP range only) before the
role runs, so the role adds the isolated host entries to it. The deployer
puts AutoDeploy's `playbooks/roles` on `ANSIBLE_ROLES_PATH`; a run by hand
needs the same. The playbook is rerunnable and leaves existing networks, NICs
and VMs (including their DHCP entries) alone.

Every VM created in the run gets its evaluation rearmed (`slmgr.vbs /rearm`,
then a reboot) right after the first WinRM wait, so each fresh clone starts a
full evaluation period; a 2022 clone would otherwise inherit the base image's
fixed expiry (user decision 2026-11-24). VMs that already existed are skipped (the role's `windows_vm_created`),
because the rearm count is limited (6 left on the 2022 image, 1 on the 2025
image). The activation stays in stage 2.

It needs from the deployer's execution environment: `ansible.windows`
(WinRM connection, facts), `redhat.rhel_system_roles`
(network role), `community.libvirt` (the AAP VM's address, the `windows_vm`
role), Python `pywinrm`,
an SSH client. `collections/requirements.yml`
lists the same pins; the AAP project sync installs it for the job templates.
The recorded complete runs exercised these dependencies; the former
first-deploy qualification is historical. Check a changed runtime against the
current requirements and the verification limits above before an authorized run.

The deployer must run on the target AAP itself: the OS check at the end
reaches the isolated hosts through the AAP VM's new NIC.

### AAP content

The deployer's content node applies `aap-content/` of the -secrets repository:
custom credential type "Nexus admin" and the credentials, inventory, project
(this repository), job templates and the workflow
**Disconnected Windows - Deploy and test** (no survey). The workflow starts
with the shutdown and the snapshot `stage-1-OS-install` of the VMs the infra
node created and ends with `stage-8-apps-upgraded`; every snapshot node is
preceded by "AutoDeploy - Shutdown VMs" (AutoDeploy base content of the
AAP).

**AutoDeploy - Retire VMs** (AutoDeploy base content, use case
`Disconnected Windows`) removes the four VMs with all their snapshots and
files (`<name>.qcow2`, `<name>-<stage>.qcow2`, `<name>-<stage>.nvram`); the
infra node creates them again.

## Automated functional tests

The end-to-end test is the workflow itself, run on freshly created VMs:

1. AutoDeploy - Retire VMs (if VMs exist), then the deployer's infra node
   (`aap-infra.yml`).
2. Workflow **Disconnected Windows - Deploy and test**; every run leaves the
   eight cold demo snapshots.

What it verifies:

- aap-infra: every VM answers WinRM and runs the configured Windows Server
  version.
- Stage 2: activation succeeds (license status 1); the internal WSUS and the
  internal feed answer from both managed servers.
- Stage 3/4: every update file and package is checked against its SHA1/SHA512
  during transfer; WsusUtil export/import succeed.
- Stage 5: the approved month is `Ready` on repo-int.
- Stage 6: `win_updates` ends with no update left and no reboot pending.
- Stages 7/8: Chocolatey installs exactly the pinned versions.
- The four proof reports show the expected progression in the job output:
  OS build and newest KB change between `before-patching` and `os-patched`;
  application versions change from `-` to baseline to upgrade.

Reverting a stage snapshot and rerunning the later job templates repeats the
demo path. Local checks without targets: `ansible-playbook --syntax-check`
on every playbook, `yamllint`, and the walkthrough tests in `demo-with-aap/`.

## Conventions

- Playbooks: `playbooks/<object>-<action>.yml`, one per job template;
  shared task files in `playbooks/tasks/`.
- Variables: snake_case; configuration variables are prefixed by component
  (`windows_`, `wsus_`, `nexus_`, `chocolatey_`, `repository_`, `proof_`,
  `snapshot_`); playbook-internal variables by playbook (`fill_`, `import_`,
  `setup_`, ...).
- `no_log: "{{ autodeploy_no_log | default(false) }}"` only on tasks that
  carry or could print secrets (passwords, keys, Nexus API calls with
  credentials, vault loading, NetworkManager profile bytes and the receipts
  that hold them); never on a play. Same switch as AutoDeploy and the AIOps
  demo. During development it stays `false`, so job output shows everything,
  including secrets (user decision 2026-12-20). For production, set
  `autodeploy_no_log: true` once as an extra variable on the job templates or
  in the private inventory, and rotate credentials used while it was off.
- Native certified modules first; inline PowerShell only where no module
  exists (WSUS server API, Windows licensing, Windows Update history, IIS MIME
  map, multipart upload from Windows), each with a comment on the gap.

## Configuration reference

Set in the -secrets repository (AAP inventory variables of
`aap-content/`, infra values in `aap-infra/`):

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
