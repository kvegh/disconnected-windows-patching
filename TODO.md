# TODO

Deferred summaries; resume only with user direction. Scores are agent estimates.

- **Remove the own Windows firewall rule** (user decision 2026-12-23,
  **7/10**): VMs on internal and disconnected networks have no firewall; the
  shared AutoDeploy job "Configure Windows OS" turns the Windows firewall off
  (AutoDeploy 2.13.1). The firewall rule task in
  `playbooks/repositories-setup.yml` and its private input
  `repository_firewall_remote_addresses` (secrets `hosts.yml`) are dead code.
  Remove both and their references; the user approved the removal and
  reviews this repository.
- **Isolated execution node** (`bead-wd-0gnz.45.2`, **6/10**): replace the AAP
  VM's second NIC with an execution node after capacity/mesh review. Verify
  intended jobs reach isolated targets before removing the existing shortcut.
- **Remaining verification boundaries**: full eight-stage runs passed on
  November 24, December 5 and December 8–9; the last used 2.4.0 and the shared
  VM role (README evidence). The old first-deploy checklist is historical,
  not a current deployment blocker. Targeted stage reverts were demonstrated
  before the 2.4.0 filename change; exhaustive newer revert/destroy coverage
  and the online-activation branch remain unestablished by those receipts.
- **Repeat-run review** (`bead-wd-0gnz.58`, **8/10**): on authorized targets,
  run the agreed operation twice, fix unexpected repeat changes and record
  outcomes. Preserve unrelated resources; earlier narrow tests do not complete
  this deferred campaign.
- **Formal after-rewrite review** (`bead-wd-0gnz.60`, **8/10**): agree scope
  on resumption, apply the current full [review policy](https://github.com/kvegh/Agent_generated_code_review/blob/main/README.md),
  and publish dated findings, fixes and verification gaps. Existing development
  checks do not establish formal acceptance.

- **Active Directory extension**: moved to `kvegh/AAP-ActiveDirectory`
  (2026-11-23); the old AD code is in the Git history (`archive/` at `3b60eaa`).
- **Apply and test the demo switch workflows** (2.5.0 / private 1.8.0, user
  decision 2026-12-12): the switch now runs AutoDeploy's generic "AutoDeploy -
  Shutdown VMs" (guest shutdown over WinRM, then ACPI, then power off), which
  replaces the in-guest-shutdown open point of 2026-11-27. Not applied to any
  AAP yet: needs a "Deploy UseCase AAP content" run (per-run approval) on an
  AAP whose base content has "Shutdown VMs" and whose AutoDeploy
  vault reads both use case repositories, then one switch in each direction.
  Check there that the managed VMs on the isolated network are reached over
  WinRM by the AutoDeploy job; if not, they fall through to ACPI/power off.
  The same apply removes the shutdown and destroy job templates (2.5.4 /
  private 1.9.0, `state: absent`); retire is then "Retire VMs",
  also untested for this use case.
- **Apply and test the cold stage snapshots** (2.6.0 / private 1.10.0, user
  decisions 2026-12-12): "Shutdown VMs" before every snapshot
  node, no quick run. Not applied to any AAP yet: needs a "Deploy UseCase AAP
  content" run (per-run approval), then one full Deploy and test run. Check
  there that the managed VMs are shut off within the generic job's escalation
  and that each snapshot node passes its shut-off check.
- **Apply and test 2.7.0 to 2.15.1** (not approved yet, review step 5): none
  of these versions has run live (AutoDeploy VM jobs, isolated network job
  templates, usecase-infra workflow, shared "Configure Windows OS" and
  "Record Windows KB" with the CMDB KB table, proof checks, WSUS guards,
  `community.libvirt.virt`, rerun-safe activation NIC, EULA standing
  approval). Prerequisites: reapply AutoDeploy Base (stage 70, AutoDeploy
  2.8.0 or later) on the target AAP; the target AAP runs on the hypervisor of
  the four VM definitions. Since AutoDeploy 2.11.0 the deployer only creates
  AAP objects, so start "Deploy windows_patching Infrastructure" explicitly.
  Then the clean redeploy order in the README and one full Deploy and test
  run; check the proof asserts and the CMDB KB records (before patching may
  show "unknown" if a base image lists no RollupFix package).
- **Runtime gaps** (README "Runtime baseline"): verify that `pywinrm` is in
  the EE `ee-proj-aap-cac` 2.0.0; no EE build definition was found.
- **AAP object removal**: AutoDeploy 2.10.0 added the generic "Retire AAP
  UseCases"; it is not yet verified for this use case. The private README
  lists the owned and shared objects.
