---
name: diffliquidtwin
description: Build liquid-cooling scenes, run supported simulations, and inspect saved numerical results in linked 3D views and charts through RDA Cooling Lab.
---

# RDA Cooling Lab

Use the connected service for modeling, simulation and saved-result exploration.
Platform supplies tools/UI/storage; Engine supplies physics. Read tools/list and
describe_hall for actual capabilities. Installing this thin plugin does not
upgrade its backend. This guide covers ordinary modeling and safety; see the
[advanced reference](references/advanced.md) for detailed co-modeling checks,
Python analysis and differentiable tasks.

The packaged Plugin **0.5.12** release pairs with Platform **0.13.11** and
Engine **0.12.8**. Use the Wave 18 modeling and sampling guidance below only
where the connected service supports it. Wave 16 and Wave 17 guidance likewise
depends on service capabilities. The accepted-state publication bridge is a
Python method, not a new MCP tool. The finalized Platform contract has 43 tools
(`API_VERSION = 4`), brief orientation in `InitializeResult.instructions`, and
one Hall UI resource, `ui://diffliquidtwin/hall/{version}/{digest}`. Discover the
URI from `open_hall` metadata rather than pinning it. Named tools work without
an App panel. Read `describe_hall(section="readProjections")` for payload
selectors or omit `section` for the full capability document; neither requires
`sessionId`. Confirm the actual schema before using newer options: the tool
count and API version alone do not establish feature availability.

## Simulation scope and physical evidence

