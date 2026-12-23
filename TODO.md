# TODO

Deferred summaries; resume only with user direction. Scores are agent estimates.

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
- **Apply and test 2.7.0 to 2.12.0**: none of these versions has run live
  (AutoDeploy VM jobs, isolated network job templates, proof checks, WSUS
  save on change, `community.libvirt.virt`). Next safe step after approval:
  one content apply, the clean redeploy order in the README, one full Deploy
  and test run with the proof report.
- **Runtime gaps** (README "Runtime baseline"): verify that `pywinrm` is in
  the EE `ee-proj-aap-cac` 2.0.0; no EE build definition was found.
- **AAP object removal**: AutoDeploy has no use-case removal from AAP (user
  direction 2026-12-17: out of current scope). Removal of the owned AAP
  objects is unimplemented and unverified; the private README lists them.
