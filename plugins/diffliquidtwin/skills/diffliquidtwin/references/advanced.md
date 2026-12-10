# Advanced Python analysis and differentiable tasks

Read this for requested analysis/objectives beyond ordinary JSON simulation.
Discover current schemas and actual applicability; this is not a tool catalog.

The packaged Plugin **0.5.11** release pairs with Platform **0.13.10** and
Engine **0.12.8**. Wave 16 and Wave 17 guidance applies only where the connected
service supports it. Confirm connected-service support for the Wave 18 modeling
and sampling guidance as well. The reference service retains the 43-tool MCP
catalog (`API_VERSION = 4`); the accepted-state bridge is a Python method, not
an MCP tool. The release pairing and catalog size do not identify the deployed
capabilities.

## Simulation scope and physical evidence

The skill's [shared scope and physical evidence rules](../SKILL.md#simulation-scope-and-physical-evidence)
apply to all advanced tasks, including inventory admission and NPSH coverage.
The sections below add Python publication details and differentiation diagnostics.

## Bounded MCP reads and compact receipts

Use `describe_hall(section="readProjections")` for the connected service's
read options, or omit `section` for the full capability document. Neither
call requires a session. For stateful reads, pass the bound `sessionId`:

| Read | Projection |
| --- | --- |
| `get_hall` | `includeSolverModel=false` omits `inputs.solverModel` without changing readiness or mappings. The default is `true`. `includeConfiguration=true` adds effective settings; `configurationDetail="full"` adds initialization and per-component evidence when available. |
| `inspect_entity` | `includeContext=false` omits model, scenario, assumptions, reference design and rack placement; the default is `true`. `seriesOffset` (zero-based) or `seriesLimit` (1–1,000, default page size 1,000) pages the saved series; follow `nextSeriesOffset`. The selected time sample or peak does not change. Without either paging parameter, the series is complete. |
| `get_scene` | `summaryOnly=true` omits the document and projected scene and summarizes the scenario, diagnostics and admission. `includeDocument=false` omits only the authored document; `includeSolverModel=false` omits `document.solverModel`. Named MCP defaults `includeProjected` to `false`. |
| `list_entities` | Use `kinds`, `scopeId`, `query`, `limit` and `offset` for a spatial catalog without downloading scene geometry. `sceneId` and `runId` are alternative selectors. |
| `get_load_profile` | `previewOnly=true` returns metadata and sampled normalized curves. The default returns normalized series; `includeRaw=true` is required for original source content. |
| `get_artifact` | `summaryOnly=true` omits content. Without a range or `page`, Named MCP returns pageable content (including all table rows) losslessly at or below 128 KiB per block of compact UTF-8 JSON, subject to the reply budget. Retrieve larger, folded blocks with `page` as described below. For legacy table ranges, an explicit zero-based `rowOffset` defaults to 200 rows if `maxRows` is omitted; `maxRows=null` reads all remaining rows. Links retain original row indexes. Legacy Markdown/chart ranges use `charOffset`/`maxChars` (up to 16,384 Unicode code points per page). Follow `nextRowOffset` or `nextCharOffset` until null, passing `artifact.revision` as `expectedRevision` on subsequent range reads. |
| `query_results` | Inline row provenance is the default. With `provenanceTable=true`, each row with provenance uses a zero-based `provenanceIndex` into the deduplicated top-level `provenanceTable`. Resolve references against that page only, not across pages. |
| `assimilate_states` / `get_task_result` | `posterior.covariance` remains a full matrix. Per-step `estimates` default to diagonal `variances` in `covarianceOrder`, in the same physical units as the posterior diagonal. Request full per-step matrices only when needed (`options.includeStepCovariance=true` when submitting); the cap is 8,192 elements across steps, excluding the posterior. This does not change estimator continuation. |

### Revision-bound pages

Named MCP auto-folds eligible pageable sub-blocks larger than **128 KiB** of
compact UTF-8 JSON. At **128 KiB or less**, the eligible block retains its
lossless v4 value in the selected projection, subject to the overall frame
budget and any separately requested ranges or summaries. A fold marker has
`truncated: true`, `count`, `byteLength`, `revision` and `pagePath`; published
field axes also give endpoints or a time range. Large task safety envelopes
can replace margins with `marginSummary`. A count or summary is not the data.

Use the `READ_PAGE` selector `page={path,offset,limit,revision}`; supported paths
come from `describe_hall(section="readProjections").readProjections.pagePaths`.
Paths are relative to the full v4 response. For example:

| Tool | Example `page.path` and required context |
| --- | --- |
| `get_scene` | `/document/equipment` with the document included; `/scene` with `includeProjected=true` |
| `get_hall` | `/configuration/analysisSummary` with the saved `runId`; `/inputs/resultFields/0/times` for the first published field's axis |
| `get_load_profile` | `/profile/series/0/points` for the first series; `/profile/source/content` requires `includeRaw=true` |
| `get_artifact` | `/artifact/content/option` for a chart, `/artifact/content/text` for Markdown, or `/artifact/content/rows` for a table |
| `get_task_result` | `/result/result/estimates` for a saved assimilation trajectory |
| `get_observation_reports` | `/safety/margins/mawp` for saved MAWP entries |

Start at `offset: 0` with a `limit` from 1 to 16,384. Omit `revision` on an
initial read, or pass the fold marker's revision for the same selectors and
format. The reply contains `page.data`, `path`, `offset`, `limit`, `unit`,
`total`, `revision` and `nextOffset` inside `page`, not the original full
response. Repeat the same selectors and path with `nextOffset` and the returned
`page.revision` (required for nonzero offsets) until `nextOffset` is null.
A changed source requires restarting at zero without the old revision. Arrays
page by items, MAWP maps by entries, and text by Unicode code points. Concatenate
JSON character slices before parsing; use `asJson=true` to slice inside an
oversized item, restarting from zero without the old revision when changing
format. Reduce the page size if a reply is too large. Do not combine `page`
with `summaryOnly=true`, `previewOnly=true`, or `get_artifact` legacy range
arguments. Pages, folds and other partial target reads do not acknowledge
Co-Pilot edits.

For a PNG content read, forward `get_artifact`'s `ImageContent` entry
(`type="image"`, `mimeType="image/png"`, base64 `data`). Its
`structuredContent.artifact.content` contains `mimeType` and `imagePresented`,
not `dataBase64`. `summaryOnly=true` returns no image pixels.

The default HTTP request body limit is **32 MiB** (`DLT_MAX_REQUEST_BYTES=0`
selects the default, not unlimited). The separate serialized workspace record
write cap is **32 MiB**. The **64 MiB** Named MCP reply ceiling counts the full
uncompressed UTF-8 JSON-RPC reply, including both text and `structuredContent`,
framing and any image content. It is not a per-block allowance. For
`response_too_large` on synchronous `assimilate_states`, submit with
`asynchronous=true` and page the saved result. A reply rejection can follow a
committed write; check saved state before retrying.

