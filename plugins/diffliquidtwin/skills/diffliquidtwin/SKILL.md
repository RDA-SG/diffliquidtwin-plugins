---
name: diffliquidtwin
description: Build liquid-cooling scenes, run supported simulations, and inspect saved numerical results in linked 3D views and charts through RDA Cooling Lab.
---

# RDA Cooling Lab

Use the connected service for modeling, simulation and saved-result exploration.
Platform supplies tools/UI/storage; Engine supplies physics. Read tools/list and
describe_hall for actual capabilities. Installing this thin plugin does not
upgrade its backend. Read [advanced analysis](references/advanced.md) only for
Python or differentiable-task workflows; ordinary and safety rules are here.

Plugin **0.5.2** targets Platform **0.13.0** and Engine **0.12.2**;
this source pairing does not announce deployment or a `1.0` release.

## Simulation scope and physical evidence

This package supports differentiable thermo-hydraulic simulation and
simulation-driven analysis/optimization. Solver-free external BI uploads are
outside scope. `run_analysis` requires a solver-backed
scene, an explicit executable model or a simulation-backed `sourceRunId`.
`publish_result_fields` and `publish_artifact` require
both a simulation/solver-backed anchor and an explicit simulation-derived
content relationship; an unrelated run ID or unused solver model is insufficient.
Simulation input/load-schedule charts and saved-run postprocessing remain valid.

Conservative equipment admission requires declared liquid/metal inventory or an
explicitly selected reference equipment assumption with recorded provenance.
Otherwise admission fails; reduced physics requires an explicit user choice.
Equipment bounding boxes cannot supply silent thermal inventory; pipe inventory
may derive from explicit inner bore and routed length.
Pump NPSH uses explicit `suctionDiameter` / `inletArea` first, then a unique
single direct suction pipe bore. Multi-branch suction is `unavailable`.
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

Call `open_hall()` first for a new modeling request so the user can see the live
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
workspace, source workspace or source scene selector. Recover a connection by
reusing the session; check actual state before retrying a timed-out write or job
submission.

Keep current inputs, displayed immutable results and camera independent. Read
revisions before editing, reconcile conflicts and preserve newer user edits.
If a write returns `user_paused_ai`, stop writes and wait for the user to choose
**Allow AI**. Reads and `validateOnly=True` checks remain available; do not
circumvent the pause with another session or replay queued writes. After handoff,
read `recentHumanEdits` with `get_hall` (Hall draft) or `get_scene` (target scene),
reconcile changes and deletions, and reread the inputs you intend to edit. The
`humanFloorRevision` fence rejects unacknowledged writes with `revision_conflict`
unless the target has been read or the caller supplies its matching
`expectedDraftRevision` or `expectedRevision`. On conflict, refresh and rebase
only the intended change; never overwrite newer edits or recreate deleted targets
without user direction.

Use explicit sceneId for a current ordinary scene and sourceRunId for a deliberate
saved-run variant. A Python analysis needs its original execution code; a source
ID alone cannot repeat arbitrary analysis controls. Displaying a result does not replace current settings or pick
the next Run inputs. Reopening a panel does not authorize another computation.

## Build and run ordinary scenes

Use `create_hall` for parameterized rooms. For a custom `cooling-scene/v1`
model, avoid one monolithic write. After opening the workbench, build in four
stages, passing the current scene revision as `expectedRevision` on edits:

1. **Place the core equipment.** Call `create_scene(show=True)` with core plant
   and IT equipment. Retain its `sceneId` and revision.
2. **Connect the loop.** Use `update_scene` batches to add terminal units and
   routed supply/return pipes. Resolve `diagnostics.unconnectedPorts` using its
   exact equipment and port IDs. Geometry uses metres and `rotationY` radians.
   Exact routes retain supplied paths; explicit auto routing connects declared
   ports around geometry. Geometry alone has no numerical coverage.
