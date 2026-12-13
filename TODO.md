# TODO

Source record IDs identify the deferred-work migration; continuation does not
require the original Beads database. Necessity scores are agent estimates from
the 2026-12-13 review, not new priorities or execution approvals.

- **AAP execution node inside the isolated network** instead of the second
  NIC of the AAP VM (documented shortcut 1). A separate execution node VM in
  the isolated network, joined to the AAP mesh, so the AAP VM is not bridged
  into the disconnected network. Costs: one more VM (hypervisor memory), mesh
  configuration, an instance group for the internal job templates. Source:
  `bead-wd-0gnz.45.2`; necessity **6/10**; deferred. Resume only on user direction,
  after checking current capacity and mesh/instance-group prerequisites. Acceptance
  must show the intended jobs reach the isolated targets through the execution
  node and the AAP VM no longer needs that network's NIC. Preserve the documented
  shortcut until its replacement is authorized and verified.
- **Remaining verification boundaries**: full eight-stage runs passed on
  November 24, December 5 and December 8–9; the last used 2.4.0 and the shared
  VM role (README evidence). The old first-deploy checklist is historical,
  not a current deployment blocker. Targeted stage reverts were demonstrated
  before the 2.4.0 filename change; exhaustive newer revert/destroy coverage
  and the online-activation branch remain unestablished by those receipts.
- **Broad repeat-run/idempotency review** — source `bead-wd-0gnz.58`, necessity
  **8/10**; deferred. When the user resumes this project's part of the campaign,
  confirm the exact current source, runtime and authorized targets. Run the
  intended operation twice, investigate every unexpected second-run change and
  record fixes and actual outcomes in the repository's verification documentation.
  Preserve unrelated resources and existing per-run approvals. Narrow passing
  fixtures or historical repeats do
  not authorize or complete this broader campaign.
- **Formal after-rewrite review** — source `bead-wd-0gnz.60`, necessity **8/10**;
  deferred. Resume only on user direction, using the then-current full
  [review policy](https://github.com/kvegh/Agent_generated_code_review/blob/main/README.md)
  and this project's actual source/version. Agree the concrete review and test
  scope, use existing approved tooling, and obtain approval before installing
  any missing tool. Publish the dated findings, fixes, checks and remaining gaps
  in this repository. Development checks and narrow passing runs are separate
  evidence and do not establish formal-review acceptance.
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
