# Design decisions history

## Comment on the non-idempotent synchronization starts (2.15.1) — 2026-12-23 12:33 CET

User decision (2026-12-23, review item #15): both synchronization-start tasks in
`wsus-external-fill.yml` get a comment that they are not idempotent on purpose
(every run starts a new synchronization and reports changed) and safe to
rerun, as the workspace idempotency rule requires. Comment only, no code change.
Implementation commit: recorded in the follow-up documentation commit.

## Nexus EULA: standing approval for every version — 2026-12-23 11:21 CET

User decision (2026-12-23, in chat: "This is a demo env, I would accept it without
reading"): the user gives a standing approval of the Nexus Community Edition
EULA for every version this demo installs. The version guard
(`nexus_eula_accepted_version == nexus_version`) and the variable
`nexus_eula_accepted_version` are removed; stage 2 accepts the EULA whenever
Nexus reports it as not accepted. Supersedes the version-bound approval of
2026-11-23 for `nexus-3.98.3-01`. Alternative considered: keep the guard and
add a clear error message (review item #12).

Verification: YAML parse; ansible-lint --strict and yamllint passed. Not run:
live stage 2. Implementation commit: `be3b0f05ab4aed9ecdd491a32d534ee5dea5ce55`.

## After-patching KB record by "Record Windows KB" — 2026-12-23 09:20 CET

User decision (2026-12-23): after "Patch Managed Windows", the Deploy and test
workflow node `kb-record-after-patching` runs AutoDeploy's small shared job
"Record Windows KB" (AutoDeploy 2.8.0 / private 1.71.0) instead of rerunning
"Configure Windows OS": only the CMDB KB record is needed after patching, and
the logic exists once in AutoDeploy. Copying the CMDB code into the patch
playbook was rejected (duplicate code; AutoDeploy repository write token in
the use case).

Verification: YAML parse. Not run: live workflow. Implementation commit: `77f32c7635046e95e263e31900a7cac64b94c9d6`.

## Rearm, OS check and host names moved to AutoDeploy; WSUS prerequirements (2.14.0) — 2026-12-23 03:42 CET

User decisions (2026-12-23, through the coordinator, Beads ccng-wd-gurc):
- The evaluation rearm (with marker and reboot), the OS version check and
  the host names move to AutoDeploy's shared Base job template "Configure
  Windows OS", which runs at deployment for all four VMs and again for the
  two managed VMs after patching. It also records their installed KB and its
  release date in the AutoDeploy CMDB.
- The Windows Update policy part stays here. `windows-basics.yml` is
  renamed `wsus-prerequirements.yml` (job template "Disconnected Windows -
  WSUS prerequirements" in the private repository); walkthrough step links
  updated.

Effect: the stage-1 snapshot is now taken after the rearm and the host
names, so a revert to stage 1 keeps the rearm.

Verification: ansible-lint `--offline --strict` passed on
`wsus-prerequirements.yml`; yamllint passed; `node --test
demo-with-aap/tests/*.test.cjs`: 13 of 13 passed. Not run live.

Implementation commit: 7060af3.

## Rerun-safe activation NIC; strict lint configuration (2.13.0) — 2026-12-23 03:11 CET

User decisions (2026-12-23, review items #19 and #30):
- #19: `activation-nic.yml` reads the live NICs first and attaches only a
  missing activation NIC. Reason (user): restarting an interrupted deployment
  must not fail on a NIC that is still attached.
- #30: `.ansible-lint` (profile `production`, strict) and `.yamllint` (project
  style) added; README gives the commands and the last result. The user
  approved installing ansible-lint and yamllint with pip on the development VM
  only (local virtual environment). Agent choices: ansible-lint 6.22.2, the
  newest version for the host's Python 3.9; `redhat.rhel_system_roles.network`
  mocked because the collection is Hub-only.

Verification: strict lint passed (20 files), yamllint passed, syntax check of
every playbook passed, walkthrough tests not affected. Limit: ansible-core 2.15
in the lint environment, not 2.20. Implementation commit: `be0c8e09e290a42fec3029305763a1daf11f8353`.

## README restructure, runtime baseline, stale statements (2.12.0) — 2026-12-23 03:05 CET

User decisions (2026-12-23, review items #25, #26, #28, #29; documentation
only, no playbook change):
- #28: the README starts with the purpose, then topology, stages, using the
  demo, deployment, tests, conventions, configuration reference and agent
  instructions. The long version paragraph and the sections "AAP use-case
  label (2.6.2 ...)" and "Continuation and verified state" are replaced by one
  short "Status" paragraph. Their content is already in this history (label
  entry 2026-12-13, continuation entry 2026-12-11, version entries) or in
  TODO.md. Reason: readers must see what the demo does first.
- #25: new "Runtime baseline" section: AAP 2.7, EE `ee-proj-aap-cac` 2.0.0
  owned by AutoDeploy Base (digest pin, stored tar), ansible-core 2.20.10,
  pinned collections through the private automation hub, `pywinrm` needed.
  Gaps stated: `pywinrm` in the EE not verified; no EE build definition found.
- #26: one short pointer to the private owned-object and removal list; the
  AAP object removal gap is stated (AutoDeploy has no use-case removal, user
  direction 2026-12-17).
- #29: stale statements fixed: three playbooks back two job templates each;
  the AAP content section names the private project "Disconnected Windows
  CaC" and the Git inventory source; "Shutdown VMs" and "Retire VMs" take
  `vm_names` instead of a use case catalog entry.

Agent choices: Status sits directly after the purpose; the label note moved
into "AAP content"; TODO.md gets three short entries (apply/test 2.7.0 to
2.12.0, runtime gaps, AAP object removal). Status states the last live run
(2.4.0) rather than only "nothing since 2.8.0", because 2.5.0 to 2.7.0 are
also untested.

Verification: `node --test demo-with-aap/tests/*.test.cjs` 13/13 pass. Not
run: live jobs (none needed). Matching private 1.13.0.
Implementation commit: `2a0b4834b222ff145328216991a6997fa5b6f2e4`.

## VM start/stop with community.libvirt.virt (2.11.1) — 2026-12-23 03:01 CET

User decision (2026-12-23, review item #20): `demo-switch.yml` and
`windows-vm-snapshot.yml` start, power off and list VMs with
`community.libvirt.virt` (already pinned at 2.4.0) instead of `virsh`
commands with hand-made state checks. Content order: certified (none for
libvirt) → community collection → command. The demo switch needs one task
instead of three; a VM that is not defined fails with libvirt's message.
Snapshot create/list/revert keep `virsh`: the collection has no snapshot
module.

Verification: YAML parse. Not run: syntax check (collection not installed
locally), live jobs. Implementation commit: `cf20fe58ebe9d8d6486a8697798ca1adbee9e7d7`.

## Proof report checks results; stage 3 guards (2.11.0) — 2026-12-23 03:01 CET

User decisions (2026-12-23, review items #18, #13, #14):
- #18: `proof-report.yml` ends with an assert. `os-patched` needs a higher OS
  build and another cumulative update than the host's last `before-patching`
  line in the proof log; `apps-baseline`/`apps-upgraded` need every
  application of that track at its pinned version. Reason: the workflow is the
  documented end-to-end test, but it only printed results, so a failed patch
  still ended successful. `before-patching` only records the starting point.
- #13: stage 3 stops when a configured WSUS classification is not found, like
  the existing product check. Reason: a typo was silently ignored and the run
  failed later with a misleading message.
- #14: both synchronization starts record the last start time first and fail
  when, after the 2-minute start wait, no synchronization runs and the start
  time is unchanged. Reason: the wait task could accept an older result.

Verification: YAML parse; the assert expression tested locally with six cases
(baseline, patched, unpatched, baseline apps complete/incomplete, upgraded
apps) on ansible-core 2.14.18, all as expected. Not run: PowerShell on WSUS,
live workflow. Implementation commit: `ec7d1686004dfcc173105644a3822d228ea003e1`.

## Current AutoDeploy job template names in comments and docs (2.10.2) — 2026-12-23 02:48 CET

Documentation and comments only (README, TODO, demo-switch and snapshot playbook comments): "Shutdown VMs", "Retire VMs" and "Deploy defined VMs" instead of the old "AutoDeploy - …" names; matching private 1.12.1 workflow fix.

Reason: the workflows called "AutoDeploy - Shutdown VMs" with the old variables `usecase_name`/`usecase_vm_names`. Current AutoDeploy names its job templates "Shutdown VMs", "Retire VMs" and "Deploy defined VMs" and expects `vm_names` as comma-separated inventory host names. The test would have failed at the first shutdown node.

Verification: YAML parse of all CaC files. Not run: live workflow. Implementation commit: `2caba534b703fe660e68dc006ba0ab7a40eddc65`.

## WSUS configuration saved only on a real change (2.10.1) — 2026-12-23 02:42 CET

User decision (2026-12-23, review item #11): the WSUS configuration task in
`repositories-setup.yml` reads the current values first and calls `Save()`
(configuration and subscription) and reports `changed` only when a value
differs, like the IIS MIME task above it. Reason: every run reported changed
and rewrote the WSUS database, so repeat-run checks could not pass. No change
to the configured values.

Verification: YAML parse. Not run: PowerShell on a WSUS server, live repeat
run. Implementation commit: `db80e6d5a25c3d91cb9ee623758e69fee00bc870`.

## VMs from AutoDeploy, isolated network job templates (2.10.0) — 2026-12-23 02:40 CET

User decisions (2026-12-23, code review, steps 2 and 3 of the clean-redeploy
plan): the four VMs move to AutoDeploy's generic base Windows VM deployment
("Deploy defined VMs" / "Retire VMs", definitions in the AutoDeploy private
CaC inventory); the isolated network gets separate setup and remove job
templates instead of a workflow node. Reason: current AutoDeploy no longer
runs the nested infra playbook, and the goal is a clean redeploy.

Change: new `playbooks/isolated-network-setup.yml` and
`playbooks/isolated-network-remove.yml` with `playbooks/tasks/aap-vm-add.yml`
(the AAP VM's lease address); the network now uses
`community.libvirt.virt_net` (state present/active, autostart; removal
absent) instead of four `virsh` commands; NIC attach/detach stays `virsh`
because community.libvirt has no interface attach. Removal order: detach the
NIC, remove its profile (network role, `persistent_state: absent`), remove
the network. `aap-infra.yml` and `tasks/windows-infra-context.yml` removed:
no vault loading, temporary SSH key or VM creation here any more. The
evaluation rearm and OS check moved to `windows-basics.yml`.

Agent choices: rearm once per VM guarded by a marker file (replaces "only VMs
created in this run"); the AAP VM name is a survey answer
(`windows_aap_vm_name`); removal detaches the device before removing the
profile, so NetworkManager does not create its own DHCP profile. Companion
changes: Windows CaC 1.12.0 `00e96e8`, AutoDeploy CaC 1.67.0 `26df477`.

Verification: YAML parse; walkthrough tests passed; `virt_net` 2.4.0 state
behavior read from the module source. Not run: syntax check of the new
playbooks (collections not installed locally), lint, any job.
Implementation commit: `6fc1d76c575c9c4763c0d9a8ecf06867518384d7`.

## Receipt engine removed (2.9.0) — 2026-12-23 02:23 CET

User decision (2026-12-23, during the code review, step 1 of the clean-redeploy
plan): delete the deployment receipts and the exact-restore removal hooks
added in 2.7.0. Reasons: current AutoDeploy (2.6.0) no longer reads receipts
or calls owning hooks (removed there 2026-12-15); the project goal is a clean
redeploy of the Windows platform and demo, not an exact restore of earlier
state; the code was about half of the repository. AutoDeploy's generic
"Retire VMs" removes each VM with its snapshots, NVRAM, disk, DHCP entry and
CMDB entry. Alternative considered: keep the engine and only refactor it for
readability (rated 6, only if kept). The stage snapshots
(`windows-vm-snapshot.yml`) are unrelated and unchanged.

Change: removed `windows-infra-lifecycle.yml`, the filter plugin
`windows_lifecycle.py`, its unit test and three task files (hypervisor and
profile capture, partial receipt); `aap-infra.yml` lost its six capture and
receipt plays, the tracked VM specification steps and the receipt block around
the shared `windows_vm` role, which now runs with its default login wait.
About 1,580 lines removed. Supersedes the 2.7.0 receipt entries below.

Pending (not approved yet): steps 2–5 of the plan — Windows VMs in the
AutoDeploy CaC inventory with its generic VM jobs, the isolated network as
setup/remove job templates, and a full redeploy test.

Verification: YAML parse of `aap-infra.yml`; no remaining references to the
removed files; walkthrough tests (`node --test demo-with-aap/tests`) passed.
Not run: syntax check (pinned collections not installed locally), lint, live
redeploy. Implementation commit: `d543288dd9598e5c6348f80216792dbef8dbcfd7`.

## Logging switch `autodeploy_no_log` instead of fixed `no_log: true` (2.8.0) — 2026-12-22 23:52 CET

User decision (2026-12-22, during the code review): remove every play-level
`no_log: true` and use one project switch, managed at job-template level, with
default `false`. The user pointed to the existing practice of AutoDeploy and the
AIOps demo; both use `no_log: "{{ autodeploy_no_log | default(false) }}"`
only on secret-handling tasks, and AutoDeploy maps
`aap_configuration_secure_logging` to the same switch. Production sets
`autodeploy_no_log: true` once as a job-template extra variable or in the
private inventory.

Change: 21 play-level values in `aap-infra.yml` and
`windows-infra-lifecycle.yml` removed; all task-level values now use the
switch. Agent choice: the switch also marks the tasks that read, hold or write
NetworkManager profile bytes (capture, receipts, restore), because those were
only hidden by the removed play-level values; the VM specification loop lost its
`no_log` because it holds no secrets. Same variable name as the other projects,
so one setting controls all; no job template sets it now (default applies).
Supersedes the 2026-11-23 convention "`no_log: true` only on tasks that carry or
could print secrets" (value changes, scope stays).

Side effect: the receipt pins the SHA-256 of `windows-infra-lifecycle.yml`;
receipts written by an earlier version do not match this file. No live 2.7.0
deployment receipt is recorded, so no known receipt is affected.

Verification: YAML parse of all playbooks; check that every `no_log` sits on a
task, not a play; 23 lifecycle unit tests passed (1 skipped) on local
ansible-core 2.14.18. Not run: syntax check of the changed playbooks (pinned
collections not installed locally), ansible-lint, live AAP run.
Implementation commit: `7df2c97b6a32c48adacefc6781f2fe395d5a5447`.

## Keep transferred TODOs concise — 2026-12-13 14:42 CET

The user requested high-level summaries instead of detailed tracker transfers.
Shorten the added backlog entries to goals, essential constraints and finish
checks. Existing deferrals, access boundaries and acceptance gaps remain.
Documentation only; source version and deployed behavior are unchanged.

Implementation `a5ee75cc9f9da44654bed242dd495dfa36972a6f` matched fresh SSH
remote main; publication receipt recorded 2026-12-13 14:43:13 CET.

## Publish deferred-work documentation — 2026-12-13 14:33:10 CET

Documentation commit `c77f5c85e037d733a2e786f1b5a510734d0ebc05` clarifies the
existing TODO, README and decision history for the execution-node alternative
and two deferred review campaigns. An ordinary SSH push was followed by an
independent fresh remote lookup: `main` matched that exact commit at the timestamp
above. Source remains 2.7.0. No topology change, live campaign or formal review
was performed by this documentation delivery.

## Preserve deferred work in repository TODOs — 2026-12-13 CET

The user requested review of unfinished Beads records, transfer of deferred work
into each owning project's TODOs, and closure only after that transfer. The exact
user decision time is unavailable. Clarify the existing execution-node entry
(`bead-wd-0gnz.45.2`, agent necessity estimate 6/10) and distinguish this project's
deferred broad repeat-run review (`bead-wd-0gnz.58`, 8/10) from formal after-rewrite
review (`bead-wd-0gnz.60`, 8/10). These are estimates, not new user priorities.

Record resume conditions and acceptance in the existing TODO rather than rely
on the old tracker or create duplicate tasks. Preserve current network shortcuts,
target boundaries, per-run approvals and the distinction between historical tests
and future acceptance. This documentation transfer changes no source version,
topology, runtime or permission and claims no new test or formal-review result.

## Publish lifecycle source 2.7.0 — 2026-12-13 13:06:40 CET

Implementation commit `1b0ac9b728fd9d61ad8e7c93fc9e415f9cd1f10a` contains deployment-only VM receipt/shared-consumer
source, meaningful fixture checks, documentation and version metadata. SSH push
was followed by a fresh remote main lookup matching that exact commit. This
supersedes earlier pending publication status. Scoped source verification and
current safety holds remain documented; live combined deployment/removal, full
pinned deployment syntax and formal review acceptance remain unverified.


## 2.7.0 — Lifecycle source delivery metadata — 2026-12-13 13:03:43 CET

Prepare the minor feature version from 2.6.2 to 2.7.0 for the user-authorized
removal/shared-consumer implementation. VERSION remains the authoritative numeric
version. This entry records final source behavior and verification; the earlier
before-code decisions are preserved below.

Add native deployment-only infrastructure receipts and guarded network/NIC/
profile reversal hooks. Preserve exact provider/domain identity and shared VM
references. The compatible shared AutoDeploy windows_vm_wait_for_login input
defaults true; this tracked owner skips only the duplicate inner wait, persists
incomplete creation proof immediately in an always path, and retains its existing
WinRM/OS checks before completeness. External applied profile state stays unknown
until real readback. URI alignment binds deploy/capture/hooks to qemu:///system.

23 native tests passed in 12.851s on core 2.20.10 / Python 3.12.15, including
provider/reuse/nil guards, failure-after-created-facts persistence and default/
explicit-skip behavior. Two changed producer task files passed focused strict
offline production lint with 0 rule findings; mocked lint filters are covered by
actual native tests. Full pinned deployment syntax and live network/guest removal
acceptance remain unverified. Retained external-network consumers still cause a
safe preflight block; the one-instance-per-hypervisor constraint is unchanged.

Publication and live acceptance remain separate from prepared source metadata.
No live action, credential change, model choice or new service is selected.
The coordinating delivery records the actual implementation commit and fresh
remote publication evidence after its serial commit/push; no commit is invented
here. General shared-object usage/version negotiation remains deferred.


## Shared VM producer source verification — 2026-12-13 12:58:10 CET

Implemented the previously approved native provider/domain identity evidence.
The producer reads actual libvirt capabilities host UUID, keeps full creation
proof separate from selected created/reused consumer references, rejects nil or
changed provider identities, and does not upgrade pre-existing/reused resources
to created. References do not authorize unknown guest bootstrap.

23 native tests passed in12.851s on core2.20.10/Python3.12.15 after the immediate partial-proof correction. This includes provider-created/reused references, nil/provider mismatch guards, native failure-after-created-facts persistence and the compatible role wait default/explicit-skip checks.
The owning deploy, capture and reversal-hook virsh commands are bound to qemu:///system, matching native creation and provider evidence. Earlier incomplete VM proof is persisted before later guest login/OS checks; external applied profile state remains unknown until its real complete readback.

Native producer task lint is focused/offline using existing tooling; source
fixtures substitute external effects and do not establish live deployment or
removal. No provider/guest API call, secret decryption, dependency installation or
Git operation ran. General version negotiation remains deferred. Publication and
actual functional acceptance remain separate; implementation commit references
will be recorded by the coordinated serial delivery.


## Persist creation proof before guest login checks — 2026-12-13 12:50:53 CET

The coordinating implementation selected the smallest compatible shared-role
change: `windows_vm_wait_for_login` defaults to true. Only this tracked Windows
owner sets it false because the next existing play already waits for login and
checks OS identity. This removes a duplicate wait and lets the owner capture
actual successful creation facts plus current exact provider/domain/disk/NIC/
NVRAM observations immediately. Ordinary callers retain the original role wait.
No callback framework or new helper/service is introduced.

Wrap the owning role call in an always path so a failure after successful
creation facts still saves incomplete proof before later guest checks. Keep
external applied configuration unknown until its real profile readback; never
mark a partial receipt complete or infer creation from a name alone. The shared
role already publishes creation facts before its original wait, so no change to
NVRAM binding or creation selection is needed. A native failure-after-facts
fixture and default/explicit-skip checks will verify the new boundary. Status:
decision documented before this correction; publication/live acceptance remain
separate.


## Shared VM consumer identity evidence — 2026-12-13 12:32:22 CET

Recorded before producer code changes. The user approved one shared, whole-file
Vault-encrypted VM registry in the existing private AutoDeploy CaC repository,
alongside per-AAP state, with consumers keyed by AAP-instance/project pairs.
Only the last consumer may retire a proven deployment-created VM as a volatile
complete unit. Keep original creation provenance while any consumer remains;
adding a reference cannot turn pre-existing/reused guests into created resources.
Exact original user-message time is unavailable; this is the source record time.

This project supplies actual provider/domain identities for selected created and
reused guests. Read the libvirt capabilities host UUID through existing read-only
virsh because the pinned native libvirt collection lacks that capability. Use
provider UUID plus domain UUID, never a hostname alias, IP or credential field.
Existing exact disk/NIC/NVRAM creation receipts remain authoritative for deletion;
references do not authorize unknown guest mutation or bootstrap. Unknown or
mismatched provider evidence must stop, not be guessed from current aliases.

Reuse existing protected state/CAS/Vault/credential mechanisms. No service, CMDB,
new dependency, helper framework or live target action is authorized by this
producer change. General shared-object versioning remains deferred. Status:
decision documented before implementation; source tests, publication/versioning
and live acceptance will be evidenced separately by the coordinating delivery.



## Deployment-created VMs include volatile workload contents — 2026-12-13 12:15:55 CET

The user explicitly selected retirement of deployment-created VMs as complete
units: “yes, retire them altogether. Workload data is volatile.” This includes
later in-guest application data and snapshots belonging to those VMs. It resolves
the earlier ambiguity about preserving all later workload effects. The exact
user-message time is unavailable; this is the decision recording time.

Pre-existing/reused VMs and separate resources created later by workload jobs
remain outside this removal scope. For example, AutoDeploy-created AAP instances
and an AIOps runtime-created TRA remain preserved. A reused Satellite is not
adopted as deployment-created. VM UUID/provenance checks, shared backing-image
protection and bounded disk/snapshot artifact selection remain mandatory; this
decision grants no blanket deletion by name or label and starts no live cleanup.

Alternative considered: block retirement after later workload state/snapshots.
The user rejected that retention requirement for these volatile owned VM units.
Implementation and source tests must cover the selected whole-VM boundary; live
acceptance and publication remain separately evidenced.

## Deployment-only infrastructure reversal — 2026-12-13 11:37:53 CET

The user approved the first Remove UseCase from AAP implementation after the
shared design discussion. Removal covers effects of Deploy UseCase jobs only;
runtime-created resources stay outside the selection. Use protected per-instance
receipts in the existing private AutoDeploy CaC repository, CoP/native modules
where supported, and shared_by consumers rather than assigning shared objects to
a project owner. General shared-object usage versioning remains deferred.

This project owns recording and reversing its deployment-created Windows guests,
isolated network/flags, AAP isolated NIC and NetworkManager profile. Preserve
pre-existing resources and the earliest baseline across repeated deployments.
Guard reversal against later edits and retained network consumers; missing or
incomplete provenance must stop before cleanup. The generic retirement engine
removes only recorded guest identities; this project supplies explicit before,
after and read-only verification hooks for its other effects. The AD use case
and runtime-created snapshots/workloads are not selected by this change.

This decision is recorded before authoring the implementation. No live action,
secret decryption, resource removal or acceptance run is claimed here. The
coordinating AutoDeploy task owns version changes, publication and target approval.

## Canonical AAP use-case label (2.6.2 / private 1.11.2) — 2026-12-13 10:40:30 CET

The user approved `windows_patching` as the sole classification for all active
owned job templates, workflow templates and the use-case inventory. It
supersedes `disconnected_windows` and `webinar`. The private companion owns the
CoP definitions and preserves existing removed-template tombstones exactly.

The existing CoP roles manage the label and template associations. Inventory
labels are relationship metadata for AutoDeploy's maintained post-dispatch step:
the pinned certified inventory module has no labels argument. No new template,
schedule, importer, credential source, VM action, workload run or deployment
boundary is introduced. Existing snapshot and generic lifecycle behavior is
preserved; source metadata advances from 2.6.1 and private 1.11.0 only for this
approved classification patch.

Source checks verify the complete expected label set and compare parsed objects
with labels removed to preserve all other fields. These checks do not establish
live application, repeat acceptance, a workload end-to-end run or formal review.
Publication and live readback remain with the coordinating deployment owner.
Label CaC implementation: `99208eb0f15fa1d3eab18b005f7b98dbd3661629`.



Latest label rollout scope: the selected base-configured test AAP only.
Production/main AAP is excluded from all
label mutations; no live application is claimed by this source entry.

## 2026-12-12 19:55 (CET): snapshot create checks libvirt's snapshot list, version 2.6.1

User approval (Karoly Vegh, 2026-12-12 CET, in chat; Beads bead-wd-0gdr):
"Okay fix it. But lean and CaC. New style."

Evidence (main test AAP aap27-v39, hypervisor hactar-ng): job 165 created
`stage-1-OS-install` (19:32), job 171 "Disconnected Windows - switch patching
stage" reverted to it (19:33). libvirt deleted the overlay
`<vm>-stage-1-OS-install.qcow2` the VMs ran on (no later snapshot built on
it); the snapshot metadata stayed. Job 188 "AutoDeploy - Shutdown VMs" (ok)
and job 192 "Disconnected Windows - Snapshot VMs" create `stage-1-OS-install`
(19:43) then failed on all four VMs: the `creates:` file guard was missing,
so `virsh snapshot-create-as` ran again: "error: operation failed: domain
moment stage-1-OS-install already exists".

Change in `playbooks/windows-vm-snapshot.yml`:
- New task "List the snapshots of the Windows VMs" (`virsh snapshot-list
  --name <vm>`, `changed_when: false`); it also runs for revert (read-only),
  so the create loops need no extra guard. Play var `snapshot_missing`: the
  VMs whose list lacks `snapshot_stage`.
- Take the snapshot only for `snapshot_missing`; `creates:` removed.
- NVRAM copy only for UEFI VMs in `snapshot_missing`, now before the
  snapshot and without `force: false` (a stale copy of a deleted snapshot is
  overwritten; after a failed snapshot the rerun copies again).
- Revert unchanged. No change to the private configuration (job templates
  and surveys unchanged).

Agent choice (routine): `virsh snapshot-list` over a module, because
community.libvirt 2.4.0 (pinned) has no snapshot module (virt, virt_net,
virt_pool, virt_volume, virt_secret, virt_install, virt_cloud_instance);
consistent with the playbook's other `virsh` calls.

Verified on aap27-v39 (project sync 206 at 4a4b893, 2026-12-12 19:46-19:51
CET): job 207 "AutoDeploy - Shutdown VMs" ok; job 211 "Disconnected Windows
- Snapshot VMs" create `stage-1-OS-install` ok, every VM listed the stage,
NVRAM copy and snapshot skipped, VMs started, WinRM answered. Revert then
create: job 216 "Disconnected Windows - switch patching stage"
`stage-1-OS-install` ok, job 221 shutdown ok, job 225 create ok as the same
no-op, WinRM answered. `ansible-playbook --syntax-check` passed.

## 2026-12-12 18:03 (CET): always cold stage snapshots, no quick run, version 2.6.0

User decisions (Karoly Vegh, 2026-12-12 CET, in chat; Beads bead-wd-j639):
"we will remove quick runs and always do cold snapshots", combined with the
earlier decision of the same day that the stage snapshots shut the VMs down
with AutoDeploy's generic "AutoDeploy - Shutdown VMs" (closes the open point
"Snapshot shutdown on AutoDeploy's generic shutdown?" of the 2.5.5 entry).
Matches private 1.10.0.

Change in `playbooks/windows-vm-snapshot.yml`:
- Removed the quick-run skip (`meta: end_play` on `not take_snapshots`) and
  the variable `take_snapshots`.
- Create path: removed "Shut the Windows VMs down" and the ACPI retry loop
  "Wait until every Windows VM is shut off" (it pressed the button on every
  retry). Instead one `virsh list --name --state-running` and a `fail` with
  "Shut the VMs down first with the job template AutoDeploy - Shutdown VMs."
  plus the still running VMs, before any snapshot. Snapshot, NVRAM copy,
  start and WinRM wait unchanged. Agent choice (routine): `virsh list` over
  `community.libvirt.virt`, consistent with the playbook's other `virsh`
  calls and without a libvirt Python binding on the hypervisor.
- Revert path unchanged (`virsh destroy`, revert, NVRAM restore, start); the
  shut-off check runs only for create.
- `snapshot_shutdown_retries` no longer read anywhere (removed from the
  private inventory).

Private 1.10.0: workflow "Disconnected Windows - Deploy and test" without
survey (`survey_enabled: false`, `survey_spec: {}` so the apply removes the
live survey); nodes `shutdown-1` to `shutdown-8` ("AutoDeploy - Shutdown
VMs", extra_data `usecase_name: Disconnected Windows`, `usecase_vm_names:
all`, format of the demo switch workflows) in front of `snapshot-1` to
`snapshot-8`; the previous node links to the shutdown node on success, the
shutdown node to the snapshot node on success; `shutdown-1` is the new
root. The use case's catalog VMs (`windows_infra_vms`) are exactly the four
snapshot VMs.

AGENT CHOICE S1 (not yet explicitly confirmed by the user; change on
request): the standalone job template "Disconnected Windows - Snapshot VMs"
keeps `create` in its survey; its description and survey text say that the
VMs must be shut down first with "AutoDeploy - Shutdown VMs". Alternative:
drop `create` from the survey (revert only).

Checks: `ansible-playbook --syntax-check`, YAML parse of all changed files.
Not applied to any AAP, not run on the hypervisor.

## 2026-12-12 17:46 (CET): snapshot shutdown wait fails when a VM stays on, version 2.5.5

User approval "yes" (2026-12-12, CET; Beads bead-wd-j639): apply the
2026-11-27 demo-switch fix (`4f2713a`, 2.3.1) to the snapshot playbook. The
wait loop "Wait until every Windows VM is shut off" in
`playbooks/windows-vm-snapshot.yml` had `failed_when: snapshot_state.rc != 0
and 'is not running' not in snapshot_state.stderr`, false on every rc 0, so
it overrode ansible-core's failure after exhausted `until` retries and the
play went on to snapshot a running VM (finding recorded in the 2026-11-27
entry).

Fix: `failed_when: "'is not running' not in snapshot_state.stderr"`, the same
condition as `until`. Reproduced locally (ansible-core 2.16.19) with the task
taken from the playbook and a stand-in `virsh`: old condition, VM always rc 0
"being shutdown": task ok after the retries, snapshot step reached; new
condition: task fails after the last retry, snapshot step not reached;
"domain is not running" (rc 1) passes with both. `--syntax-check` passes. The
revert path is unchanged (VMs are off after `virsh destroy`, the wait passes).
Not tested on the hypervisor or in AAP.

Not changed (observation): the playbook still shuts down with its own ACPI
`virsh shutdown` loop, not AutoDeploy's generic "AutoDeploy - Shutdown VMs"
(user decision 2026-12-09); open point in `TODO.md`.

## 2026-12-12 17:50 (CET): shutdown and destroy playbooks removed, version 2.5.4

Follows the user decision of 2026-12-09 (CET; Beads bead-wd-4gak): one
generic, OS-specific escalating "AutoDeploy - Shutdown VMs" and one generic
"AutoDeploy - Retire VMs" from AutoDeploy's base content replace the
projects' own shutdown and destroy jobs. User approval "go" (2026-12-12,
bead bead-wd-jl2b). Private 1.9.0 sets the job templates "Disconnected
Windows - Shutdown Windows VM", "- Shutdown Linux VM" and "- Destroy VMs",
the groups `shutdown_windows`/`shutdown_linux` and the host win-ad to
`state: absent`.

Change: `playbooks/shutdown-windows.yml`, `playbooks/shutdown-linux.yml` and
`playbooks/windows-vms-destroy.yml` removed; README (shutdown/retire section,
AAP content, test sequence, inventory variables) and TODO updated. Checked
before removal: no other playbook, private job template or workflow, README
or TODO used them. Not applied to any AAP, not tested.

## 2026-12-12 (CET): no separate AD guest AAP, version 2.5.3

User decisions 2026-12-12 (CET): Active Directory logins and local users work
side by side in one AAP (tested on the main AAP, AD use case deployed there),
so the AD demo no longer needs a separate guest AAP. AAP-ActiveDirectory stays
a separate use case; this repository does not bundle its job templates (the
patching demo does not use AD). `AGENTS.md`: all demos target the main AAP.
Supersedes the 2.5.1/2.5.2 target wording.

## 2026-12-12 (CET): demo AAP target per demo, version 2.5.2

User clarification 2026-12-12 (CET), supersedes the 2.5.1 wording: only the
Active Directory demo needs the current guest/secondary AAP; the Windows
patching demo can run on either the primary or the guest AAP.

## 2026-12-12 (CET): demo target is the current guest AAP, version 2.5.1

User decision 2026-12-12 (CET): in demo mode the target is always the current
guest/secondary test AAP, never production. `AGENTS.md` names the rule
instead of a fixed instance, because test instances are retired and rebuilt.

## Demo switch on AutoDeploy's generic shutdown (2.5.0) — 2026-12-12 07:55 CET

User decision (2026-12-12 CET, in chat; bead bead-wd-j639): "The demo should
switch to these new playbooks": the demo switch uses AutoDeploy's generic,
escalating VM shutdown (public `playbooks/vm-shutdown.yml`, role `libvirt_vm`
`tasks/shutdown.yml`, user decision 2026-12-09) instead of its own `virsh
shutdown` loop.

Change: `playbooks/demo-switch.yml` only starts the chosen demo's VMs (the
shutdown task and the stop list are removed; state check, start and WinRM
wait unchanged). Private 1.8.0: per direction an AAP workflow under the old
job template name: node 1 "AutoDeploy - Shutdown VMs" with the survey answers
as node `extra_data` (`usecase_name` = the other demo's catalog name,
`Disconnected Windows` or `Active Directory`; `usecase_vm_names: all`), on
success node 2 the start job template, renamed "Disconnected Windows - start
Windows Patching VMs" / "- start AD-AAP VMs".

Checked before implementing (read-only, AutoDeploy origin/main public
`playbooks/tasks/usecase-vms-load.yml`, private
`aap-content/usecase-deployer/usecase_catalog.yml`): the catalog lists both
use cases with VM variables (`windows_infra_vms`: the four VMs;
`ad_infra_vm`: win-ad with a flat ip, which the loader supports); win-ad's
Administrator has the base image password the generic job logs in with. The
former AD demo AAP VM aap27-v33 is not a use case VM, but it left
`demo_switch_ad_vms` with its retirement (private 1.5.3, 2026-12-03), so
nothing else needs shutting down.

Agent choices: `all` instead of listing VM names (the whole other demo, no
second VM list in the workflow); the workflows keep the names users start,
the job templates get new names (old names as `state: absent` entries,
deleted before the workflows are created); no workflow inventory (the
AutoDeploy job keeps its own); MINOR version (behaviour of existing
entry points kept). The 2026-11-27 open point "in-guest shutdown in the demo
switch" is superseded. The single-VM shutdown job templates are unchanged.
Not applied to any AAP and not tested.

## Correct stale shutdown and first-deploy entrypoints — 2026-12-11 18:26:50 CET

The repository-only reader found that the earlier continuation update left
contradictory text in this README's detailed operating sections. Correction
`b3e2b512529d10399e7622dd62dfca3d184c9c41` is documentation only; the
application remains 2.4.0, with no runtime or configuration change.

The owning private configuration at
`643412de19d68c34fee1d62da3c9e34df9e35774` declares `shutdown_linux` with
no hosts and excludes the monitoring system from shutdown. The public README
now states that empty configured target set rather than naming historical
possible targets. Future target selection still follows owning CaC and actual
operational authority; the old examples authorize no additional VM operation.
The alternative of retaining those examples as current targets was rejected
because it contradicted current configuration.

The dependency paragraph's old “verify at first deploy” qualifier is also
superseded by the recorded complete runs. Current requirements and runtime-
change verification remain necessary; this correction claims no new test.
Checked the exact private group declaration, recorded full-run evidence,
Markdown file scope, relative links, whitespace and added-public-text privacy.
The correction does not change the remaining lifecycle/activation limits or
complete a fresh-agent recreation test.

## Reconcile continuation evidence and cross-project boundaries — 2026-12-11 18:17:08 CET

Documentation-only reconciliation authorized by the user on December 11;
recording time above, original decision times below. No new architecture,
code, version, deployment, license acceptance or test campaign is selected.
The alternative of copying chat/task history into Git was excluded: retain
only the facts needed to continue using the owning repositories.

Derived from the published AutoDeploy test record at
`0a80236f32cedaf7bcfec0ab607fc4844a411457` and the existing shared-role
implementation `d294e9a168315a1e1bde64812098c9c4f32015e0`:

- The December 8–9 fresh deploy and complete eight-stage patching run used
  Windows 2.4.0 with the shared `windows_vm` role. This supersedes the
  December 8 entry's then-current “not tested” status for provisioning,
  isolated connectivity and stage creation. It does not establish all newer
  revert/destroy cases or a present live environment state.
- Earlier November 24 snapshot and targeted revert evidence remains relevant
  to the cold-checkpoint design, but predates the 2.4.0 disk-name change.
  The December 5 complete rebuild is another historical full-run outcome;
  these are individual run proofs, not a multi-cycle idempotency campaign.
- AutoDeploy owns generic provisioning/lifecycle code; this project retains
  guest setup and its stage workflow. Shared-role changes must remain
  compatible with consumers or adapt them together (approved December 8).
  Keep current private VM definitions and shared credential references; do
  not recreate archived project-owned provisioning layers.
- The user deferred the broad rewritten-project repeat-run review
  (December 4) and formal after-rewrite reviews (December 7). They remain
  separate from narrow passing tests. Generic lifecycle publication is not
  evidence of this demo switch's migration or wider Windows lifecycle tests.
- Existing version-specific legal/input boundaries and preservation of
  unrelated VMs, network, base images and the orchestrating AAP remain in
  force. Historical permission receipts are evidence, not new authority.

The existing November 27 snapshot shutdown retry finding remains in current
source; only the demo-switch task received that historical correction. The
existing TODO now surfaces that remaining limitation without a code fix.

README and the existing TODO now distinguish demonstrated behavior from
remaining checks. The review examined relevant accessible native Codex/Claude
project history and Beads, reconciled against current published source; it is
not a full history archive, formal code review or fresh-agent recreation test.
Implementation references above identify prior executable changes; this entry
itself makes no executable change.

## Windows VMs from AutoDeploy's shared windows_vm role (2.4.0) — 2026-12-08 13:50 CET

User decisions (2026-12-08 CET, in chat; recorded in AutoDeploy `design_decisions_history.md`, "Shared Windows VM role for all Windows VMs", "Shared VM roles: detailed decisions", "Shared RHEL and Windows VM roles implemented", private "Address plan per project"):
- `playbooks/aap-infra.yml` creates the four VMs with AutoDeploy's role `windows_vm` (`include_role` on the hypervisor, list `windows_infra_vms` from the private configuration); the replaced code is deleted: DHCP host entries on the management network (`virsh net-update`), `virsh list`, `qemu-img convert`, `virt-install`. Rearm only for VMs the role created (`hostvars['hypervisor'].windows_vm_created` instead of the pre-creation `virsh list`); OS check, activation and everything else unchanged.
- Disk files are `<VM name>.qcow2` (was `win-<name>.qcow2`). Same commit: `windows-vm-snapshot.yml` writes `<name>-<stage>.qcow2` and `<name>-<stage>.nvram` (was `win-` prefixed; still cold, disk-only, one stage name for all four VMs), `windows-vms-destroy.yml` deletes `<name>.qcow2` and `<name>-*` (was `win-<name>*`).
- DHCP reservations come from this use case's VM/NIC list via the role (AutoDeploy removed repo-ext and repo-int from its network configuration). Address plan: Windows patching .20-.29 on the management network; repo-ext .20 and repo-int .21 unchanged. win-ad (AD use case) moves to .30: the private shutdown host `win-ad` follows (private 1.7.0).
Agent choices:
- Isolated network: the playbook still creates it (before the role), but the template no longer lists host entries; the role adds them for each new VM from the same NIC list. Duplicates were not possible either way (`community.libvirt.virt_net` `modify` matches by MAC and changes nothing for an equal entry); the role is the one place that writes reservations, as decided. Consequence: a network redefined by hand while the VMs exist has no host entries until the VMs are rebuilt.
- Private configuration: each VM entry carries the role's keys (`image`, `osinfo`, `uefi`) directly; `windows_infra_images` and `windows_infra_management_network` (now unused) are removed; `version` stays for the OS check.
- Destroy patterns `<name>.qcow2` and `<name>-*` instead of `<name>*`, so a file of another VM whose name starts with the same text is never matched.
- The WinRM wait for all four VMs stays before the rearm (existing VMs; the role waits only for the ones it created).
Verified locally: YAML load; `ansible-playbook --syntax-check` of every playbook in `localhost/ee-proj-aap-cac:2.0.0` (ansible-core 2.20.10) with `ANSIBLE_ROLES_PATH` = AutoDeploy `playbooks/roles` and the pinned collections from Galaxy in a temporary path (the EE lacks ansible.windows etc.); role expressions evaluated against the private VM list (new-VM selection, DHCP entries for both networks, UEFI only for win2025-managed), isolated network template rendered, destroy patterns evaluated. The `include_role` is dynamic, so the syntax check does not load the role itself.
Not tested (full hardware reset test planned by the user): the role on libvirt, the WinRM login wait by delegation through the AAP VM's isolated NIC, the DHCP entries on the isolated network, snapshot/revert/destroy with the new file names. Existing VMs with `win-<name>` disks are not migrated: destroy them before this version's destroy job (or delete their `win-*` files by hand); the reset test starts from scratch.

## Old code archive removed (2.3.4) — 2026-12-08 06:24 CET

User decision (2026-12-08 CET, in chat): `git rm` the `archive/` folder (old 1.x
code incl. the old AD code, 210 files); it stays in the Git history (last present
in `3b60eaa`). This follows the 2026-12-04 decision to drop archives once the rewrite
is feature complete (full rebuild test passed 2026-12-05; AD lives in
AAP-ActiveDirectory). README and TODO now name that commit.

## AutoDeploy references follow the rename (no NGNG names) — 2026-12-08 05:31 CET

Follows the user-approved AutoDeploy rename: the vault key `vaulted_controller_credentials_hactar_ng_ansible_ngng_ssh_key_data` is now `vaulted_controller_credentials_hypervisor_ssh_key_data` (`playbooks/aap-infra.yml`, README). Reference rename only, no behaviour change; private v1.5.4 `f43c33c`. Version 2.3.3. Implementation commit: `9a79716`.
User decision (2026-12-07 evening CET, approved in chat): the AutoDeploy objects lose their NGNG names; "try not to break anything, but don't overengineer; we test later", so a plain atomic rename without transition names or shims.
Status: prepared locally, not pushed; pushed together with the AutoDeploy rename after the live AAP rename (needs per-run user approval).

## How CaC values reach AAP: Git-sourced inventories, manual apply for objects — 2026-12-04 11:47 CET

User decisions (2026-12-04 11:47 CET, recorded in all affected repositories; not yet implemented):
- Format: configuration as plain YAML; each sensitive value as an inline
  `!vault` value (vault IDs unchanged); secrets only in credentials, never in
  inventory variables.
- Inventory values that jobs read come from AAP inventories with a Git source
  on the private repository and "update on launch", so jobs always use current
  Git values without an apply. These values move into standard Ansible
  inventory files.
- AAP objects (job templates, credentials, projects, EDA objects) keep coming
  from a manual CaC apply / deployer run for now; no webhook.
- Prerequisite: state written by jobs leaves the Git-sourced inventories
  (bead-wd-0gnz.50).
Alternatives considered: manual apply only (drift until someone applies),
webhook-triggered apply. Research: CoP aap_configuration_template, Red Hat
"controller config as code pipeline" blog, AAP 2.7 docs (local notes).

The history of the 1.x implementation is in `archive/design_decisions_history.md`.

## 2026-11-27 (CET): demo mode instructions in AGENTS.md, version 2.3.2

User decision 2026-11-27 (CET): the demo mode instructions live in this
repository's `AGENTS.md`, not in the shared development environment
`AGENTS.md`. Content: switching and screen output, behaviour during the demo
(fresh requests, audience explanations, code tables with indentation), and
targets/approval/scope (designated test AAP only, public generic repositories,
one step per instruction, human approval before content goes into AAP).
The concrete demo instance is environment-specific and stays out of this
public file. Agents are told to load project `AGENTS.md` files by a separate
rule in the shared environment instructions (pending at the time of writing).

## 2026-11-23 (CET): WF3 review and rewrite, version 2.0.0

Correction (2026-12-03 CET): the major version 2.0.0 was an agent choice,
derived from the general versioning rule, not a user decision. The user
accepted it afterwards (2026-12-03: "we will go everywhere with the 2.0.0").

Line-by-line review of the 1.x code (task ratings in the workspace analyses
`windows-analysis/00..04`, tracked in bead-wd-0gnz.45), then archive and
clean reimplementation of the patching use case. Active Directory is out of
scope (later review).

Implementation: public `60829ee` (this repository, 2.0.0), private
`11f6bdc` (`disconnected-windows-patching-secrets`, 1.0.0).

### User decisions

- 10:51 Archive both repositories in `archive/` and rebuild from a clean state.
- 12:06 No partial live deploy; test the rewrite, run end to end, then rerun
  stage by stage with a cold, disk-only snapshot of all four VMs between
  stages. 12:07 Stage names `stage-1-OS-install` ... `stage-8-apps-upgraded`.
- 12:09 Drop the runtime-profile layer, filter plugins, helper scripts, the
  JT/workflow creator playbooks, teardown/regression/inspect playbooks and
  tests (old code stays as reference).
- 12:10 Keep the evaluation activation, once, in stage 2.
- 12:15 AAP reaches the isolated network through a second NIC of the AAP VM
  (shortcut 1, documented); execution node inside the network is a TODO
  (bead-wd-0gnz.45.2).
- 12:17/12:24 One sequential repository setup (features and Chocolatey CLI,
  one reboot, WSUS, Nexus) instead of three jobs.
- 12:19 Drop the WSUS prerequisite playbook; one free-disk check in the WSUS
  download step.
- 12:29 Public Chocolatey community packages as published (with their
  dependency) instead of self-built packages.
- 12:39/12:51 New proof report: one CSV line per run via
  `community.windows.win_lineinfile`, four workflow points, a desktop script
  that only displays the CSV. Drop the patch level assessment.
- 12:52 Destroy-all-VMs job template (keeps base images, network, AAP NIC).
- 12:53 Keep `demo-with-aap/` updated to the new flow; the simple `demo/`
  stays archived.
- 13:33 AAP VM NIC configured with `redhat.rhel_system_roles.network`.
- 13:34 Fixed Windows addresses through libvirt DHCP host entries instead of
  in-guest static IP configuration.
- 13:35/13:39 All four VMs in one run, parallel first boot, skip defined VMs,
  version -> image/osinfo/boot mapping (2022 BIOS, 2025 UEFI), OS version
  check after the first boot.
- 14:37 Anonymous read on the repo-int Nexus.
- 14:41 Nexus 3.98.3-01, EULA accepted for exactly that version (recorded in
  the private configuration).
- 14:55 repo-int keeps its second NIC on the management network via DHCP
  (shortcut 2, documented; no router TODO).
- 14:57 Applications: explicit export archive -> transfer -> import; hosted
  feed on repo-ext, no proxy.
- 15:00 Fixed patch month in the configuration (stage 3 downloads it, stage 5
  approves it).
- 15:02 One workflow; snapshot nodes switched by the survey `take_snapshots`,
  default yes.
- 15:07/15:19 Custom credential type "Nexus admin" for the jobs that call the
  Nexus API.
- 15:22/15:23 The Windows infra is deployed by the AutoDeploy deployer's infra
  node; the infra playbook lives in this public repository
  (`playbooks/aap-infra.yml`), configuration in the private `aap-infra/`.
- `no_log: true` only on tasks that carry or could print secrets (user
  correction during the rewrite; supersedes a play-level proposal).

### Agent choices (within the decisions)

- Activation NIC on the management network (old baseline); only the managed
  servers get it (`windows_activation_mac`): the repository servers already
  reach the Internet through that network (repo-int by shortcut 2).
- Activation as four workflow nodes, not three: attach, activate, detach on
  success (continues) and a second detach after a failed activation (stops
  the workflow), so a failure never leaves the NIC attached nor continues
  with an unactivated server.
- WSUS transfer through the existing WSUS IIS site (`/Content` and a new
  `/export` virtual directory) instead of a dedicated site; IUSR read on the
  export folder; `.gz` added to the IIS MIME map next to `.msu`/`.wim`.
- WSUS API and WsusUtil as SYSTEM (`become` runas), as in 1.x.
- Snapshot and revert in one job template (survey action/stage); NVRAM copy
  of the UEFI VM next to each snapshot and back on revert (libvirt does not
  capture it offline).
- Package upload: AAP (EE) uploads to repo-ext with `ansible.builtin.uri`
  multipart; repo-int uploads the unpacked archive to its own Nexus with a
  short inline PowerShell HttpClient call (gap: `win_uri` has no multipart,
  PowerShell 5.1 no `-Form`).
- Baseline/upgrade versions: 7-Zip 26.3.0 -> 26.4.0, Git 2.55.0.5 ->
  2.56.0.2 (the versions of 1.x, now as community packages),
  chocolatey-core.extension 1.3.3 (no further dependency; 1.4.0 would pull
  chocolatey-compatibility.extension). SHA512 pins from the community feed,
  checked against downloaded files.
- Same SSH key and automation account for the hypervisor and the AAP VM
  (AutoDeploy pattern); AAP VM address = its fixed DHCP reservation
  (configuration), its virsh name = `usecase_target_aap`.
- All job template configuration as AAP inventory variables (they also
  apply to the plays on the job's localhost).

### Unverified until the first deploy

Listed in `TODO.md` and in the README (execution environment contents of the
deployer, Nexus 3.98 service script and asset download, IIS export reads,
WsusUtil import, UEFI NVRAM path, repo server disk space).

## Anonymous read on repo-ext as well — 2026-11-23

User decision (20:41 CET): repo-ext's Nexus also allows anonymous read. The
export reads (search and the pinned package download into the export folder) no
longer log in, which removes the unverified login-across-redirect risk of the
asset download. Writing (uploads to repo-ext) still uses the admin login. Supersedes
"anonymous read on the repo-int Nexus" (14:37). Commit: `ec71fef` (v2.0.1).

## AAP VM address from its DHCP lease — 2026-11-23

AutoDeploy decision (user, 19 November 2026, CET; approved for implementation
23 November 2026, CET; AutoDeploy bead bead-wd-0gnz.42): one hypervisor may
host several AAPs, whose VMs get DHCP-assigned MACs and addresses. The AAP VM
address is therefore no longer configuration (`windows_infra_aap_vm.address`,
the old fixed reservation): `playbooks/aap-infra.yml` reads it from the VM's
DHCP lease on the hypervisor with `community.libvirt.virt`
(`get_ifaddresses`, source `lease`), by the name `usecase_target_aap`, and
fails with a clear message if there is no lease. Agent choices: the native
module (same as the AutoDeploy AAP VM stage, same 2.4.0 pin, added to
`collections/requirements.yml`) instead of `virsh domifaddr`; the delegated
task sets `connection: ssh`, because the play's `connection: local` would
otherwise run it in the execution environment (checked locally). The AAP VM's
isolated NIC has a static address and no lease, so only the management
address is found. Still one Windows use case per hypervisor: the Windows VM
names, the isolated network and the AAP VM's isolated NIC MAC and address are
fixed. Syntax check passes (ansible-core 2.16.19); not run.
Commit: `21867e4` (v2.1.0).

## take_snapshots read as a boolean — 2026-11-23

Found in the first v32 test run (Workflow 47, take_snapshots=no): Job 48
and Job 62 — Disconnected Windows - Snapshot VMs shut the VMs down and took
snapshots. AAP passes extra vars tagged `!unsafe`, and ansible-core 2.20
loads `!unsafe 'no'` as the boolean false, so `take_snapshots == 'no'` never
matched (reproduced locally with ansible-core 2.20.11). Agent choice
(routine fix): the skip condition reads `take_snapshots | bool`; the survey
keeps its yes/no choices.

Implementation commit: `b6e2cee` (2.1.1).

## External feed upload from repo-ext — 2026-11-23

Found in the v32 test run (Job 87 — Disconnected Windows - Fill External
Applications, details from debug Job 89/92): Nexus answered every AAP-side
upload with HTTP 500 "Missing nuspec". `ansible.builtin.uri` with
`body_format: form-multipart` base64-encodes file parts (documented in
`prepare_multipart`), and the Nexus Components API does not decode them.
Agent choice (routine fix, no new technology): AAP still downloads and
checks the pinned packages, copies them to repo-ext, and repo-ext uploads
them with the .NET HttpClient multipart the internal import already used;
both playbooks share `tasks/nexus-packages-upload.yml`. Verified by Job 95
(successful).

Implementation commit: `7f492ad` (2.1.2).

## WSUS free-space check counts downloaded content — 2026-11-23

Found when rerunning Workflow 98 on v32 (Job 114 — Disconnected Windows -
Fill External WSUS): the free-space check failed with 3.9 GB free on the
40 GB C: volume, because the first run had already put the patch month
into the WSUS content folder. Agent choice (routine fix): the check adds the
content folder size (win_stat) to the free space, so a rerun passes and a
first run checks exactly as before.

Implementation commit: `9b3a878` (2.1.3).

## Proof KB from the rollup package; power button pressed until off — 2026-11-24

Found in the v32 test run (Workflow 138, Job 62 — Disconnected Windows -
Snapshot VMs) and confirmed on the running VMs with ad hoc diagnostics:

- Proof report `newest_kb` showed `-` on win2022-managed although KB5082142
  was installed: the Windows Update history there is empty
  (`GetTotalHistoryCount` 0; win2025-managed lists its entries), so the
  title filter never had a match. Agent choice (routine fix): read the KB
  from the installed `Package_for_RollupFix` servicing package
  (`Get-WindowsPackage`, description "Fix for KB..."); verified on both
  managed servers (KB5082142, KB5082063). The SYSTEM become is no longer
  needed.
- The managed servers ignored the ACPI shutdown for 10 minutes. Not the
  activation NIC: their displays were idle-off (10-minute timeout) and the
  power button press only woke them (Kernel-Power 566, reason PowerButton,
  at the exact press time); the repository servers had rebooted less than
  10 minutes earlier. Reproduced: one `virsh shutdown` on an idle server
  woke the display, a second shut it off. A display-timeout policy value
  under `HKLM:\SOFTWARE\Policies\Microsoft\Power` did not take effect
  (tested). Agent choice (routine fix, hypervisor side, covers stage 1 and
  any guest setting): the wait loop of the snapshot playbook presses the
  power button again (`virsh shutdown`) until virsh reports the VM as not
  running, instead of only polling `virsh domstate`.
  User (2026-11-24): the workaround is accepted as long as it is documented.
  Untested alternative inside the guest: `powercfg /change monitor-timeout-ac 0`
  (one win_command) would keep the virtual display on.

Implementation commit: `1441a3d` (2.1.4).

## Community feed download timeout — 2026-11-24

Found in the v32 snapshot run (Job 250 — Disconnected Windows - Fill
External Applications): the downloads of the older pinned versions
(7zip.install 26.3.0, git.install 2.55.0.5) failed with read timeouts after
get_url's default 10 s, three times each; the newer versions downloaded at
once. Measured: community.chocolatey.org answered 7zip.install 26.3.0 after
99 s, a repeated request in under a second (the feed serves an older version
slowly when it has not served it recently). Agent choice (routine fix): the
download task gets `timeout: 180`.

Implementation commit: `06a801b` (2.1.5).

## No copied secrets: SSH key and base image password from AutoDeploy — 2026-11-24

User decision (24 November 2026, CET): "don't copy". The AutoDeploy private
repository is the shared storage for values several use cases need. The
infra playbook requires `autodeploy_secrets_dir` from the deployer
(AutoDeploy `944a138`, v0.5.0), loads the AutoDeploy vault as
`autodeploy_vault` and takes from it the automation account's SSH key
(`vaulted_controller_credentials_hactar_ng_ansible_ngng_ssh_key_data`) and
the base images' local Administrator password
(`vaulted_windows_base_image_admin_password`, moved to the AutoDeploy vault
as a property of the images AutoDeploy downloads). The private vault copies
`vaulted_windows_hypervisor_ssh_key_data` and
`vaulted_windows_managed_hosts_password` are removed; the two AAP
credentials reference the AutoDeploy names.

Implementation commit: `eed8108` (2.1.6); private `7707bec` (1.1.2),
AutoDeploy private `4b1c9ed` (0.4.2). Not deployed.

## Evaluation rearm of every fresh clone — 2026-11-24

User decision (24 November 2026, CET): rearm every Windows clone right after
cloning, so each fresh clone gets a full evaluation period. Live facts (Ad
hoc 310 on v32): the base images are ServerDatacenterEval, TIMEBASED_EVAL;
2022 clones inherit a fixed expiry from the base image (about 131 days left,
rearm count 6); 2025 clones showed 180 days, rearm count 1. The infra
playbook runs `cscript //nologo C:\Windows\System32\slmgr.vbs /rearm`
(`ansible.windows.win_command`) and `ansible.windows.win_reboot` after the
first WinRM wait and before the OS check, only on VMs created in this run
(not in the hypervisor's `virsh list --all` before creation): the rearm count
is limited, a rerun must not use it up. The activation after the rearm is
left to the existing stage-2 activation (activation NIC for the managed
servers, internet through `internal` for the repository servers), not
duplicated.

To verify at the next deploy: the license status after the rearm (evaluation
period reset, or a grace state waiting for activation), and that the stage-2
activation succeeds on the rearmed clones.

Implementation commit: `ee6a53d` (2.1.7). Not deployed.

## Demo switch between the patching demo and the AD demo — 2026-11-24

User request (24 November 2026, CET): "the windows disconnected usecase needs
an additional playbook and JT and CaC of that too. It needs to switch between
the Windows-Patching Demo and the AAP-AD demo ... VM shutdowns and other
startups, and vice versa". Both demos do not fit into the 62 GiB hypervisor
at once; the AAP running this use case stays on. User clarification: the VMs
start with their last state, plain start, never a snapshot revert or a
recreation.

`playbooks/demo-switch.yml` (hosts `hypervisor`, `virsh` through
`ansible.builtin.command` like the snapshot and destroy playbooks): reads
every VM's `virsh domstate`, fails on an undefined VM, presses the ACPI power
button on the other demo's running VMs until they are off (same loop and
`snapshot_shutdown_retries` as the snapshots), then `virsh start` on the
chosen demo's shut-off VMs; for `patching` it waits for WinRM. The four
Windows VMs are the inventory group `windows`; the AD demo VMs are the
private inventory variable `demo_switch_ad_vms` (`aap27-v33`, `win-ad`). Job
template "Disconnected Windows - Switch Demo" (survey `demo`: patching / ad,
required, no default), not part of the workflow.

Implementation commit: `bf0e3f3` (2.2.0); private `cde006e` (1.2.0). Tested
locally against a stand-in `virsh` (both directions, rerun skips, undefined
VM, missing demo); not run on the hypervisor.

## Stage switch job template — 2026-11-24

User request (24 November 2026, CET): a job template whose survey offers the
eight stage snapshots (required, no default) and boots the four Windows VMs
safely into that state. Reuses `playbooks/windows-vm-snapshot.yml` with
`snapshot_action: revert` fixed in the job template "Disconnected Windows -
Switch Stage" (private `7ac6892`, v1.3.0); no new playbook.

The revert path had never run live; it was read against the libvirt 11.10
source (`src/qemu/qemu_snapshot.c`, v11.10.0): the snapshot's saved domain
XML points at the image that became read-only when the snapshot was taken
(`qemuSnapshotCreateAlignDisks` captures it before the overlay switch); the
inactive revert (`qemuSnapshotRevertInactive`) creates a new overlay on it
with `qemu-img` and deletes the overlay the VM ran on (the previous revert's
overlay, or the leaf snapshot's own overlay); a snapshot with children keeps
its disks and records the new overlay as revert disks. The snapshot images
stay read-only, so each revert gives the pristine stage. The playbook's
order (power off, revert, restore the NVRAM copy, start) fits: the NVRAM is
not part of an offline external snapshot and the copy is only read. No code
change needed.

Side effect to know: a revert to the last snapshot taken
(`stage-8-apps-upgraded`) deletes that stage's overlay file
`win-<vm>-stage-8-apps-upgraded.qcow2` (libvirt replaces it); the create
path's `creates:` guard on that file would then take the stage-8 snapshot
again on a later workflow run (libvirt would refuse the existing name).

README: Switch Stage replaces the manual Snapshot VMs revert in "Using the
demo", with the eight stage states and the next live step. Version 2.2.1.
Not run.

## Switch job templates split and renamed — 2026-11-24

User request (2026-11-24, CET): the demo switch is two job templates without survey
("switch demo to AD-AAP", "switch demo to Windows Patching"), the stage switch is
"switch patching stage" with a dropdown of the 8 stages; all labelled webinar. No playbook
change (`playbooks/demo-switch.yml`, `playbooks/windows-vm-snapshot.yml`). CaC: private
`2dd100b` (v1.4.0), applied on test AAP v32 by Job 335. Live test before the split, all
successful: Job 323 (to patching), Job 325 (stage-5 revert), Job 327 (proof: pre-patching
builds), Job 329 (stage-8 revert), Job 331 (proof: April builds, upgraded apps), Job 333
(to AD). README updated (v2.2.2).

## 2026-11-26 (CET): shutdown job templates for Windows and Linux VMs, version 2.3.0

User decisions 2026-11-26 (CET), bead bead-wd-0gnz.45.14: two playbooks and
two job templates, one per OS, each shutting down the VM named in the survey
(`shutdown_host`) from inside the guest; win-ad's ACPI button is not fixed,
WinRM shutdown is the method. The AD domain Administrator uses the base
image password (AAP-ActiveDirectory 0.1.5), so the existing Windows machine
credential serves win-ad too. Placed in this use case because its AAP (v32)
is always on and its inventory already reaches the hypervisor's VMs.
Implementation `d4dc9c8` (2.3.0), private `8fe81c0` (v1.5.0).

- `playbooks/shutdown-windows.yml`: `ansible.windows.win_command`
  `shutdown.exe /s /t 5 /d p:0:0` (returns before the guest goes down, so
  no async is needed). `playbooks/shutdown-linux.yml`: `ansible.builtin.command`
  `shutdown -h +0` with become, `async`/`poll: 0` (the shutdown closes the
  SSH connection); `community.general.shutdown` avoided (community).
- Agent choice, wait: a second play on the job's localhost waits with
  `ansible.builtin.wait_for` `state: stopped` until WinRM (5986) or SSH is
  closed, instead of `virsh domstate` on the hypervisor. Reason: a job
  template carries one machine credential (Windows Administrator or the
  automation key); a hypervisor login for the Windows job would need a
  custom credential type. Tradeoff: a closed port is not libvirt's
  "shut off"; power-off follows within seconds.
- Agent choice, safety: plays target `<shutdown_host>:&shutdown_windows` or
  `:&shutdown_linux`; the new hosts (win-ad, the AD demo's AAP VM, the
  monitoring VM) are only in those groups, not in `windows`, so the
  destroy, snapshot, patching and demo switch jobs never touch them, and
  the Linux job can never shut down the hypervisor (same credential) or the
  AAP running it. A name outside the group fails the run without action.
- Applied on v32 (Job 431 — Deploy UseCase AAP content, project synced to
  `d4dc9c8` by update 430): JT 65 Shutdown Windows VM, JT 64 Shutdown Linux
  VM, surveys and labels verified. Not run (all targets off except the
  monitoring VM, which must stay on).
- Ad hoc ping (v32 ad hoc 435) to the monitoring VM with the automation key
  credential: permission denied (publickey). The Linux job cannot shut that
  VM down until its access is decided. Unverified: the AAP VM of the AD demo
  (off; AutoDeploy installs the same key on AAP VMs), both shutdown paths
  end to end.

## 2026-11-27 (CET): demo switch fails when a VM does not shut down, version 2.3.1

User request (2026-11-27, CET): "Fix the bug anyway". Bug evidence: Job 407
(Disconnected Windows - switch demo to Windows Patching, v32, 2026-11-25
about 01:48 CET) reported "changed" for shutting down win-ad, but libvirt's
log shows win-ad kept running. Cause: the shutdown loop's
`failed_when: rc != 0 and 'is not running' not in stderr` is false for every
`virsh shutdown` that returns rc 0. ansible-core marks a task as failed when
its `until` retries run out, but an explicit `failed_when` result overrides
that (`executor/task_result.py`, `is_failed` reads `failed_when_result`), so
the exhausted loop passed silently. Reproduced locally with a stand-in
`virsh` (always rc 0) on ansible-core 2.16.19 and 2.20.0: old task "changed",
play continues; new task fails after the last retry; "domain is not running"
(rc 1) still passes.

Fix (agent choice, routine): `failed_when: "'is not running' not in
demo_shutdown.stderr"`, the same condition as `until`, so the task fails
when the VM is still running after `snapshot_shutdown_retries` presses and
the chosen demo's VMs are not started. No extra task.

Implementation commit: `4f2713a` (2.3.1). Not run on the hypervisor.

Not done: the in-guest shutdown (decision 2026-11-26, `shutdown.exe` over
WinRM in `playbooks/shutdown-windows.yml`) is not applied to the demo switch:
its job template carries the hypervisor machine credential, and a job
template carries one machine credential (2026-11-26 entry). Open decision
in `TODO.md`. The snapshot playbook's wait loop
(`playbooks/windows-vm-snapshot.yml`, "Wait until every Windows VM is shut
off") has the same `failed_when` and the same silent exhaustion; not changed
(outside the request).

### Windows receipt first-draft boundary — 2026-12-13 (time unknown, CET)

Implementation captures selected NetworkManager profile bytes/ownership and
activation, exact AAP NIC attachments, isolated-network flags/definition, and
newly created BIOS VM identities. It refuses pre-existing orphan disk paths and
current/persistent DHCP MAC/IP collisions before tracked changes. Removal
preserves pre-existing guests, unrelated network consumers and unrelated DHCP
rows on an unchanged existing network; later selected-state edits require
reconciliation. Earliest complete baselines survive repeat deployments.

The parent implementation stream confirmed that this first draft must refuse
new UEFI creation before tracked changes. The shared VM role currently delegates
NVRAM-path selection to libvirt, leaving no explicit before-creation file
provenance. No new storage-path architecture was selected. Existing UEFI guests
are preserved; ordinary non-receipt deployment stays compatible. Full UEFI
receipt/removal readiness remains unimplemented. This is source work, not a
live deployment or removal. Implementation commit: pending parent publication.

### Explicit tracked UEFI NVRAM and prior-receipt loading — 2026-12-13 (time unknown CET)

The initial BIOS-only limitation above is superseded by the coordinating stream's
concrete AD/Windows UEFI requirement. Existing community.libvirt 2.4.0 supports
`boot: uefi` with `boot_opts.nvram`; the shared VM role now accepts an opt-in
new-guest path under its existing VM directory and refuses any pre-existing
file/link before DHCP or disk changes. Windows tracked specs bind that path,
capture its absence, verify actual XML/file identity, and record optional scalar
`nvram` provenance for generic retirement. Untracked callers retain defaults.
No directory, credential, service or alternate provisioner is introduced.

The prior JSON receipt is now loaded under a separate include_vars name and
selected explicitly into a fact. This prevents an initialized set_fact value
from shadowing include_vars and hiding prior creation evidence on repeat runs.
A native regression covers the real loader/spec/capture expressions. These are
source fixes, not live deployment/removal acceptance. Commit: pending parent
publication.
