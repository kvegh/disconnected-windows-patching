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
- **In-guest shutdown in the demo switch** (open decision, 2026-11-27): win-ad
  ignores the ACPI power button; the demo switch now fails visibly instead of
  starting the patching VMs. A `shutdown.exe` over WinRM inside
  `playbooks/demo-switch.yml` needs the Windows credential, but its job
  template carries the hypervisor machine credential (one machine credential
  per job template). Until decided: run "Shutdown Windows VM" for win-ad
  first.
- **Snapshot shutdown retry finding** (existing November 27 history):
  `playbooks/windows-vm-snapshot.yml` still uses the older `failed_when`
  condition in its shutdown wait. The demo-switch correction did not change
  this task. Its documented retry-exhaustion risk remains unresolved;
  successful runs do not establish the failure branch. Any correction and
  focused verification need their own authorized implementation scope.