### Compact receipts

Named MCP receipts are not refreshed workspaces or full readbacks. Preserve
commit IDs, revisions and warnings; use the corresponding read for details.

| Operation | Named receipt and readback |
| --- | --- |
| `create_scene` / `update_scene` | `sceneId`, `revision`, counts and compact readiness diagnostics; read the document and exact diagnostics with `get_scene`. |
| `configure_scenario` with `sceneId` | Includes `validated`, scene and geometry revisions, compact [`preflight`](#inspect-static-preflight-and-warnings) and `diagnostics`, and `equipmentCount`. Both validation and save omit the scenario and equipment ID list; only a save persists settings. Read saved inputs with `get_scene`. This projection is specific to ordinary scene configuration, not Hall configuration. |
| `import_load_profile` | `profileId`, compact `profile` (including `revision` and `seriesTotal`) and `warnings`, not `preview`; read `get_load_profile(previewOnly=true)` separately. |
| `bind_load_profile` | `profileId`, `bound`, `validateOnly`; applying also returns `draftRevision`. Neither the validation nor the apply echoes the candidate scenario or preview. |
| `publish_artifact` / `publish_result_fields` | Artifact metadata includes `artifact.id` and `artifact.revision`, without `artifact.content`; use `get_artifact`. Field descriptors omit values and may fold long axes; read descriptors with `get_hall` and values with `query_results`. |
| `delete_scene` / `delete_artifact` / `delete_load_profile` / `delete_simulation` | `deletedSceneId` and `deleted` scene metadata; `deletedArtifactId`; `deletedProfileId`, compact `deleted` profile metadata and `draftRevision`; or `deletedRunId`, compact `view` and `deletionPending` / `deletionWarning`, respectively. Refresh with the corresponding `list_*` tool, not a receipt's workspace inventory. |
| `delete_workspace` | `deletedWorkspaceId`, `deletionPending` and `deletionWarning`; refresh with `list_workspaces`. |
| `set_retention` / `cleanup_workspace` | Keep returns `kept` and the target (`runId` or `artifactId`, neither for workspace scope). Cleanup preview gives exact `candidateRunIds` and skip reasons; pass those reviewed IDs as `runIds` for execution with `dryRun=false`. Execution reports counts, pending status, a warning count with at most one `deletionWarnings` entry, and `freedBytes` (`null` when pending or unknown), not a refreshed run inventory. |

Direct Python dispatch and app-private `hall_api` keep their own payload
contracts. Do not call `hall_api` from the model to obtain a larger receipt.

### Exploded view routing and readback

See the skill's [`focus_hall(explode=...)` examples](../SKILL.md#present-retain-and-clean)
and check `describe_hall(section="semantics")` for Wave 26 support. These Hall
views do not edit the scene, solver model or saved results.

**Elevation Cut (`target: null`).** This top-down dollhouse cutaway changes
visibility and opacity, not coordinates. Pipes, risers, flow arrows, equipment,
floors and grids stay at their physical positions. The stages build on each other:

| Factor | What the cut reveals |
| --- | --- |
| `0 < factor <= 0.35` | **Overhead** (`0.35`): ghost roofs, ceilings and canopies to reveal headers and rack tops. |
| `0.35 < factor <= 0.70` | Show walls and containment as `0.35 m` cutaway curbs and X-ray dry outer equipment shells, without changing the baseline enclosure setting. |
| `0.70 < factor <= 1.00` | **Underfloor** (`1.00`): X-ray elevated raised-floor decks and dry housings over a solid ground slab. Wetted routes and components, including vertical risers, stay crisp. |

**Explode assembly (`target: "<spatialId>"`).** Only three anatomy-backed
families qualify:

- **Populated server racks (`rack`, `gpu_rack`) — Focus-Slot Rail Pull-Out.**
  The skeleton stays upright and stationary. The cabinet peel reveals all
  slots' cold plates and thermal strips. One focused slot slides forward with
  a lifted lid and two rear supply/return UQD whips to the manifold.
- **Physical `cdu` skids — In-Place Peelaway Skid.** The outer door and cabinet
  peel away. All descendant equipment stays whole at its authored coordinates
  and is exempt from background and unmapped-result dimming. This does not
  imply numerical coverage for unmapped parts.
- **Rendered plate-stack exchangers — Bounded Coaxial Tie-Rod Fan-Out.**
  Use `plate_heat_exchanger` with role `process` or `context`, or `heat_exchanger`
  only if rendered as a plate stack. Plates and the movable follower `end-frame`
  fan out along the tie-rod axis within a bounded travel; the ported head stays fixed.

Reservations, unpopulated equipment, enclosures, logical groups (including
`pod:<id>`) and shell-less `displayProxy` aliases are excluded. Use
`inspectionTarget` (**Inspect inside**) rather than `explode` for CRAH/CRAC,
FWU, Pump, Chiller, Cooling Tower, Tank, `support_rack`, manifolds and pipe
junctions or valves. Explicit ineligible assembly targets raise `ValueError`
and direct callers to `inspectionTarget`; unknown IDs are also rejected.

Discover the exact spatial ID, such as that of `CDU-01` near `Row-02L` in `DH01`;
labels and group names are not necessarily IDs. In multi-DU DSX runs, use the
global spatial ID rather than guessing a partition-local ID. An explicit
`explode.target` routes to its hall/DU through global/local ID remapping. If an
explicit `entity`, `cameraTarget`, `spatialEntity`, `detailHall` or `detailDu`
in the same request resolves to a different hall/DU, the request fails with
`ValueError` instead of substituting a same-numbered local assembly. An
inherited target persists if still valid and collapses to `null` if it no
longer resolves after a source or DU switch. Deleting the active scene or run
also collapses the view.

`get_hall().view.explode` is the normalized requested state (`null` or
`{ target, factor }`), not evidence of displacement. When verifying rendering,
check `context.appliedViewSequence` against `view.sequence` and read the live
`get_hall().context.explode` telemetry:

| Field | Meaning |
| --- | --- |
| `active` | Whether the renderer is showing a cut, assembly peel or part displacement. |
| `mode` | `none`, `stratum` (Elevation Cut) or `assembly`. |
| `targetId` | Rendered assembly's spatial ID, or `null` without an assembly target. |
| `factor` | Renderer-reported explode factor. |
| `stratumCount` | Occupied architectural/equipment peel bands (`0`–`4` for Elevation Cut), excluding datum plinth and grid helpers. |
| `displacedPartCount` | Number of visually displaced parts; always `0` for Elevation Cut. |
| `tetheredPortCount` | Number of tethered ports; always `0` for Elevation Cut. |

At a positive factor, Elevation Cut reports `active: true` when `stratumCount > 0`
even though the displacement and tether counts are both zero. An empty stage reports no occupied
bands and is inactive. An assembly can also be active when only its shell peels
and no parts move. Settled human adjustments checkpoint into `view.explode` when
`context.appliedViewSequence` matches `view.sequence`. Picks hit the displaced
geometry, but reported coordinates and quantities remain physical: the renderer
subtracts the visual displacement from the hit point. `context.hover.point`
is physical; optional `context.hover.visualOffsetM` describes only the visual
offset in meters. Do not use it as an elevation, length or solver input.

## Differentiation diagnostics

Preserve returned `differentiationStatus` and `differentiationReason` separately
from trajectory qualification. Status precedence is
`unavailable > non_differentiable > saturated > differentiable`:

- `unavailable`: disabled AD, failed equilibrium, unsupported derivative order,
  or an opaque/non-AD callback. Never serialize missing evidence as `0.0`.
- `non_differentiable`: active kink/switching boundary, including a connectivity
  or pressure-gauge change, pump shutoff or hard PID clamp.
- `saturated`: an authoritative smooth zero-slope saturation/deadband with a
  fixed connectivity/gauge map. A zero local actuator slope cannot override a
  simultaneous switching boundary.
- `differentiable`: active AD with smooth dependence and no straddled kink.

`gradientQualification` independently reports `qualified`, `failed`,
`not_requested` or `inherited_source_evidence`; exact cache reuse may report
`reused`. Preserve the returned scope and executed layers. Smooth local AD
support alone does not qualify a trajectory; saturation does not mean broken AD.
Use reproducible synthetic multi-circuit reference cases for calibration,
assimilation and efficiency/capacity comparisons. Keep real customer/site data
out of this repository and compare feasible results against explicit baseline
controls without assuming a fixed percentage improvement.

## Python execution and publication

`run_analysis` uses the shared asynchronous scheduler. For analysis and all six
named tasks, follow the [input revision rules](../SKILL.md#sessions-sources-and-recovery):
use an explicit current `sceneId` with its `expectedRevision`, or guard current
Hall draft inputs with `expectedDraftRevision`. Use `sourceRunId` separately for
an immutable saved-run source. Do not pair `sceneId` with `model` or `sourceRunId`.
Without `sceneId`, `sourceRunId` or `model`, an ordinary scene selected in
model mode is used; otherwise the initialized Hall draft is used. To analyze
the Hall draft while an ordinary scene is selected, return to the draft
(`focus_hall(sceneId=null)`) before submitting with its `expectedDraftRevision`.
`run_analysis` does not run a solver implicitly and defaults to `show=false`.
Inspect the actual worker context and APIs;
ctx exposes model, scene, scenario and output directory. Publish numerical fields
through ctx.publish and artifacts through ctx.publish_artifact. Both require
an eligible solver-backed scene or simulation-backed run, plus explicit
[`simulationSource` provenance](#publication-provenance). Never catch or swallow
`ValueError` from `ctx.publish`, `ctx.publish_solver_state` or
`ctx.publish_artifact`. Let it propagate so the job fails visibly; fix the input
or provenance instead of reporting partial output as success. For current scene
inputs, check [canonical `solverState`](../SKILL.md#verify-solver-readiness): on Wave 17,
only `preflight_ready` implies `solverAvailable`, and it does not imply
that a run completed. For execution, fix and validate an unready model or
select a separately supported source; a visual-only scene cannot execute.
An unused `solverModel` or unrelated `runId` never authorizes arbitrary
external charts/fields. Fields use exact entity IDs, sorted seconds,
time-major values, explicit units/provenance and null for unavailable data;
they cannot impersonate builtins. Actual solver/spatial associations drive
geometry. Publish registered bytes for remote images.

For unsimulated geometry with no eligible solver-backed source,
[explain topology and circuits directly](../SKILL.md#explain-topology-and-draw-circuits)
from actual ports and connections instead of calling simulation-gated
`publish_artifact` or submitting a Python analysis. Keep fixed, source-bound
circuit artifacts for eligible solver-backed scenes and runs.

Retain job IDs and poll `list_simulations` to terminal status. A row with
`kind: "analysis"` and `status: "complete"` includes `analysisSummary` when the
saved JSON summary is non-empty and serializes to at most 2,048 UTF-8 bytes.
If it is larger, the row omits it and sets `summaryTruncated: true`. Read the
full saved summary at
`get_hall(runId=..., includeConfiguration=true).configuration.analysisSummary`
instead of the retired Named `get_configuration` tool. Use
`page.path="/configuration/analysisSummary"` if the block is folded.
If no summary is available, report it
as unavailable. Never raise a synthetic `RuntimeError` to extract data through
an error message. Explain actual errors without treating them as results.

Opening an artifact or live selection trend is separate from publication.
Use the shared [naming rules](../SKILL.md#naming-and-group-kinds) for authored
model, scenario and artifact names or titles: default to concise
English engineering names unless the user explicitly requests another language
for them, regardless of the conversation language. Do not repeat `kind`, the
parent path or `lifecycle` in `name`. Associate saved content with its real
run/entity/time/window so the user can revisit evidence. Immutable source
snapshots preserve independence from source deletion without establishing
predictions under changed inputs.

### Build independent analysis instances

Check `describe_hall` under `corePythonAPIs.analysisContext.methods` before
using these factories. Each call parses `ctx.model` into a fresh topology;
mutating a returned instance, including nested passage geometry, does not
change `ctx.model` or a later instance. Edit `ctx.model` itself only when you
intend to change the inputs for subsequent calls.

- `ctx.topology(*, inertial_hydraulics=None)` returns the pre-event topology
  with fixed DSX equipment isolation, excluding dynamic DSX events even at
  `t=0`. It does not apply the simulator's nominal qualification parameter
  callback and has no managed execution observer. Use it for static queries
  or a steady solve with the intended parameters and controls applied explicitly.
- `ctx.simulator(*, dt=None, dtype=None, verbose=False, parameter_apply=None,
  **solver_options)` builds a fresh `TransientSimulator` using saved settings
  and validated overrides. Before simulator initialization, it applies the
  nominal scenario values from active `gradientQualification.parameters`,
  then calls the optional `parameter_apply(topology)` on that same local
  topology. Construction does not execute a solve or apply scenario events.
  Drive the simulation explicitly with the intended initial state, loads,
  controls and events; use `run_simulation` for ordinary scenario replay.
- Keep the factory's `sim.execution_observer` installed so `run()` and
  `rollout_tensor()` report actual execution, not just the requested settings.
  The observer captures the report, resolved topology and solver settings at
  completion for `managedExecutions`; construction alone records no execution.
  A failure report is not a solved state, and arbitrary Engine instances do not
  automatically produce managed reports.

### Publish accepted solver states

Before submitting Python to a remote backend, call `describe_hall`. Confirm
`corePythonAPIs.analysisContext.methods` advertises the signature below and
check `reservedResultFieldIds` for the canonical IDs. If either is missing,
report that bridge support is unconfirmed; do not substitute handwritten
fields under reserved IDs.

```text
publish_solver_state(solver, state, *, time=0., times=None, heat_inputs=None, thermal_boundary_inputs=None, conservative_scope=None)
```

Use Engine `solve_conservative_steady` plus canonical publication for a steady
operating point, a specified worst-case condition, or a design envelope sampled
at chosen operating points. For a conservative model prepared for the intended
fixed inputs, the body of a `run_analysis` job can be as short as:

```python
from solvers.conservative_steady import solve_conservative_steady

topology = ctx.topology()
state = solve_conservative_steady(topology)
ctx.publish_solver_state(topology, state)
```

A series of steady points is not a transient trajectory. Use `run_simulation`
with explicit scenario schedules for load steps, trips or recovery, or the
[simulator factory](#build-independent-analysis-instances) for custom transient
Python. Publishing an accepted state does not run a solve.

- Pass an Engine `Topology` or `TransientSimulator` with an accepted Engine state
  dict (with `node_pressures`, `node_temperatures`, `component_flows` and optional
  `component_states`) or a conservative steady tuple
  `(P, Q, T, component_states, certificate)` with `certificate["converged"] is True`.
  Supply the topology and controls at the sampled state. Publication neither
  solves nor modifies supplied states; saved values are detached from AD.
- For disjoint partitions of the current model, pass parallel lists of solvers
  and states. Node and component IDs cannot overlap between partitions. Supply
  `time` for a single sample; `times` replaces it and requires one state per
  sample for each partition. Sample seconds must be finite, strictly increasing
  and within `[0, duration]`. `heat_inputs` and `thermal_boundary_inputs` are
  shared defaults or per-partition lists; state-local inputs take precedence.
- Raw `ctx.publish` and `publish_result_fields` use `allow_automatic=False`:
  they reject built-in metric IDs and the six automatic IDs advertised by
  `reservedResultFieldIds`. Publish these through `ctx.publish_solver_state`:

  | Field | Unit | Meaning |
  | --- | --- | --- |
  | `solverTemperatureK` | K | Liquid node temperatures and passage means of the two port nodes |
  | `solverPressurePa` | Pa | Absolute liquid pressure; null for mechanical or floating references |
  | `solverFlowM3S` | m³/s | Signed component volume flow |
  | `storedEnergyJ` | J | Represented sensible-energy stores |
  | `externalHeatW` | W | Represented external heat sources |
  | `solverHeatTransferW` | W | Signed heat transfer for applicable equipment |

  The last three require conservative transport and component states. The
  energy and external heat fields exclude expansion-tank gas energy and
  pressure–volume work. By default, `externalHeatW` is published only when
  the partition union covers the full model. Pass `conservative_scope` to
  limit it to explicit component IDs within the published partitions, including
  for a partial solve.
- Publication binds scene `solverEntities` and records a `managedExecutions`
  report with `kind` (`steady` if all samples are certified steady tuples,
  otherwise `custom`), `sampleTimesS`, `partitions` and `externalHeatScope`.
  Canonical fields use `simulationSource.kind='numerical_output'` and reference
  `/results/managedExecutions/{i}/report`. Read back the actual run to identify
  the recorded report index; do not assume it is zero.

### Publication provenance

For fields and artifacts, `simulationSource` is
`{kind, references, description}`. All references must resolve as JSON pointers
on one solver-backed anchor. Include at least one reference under a primary
root; other references may use only the roots listed for that kind.

| `kind` | Primary roots (at least one) | Auxiliary roots |
| --- | --- | --- |
| `simulation_input` | `/model`, `/scenario` | None beyond the primary roots |
| `load_schedule` | `/scenario` | `/model` |
| `model_diagnostic` | `/model` | `/scenario` |
| `numerical_output` | `/results` | `/model`, `/scenario` |
| `postprocessing` | `/results` | `/model`, `/scenario` |

Use pointers below the roots, such as `/model/network/edges` for a model
inventory, `/scenario/loadInputs` for a load schedule, or
`/results/publishedFields/<escaped-field-id>` for a derived summary. Escape `~`
as `~0` and `/` as `~1` in pointer tokens. A present null leaf resolves; an empty
`/results/managedExecutions` is rejected. Reference a managed report only after
its execution has been recorded. `description` must explain how the evidence
derives the content; free-text `provenance` alone is not sufficient. The caller
is responsible for numerical correctness.

## Parameter, control and observation tasks

Use the six advertised task tools: `calibrate_parameters`, `optimize_controls`
(static setpoints or initial-scope PID gain/setpoint tuning), `optimize_design`, `analyze_observability`, `design_sensors`
and `assimilate_states` for supported bounded scalar Engine parameters/observations.
The first five tools run as asynchronous jobs. `assimilate_states` defaults to a
synchronous single step with `measurements`, while `trajectory` mode defaults to
an asynchronous batch; its `asynchronous` option explicitly overrides the default.
Poll asynchronous jobs with `get_task_result(jobId)` to terminal status;
synchronous assimilation returns JSON directly. Tasks do not mutate current
inputs. Read-only sessions cannot execute. Existing cancellation/retention applies
to jobs; polling does not keep them.
Declare physical bounds and scales for mixed pressure/temperature/flow objectives.
Use actual Engine attribute names and units, not presentation labels.

executionScope=initial concerns the operating point. Where advertised, scenario
scope and observationTimesS follow actual Hall warmup/control/event clocks with
right-continuous samples. Generic solver scenes also support scenario schedules.
`scenarioAggregation="mean"` retains legacy scalar measurements.
`scenarioAggregation="time_resolved"`, or per-channel calibration arrays aligned
with `observationTimesS`, retains the time-major trajectory. Declare arrays for
every calibration channel in this mode. `jacobianMode="auto"|"fwd"|"rev"`
selects observability and sensor-design AD routing; sensor selection retains
each physical sensor's complete temporal block.

All five observation channels are available: `pressure:<node>` [Pa],
`flow:<component>` [m3/s], `temperature:<node>` [K],
`ode_state:<component>.<temp_state>` [K], and `elec_power:<component>` [W].
Use independent Kelvin aliases from the actual model, never raw `E_*` energy
coordinates. Initial thermal/power observations select coupled evaluation.

Structured design `objective` terms add normalized `flowTargets` (1e-3 m3/s),
`temperatureTargets` (1 K), smooth `chipPeakWeight` (LogSumExp, tau=1 K,
`referenceK=273.15` by default), and `elecPowerWeight` (1 kW).
`powerComponents` optionally selects electrical consumers; omission includes all.
`safetyPenalty={enabled:true,method:"softplus"|"huber",weight:1}` adds the
Engine envelope using `scenario.safetyLimits`, with or without scene metadata.
Pipe velocity and adjacent pump-inlet areas retain live optimized diameters.
Limits remain explicit illustrative assumptions, not equipment certification.
Legacy `objective={flow:"pipe",target:0.001}` remains supported.

For minimum plant electrical power (Min-PUE under matched IT load), combine
`elecPowerWeight`, `temperatureCeilings`, and `safetyPenalty`. Bound actual
equipment controls: economizer valve opening, chiller `command`/`T_chw_set`,
pump `N`, and tower `fan_speed`. Retain the baseline load, wet-bulb temperature,
equipment and tolerances in comparisons; report watts and feasibility separately.

For maximum thermal capacity, add positive `thermalPowerMaximizeWeight` and
learnable `coldplate_power` (or `Q_chip`) / prescribed-heat `Q_air_W` coordinates.
The objective subtracts weight times distinct selected thermal watts / 1e6 W;
optional `thermalPowerComponents` restricts the component IDs. At least one
active thermal coordinate is required. Omitted objective mode becomes `coupled`.
Never specify both cold-plate aliases on one component; `air_ntu` coils reject
thermal-power coordinates because their duty depends on UA and air inlet state.
In scenario scope, candidates override heat inputs during rollout, including
scheduled heat inputs, so comparisons use executed candidate power.

`temperatureCeilings=[{target:"ode_state:coil.T_coil",maxK:315,weight:1000}]`
also accepts `temperature:<node>` and `chip_peak`. All ceilings use Kelvin.
Each adds `weight * mean(softplus(T - maxK))` (1 K width); default weight is 1000.
Every declared `observationTimesS` sample participates even with mean aggregation.
The result reports worst-sample `thermalMargins`, `thermalFeasible`,
`safetyEnvelope`, `safetyFeasible` and mean total `electricalPowerW`. Sum the
distinct thermal coordinates from returned parameters for capacity comparisons;
retain fixed and time-varying non-optimized loads separately.
Soft penalties do not guarantee feasibility: reject infeasible candidates and
retain a hot spike even when the trajectory mean is cool. Neither samples nor
initial-point gradient certificates establish continuous-time safety.

A composable workflow is: qualify the initial parameter point's declared
trajectory with `gradientQualification`; recover hydraulic/thermal parameters
with `calibrate_parameters` from pressure, flow, Kelvin temperature and
`elec_power` observations; track HX/coil UA or chiller COP degradation through
first-order conservative EKF/MHE `assimilate_states`; then optimize plant power
or thermal capacity. Keep each task's initial-point certificate and its scope,
check both feasibility flags, and compare against a matched baseline.
Publish baseline/candidate numeric fields with `publish_result_fields` for 3D
selection, and persist ECharts charts plus table summaries with `publish_artifact`.
Task JSON alone has no simulation frames; associate publications with an actual
completed analysis/simulation and declare units, entity IDs and provenance.

Scenario `controllers` admit pump `N`, valve/PICV `opening`/`u`, tower
`fan_speed`, CRAH `fan_speed`/`T_air_in`/`Q_air_W`, and chiller
`command`/`T_chw_set`. A `splitRange` (or `split_range`) list replaces the
single component/attribute binding. Each row declares `control_key`,
`u_min`, `u_max`, `out_min`, and `out_max` in physical SI units.
PID command bounds must lie in [0,1]; descending output ranges are allowed.
`optimize_controls.options.controller` uses that declaration in initial scope;
`optimizeSetpoint=true` includes the working setpoint alongside PID gains.
Initial-scope PID optimization requires `sampleIntervalS == scenario.dt`;
scenario replay and live editor sessions support independent sampling clocks.
The 2D editor displays temperature setpoints/actuators in Celsius and power
in watts, preserves SI values on export, and connects every split-range target.
Unsupported objectives need an explicitly requested Python workflow. AD interface support does not establish a
complete trajectory's gradient grid accuracy. Respect paused studies and the
user's compute scope; retain live tensors across differentiable wrappers.

## Trajectory gradient qualification

Discover `gradientQualification` in the connected scenario and task schemas
before using it. Ordinary JSON runs declare the policy in `config`; the five
transient task tools declare it in `options.gradientQualification`. It is
separate from observable-only `meshQualification`, which exposes Engine's
thermal-resolution workflow (`solvers/thermal_resolution.py`). `thermalResolution`
is not a Platform config field. Use observable refinement for physical outputs under absolute SI
budgets; use gradient qualification before relying on declared trajectory
sensitivities for calibration, design, controls, observability or sensor choice.
Never combine the policies on the same request. No opt-in means no gradient
qualification rollouts; ordinary simulation retains its existing compute budget.

Policy fields:

- `enabled` defaults to true. `candidates` is a nonempty increasing array of
  positive integer meshes or axis-to-integer maps; `references` contains exactly
  two strictly finer meshes. `axes` declares each axis through `components` or
  `componentTypes`; vector meshes must match its keys. It can refine pipes,
  HX passages, CRAH coils, chillers/condenser legs and towers where admitted.
- `parameters` contains `{component,parameter,value,bounds:[low,high]}` rows.
  Ordinary scenario policies can address `controller:0`, `controller:1`, etc.
  (zero-based indices in `controllers`) with `kp`, `ki`, `kd` or `setpoint`;
  component and controller tensors retain live reverse/forward derivatives.
  Task policies retain the task's own parameter scope.
  `observations` maps names to actual measurement declarations (or lists
  channels), and `timesS` specifies strictly increasing common formal samples.
- `relativeGradientBudget` defaults to `0.01`, `gradientFloor` to `1e-8`.
  Optional `observableBudgets` adds positive absolute SI channel budgets;
  `absoluteBudgets` is an alternative spelling, never combined with it.
- `fdStep=1e-6`, `fdRtol=1e-5`, `fdAtol=1e-7` control frozen-trace central FD.
  The Engine records and replays the accepted implicit schedule to compare
  reverse AD, forward JVP and FD at the same initial parameter point.
- Optional `dtCandidates=[dt,dt/2,dt/4]` requests temporal convergence. All
  duration, event and formal sample times must align with every step; default
  recording tracks each step. Non-geometric triples fail. Without this field,
  Layer 2 reports `not_requested`; machine-floor differences have no fitted
  order. `auto` resolves to SDIRK2 for qualification, without changing physics.

For example, refine an actual pipe while measuring its flow:

```json
{
  "candidates": [{"transport": 2}],
  "references": [{"transport": 4}, {"transport": 8}],
  "axes": {"transport": {"components": ["pipe"]}},
  "parameters": [{"component": "pipe", "parameter": "d", "value": 0.02, "bounds": [0.01, 0.03]}],
  "observations": {"flow:pipe": "flow:pipe"},
  "timesS": [0, 1], "dtCandidates": [1, 0.5, 0.25],
  "relativeGradientBudget": 0.01, "fdStep": 0.000001,
  "fdRtol": 0.00001, "fdAtol": 0.0000001
}
```

A transient task defaults omitted `parameters`, `observations` and `timesS` to
its own parameters, measurement/objective channels and `observationTimesS`.
Initial-scope `optimize_controls` defaults times to its positive rollout steps.
Explicit conflicting scope declarations fail. Steady-only initial calibration,
design, observability and sensor tasks reject trajectory qualification; use
`executionScope="scenario"`. Qualification runs once at theta_0 before iteration,
and every objective/gradient evaluation reuses the selected fixed mesh. The
workspace caches exact policy, physics, execution, scope and numerical-source
identity (including Engine task code); unchanged requests report `reused` without
repeating three-grid solves. Changed inputs require new evidence.

Read `get_observation_reports(runId).thermal_transport.gradient_certificate`
alongside `resolution_certificate` when transport evidence exists. A completed
analysis with no saved solver model returns `status: "unavailable"` and
`thermal_transport: null`; do not treat either as a numerical certificate. Inspect `layer1_ad_fd_parity`,
`layer2_temporal_convergence`, selected `resolution`, `references`,
`candidate_relative_error`, `reference_relative_change` and the declared budget.
The three-grid error includes candidate/reference error plus reference change.
`get_hall(runId,includeConfiguration=true).configuration.reports.gradientAccuracy`
provides bounded evidence, including task jobs. `get_task_result(jobId).result`
exposes saved `gradientQualification` and `gradientCertificate` evidence; page
folded blocks when full evidence is needed. Saved
`model.json` retains `thermal_transport.gradient_certificate`. The bilingual
configuration panel reports gradient accuracy and structured layer diagnostics.
Edited source variants without verified fresh/reused evidence are downgraded to
`inherited_source_evidence`. Certificates cover the evaluated initial parameter
point, observations, times and aggregation/scope only. They provide measured
three-grid agreement, without a continuum proof or off-point iterate guarantee.

## Component parameters and conservative cooling towers

`Re_ref`, `Re_0`, `n_re` and `Q_bep_ref` are not supported component constructor
parameter names. Use `htc_reference_mdot`, `htc_hydraulic_diameter` and
`htc_flow_area` where the component admits flow-dependent HTC, and
`q_bep_fraction` for the pump's best-efficiency flow fraction. Discover actual
component applicability rather than treating these as universal parameters.

Conservative cooling towers support declared wetted inventory/thermal geometry,
transport dynamics, heat rejection and fan control. Supported tower parameters
include `thermal_mode`, `hinge_width_K`, `capacity_transition_W` and
`fan_transition_fraction`. Inspect model admission and execution evidence;
this does not qualify every coupled model or trajectory gradient.

## Multi-circuit water networks and composed equipment

Follow the [scene authoring workflow](../SKILL.md#build-and-run-ordinary-scenes)
and the shared [3D geometry rules](../SKILL.md#author-3d-geometry) for ports,
enclosures, raised floors and routing. Follow the shared
[naming and group-kind rules](../SKILL.md#naming-and-group-kinds): logical
`folder` and `system` groups organize the hierarchy without adding spatial
bounds or labels. Use advertised spatial kinds such as `hall`, `aisle`, `zone`
and `row` for physical areas. Neither a group kind, a lifecycle nor a display
label establishes numerical participation. Read exact associations from the
`scene` field of `get_scene(sceneId, includeProjected=true)` or from spatial
descriptors, and use saved samples for evidence. `includeProjected` defaults to
`false`. For updates, use the `cooling-scene/v1` document, not the `hall-view/v1`
projection.
Stage `update_scene` by circuit within each hall, then tie the halls into shared
headers. Use each committed revision's [framing and exact delta](../SKILL.md#present-retain-and-clean)
for review and [check geometry readiness](../SKILL.md#verify-geometry-readiness)
before moving to the next stage.

Use [workspace rename and creation recovery](../SKILL.md#sessions-sources-and-recovery)
for staged modeling: rename a writable experiment in place with
`open_hall(sessionId=..., name=...)` under the Co-Pilot guards, and reuse the
same `clientRequestId` only when retrying that workspace creation. Use
[structured equipment design loads](../SKILL.md#naming-and-group-kinds):
`properties.designLoad` records `liquidKW`, `airKW` and `totalKW` in kW, not in
`equipment.name`. Nested `properties` merge recursively; `null` deletes a key,
and a remaining `designLoad` must be complete. These metadata patches do not
declare simulation loads. For imported curves, follow the skill's
[staged binding and conflict review](../SKILL.md#build-and-run-ordinary-scenes).

Hall coolingSystems supports TCS+HTFW, standalone CHW+CW and hybrid
TCS+HTFW+MTFW+CW. CHW and MTFW are mutually exclusive. primaryPlantMode is the
plant authority: prescribed_boundary, dedicated_plant or shared_plant. A shared
plant requires facility scope and sharedPrimaryLoop=true. Do not sum its
whole-model energy ledger across DU partitions.

Use crah_coil parameters load_mode (prescribed_heat or air_ntu), Q_air_W,
UA, T_air_in [K], air_flow_kg_s, fan_speed and fan_power_rated_W. Chiller
parameters include command, T_chw_set [K], UA_evap, cooling_capacity [W],
cop_nominal, cop_temp_coeff, design_lift_K, cop_min and W_aux [W].
chiller_condenser_side carries a separate hydraulic curve and liquid inventory.
Runtime events/controllers admit coil fan_speed/T_air_in/Q_air_W, chiller
command/T_chw_set and PICV opening (canonical u); fan/command/opening bounds
are [0,1]. Read actual constructor/schema fields; do not substitute volumetric
air flow or UA_coil for the Engine's mass-flow and UA contract.

`solverExport` on `cooling-scene/v1` supports four-port HX/CDU and chiller,
two-port CRAH/tower, and one-port `expansion_tank`. Export preserves exact port
node identities, passage liquids, paired couplings and conservative geometry.
Boundary port targets use the skill's
[per-segment escaping](../SKILL.md#author-3d-geometry), not raw colon joining.
The 2D editor retains paired legs, geometry, parameters
and runtime setpoints. Published `storedEnergyJ`/`externalHeatW` sum represented
sensible stores/sources; mechanical expansion tanks have empty sums (zero).
Gas energy and pressure-volume work remain excluded, without an invented tank
thermal inventory.

For Wave 17 automatic fields, `solverHeatTransferW` carries solver passage
heat transfer in watts; present it in kW without changing the stored field or
substituting equipment design loads. Follow the shared
[engineering-unit guidance](../SKILL.md#inspect-results-and-physical-evidence)
for temperature, pressure, signed flow direction and energy. In Python and
solver inputs use the actual declared SI units; do not reconvert values that
`query_results` or the viewer already projected. Missing historical fields and
null samples are not zero duty.

summary.plant stores temperatureC, pressureKpa, dropKpa, flowLpm and heatMW on
run.times, separately from rack summaries. query_results and viewer
hover/series resolve these from every saved DU view. liquidHeatKW reports
positive absorbed plate/CRAH heat, positive chiller evaporator removal,
positive condenser rejection (evaporator plus compressor duty), and positive
tower rejection. Select the condenser solver edge explicitly to inspect its
distinct duty; the chiller asset defaults to the evaporator.

thermalDiagnostics.energy.circuits separates TCS, HTFW, MTFW/CHW and CW
storage changes, external heat, HX exchange and boundary exchange.
Electrical terms distinguish pump, compressor/auxiliary and tower/CRAH fan
power. totalElecPowerW, totalCoolingElecJ, pueCooling and plantCop retain their
declared represented-load basis. Sampled cumulative residualJ uses quadrature;
the instantaneous Engine balance defect remains a separate certificate.
All geometry and plant ratings are illustrative unless a declared physical
source replaces them. Static admission and saved samples do not certify
OEM operation, continuous safety, spatial accuracy or trajectory gradients.

### Author thermal inventory and meshes

Choose the [thermal transport model](../SKILL.md#simulation-scope-and-physical-evidence)
for the physics you need. Selecting conservative transport does not supply a
missing inventory. In a flat V3 model, put the physical dimensions on each
liquid passage's `thermal_geometry`, not in constructor `params`. For example,
an illustrative passage inventory for `CDU-01` is:

```json
{
  "volume_m3": 0.0002,
  "flow_area_m2": 0.001,
  "length_m": 0.2,
  "source": {"basis": "Illustrative design assumption"}
}
```

Author positive finite dimensions and a nonempty `source` (string or mapping).
`flow_area_m2` is the effective axial liquid-conduction area, not wall area or
a substitute for `UA`. `parallel_volume_fraction` and `wall` are physical
fields, not mesh settings. Use a declared `referenceInventory` with provenance
when supported by the scene schema; do not present it as measured data.

- **Let Engine size the grid:** omit both `cells` and `cell_edges`. Engine
  `enable_physical_thermal_model` preserves the inventory and fills in the
  mesh per passage, including companions. HX passages normally use
  source-resolving grids; a requested `heat_exchanger_cells` selects uniform
  sizing unless a `heat_exchanger_mesh` mapping is also supplied.
  `chiller`, `chiller_condenser_side`, `crah_coil` and `cooling_tower` use
  `distributed_cells` (default 32) and need explicit physical inventories.
  Direct Engine loading without preparation does not run this mesh policy.
- **Pin a grid:** give `cells` for a uniform grid or `cell_edges` for normalized
  edges from 0 to 1. If both are present they must agree; otherwise infer the
  count as `len(cell_edges) - 1` from the edges. On a conservative `Pipe`,
  explicit nonzero `params.n_cells` must agree with either pinned mesh form.
  Omitted or zero `n_cells` lets the pinned mesh supply the effective count.
  Preparation preserves declared grids unless an explicit mesh override or
  resolution qualification targets them. Meshes stay fixed during solves and
  differentiation.
- **Check coarse-grid error:** for balanced counterflow with equal stream
  heat-capacity rates and aligned uniform grids of `N` cells per stream,
  high-NTU effectiveness is bounded by `N/(N+1)` (0.5 at one cell, about
  0.94 at 16). This illustrates upwind truncation, not a universal bound for
  unequal grids, parallel flow or capacity-limited devices. Refine and check
  duty, temperatures, stored energy and relevant sensitivities for the study.

### Bind four-port companion passages

- **Compact:** both four-port owners use `primary_from` and `primary_to`, with
  optional `primary_edge_id`, `primary_spec` and `primary_params`. Use
  `thermal_geometry.primary` for HX/CDUs and `thermal_geometry.condenser` for
  chillers. The other companion key is an alias; if both are supplied they
  must match after mesh normalization. Set owner `fluid` for the secondary or
  evaporator and `primary_fluid` (default `water`) for the generated companion.
  Engine can infer omitted compact HX companion geometry from that circuit's
  bores, but a chiller and its condenser need explicit inventories.
- **Explicit:** in `primary_hx_mapping` or `chiller_coupling`, the bound
  companion edge supplies its own `thermal_geometry` and `fluid` (falling back
  to the model fluid when omitted). Owner-side companion geometry and liquid
  do not override the bound edge. Hall `componentParameters` rejects
  `primary_fluid` on an owner that binds an explicit companion edge; set
  `fluid` on that passage/circuit instead. Conservative HX film properties
  use the bound primary liquid. Each junction shares one liquid, but thermally
  coupled circuits can use different liquids, for example `dowfrost-lc25`
  secondary and `water` primary at `CDU-01`.
- **External HX primary:** use `thermal_geometry.primary` and `primary_fluid`.
  Without declared primary geometry, Engine can estimate it from an explicit
  positive nominal `primary_flow_m3s` and `primary_design_velocity_m_s`; it
  does not copy the secondary bore. A zero-flow operating schedule does not
  erase the fixed design geometry.
- **ExpansionTank:** `expansion_tank` is a mechanical pressure reference, not a
  liquid passage. Preparation neither adds `thermal_geometry` nor uses it
  for bore inference. Conservative expansion uses connected liquid inventories
  and does not support `network_volumes`. Do not use the two-port `Tank`
  inventory rules for an `ExpansionTank` chassis.

### Check part coverage

Use [`role: 'process'` and `parentId`](../SKILL.md#author-3d-geometry) for
modeled parts of a skid, CDU or facility assembly. `parentId` records ownership;
it does not create a solver binding. On Platform builds with `df99934`, the
projection preserves the authored `role` and reports `coverageReason: 'modeled'`
for solver-bound hardware. An assembly can be covered through its mapped parts
without a redundant binding. Reserve `role: 'context'` for unmodeled spatial
references, which report `coverageReason: 'unmodeled_context'`. A legacy bound
item may retain `role: 'context'` while reporting `modeled` instead.
Read the projected coverage and exact bindings in
`get_scene(sceneId, includeProjected=true).scene` rather than inferring either
from the role or hierarchy.

### Check pressure boundaries and pipe geometry

Follow the [shared solver input rules](../SKILL.md#solver-inputs-for-sealed-and-open-circuits).
For example, connect a hall's `expansion_tank` from `mechanical-ref` (`0 Pa`)
to `secondary-return` (unfixed liquid pressure). A thermally coupled primary
circuit can have its own separate pressure authority.

For an open circuit, add a `kind: "temperature"` boundary in kelvin at the
same `target` as each inflow-capable `kind: "pressure"` boundary. Engine
`preflight_model` reports unprescribed fixed-pressure liquid nodes in
`pressureReferences.unprescribedTemperatureNodes`. It rejects strictly inward
reservoirs without a temperature when all incident passages are forward-only
quasi-static pump inlets. Other nodes can be listed without static rejection;
a preflight pass does not permit inflow without a prescribed temperature.

For `Pipe`, keep the bore and length authoritative. When retaining generated
geometry, Engine checks any supplied `flow_area_m2`, `volume_m3` and `length_m`
with `rel_tol=1e-6` and zero absolute tolerance. Remove stale derived fields or
regenerate the geometry after a dimension change; do not adjust the physical
dimensions to match old metadata.

### Inspect static preflight and warnings

For an ordinary scene, use `configure_scenario(sceneId=..., config=...,
validateOnly=true)` for static admission and target checks without saving or
solving. Inspect the compact `preflight` block on **both** validation and save:
`pressureReferences` for pressure/temperature boundary evidence,
`energyStateCount` for the conservative state count (`null` for reduced),
`runtimeConditions` for limits of static admission such as the need to prescribe
an actual inflow reservoir's liquid temperature, and `warnings` for advisories. For current
scene inputs, inspect
`get_hall(sceneId=..., includeConfiguration=true).configuration.reports.admission`.
For a saved run, inspect `get_observation_reports(runId=...).admission`; the
saved admission reflects the submitted inputs, not a later scene edit. In
Engine Python, call `parser.preflight.preflight_model(model, solver_options=...)`
on the exact prepared inputs intended for execution.

Inspect each warning by `code` and its structured fields, not by parsing
`message`:

| `code` | What to check |
| --- | --- |
| `coarse_heat_exchange_mesh` | `componentId`, `componentType` and `cells`: an active conservative HX, chiller, `air_ntu` CRAH coil or cooling tower has an explicit owner mesh below 16 cells without a nonempty `resolution_certificate`. A `gradient_certificate` alone does not suppress the warning. |
| `unprescribed_temperature_nodes` | `nodes`: open fixed-pressure references without a prescribed liquid temperature. `pressureReferences.unprescribedTemperatureNodes` can also list closed-loop gauge nodes; do not treat them as reservoirs. |
| `unpaired_chiller_condenser_side` | `componentId`: the passive condenser passage has no bound chiller and receives no chiller heat rejection. |
| `unused_component_parameter` | `componentId`, `parameter`, `inputName` and `source`: a declared input is not used. Review resolved parameters before relying on it. |

An empty `warnings` list means no advisories were reported; an absent field
means they were not collected. Bounded responses can summarize a large list
with `truncated`, `count` and `preview`; do not treat the preview as exhaustive.
Warnings do not override admission errors. A pass does not certify runtime
convergence, spatial accuracy or gradients.

### Resolve initial fluid temperature

On Engine builds with `6093fa7`, `Pipe` and `Tank` resolve each initial fluid
temperature in this order (kelvin):

1. An explicit cell state in `component_states` (a per-CV override).
2. An explicit `Pipe.T_fluid_init` or `Tank.T_init` component parameter. An
   explicit `298.15 K` is a value, not an omission. Omitted or `None` skips
   this step.
3. The arithmetic mean of the declared `start` and `end` node temperatures,
   but only when both are declared via `fixed_T`, nodal `T_init`, or node `'T'`.
   A solver-filled node default is not a declaration.
4. `298.15 K` if either endpoint declaration is missing.

`T_wall_init`, `T_ext`, `T_amb` and `T_primary_in` remain independent. Fluid
initialization does not substitute for a prescribed inflow temperature.

### Sample a generic campus scene

For halls sharing campus headers, set `recordIntervalS` in the complete generic
scene `config` passed to `configure_scenario` or `run_simulation`. Use a positive
finite interval, or supply explicit `timesS` instead. If neither is supplied,
recording defaults to `dt`. Interval-based recording starts at zero and includes
the final time even when it falls between intervals. The saved config uses
canonical `timesS`; remove that field before switching back to `recordIntervalS`.
Hall `recordIntervalS` must be a multiple of `dt`. For composed scenes the
outer-step limit counts warmup and duration independently of recording, so
sparser recording does not increase the permitted integration-step count.

For example, with `duration: 3600`, `dt: 2` and `recordIntervalS: 30`, a campus
run records 121 samples before any added qualification times. At 20,000 output
columns that's 2,420,000 cells, versus 36,020,000 when recording every step.
Budget **total samples × output columns** below `MAX_FIELD_CELLS = 8_000_000`,
including final and qualification times, automatic fields, generated passages,
and custom observations. Null cells still count. Leave headroom for additional
halls and observations. Use `validateOnly` on the combined scenario and increase
the interval or choose sparser explicit times if needed; keep `dt` suited to the
physics and keep the samples required for the study.

## Conservative and reduced estimation boundaries

Follow the [physical model selection rules](../SKILL.md#simulation-scope-and-physical-evidence).
Do not apply reduced quasi-steady HX or transparent-pipe behavior to conservative
models. Check actual component applicability rather than assuming all features
listed in the schema work together.

`assimilate_states` supports first-order conservative backward-Euler EKF and
fixed-window MHE alongside reduced frozen-inlet linearly implicit Euler estimation.
Conservative dynamic states must be independent Kelvin storage aliases such as
`ode_state:coil.T_coil` or `ode_state:pipe.T_cv_0`; algebraic junctions,
mechanical references, overlapping aliases and raw Joule energy keys are rejected.
Pressure, flow, liquid-node temperature, ODE temperature and electrical-power
telemetry may be combined. The joint state-plus-parameter limit is 64.
Declare selected scalar states, bounded slow parameters, SI prior variances and
per-second process variance rates. Pass `result.continuation` with unchanged
model/options to continue. Do not switch physical models silently or reset
physical/control continuation merely to make a request run.

Optional inertia/coast-down, field plates, expansion references and shared primary
coupling have joint applicability limits. Read static admission and actual
execution reports. Unsupported combinations must fail visibly rather than
falling back to different physics. Complete-trajectory gradient qualification is
separate from local derivative interfaces.