3. **Bind the numerical model.** Use `update_scene` to attach either
   `solverExport` or `solverModel`. Check `diagnostics.solverBound` and resolve
   `diagnostics.unmappedEquipmentIds` for equipment intended to be solved. An
   empty unmapped list before binding is not evidence of coverage. Identify
   any deliberately visual-only equipment.
4. **Validate, save, then run.** Call
   `configure_scenario(sceneId, validateOnly=True)` with the intended config,
   then `configure_scenario(sceneId, expectedRevision)` with the same accepted
   config and reviewed revision. Use the saved revision for `run_simulation`
   when the user requests a run. Follow the scenario and job rules below.

Attach an executable supported solverModel, or use advertised solverExport for
two-port devices (including crah_coil and cooling_tower), four-port
heat_exchanger/CDU and chiller, and one-port expansion_tank. HX ports use
secondary_in/out (or in/out) plus primary_in/out; chiller uses evap_in/out and
cond_in/out. Paired passages retain primary_hx_mapping/chiller_coupling,
primary_fluid and explicit thermal_geometry. Only the canonical
secondary/evaporator edge maps to the equipment; query the other solver passage
by its exact ID. A tank liquid port creates a 0 Pa mechanical reference and
permits solverExport.boundaryConditions=[]. Conservative transport is the
default where admitted. Exported pipe inner bores and routed lengths may supply
pipe inventory with source.basis=3d-instance-geometry. Chillers, HX/CDUs, towers,
CRAH coils and cold plates need explicit thermal_geometry or a user-selected
reference equipment assumption with recorded provenance; their 3D bounding boxes
cannot establish internal liquid/metal stores. Missing declarations reject
conservative admission; reduced physics requires an explicit user choice.
Reference assumptions remain engineering idealizations, without OEM calibration.
Reference equipment may remain visual-only.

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
Use `validateOnly=true` to check a candidate without editing the draft. Invalid
bindings leave the draft unchanged. Hybrid liquid+air and standalone air
allocations conserve total IT power; do not manually add a second air copy.

For ordinary simulation, prefer JSON configuration over Python analysis.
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

If persistent scene settings are absent but run_simulation advertises sceneId/
config, an explicitly requested one-run experiment may still use them. Explain
that it does not save settings. Never replace a save-only request with a run or
send guessed fields to an older service.

Discover warmupSeconds, canonical initialState, SI boundary/actuator events,
controllers, observations, explicit timesS and optional meshQualification from
the connected schema. Changing dt preserves explicit output times. Invalid
dependent times require correction; do not silently trim events or loosen
precision. Default conservative support is subject to actual Engine admission.
Reduced remains frozen and explicit, with different physical assumptions.

## Inspect results and physical evidence

get_hall(runId,includeConfiguration=true) returns actual model/solver settings,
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
jobs use `get_task_result(jobId)` and have no 3D simulation frames.

## Present, retain and clean

Use focus_hall to select exact entities, results, metrics and time/window, or to
open the existing selection trend. Unmapped numerical channels can plot without
camera targets. Request camera movement explicitly and only for spatial objects;
selection does not imply movement. Geometry previews have no computed readings.

view.sequence acknowledges receipt, not rendering. Check actual
context.appliedViewSequence, source/selection and viewError before claiming that
the panel displayed a request. Read actual camera pose/transition after movement.
Preserve the user's investigation and unsaved input when saving or queueing.

Publish sourced fields for derived numerical data and artifacts for durable
charts/tables/Markdown/images. Publishing and opening are separate actions.
Use registered image bytes for remote services, not caller-local paths. Imported
loads require declared units, elapsed/absolute time basis, IT/liquid power basis,
interpolation and conserved total/per-member allocation. Importing does not bind
a source; apply it through the service's explicit binding/snapshot tools.

Keep requested results and dependencies through existing retention controls.
Closing a panel deletes nothing. Preview cleanup candidates and delete only in
the requested scope, respecting active jobs and kept content. Use host-managed
OAuth and never expose credentials in content, tools or code.
