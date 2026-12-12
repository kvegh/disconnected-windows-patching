# TODO

- **AAP execution node inside the isolated network** instead of the second
  NIC of the AAP VM (documented shortcut 1). A separate execution node VM in
  the isolated network, joined to the AAP mesh, so the AAP VM is not bridged
  into the disconnected network. Costs: one more VM (hypervisor memory), mesh
  configuration, an instance group for the internal job templates. Tracked as
  bead-wd-0gnz.45.2.
- **Remaining verification boundaries**: full eight-stage runs passed on
  November 24, December 5 and December 8–9; the last used 2.4.0 and the shared
  VM role (README evidence). The old first-deploy checklist is historical,
  not a current deployment blocker. Targeted stage reverts were demonstrated
  before the 2.4.0 filename change; exhaustive newer revert/destroy coverage
  and the online-activation branch remain unestablished by those receipts.
- **Broad repeat-run campaign and formal review** remain deferred. Narrow
  passing tests do not authorize or complete either campaign.
- **Active Directory extension**: moved to `kvegh/AAP-ActiveDirectory`
  (2026-11-23); the old AD code is in the Git history (`archive/` at `3b60eaa`).
- **Apply and test the demo switch workflows** (2.5.0 / private 1.8.0, user
  decision 2026-12-12): the switch now runs AutoDeploy's generic "AutoDeploy -
  Shutdown VMs" (guest shutdown over WinRM, then ACPI, then power off), which
  replaces the in-guest-shutdown open point of 2026-11-27. Not applied to any
  AAP yet: needs a "Deploy UseCase AAP content" run (per-run approval) on an
  AAP whose base content has "AutoDeploy - Shutdown VMs" and whose AutoDeploy
  vault reads both use case repositories, then one switch in each direction.
  Check there that the managed VMs on the isolated network are reached over
  WinRM by the AutoDeploy job; if not, they fall through to ACPI/power off.
  The same apply removes the shutdown and destroy job templates (2.5.4 /
  private 1.9.0, `state: absent`); retire is then "AutoDeploy - Retire VMs",
  also untested for this use case.
- **Apply and test the cold stage snapshots** (2.6.0 / private 1.10.0, user
  decisions 2026-12-12): "AutoDeploy - Shutdown VMs" before every snapshot
  node, no quick run. Not applied to any AAP yet: needs a "Deploy UseCase AAP
  content" run (per-run approval), then one full Deploy and test run. Check
  there that the managed VMs are shut off within the generic job's escalation
  and that each snapshot node passes its shut-off check.
