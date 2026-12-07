# Connecting another harness to DiffLiquidTwin

Use the existing remote MCP service, tool contracts and MCP App frontend when
connecting Codex, Claude custom connectors or Antigravity IDE. This repository
ships only a Codex package. The other host paths below are setup and verification
guidance, not claims of native OAuth or panel compatibility.

## Repository boundaries

- This public repository contains client manifests, skills, installation instructions and display assets. Use the target harness's actual package format and keep each installation entry independently testable.
- Platform owns the MCP endpoint, OAuth resource validation, workspace state, job workers, result storage and the viewer bundle. Engine owns pure thermo-hydraulic physics, numerical integration and derivative APIs; Platform owns application tasks and analysis orchestration. Neither belongs in a thin client package.
- The Codex references are [`plugin.json`](plugins/diffliquidtwin/.codex-plugin/plugin.json), [`.mcp.json`](plugins/diffliquidtwin/.mcp.json) and the [skill](plugins/diffliquidtwin/skills/diffliquidtwin/SKILL.md). They illustrate the boundary, not a manifest format to copy into another harness.

## Connection and OAuth

Use the service's Streamable HTTP URL. The included Codex manifest supplies its
hosted endpoint; for a private deployment, a generic example is
`https://service.example.com/mcp` with issuer `https://id.example.com`.

Operators set `DLT_PUBLIC_URL` to the canonical public HTTPS `/mcp` endpoint
without a trailing slash. That same URL is advertised as `resource` in OAuth
protected-resource metadata (for the example, at
`https://service.example.com/.well-known/oauth-protected-resource/mcp`) and
used as the RFC 8707 `resource` in OAuth requests. It is also the default
required token audience. Set `DLT_OIDC_AUDIENCE` only if the issuer maps this
resource to a dedicated, different audience. If set, only that audience is
accepted; there is no fallback to the MCP URL. Empty or whitespace-only
values fail startup. The override does not change the advertised resource URL
or what the host sends as `resource`.

Use the harness's native OAuth client. Follow the endpoint's `401` challenge and protected-resource metadata, then authorization-server discovery. Use authorization code with PKCE S256, the advertised registration mechanism (CIMD or DCR when supported), and the endpoint's resource identifier in authorization and token requests. Let the harness generate its own callback and store and refresh credentials. Do not copy Codex's callback, client identity or cached tokens into another harness.

Client-registration support must be verified against the target harness and live discovery. If its native client cannot use the advertised registration mechanism, report that specific gap before adding an adapter or asking the authentication administrator for a pre-registered client. A static bearer-token example is not the normal installation path.

The service checks access-token validity and resource audience. Successful login to the same issuer alone does not grant access to this resource. Preserve rejection of expired, revoked, wrong-resource and ID tokens. Do not put user tokens, client secrets, deployment credentials or private configuration in this repository, skills, HTML or browser JavaScript.

## Tools, workspaces and sessions

Negotiate MCP with `initialize`, read the orientation in
`InitializeResult.instructions`, then discover `tools/list` and `resources/list`.
The finalized Platform contract exposes 43 tools (`API_VERSION = 4`), including
app-only `hall_api`. The catalog budget for the uncompressed JSON-RPC
`ListToolsResult` is 110,000 bytes. Hosts may filter app-only tools from the
model; do not count a model-facing picker as the wire catalog. Read
`describe_hall(section="readProjections")` for one capability section, or omit
`section` for the full catalog; this call does not need an application session.
The connected server's schemas are authoritative; do not copy the catalog.

1. `open_hall({})` creates a workspace and editable application session. Keep its returned `sessionId` and `workspaceId`.
2. Pass that explicit `sessionId` to subsequent stateful tools. An MCP transport session and a DiffLiquidTwin application session have different lifetimes.
3. `open_hall({"sessionId":"…"})` reopens the same application session. `open_hall({"workspaceId":"…"})` opens an existing workspace read-only. Use `sourceWorkspaceId` to create an editable input copy when required; it does not copy historical results.
4. Use the returned draft revision for edits. On a revision conflict, reread the inputs and reconcile the human or agent's newer edit. After a transport timeout, query state before retrying a write or submitting another job.

Keep saved-run inputs and execution evidence separate from current draft edits.
Async simulation tools return jobs that must be polled to a terminal state.
`list_simulations` may inline analysis summaries up to 2,048 UTF-8 bytes. Read
the full saved summary from
`get_hall(runId=..., includeConfiguration=true).configuration.analysisSummary`,
not the retired Named `get_configuration` tool. Page the summary if folded.
Reopen the existing panel session without submitting another simulation.

### Payload limits and result handling