This package supports differentiable thermo-hydraulic simulation and
simulation-driven analysis/optimization. Solver-free external BI uploads are
outside scope. `run_analysis` needs executable inputs: an initialized Hall
draft, explicit Hall `model` inputs, a solver-backed scene, or a solver-backed
saved run selected with `sourceRunId`.
`publish_result_fields` and `publish_artifact` require
both a simulation/solver-backed anchor and an explicit simulation-derived
content relationship; an unrelated run ID or unused solver model is insufficient.
Simulation input/load-schedule charts and saved-run postprocessing remain valid
when their `simulationSource` matches the [provenance rules](references/advanced.md#publication-provenance).
Never catch or swallow `ValueError` from `ctx.publish`,
`ctx.publish_solver_state` or `ctx.publish_artifact`; let the job report the
validation failure.

Use `thermal_transport.model = "conservative"` (the default) for fixed liquid
inventory, stopped-flow conduction, resolved flow reversal, local energy storage
or four-port chiller heat rejection. It models sensible heat, not filling,
draining or phase change. Choose `"reduced"` explicitly to reproduce historical
outlet and node-mixing laws, not for spatially resolved low- or zero-flow
transport. A coupled chiller or `chiller_condenser_side` requires conservative
transport.

Conservative scene export derives routed pipe inventory from the inner bore and
route length. A two-port `Tank` can derive liquid inventory with
`source.basis="3d-instance-geometry"`; this is a model assumption, not a
measured volume. A one-port `ExpansionTank` is a mechanical pressure reference,
not a liquid passage; its chassis does not define `thermal_geometry`, and
conservative transport does not support `network_volumes`. The cushion uses
separate Engine parameters, including `total_volume` (default 0.10 m³) and
`initial_liquid_volume` (default 0.03 m³). Strict equipment such as HX/CDUs,
chillers, towers, CRAH coils and cold plates needs declared `thermal_geometry`
or an explicitly selected `referenceInventory` assumption with recorded
provenance. Do not use bounding boxes as a substitute for passage inventory.
Author `volume_m3`,
`flow_area_m2`, `length_m` and `source` per passage. Omit both `cells` and
`cell_edges` to let Engine preparation choose the mesh; specify either to pin
it. On aligned uniform grids with balanced counterflow, the high-NTU upwind
effectiveness ceiling is `N/(N+1)` for `N` cells per stream. Refine or qualify
the mesh for the intended operating envelope. See
[thermal inventory and meshes](references/advanced.md#author-thermal-inventory-and-meshes).

For pump NPSH, use `inletArea` first, then `suctionDiameter`, then an explicit
`scenario.safetyLimits.pumpInletDiameterM`. Otherwise use the suction-end bore
of a uniquely adjacent pipe (its `outlet_diameter` if the tapered outlet meets
the pump). Without one of these sources, suction area is unavailable; there is
no default pump suction bore.
A configured NPSH constraint with unknown suction area has incomplete safety
coverage and cannot establish `safe=True` or `safetyFeasible=True`; provide
suction geometry before claiming safety.

Read `differentiationStatus` and `differentiationReason`:
`differentiable | saturated | non_differentiable | unavailable` distinguish
smooth dependence, authoritative smooth zero-slope saturation, switching/kinks
and missing derivative evidence. Missing derivatives must never become numeric
zero. These states are independent of `gradientQualification`; a status alone
does not certify trajectory-gradient accuracy.

## Sessions, sources and recovery

Call `open_hall` first for a new modeling request so the user can see the live
workbench before modeling starts. It creates an independent writable experiment
with `starter='blank'` by default. Pass `starter` only if the user explicitly
requests a named reference Hall (`schematic`, `vera-rubin-nvl72` or `dsx-v2`);
check the connected schema and `get_hall.starterTemplates` rather than assuming
an older service supports this workflow.

Retain `sessionId` and pass it to stateful calls. Reopen an existing experiment
with that `sessionId`, not a fresh blank workspace. Login and MCP transport do
not choose an application session. `list_workspaces` finds retained experiments.
`workspaceId` opens read-only; `sourceWorkspaceId` copies inputs into a writable
workspace without historical results. Do not combine `starter` with a session,
workspace, source workspace or source scene selector.

On Wave 17 services, `open_hall(sessionId=..., name="DH01 Cooling")` renames
that writable workspace in place. Omit `name` to reopen without renaming. A
rename is a write subject to the Co-Pilot guards below, not a workaround for a
read-only session or paused AI. If the workspace is still `Untitled experiment`,
`create_scene` can adopt the scene name as the workspace name (truncated to 80
characters) without making scene saves depend on the rename. It does not replace
an existing custom workspace name.

For a new workspace, supply a fresh `clientRequestId` when the schema supports
it. If the creation response is lost, retry the same creation request with the
same ID. The service durably reuses the created workspace and issues fresh
viewer proof instead of creating a duplicate. Use a different ID for a distinct
creation, and use `sessionId` for ordinary reopening. For other timed-out writes
or job submissions, read actual state before retrying.

Keep current inputs, displayed immutable results and camera independent. The
Co-Pilot edit lease is workspace-scoped; the viewer is bound to a session and
may be read-only. Only the current writable viewer can **Pause AI** or
**Take over** and later choose **Allow AI**. Reads, view navigation and
`validateOnly=true` checks do not acquire the edit lease. If a write returns
`user_paused_ai`, stop writes and wait for **Allow AI**; never open another
session to bypass the pause. After handoff, read `recentHumanEdits` with
`get_hall` or `get_scene` and reread the actual targets. An unacknowledged
human edit can cause `revision_conflict`; acknowledge with a target read or a
matching revision and reconcile changes and deletions before proceeding.
Partial, auto-folded and rejected reads do not acknowledge the handoff; use
pages for inspection and the matching revision guard for the reviewed edit.
On conflict, rebase only the intended change. Never replay stale writes or
recreate deleted targets without user direction.

Use `expectedRevision` from `get_scene(sceneId).revision` on scene updates,
deletes, scenario saves and scene execution. Copy in place through
`create_scene(sourceSceneId=..., expectedRevision=...)`; to fork into a writable
experiment, use `open_hall(sourceWorkspaceId=..., sourceSceneId=...,
expectedRevision=...)`. Do not send a scene revision without a scene source.
Use `get_hall().draftRevision` as `expectedDraftRevision` when editing or
executing current Hall draft inputs. Both guard fields are advertised on
`run_analysis` and the six differentiable tasks; choose the guard for the
actual input source, not the panel's displayed result. Immutable `sourceRunId`
variants do not use the draft or scene guard. For a confirmed `delete_simulation`,
pass the run's `resultFieldsRevision` as `expectedRevision`, including `0` when
unpublished. For `delete_artifact`, use the artifact's own revision.

Use explicit `sceneId` for a current ordinary scene and `sourceRunId` for a
deliberate saved-run variant. For `run_analysis` without `sceneId`, `sourceRunId`
or `model`, an ordinary scene selected in model mode supplies the inputs;
otherwise the initialized Hall draft supplies them. To intentionally analyze the
Hall draft from that scene, first return to the draft with
`focus_hall(sceneId=null)` and use its reviewed `expectedDraftRevision`. Merely
displaying a saved result does not select that result's inputs. A Python analysis
needs its execution code; a source ID alone cannot repeat arbitrary analysis
controls. Reopening a panel does not authorize another computation.

## Author 3D geometry

- **Ports.** In equipment-local coordinates, place each coupled port on its
  intended outer face: set the normal-axis coordinate `i` to
  `±dimensions[i] / 2`, keep the other coordinates within the face, and set
  `direction` to the outward unit normal (for example, `[1, 0, 0]` on `+X`).
  Keep all port positions inside or on the equipment box; do not bury coupled
  ports inside it. The equipment's `rotationY` rotates the port and its direction
  together. For a `solverExport.boundaryConditions` port target, escape each
  equipment and port ID segment independently (`%` → `%25` first, then `:` →
  `%3A`), then join them with a literal `:`. For example, equipment `CDU:01`
  and port `in%a` yield `CDU%3A01:in%25a`. Pipe endpoint `{equipmentId, portId}`
  fields still use the exact authored IDs.
- **Roles.** Reserve `role="enclosure"` for architecture such as shells, floors,
  partitions and aisle containment (for example, `raised_floor`, `hac_frame`,
  `hac_panel`), never for equipment skids. Use `process` for process equipment
  and `context` only for unmodeled spatial references (for example, a visual-only
  `cable_tray`). Author modeled skid, CDU and facility sub-equipment with
  `role: 'process'` and `parentId` pointing to its owning assembly. The service
  infers roles for known kinds only when the item is unported, unbound and has
  no explicit role. Authored roles are preserved; check `coverageReason`
  separately. See [part coverage](references/advanced.md#check-part-coverage).
- **Datum and floors.** Use world `y = 0` as the ground datum. Ground-seated
  equipment should have `bounds.min.y >= 0` (for a centered body, set
  `center.y` to half its height). Treat a raised floor as a separate elevated
  enclosure. Leave room for the full pipe diameter and clearance below the
  deck underside; do not route through a solid slab. On services supporting
  these modes, `Full` keeps floors opaque, `Cutaway` makes decks above
  lower pipes or equipment translucent, and `Inspect` peels obstructing slabs
  when inspecting a below-deck target or route. Visibility is not clearance.
- **Routes.** Use `exact` for authored waypoints: the service retains the path,
  so have the pipe leave each port along its outward direction, regardless of
  route point order. Check the full pipe envelope against equipment and solid
  barriers. Use `auto` to join declared ports around obstacles. Default auto
  layers stay above the ground datum by the routing clearance; use explicit sub-datum
  `layerHeightsM` or sub-datum endpoint ports only for intended below-ground
  routing. Below a raised deck does not necessarily mean below ground.

### Verify geometry readiness

After every `create_scene` or `update_scene`, check the receipt's
`diagnostics.geometryWarningCount`. If it is positive or missing, read
`get_scene(sceneId).diagnostics.geometryWarnings` before proceeding. To inspect
resolved geometry, read the `scene` field from
`get_scene(sceneId, includeProjected=true)`. Use the Readiness menu, when
available, to highlight the implicated equipment, pipes or port owners. Resolve
or report advisory warnings before handing off or running the scene. Missing
diagnostics mean unknown, not zero; zero warnings, a successful save or a solve
do not prove clearance.
Check `describe_hall` and the connected schemas for support on older backends.

## Naming and group kinds

For new `name` and `title` values on workspaces, scenes, groups, equipment,
pipes, models, scenarios and artifacts, default to concise English engineering
names (`DH01`, `HAC-03`, `CDU-01`, `Row-02L`), regardless of the conversation
language. Use another language only if the user explicitly requests it for the
names. Keep `name` local: do not repeat `kind`, the parent path or `lifecycle`
in it. For example, use `HAC-03` under `DH01`, not `DH01 HAC-03`, and `R14`,
not `R14 · planned rack`. Use stable, scene-unique IDs and `parentId` for
hierarchy; use `equipment[].lifecycle` (`installed`, `planned`, `reserved`;
default `installed`) for planning state.

Put authored equipment design loads in optional `properties.designLoad`, not in
`equipment.name`. For example, `{"liquidKW": 80, "airKW": 20, "totalKW": 100}`
records the design split and total, all in kW. This is design metadata, not a
load schedule or a computed heat reading. `update_scene` merges nested
`properties` objects recursively: omitted keys remain, arrays and other
non-object values replace the old value, and a `null` value deletes its key.
A partial `designLoad` patch is valid only if the merged record still has
`liquidKW`, `airKW` and `totalKW`. Supply all three when creating it, or use
`{"properties": {"designLoad": null}}` to remove the whole record.
Prose-stuffed equipment names can trigger non-blocking readiness warnings; do not
rewrite legacy names just to read or inspect an existing scene.

Use `groups[].kind` (default `group`) to distinguish logical organization from
physical space:

- `folder` and `system` organize the hierarchy without their own 3D bounds or
  spatial labels, even when their descendants have geometry.
- Spatial group kinds describe physical areas, such as halls, rooms, aisles,
  zones and rack rows. Use the exact kinds advertised by the connected schema
  (for example, `hall`, `aisle`, `zone` and `row`; use `room` or `rack_row`
  only if advertised). An empty group with no spatial descendants does not
  create a placeholder 3D box.

Check `describe_hall` and the connected scene schema before using newer kinds
such as `folder` and `system` on an older service. Neither group kind nor
lifecycle determines solver participation.

## Build and run ordinary scenes

Use `create_hall` for parameterized rooms. For a custom `cooling-scene/v1`
model, work in vertical slices. Separate **geometry** (equipment, groups and
routes), **attachments** (`parentId`, port endpoints and exact solver-to-spatial
bindings) and the optional flat V3 **`solverModel`**. These are modeling roles,
not three new top-level fields. The configuration panel reads V3 component
parameters; change the graph with an explicit scene patch. Hall draft
`parameters` and supported `componentParameters` are editable separately.

1. **Show the footprint first.** Aim to commit the campus bay/zone footprint
   and primary plant anchors in the first minute with `create_scene(show=true)`.
   Retain `sceneId` and `revision`, not just the panel's displayed name.
2. **Complete one system or hall at a time.** Use revision-guarded
   `update_scene` batches for equipment, attachments and routed supply/return
   pipes. For example, complete a hall's secondary loop before adding its
   primary tie-in. After each commit, retain its revision, check
   [geometry readiness](#verify-geometry-readiness), and review
   [that revision's delta](#present-retain-and-clean) before sending the next
   batch. Declare `equipment[].role` (`process`, `enclosure`, `context`) and `ports[].termination`
   (`coupled`, `capped`, `drain`, `vent`, `standby`, `external`) intentionally.
   Only unconnected `coupled` ports count as missing links; a termination is
   not a boundary-condition declaration. Geometry uses metres and `rotationY`
   radians. Follow the [3D geometry rules](#author-3d-geometry) for ports,
   floors and routing.
3. **Bind and verify that slice.** Attach or extend a single-loop `solverModel`
   (or generate it with a supported `solverExport`). Read
   `get_scene(sceneId, includeProjected=true)` for the authored `document`,
   projected geometry in `scene` and exact diagnostic IDs. `includeProjected`
   defaults to `false`; omit it when you only need the document or diagnostics.
   Read `get_hall(sceneId=..., includeConfiguration=true)` for effective configuration.
   Do not treat slim `create_scene`/`update_scene` receipts as scene documents.
   Check [solver readiness](#verify-solver-readiness) and reconcile
   `unmappedEquipmentIds`: enclosures, unmodeled context and assemblies covered
   by mapped parts do not need fake bindings. An empty unmapped list before
   model attachment proves no coverage.
   Use `configure_scenario(sceneId=..., config=..., validateOnly=true)` to check
   the executable single-loop slice without saving or solving it. If earlier
   slices are not yet connected, validate against the intended slice, not a
   guessed campus-wide configuration.
4. **Join the campus and validate again.** Tie completed slices into the campus
   headers and validate the combined model and full scenario. Save the reviewed
   `config` with `configure_scenario(sceneId=..., expectedRevision=..., config=...)`;
   use its returned revision for `run_simulation` when the user requests a run.
   Static validation is not a result.

Attach an executable supported solverModel, or use advertised solverExport for
two-port devices (including crah_coil and cooling_tower), four-port
heat_exchanger/CDU and chiller, and one-port expansion_tank. HX ports use
secondary_in/out (or in/out) plus primary_in/out; chiller uses evap_in/out and
cond_in/out. Compact owners use `thermal_geometry.primary` for HX/CDUs or
`thermal_geometry.condenser` for chillers, with `primary_fluid` for the compact
companion. Explicit `primary_hx_mapping` or `chiller_coupling` bindings use the
companion edge's own geometry and liquid. Hall rejects an owner-side
`primary_fluid` override when it binds an explicit companion edge; set `fluid`
on the companion passage/circuit instead. See
[companion passage rules](references/advanced.md#bind-four-port-companion-passages).
Keep `nodes`, `components`, `observations` and `couplings` separate in
`solverModel.metadata.spatialMapping`.
For an HX, an unassigned primary companion can inherit the secondary's spatial
owner. If the primary explicitly maps to another object, do not count it in the
secondary object's `solverEdgeIds`. Use the exact solver passage ID to inspect
its results. Follow the [solver input rules](#solver-inputs-for-sealed-and-open-circuits)
for pressure boundaries and pipes. Follow the [inventory rules](#simulation-scope-and-physical-evidence)
for strict equipment and tanks. Reference assumptions remain engineering
idealizations, without OEM calibration. Reference equipment may remain visual-only.

For parameterized DSX rooms, coolingSystems selects ["TCS","HTFW"],
["TCS","HTFW","MTFW","CW"] or ["CHW","CW"]. primaryPlantMode selects
prescribed_boundary, dedicated_plant or shared_plant. shared_plant requires
solveScope=facility and sharedPrimaryLoop=true; conflicting authorities fail.
CRAH water coils, economizer HX, chillers and towers are solved where active;
air ducts remain visual context. Discover support before editing older services.

Import time-varying curves with `import_load_profile`, then snapshot them with
`bind_load_profile`; importing alone never changes the draft. Declare
`basis="it" | "liquid" | "air"`, units, interpolation, and total/per-member
allocation. Discover exact target IDs from the model:
- `liquid` requires TCS and facility/hall/DU/SU/rack/tray targets.
- `air` requires MTFW or CHW and facility/hall/DU/`target.kind="crah"`.
  Rack, SU and tray bindings are invalid for this basis.
- `it` uses the IT hierarchy and rejects CRAH. Liquid-only applies
  `liquidFraction`; hybrid adds the remaining fraction across the serving
  Hall/DU coils. Disjoint rack/SU profiles add their air shares once.
  Standalone CHW+CW sends all IT power to coils (facility/hall/DU/rack scope,
  with no cold plates).
Choose one binding form:
- Container scope: pass `target={"kind": "facility"|"hall"|"du"|"su"|"rack", "id": ...}`
  with `bindings` omitted, plus `allocation="total"|"per-member"` and, for a
  multi-series source, `seriesId`. The service expands the container into load
  entities. Use discovered IDs; facility scope may omit `id`. Leaf `tray` and
  `crah` targets are also available subject to the basis rules above.
- Explicit leaves: pass `bindings=[{"seriesId": ..., "entityIds": [...],
  "distribution": "total"|"per-member"}]`. Each `entityIds` entry must be an
  actual leaf coldplate, rack or CRAH ID compatible with the declared basis.
  Facility, Hall, DU and SU container IDs are invalid here; use `target` for
  expansion instead. Top-level `allocation` does not replace each binding's
  required `distribution`. Optional weights apply only to total distribution.

`bindings=[]` unbinds the profile; it does not request container expansion.
Stage the binding by reading `get_load_profile(previewOnly=true)` and the
current Hall draft. Review source, series, target and allocation, then call
`bind_load_profile(validateOnly=true)` with the reviewed
`expectedProfileRevision` and `expectedDraftRevision`. Apply with the same
inputs and guards only after review. A conflict does not apply the binding;
keep the staged intent, reread both revisions, compare the current source and
bindings, and revalidate the reconciled change before applying. In the panel,
the prepared source and target remain available for review; do not silently
replace the staged revision and resubmit. Hybrid liquid+air and standalone air
allocations conserve total IT power; do not manually add a second air copy.

### Choose steady-state or transient execution

For steady-state, worst-case operating-point or envelope design checks, use
Engine `solve_conservative_steady` inside `run_analysis` and publish the accepted
state with `ctx.publish_solver_state`. Before submitting code that calls this
bridge, check `describe_hall` on the connected backend for the method under
`corePythonAPIs.analysisContext.methods` and the reserved IDs under
`reservedResultFieldIds`. If the method or reserved IDs are not advertised,
report that bridge support is unconfirmed; do not write those IDs with
`ctx.publish` or `publish_result_fields`. Both raw publication paths use
`allow_automatic=False`. See
[accepted solver states](references/advanced.md#publish-accepted-solver-states)
for the signature, fields and coverage rules. A steady envelope checks the
chosen operating points, not transient peaks or continuous-time safety.

For dynamic events (for example, a load step, pump trip or recovery), use
transient `run_simulation` with the scenario's schedules. Prefer JSON
configuration for ordinary simulation. In `run_analysis`, use `ctx.topology()`
for a fresh pre-event baseline (fixed DSX isolation, no dynamic events even at
`t=0`) and `ctx.simulator(parameter_apply=...)` for a fresh isolated transient
simulator with nominal scenario parameters and an optional callback. Keep its
`execution_observer` for managed reports. Neither call solves or replays events;
see [analysis factories](references/advanced.md#build-independent-analysis-instances).
For an existing scene, read `get_scene(sceneId)` for its saved scenario,
numerical association and revision before stage 4. Validate a complete config
against the advertised ordinary schema. Validation checks static admission
and targets without a solve, a job or an input mutation; read-only sessions may
validate. For a small edit, modify the full config just read, preserving
controls, limits, events and output times. A supplied config is not a patch;
Hall recipes and convenience patches stay scoped to Hall.

Omitting run config uses the saved scenario; explicit config is a complete
one-run replacement and saves nothing. Use `sourceRunId` for an immutable result
variant. Without a source selector, a run uses the Hall draft and cannot run an
empty workspace without explicit inputs. Retain `jobId`, poll `get_hall` or
`list_simulations` to terminal status, and inspect the saved inputs and actual
execution. A queued job or static admission is not a result.

For completed `analysis` jobs, use `list_simulations` for inline
`analysisSummary` up to 2,048 UTF-8 bytes. When `summaryTruncated: true` or
full evidence is needed, read
`get_hall(runId=..., includeConfiguration=true).configuration.analysisSummary`
instead of the retired Named `get_configuration` tool. Page that block if
folded. Never use synthetic `RuntimeError` probes to extract data.

If persistent scene settings are absent but run_simulation advertises sceneId/
config, an explicitly requested one-run experiment may still use them. Explain
that it does not save settings. Never replace a save-only request with a run or
send guessed fields to an older service.

Discover warmupSeconds, canonical initialState, SI boundary/actuator events,
controllers, observations and optional meshQualification from the connected
schema. For a generic multi-hall campus scene, choose either `config.recordIntervalS`
(saved-sample cadence in seconds, independent of integration `dt`) or explicit
`config.timesS`, never both. Changing `dt` preserves explicit output times.
For parameterized Hall inputs, `recordIntervalS` must be a multiple of `dt`.
Leave headroom below `MAX_FIELD_CELLS = 8_000_000` for the combined scene; see
[campus sampling](references/advanced.md#sample-a-generic-campus-scene) for the
budget and an example. Correct invalid dependent times rather than trimming events
or loosening precision.

### Solver inputs for sealed and open circuits

- **Sealed secondary (TCS) loop:** Use one `expansion_tank` per sealed hydraulic
  circuit. In a flat model, connect it from a dedicated `0 Pa` mechanical-only
  reference node to an unfixed liquid node. The gas cushion sets liquid pressure;
  do not add a fixed liquid pressure datum anywhere in that circuit. The
  mechanical reference is not a reservoir and has no liquid temperature.
  With one-port `solverExport`, the exporter creates the reference for you;
  use `boundaryConditions: []` if the model has no other boundaries to declare.
- **Open fixed-pressure boundary:** Prescribe `temperature` in kelvin at every
  fixed-pressure liquid node that can feed the network, including on flow
  reversal. An initial temperature is not a boundary condition. Use
  `preflight_model` diagnostics to distinguish a missing declaration from
  a valid outflow-only boundary; see [boundary checks](references/advanced.md#check-pressure-boundaries-and-pipe-geometry).
- **Conservative `Pipe`:** Supply the inner `diameter` and `length` (and
  `outlet_diameter` for a taper), or the inner bore and routed length through
  scene export. Model preparation derives area and liquid volume automatically;
  omit redundant `flow_area_m2` and `volume_m3` in `thermal_geometry`. If supplied,
  Engine checks them against the `Pipe` dimensions (`rel_tol=1e-6`).
  This does not waive inventory declarations for other equipment.
- **Initial fluid temperature:** For `Pipe` and `Tank`, omit `T_fluid_init` or
  `T_init`, respectively, to inherit the mean of both declared endpoint node
  temperatures. With either declaration missing, the fallback is `298.15 K`.
  An explicit `298.15 K` opts out of inheritance; an explicit cell state takes
  precedence. See [initialization precedence](references/advanced.md#resolve-initial-fluid-temperature)
  for omitted values and independent temperatures.

### Verify solver readiness

On Wave 17 services, read the current scene's canonical `solverState`:

- `visual_only`: no solver model is bound.
- `bound_unverified`: a binding exists but preflight readiness is not established.
- `solver_invalid`: preflight rejected the model. Inspect `solverError` when
  provided; the draft may still be saved and inspected.
- `preflight_ready`: the bound model passed preflight for the applicable
  scenario and Engine contract.

`solverAvailable` is true only for `preflight_ready`. A binding, a successful
save or even a preflight pass does not prove execution or saved results.
When `solverState` is absent on an older service, check its actual validation
and run evidence rather than inferring readiness from `solverBound` or
`solverModel`. Use the authored scene for geometry inspection and an explicit
saved run for historical results.

For ordinary scenes, inspect `configure_scenario` receipt `preflight` on both
validation (`validateOnly=true`) and save. Check `pressureReferences`,
`energyStateCount`, `runtimeConditions` and `warnings` when present. Read
`get_hall(sceneId=..., includeConfiguration=true).configuration.reports.admission`
for current scene admission and `get_observation_reports(runId=...).admission`
for saved run admission. Advisory warnings can accompany a pass; a missing
`warnings` field is not an empty list. See
[preflight and warning inspection](references/advanced.md#inspect-static-preflight-and-warnings).

## Inspect results and physical evidence

Start with `get_scene(summaryOnly=true)` or `get_artifact(summaryOnly=true)`,
`get_scene(includeDocument=false)` when the authored document is unnecessary,
or `get_scene(includeSolverModel=false)` / `get_hall(includeSolverModel=false)`
when the solver graph is unnecessary. Use `get_load_profile(previewOnly=true)`
for sampled curves and filtered `list_entities` for spatial detail. Named MCP
auto-folds eligible sub-blocks over 128 KiB of compact UTF-8 JSON; at or below
128 KiB those sub-blocks keep their v4 values, subject to the requested
projection and reply budget. Recover a folded block with
`page={path,offset,limit,revision}` and follow `nextOffset` until null. Use
`describe_hall(section="readProjections")` for supported paths and the
[bounded reads and compact receipts guide](references/advanced.md#bounded-mcp-reads-and-compact-receipts)
for paging, payload limits and dedicated range options.

`get_hall(runId=..., includeConfiguration=true)` returns actual model/solver settings,
origins, initialization, clocks, execution reports and bounded evidence. Static
admission does not certify runtime convergence, safety or accuracy. Ordinary
qualification applies only to its declared observables, budgets and exact
validated inputs; reuse is not a universal scene certificate. It does not qualify
trajectory gradients. Where advertised, opt-in `gradientQualification` separately
measures Layer 1 frozen-trace reverse/forward AD versus finite differences,
Layer 2 optional geometric `dtCandidates` convergence, and Layer 3 three-grid
spatial gradient agreement (default `relativeGradientBudget=0.01`). Declare
`candidates`, two finer `references`, optional component/type `axes`, bounded
`parameters`, `observations` and common formal `timesS`. `fdStep`, `fdRtol` and
`fdAtol` control the parity check. See [policy fields and task defaults](references/advanced.md#trajectory-gradient-qualification).
Do not combine it with observable-only `meshQualification` (Engine thermal
resolution); ordinary runs without opt-in execute no gradient qualification.
Read `get_observation_reports(runId).thermal_transport.gradient_certificate`,
`get_hall(runId,includeConfiguration=true).configuration.reports.gradientAccuracy`,
or `get_task_result(jobId).result.gradientQualification` / `.gradientCertificate`.
`qualified` and `reused` cover the declared initial parameter point and measured
trajectory; `inherited_source_evidence` cannot qualify edited inputs. The result
is a measured three-grid refinement certificate, without an unbounded continuum
proof or a guarantee at distant optimizer iterates. Respect the user's compute
scope or paused studies.

Discover exact solver-node/component/observation descriptors using list_entities
kinds/query/pagination. Preserve full IDs, including colons; use discovered metric
IDs, units and unavailable nulls in query_results. Numerical results do not require
geometry. Only actual export associations or explicit physical mappings permit
3D coloring. Names, positions and matching counts cannot establish a mapping.
Multiple ports/paths need a declared measurement, not an arbitrary outlet.

Keep canonical SI fields and present engineering units: `solverTemperatureK`
(K) as °C, `solverPressurePa` (Pa) as kPa with the applicable pressure datum,
`solverFlowM3S` (m³/s) as L/min, and `externalHeatW` and
`solverHeatTransferW` (W) as kW when appropriate. Wave 17 uses flow magnitude
for its logarithmic color scale and keeps direction separate. Present
`storedEnergyJ` (J) using a suitable J, kJ, MJ or GJ scale. Read the
returned units before converting; the viewer or query may already project them.
Use the exact passage ID for heat-transfer samples, not authored `designLoad`.
Unavailable values (including mechanical-reference or unidentifiable pressures)
remain null, not zero. For historical runs, use the available projected evidence;
do not assume every newer field is present.

Safety is sampled. A violation may coexist with incomplete coverage. Distinguish
no limits, no samples, unavailable checks, unknown absolute pressure, evaluated
pass and violation. Zero alerts alone proves nothing. Read actual limit
assumptions, scope, worst margin/entity/time and sampling. Never invent a rating
or turn an arbitrary gauge into absolute pressure with an assumed offset.

The viewer's circuit filters cover TCS, HTFW, MTFW, CHW and CW. Query
temperature, pressure, drop, flow and liquidHeatKW on exact solved equipment
and route IDs. summary.entityIds remains rack-only; summary.plant carries
shared plant and gallery time series in root and non-root DU views. Chiller
sampleEdgeId selects evaporator cooling (+Q_evap); its condenser passage reports
+Q_cond, including compressor heat. CRAH/plates report positive heat absorbed
into liquid, and towers report positive rejection to ambient.

Energy evidence separates storage, external/boundary power and physical/junction/
assembly defects. HX internal exchange is not extra external heat; fan electricity
is separate from liquid heat. Storage change from formal t0 requires its recorded
baseline. Sampled power quadrature is not an integration-stage energy identity.
Do not fabricate thresholds or reconstruct constitutive duty from mixed nodes.
Inherited source observations are not predictions for edited inputs.

When advertised, query_results(report=safety|energy,limit/offset) reads detailed
scalar evidence and preserves coincident event observations. Reject combinations
with ordinary metric/entity/aggregate selectors. Follow nextOffset/hasMore;
missing historical reports remain unavailable, without hidden recomputation.

## Differentiable tasks and online assimilation

Use the six advertised tasks for calibration, observability, sensor selection,
design, controls and state assimilation. Read [advanced task contracts](references/advanced.md)
before submitting them. All support pressure, flow, temperature, Kelvin
`ode_state:` and `elec_power:` channels where physically available.
Scenario `time_resolved` aggregation preserves transient sensitivities;
`jacobianMode` selects auto/fwd/rev. Structured multi-loop design objectives
combine temperature/flow tracking, chip peaks, electrical power and scene-free
safety penalties. Compose `elecPowerWeight` + `temperatureCeilings` +
`safetyPenalty` for minimum plant power/PUE, or `thermalPowerMaximizeWeight` +
those constraints for maximum thermal capacity. Check returned
`thermalFeasible`, `thermalMargins` and `safetyFeasible` before comparing designs.
Use initial-point `gradientQualification` for the declared trajectory, then
calibrate, assimilate and optimize on the fixed mesh; it does not certify every
optimizer iterate. Publish comparative 3D fields with `publish_result_fields`
and ECharts/table evidence with `publish_artifact`.
PID controllers support `splitRange` multi-actuator bindings.

`assimilate_states` supports first-order conservative EKF/MHE over independent
Kelvin storage states and bounded slow parameters (64 joint coordinates), plus
reduced-model estimation. Conservative algebraic junction states and raw energy
coordinates are rejected. Streaming returns JSON directly; asynchronous batch
jobs use `get_task_result(jobId)` and have no 3D simulation frames. Per-step
`estimates` default to diagonal `variances`, not full step covariance; the
final `posterior.covariance` remains full.

## Explain topology and draw circuits

For **Explain object**, **Explain scene**, **Draw circuit** or **List connections**
on an unsimulated geometry scene without an eligible solver-backed source,
read the current scene and requested scope. Explain or sketch the topology
directly in the conversation using actual equipment, ports and pipe endpoints.
Label the diagram as schematic, show missing or open links, and distinguish
authored connections from simulated flow direction. Do not invent temperatures,
flows or other results, call simulation-gated `publish_artifact`, or start a solve
just to provide the explanation.

For a solver-backed scene or saved run that meets the publication requirements,
keep publishing fixed circuit artifacts. Bind the artifact to its actual source
and relevant object or scene scope, and state the relationship to the solver
model or saved results. A schematic tied to a solver model is still not a
measured result. A plain image does not create per-node scene links.

## Present, retain and clean

Use `focus_hall` to open a saved scene, or to select exact entities, results,
metrics, time/window or the existing selection trend. Request camera movement
explicitly and only for spatial objects. Unmapped numerical channels can plot
without camera targets; geometry previews have no computed readings.

Use `focus_hall(colorScale=..., filters=...)` for display-only changes. For
example, while comparing temperature around `CDU-01` in `DH01`:

```json
{"sessionId":"session","metric":"temperature","colorScale":{"mode":"manual","min":25,"max":45,"unit":"degC"},"filters":{"systems":["TCS"]}}
```

`colorScale={"mode":"auto"}` returns to the visible-data range. Manual bounds
must be finite with `min < max` in the active metric's display unit; `flow`
and `solverFlowM3S` also require positive bounds and a finite `max/min > 1`.
For `storedEnergyJ`, use `J` (default), `kJ`, `MJ` or `GJ`. Custom fields use
their declared unit. A patch without `metric` uses the resolved active metric;
manual bounds reset when the effective metric or unit changes. Read actual
`get_hall.context.colorScale` and verify the applied view sequence. `filters.systems`
is an exact tag allowlist: `null` removes it; `[]` hides all tagged items.
Untagged objects still follow other visibility rules. A systems-only patch
preserves existing pod/rack isolation, such as the scope around `Row-02L`;
the mask persists across source switches and checkpoints. Neither control
changes solver inputs or saved values.

Confirm the connected service supports Wave 26 Hall spatial revelation before
using these `focus_hall` options. They do not change physical geometry or results:

- `explode=null` closes the cut or assembly view.
- `explode={"target":null,"factor":0.35}` opens **Elevation Cut** at the
  **Overhead** preset. Increase the factor to reveal wall curbs and dry-shell
  X-Ray, then raised-floor X-Ray over solid ground. Nothing moves; hydraulic
  routes remain intact.
- `explode={"target":"CDU-01","factor":0.5}` opens **Explode assembly** if
  `CDU-01` is the discovered spatial ID of a physical CDU skid. Only populated
  server racks (`rack`, `gpu_rack`), physical `cdu` skids and rendered plate-stack
  heat exchangers qualify. For coarse equipment, `support_rack`, manifolds,
  pipe junctions and valves, use `inspectionTarget` (**Inspect inside**) instead.

`factor` ranges from `0` to `1` and defaults to `1.0`. A factor of `0`
normalizes the whole value to `explode=null`. Supplying `explode` replaces the
whole value; an object without `target` selects Elevation Cut. Omitting `explode`
from a patch preserves it unless the patch sets a non-null `inspectionTarget`.
In the same patch, an active `explode` and a non-null `inspectionTarget` fail
atomically. Activating either one on its own clears the other.

Read `get_hall().context.explode` to verify what the renderer shows, not just
`get_hall().view.explode`, which reports the normalized request. An Elevation
Cut with `stratumCount > 0` and a positive factor is `active: true` even though
`displacedPartCount` and `tetheredPortCount` are both zero. Hover and pick
readouts stay in physical coordinates. See [Exploded view routing and readback](references/advanced.md#exploded-view-routing-and-readback)
for cut stages, assembly behavior, DSX multi-DU routing and telemetry.

Respect the user's **Follow AI** setting. When supported and enabled, it can frame the
current `update_scene` revision from `activityDelta.focusBounds`: two XYZ
corners (minimum and maximum) enclosing added or updated equipment and pipes,
even if IDs are truncated. The delta includes exact `addedIds`, `updatedIds`
and `removedIds` for up to 256 total changes if every changed ID is at most 96
characters. If `idsTruncated: true`, use `focusBounds` for framing and reread
`get_scene` for current entity IDs; the receipt is not an exact change list.
If `focusBounds` is null, use only spatial targets from that revision's exact
added or updated IDs; without any, leave the camera alone rather than reusing
an older delta.
Let the user navigate with Back or **◀ Rev 1..N ▶**: the stepper selects
surviving changed entities, not an old document, and does not undo edits.

Inline is a bounded-height host card; use concise updates and avoid unnecessary
camera changes while the user inspects. Fullscreen, when supported by the host,
gives more room for campus geometry, editors and docked charts without changing
sessions. Do not assume a tool result opened a panel or force a host layout
change. If a panel is superseded, let the user choose **Reopen here** for the
same session; do not create a replacement experiment.

view.sequence acknowledges receipt, not rendering. Check actual
context.appliedViewSequence, source/selection and viewError before claiming that
the panel displayed a request. Read actual camera pose/transition after movement.
Preserve the user's investigation and unsaved input when saving or queueing.

Publish sourced fields for derived numerical data and artifacts for durable
charts/tables/Markdown/images. Publishing and opening are separate actions.
Read Named MCP receipts for commit IDs, revisions and warnings, then use
separate reads for saved content or inventories. `publish_artifact` omits
content; retrieve it with `get_artifact`. A registered PNG comes back as MCP
`ImageContent`; `structuredContent` carries metadata, not pixel bytes. Use
registered image bytes for remote services, not caller-local paths. `hall_api`
is app-only, not a model readback path.

Workspace **Keep** protects the draft and the selected result/content and
its dependencies captured at that time, not future runs. The latest unkept
success gets only finite protection under the workspace idle horizon (30 days
by default), even in a kept workspace. Use `set_retention` with the specific
`runId` or `artifactId` for later content that must be kept. Closing a panel
deletes nothing. Preview cleanup and act only on the reviewed
`candidateRunIds`; the execution receipt reports counts, warnings and actual
`freedBytes`. Use host-managed OAuth and never expose credentials in content,
tools or code.