The default HTTP request body limit is **32 MiB**; `DLT_MAX_REQUEST_BYTES=0`
selects that default, not unlimited. The separate serialized workspace record
write cap is **32 MiB**. The **64 MiB** Named MCP reply ceiling applies to the
complete uncompressed UTF-8 JSON-RPC reply, including `structuredContent`,
text, metadata and any image content. Transport compression does not raise it.

Preserve structured content and errors rather than flattening everything to
text. `get_artifact` returns registered PNG pixels as `ImageContent` with
`mimeType="image/png"`; `structuredContent` carries MIME and presentation
metadata, not `dataBase64`. Forward the image entry as well as the structured
response. `summaryOnly=true` requests metadata without pixels.

Keep compact Named MCP write, validation and deletion receipts distinct from
full reads: preserve IDs, revisions, readiness and warnings, then read saved
inputs or refresh inventories separately. For instance, `publish_artifact`
omits `artifact.content` and `import_load_profile` omits the sampled preview.
App-private `hall_api` and direct Python dispatch have different contracts.
An over-limit reply may follow a committed write; check saved state before
retrying.

Expose projection flags and revision-bound `page` selectors without treating
partial responses as complete. Named MCP auto-folds eligible sub-blocks over
**128 KiB** of compact UTF-8 JSON; eligible blocks at or below that threshold
retain their v4 values, within the selected projection and reply budget. Pages,
folds and rejected reads do not acknowledge Co-Pilot handoff changes. See the
[bounded reads and compact receipts guide](plugins/diffliquidtwin/skills/diffliquidtwin/references/advanced.md#bounded-mcp-reads-and-compact-receipts)
for selectors, continuation rules and receipt fields.

## Ordinary composed-scene lifecycle

Discover configure_scenario sceneId/generic-config support before saving settings.
get_scene returns scenario and scene revision. Validation is read-only; saves
require expectedRevision and a complete config. Omitted Run config uses saved
settings; explicit config is a one-run replacement. For `run_simulation`,
`sceneId` selects current scene inputs, `sourceRunId` selects immutable
historical inputs, and no selector runs the Hall draft. `run_analysis` differs:
without `sceneId`, `sourceRunId` or `model`, it uses the ordinary scene selected
in model mode, otherwise the initialized Hall draft. For deliberate draft
analysis, return from an ordinary scene with `focus_hall(sceneId=null)` and
use the reviewed `expectedDraftRevision`. A displayed result is not a saved-run
selector for either tool.

Use `get_hall(includeConfiguration=true)` with `sceneId` for current ordinary
scene settings or `runId` for saved inputs and execution evidence.
Discover numerical descriptors through `list_entities` kinds/query/pagination and
use existing query/selection/trend paths independently of geometry. Only actual
export or explicit physical mappings permit coloring. Temporal safety/energy
report queries are paged and separate from ordinary metric queries.

## Advanced tasks

The connected service may advertise six task tools:

- `calibrate_parameters`: fit bounded model parameters to declared observations.
- `optimize_controls`: optimize static setpoints or initial-scope PID gains,
  optionally including the working setpoint; discover actual execution scope
  and controller applicability before submitting.
- `optimize_design`: optimize bounded design parameters against physical objectives.
- `analyze_observability`: evaluate sensitivity and identifiability of declared observations.
- `design_sensors`: select physical sensors using their complete temporal blocks.
- `assimilate_states`: estimate supported states and bounded slow parameters
  with EKF or fixed-window MHE.

Discover schemas from the service; pass the application session, bounded scalar
parameters and task-specific options. The first five tools are asynchronous.
`assimilate_states` defaults to a synchronous single step with `measurements`;
`trajectory` mode defaults to an asynchronous batch. Its `asynchronous` option
explicitly overrides that default. First-order conservative backward-Euler EKF/MHE
supports independent Kelvin storage states and bounded slow parameters (64 joint
coordinates), alongside reduced-model estimation. Conservative algebraic junction
states and raw energy coordinates are rejected. Pass
`result.continuation` with unchanged model/options for subsequent steps and
declare SI prior variances and per-second process variance rates.

Poll asynchronous jobs with `get_task_result(jobId)` to a terminal state;
synchronous assimilation returns JSON directly. JSON task results have no
simulation frames and never modify the draft. Read-only sessions can retrieve
results, but cannot execute tasks. Existing cancellation, deletion and retention
tools apply to jobs; polling does not keep them.

Preserve `run.safetyEnvelope` and violation `alerts`, and the viewer's reported
`context.safetyEnvelope` / `safetyAlerts`. Limits are declared assumptions and
samples cannot certify continuous-time or OEM safety. Optional `dsxControls`,
`controlEvents`, `sharedPrimaryLoop`, `traySubmodels` and scene `solverExport`
are service contracts; do not enable them merely to open a legacy result.
The paired Engine supports water and DOWFROST LC25 selectors; generic `pg25`
and `eg30` selectors remain unsupported. `Re_ref`, `Re_0`, `n_re` and `Q_bep_ref`
are not supported component constructor parameter names. Use the supported
`htc_reference_mdot`, `htc_hydraulic_diameter` and `htc_flow_area` parameters
where the component admits flow-dependent HTC, and `q_bep_fraction` for the
pump's best-efficiency flow fraction. Discover component-specific applicability;
do not substitute these names blindly across component types.

Conservative cooling towers retain declared wetted inventory/thermal geometry
and transport dynamics, with heat rejection and fan control. Supported tower
parameters include `thermal_mode`, `hinge_width_K`, `capacity_transition_W` and
`fan_transition_fraction`. Verify actual model admission and execution evidence;
model admission and trajectory-gradient qualification remain separate from
conservative assimilation support. Read the skill's advanced reference for
five-channel observations, time-resolved aggregation, structured design terms
and split-range PID bindings.

Forward the advertised load basis `it|liquid|air` without inference.
Liquid requires TCS and IT hierarchy targets; air requires MTFW/CHW and
facility/hall/DU/CRAH targets. IT rejects CRAH, splitting once into liquid and
serving Hall/DU air shares in hybrid operation; standalone CHW+CW allocates all
IT heat to coils. Preserve additive disjoint rack profiles, total/per-member
allocation and weights. Reject incompatible targets without changing drafts.

For container-scoped `bind_load_profile`, use
`target={"kind": "facility"|"hall"|"du"|"su"|"rack", "id": ...}` and omit
`bindings`; supply `allocation="total"|"per-member"` and select `seriesId` for
multi-series sources. The service expands that scope; facility may omit `id`.
Leaf `tray` and `crah` targets follow the same basis restrictions.
For explicit leaves, use `bindings=[{"seriesId": ..., "entityIds": [...],
"distribution": "total"|"per-member"}]`. Those IDs must identify compatible
leaf coldplates, racks or CRAHs, never facility/Hall/DU/SU containers. Each
binding requires `distribution`; top-level `allocation` cannot substitute for
it. Weights apply only to totals. `bindings=[]` unbinds instead of expanding a
target. Preview the source with `get_load_profile(previewOnly=true)` and stage
the source, series, target and allocation for review. Validate with
`bind_load_profile(validateOnly=true)` and both the reviewed
`expectedProfileRevision` and `expectedDraftRevision`; apply using those same
guards. On conflict, retain the proposed binding for review, reread the source
and draft, and revalidate the reconciled change. Do not automatically retry
with newer revisions or discard the staged intent.

Compose calibration and first-order EKF/MHE assimilation with qualified
initial-point trajectory evidence and design optimization. Min-PUE combines
`elecPowerWeight` + `temperatureCeilings` + `safetyPenalty`; Max-IT Capacity
uses `thermalPowerMaximizeWeight` plus those ceilings/safety terms and active
thermal coordinates. Forward optional `thermalPowerComponents` unchanged;
duplicate `coldplate_power`/`Q_chip` aliases and `air_ntu` `Q_air_W` are invalid.
Ceilings accept Kelvin node/storage temperatures or `chip_peak`, preserve
every sample regardless of mean aggregation, and return worst-case
`thermalMargins`/`thermalFeasible` alongside `safetyEnvelope`/`safetyFeasible`.
Check both flags before claiming a usable optimum; initial-point qualification
does not qualify distant iterates or continuous-time safety.
Use `publish_result_fields` for sourced comparative 3D fields and
`publish_artifact` for ECharts/table evidence associated with completed runs.

### Opt-in trajectory-gradient evidence

Forward the service's `gradientQualification` object unchanged in scenario
`config` or transient task `options`. Discover fields from the schema:
`candidates`, two strictly finer `references`, component/type `axes`, bounded
`parameters`, `observations`, common `timesS`, optional geometric
`dtCandidates=[dt,dt/2,dt/4]`, `relativeGradientBudget` (default 0.01),
`gradientFloor`, `observableBudgets`, `fdStep`, `fdRtol` and `fdAtol`.
Three layers measure frozen-trace reverse/forward AD versus FD, optional temporal
convergence, and three-grid spatial gradient agreement. Keep this opt-in
separate from observable-only `meshQualification` / Engine thermal resolution
(the conceptual `thermalResolution` workflow, not a Platform JSON field); do not enable either merely to open an old result.

Transient tasks default policy scope to their own parameters, channels/objective
and observation times, reject explicit mismatches and steady-only initial tasks,
and qualify theta_0 once before reusing a fixed mesh through optimization.
Cache reuse binds exact execution and numerical-source identity. Preserve
`qualified`, `reused`, `failed`, `unqualified` and `inherited_source_evidence`
statuses; inherited evidence cannot qualify edited inputs. The certificate is
measured at the initial parameter point, without a continuum proof or coverage
of distant optimizer iterates. Respect explicit compute scope and paused work.

Retain `get_observation_reports(runId).thermal_transport.gradient_certificate`
(and `resolution_certificate` when present),
`get_hall(runId,includeConfiguration=true).configuration.reports.gradientAccuracy`,
and `get_task_result(jobId).result.gradientQualification` / `.gradientCertificate`.
The full certificate includes accepted-step AD/FD errors, temporal status/order,
selected/reference meshes and relative error budget. Configuration reports stay
bounded; page folded certificate evidence without starting a new solve. The
shared English/Chinese panel renders the same gradient overview and structured
trajectory-qualification section. See the [advanced reference](plugins/diffliquidtwin/skills/diffliquidtwin/references/advanced.md#trajectory-gradient-qualification)
for policy examples and numerical scope.

## Reusing the MCP App

`ui_resource_uri(bundle)` produces `ui://diffliquidtwin/hall/{version}/{digest}`,
the sole listed and readable Hall UI MCP resource. There are no `ui://.../docs/...`
resources. Obtain the current URI from `open_hall` metadata
(`_meta.ui.resourceUri`) or resource discovery; do not hardcode it. The digest
changes with the bundle bytes. Read `text/html;profile=mcp-app` over the
authenticated connection and run it in the host's MCP App container, honoring
its declared CSP and negotiated host capabilities.

### Private viewer attach

| Successful call | Model-visible result | App-private result metadata |
| --- | --- | --- |
| `open_hall` | Named tool result, including public `sessionId` and `workspaceId` | Top-level result `_meta.viewerToken` and `_meta.viewerTokenSeq` when proof is issued, alongside `_meta.ui.resourceUri`. The proof is **not** under `_meta.payload`. |
| `hall_api(action="session_open", args=...)` | Generic `Hall UI updated.` text, not a structured workspace result | `_meta.payload` carries the workspace/session data and, when issued, `viewerToken` and `viewerTokenSeq`. |

Forward the first envelope intact to the App's tool-result channel. The bundled
App binds the public `sessionId` by calling `hall_api(session_open)` with
`args.sessionId`, its own `args.viewerSessionId` and `args.viewerToken` when
provided. It uses `viewerTokenSeq` to order attach results for the same session;
the sequence is not a `session_open` argument. The second envelope also covers
App-initiated open/reopen calls. Keep its proof scoped to the panel and session.
A public `sessionId` alone does not authorize a new viewer to attach.

Forward `callServerTool` over the same authenticated connection and preserve
`_meta.payload` for the App. `_meta.ui.visibility=["app"]` is host-side filtering,
not server authentication; preserve server viewer-binding and read-only checks.
Never echo viewer tokens or raw private envelopes into model-visible content
(including `structuredContent`, tool arguments exposed to the model, and model
context attachments) or logs, traces or diagnostics. If the host cannot keep
App metadata private, do not enable panel attach; use the named tools instead.

Keep the viewer's existing panel-instance binding and applied-state reporting. A requested camera or playback change is not proof the panel displayed it; inspect the applied revision and panel context. A reopened panel takes ownership according to the service's existing rules. Do not invent a new host/session routing layer.

Message, model-context attachment and fullscreen capabilities are optional and must follow capability negotiation. A harness without MCP Apps can still use the numerical tools, but cannot claim interactive viewer support. A standalone browser preview verifies page behavior only; the target harness needs its own native panel and screenshot checks.

## Simulation scope and physical evidence

Apply the packaged skill's shared [simulation scope and physical evidence rules](plugins/diffliquidtwin/skills/diffliquidtwin/SKILL.md#simulation-scope-and-physical-evidence)
in every harness. Preserve solver-backed `run_analysis`, `publish_result_fields`
and `publish_artifact` admission/provenance, inventory assumptions, NPSH coverage
and derivative diagnostics. A two-port `Tank` can derive liquid inventory from
instance geometry; a one-port `ExpansionTank` uses separate cushion parameters.
NPSH needs explicit suction data or a uniquely adjacent pipe bore; do not fill
missing coverage with a synthetic pump default. Keep unavailable evidence and
qualification scope intact in both model-facing responses and the App. Preserve
[boundary port escaping](plugins/diffliquidtwin/skills/diffliquidtwin/SKILL.md#author-3d-geometry)
and [recursive properties patches](plugins/diffliquidtwin/skills/diffliquidtwin/SKILL.md#naming-and-group-kinds)
when adapting scene authoring.

Workspace Keep captures selected content and dependencies; it does not
indefinitely retain future runs. Latest-success protection uses the finite
workspace idle horizon even when the workspace is kept. See the
[retention workflow](plugins/diffliquidtwin/skills/diffliquidtwin/SKILL.md#present-retain-and-clean).

## Solver configuration and results

New experiments use Engine `method="auto"` and `max_thermal_step_s=null`. `null` delegates thermal-step selection to Engine; zero is invalid. Positive caps and explicit methods remain available. Read current schemas rather than maintaining a separate method list. The service's configuration summary is suitable for ordinary inspection; request full configuration for detailed diagnosis.

Outer integration timing, control timing, output recording and internal thermal
steps are distinct. For ordinary scenes use `config.recordIntervalS` or explicit
`config.timesS`, not both, in a complete configuration. Hall convenience
patches retain their own scope; the Hall recording interval is a `dt` multiple.
Standalone Editor `maxSteps` limits history-file replay rows, not CSV-free
interactive canvas sessions or the Hall run duration.
Saved execution evidence records actual methods, fallbacks, work and tolerance
scope. A requested `auto` method or a successful run alone is not a global
accuracy guarantee. Inspect model assumptions and result provenance before
interpreting temperatures, flows or pressures. For panel checks, use the skill's
[`focus_hall` display controls](plugins/diffliquidtwin/skills/diffliquidtwin/SKILL.md#present-retain-and-clean)
to verify `colorScale` and `filters.systems` without changing saved samples.

## Native host setup and verification

Use the host UI, not a CLI relay or standalone preview. Test only with an
authorized account and disposable experiment. Record the host build and service
version, and mark each column separately as passed, failed, blocked or not run.
The matrix lists checks to perform; none of the live checks is certified here.

| Host and setup | OAuth | Tool discovery and calls | MCP App panel attach |
| --- | --- | --- | --- |
| **Codex**: Install RDA Cooling Lab from the marketplace in the host UI. Use the manifest's connection entry; do not add it twice. | Complete native sign-in, then reconnect and verify refresh. | Check the connected server and call `describe_hall(section="readProjections")`. A local manifest loader result does not prove live discovery. | Ask Codex to open Cooling Lab. Check that it mounts the current bundle, attaches to the returned session, and reopens that same session. |
| **Claude custom connectors**: In the host's connector settings, add a custom connector with the HTTPS `/mcp` URL and enable it in a conversation if available. This is not a Claude Code package. | Verify the connector can discover the issuer, register as supported, and complete native login and refresh. Report account or admin restrictions separately. | Call `describe_hall(section="readProjections")` in the connector-enabled conversation. Check for app-only filtering; a working named tool does not prove Apps support. | Only if the connector surface supports MCP Apps and private metadata, call `open_hall` and test mount, attach and reopen there. Otherwise record the missing capability, not a passed panel check. |
| **Antigravity IDE**: In the IDE's MCP server settings, add the HTTPS `/mcp` URL if the installed build offers remote Streamable HTTP. Do not substitute a local stdio bridge. | Check that the installed IDE can complete native OAuth discovery, login and refresh for this remote server; report a missing step without switching to pasted bearer tokens. | Confirm the connected server and call `describe_hall(section="readProjections")` from the IDE agent. A server entry in settings is not a successful call. | Only if the IDE supports MCP App resources and private metadata, run `open_hall` and test native mount, attach and reopen. Otherwise record the gap separately from OAuth and tools. |

For each host, verify that an unauthenticated connection is rejected before
marking the OAuth column passed. Where wire discovery is observable, check the
orientation, catalog and sole resource against the contract above. For a panel
pass, observe authenticated App calls and session binding without recording
proof values. Check revision conflicts after alternating human and agent edits,
then inspect a saved result and observe Equipment/Cooling, Inspection, playback
and a matching `context.appliedViewSequence`. For native WebGL2 acceptance,
confirm that the mounted panel uses WebGL2 and capture a sanitized screenshot
of rendered Hall geometry. An iframe opening, tool success, backend test, or
browser preview alone is not native panel or WebGL2 evidence.

Add only the target harness package and the smallest demonstrated transport adaptation. Backend deployment, OAuth policy changes and numerical changes require their own scoped work in their owning repositories.
