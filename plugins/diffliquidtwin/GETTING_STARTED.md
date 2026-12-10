# Install and sign in to RDA Cooling Lab for Codex

The thin plugin connects to `https://diffliquidtwin-mcp.demo.rda.ai/mcp`.
Codex manages native OAuth sign-in, credential storage and refresh. Users need
no local Python, Node, Torch or backend.

## Install

Add this repository's marketplace in Codex and install **RDA Cooling Lab**.
The marketplace points to `plugins/diffliquidtwin`; that directory contains the
client package. Its manifest references the remote HTTP `.mcp.json`. Use native
connection discovery/sign-in; avoid registering the same URL twice. Installing
alone grants no service access: sign in with an authorized account. Ask Codex
to open Cooling Lab, then check that the native panel shows the experiment.
The named tools can still work if the host cannot mount a panel.

For Claude custom connectors and Antigravity IDE, use the host's native remote
connector settings if available. There is no separate plugin package here.
Follow the [native host setup and verification matrix](../../HARNESS_DEVELOPMENT.md#native-host-setup-and-verification)
to check OAuth, tool discovery and MCP App panel attach separately.

## Prepare, run and inspect

Ask for a parameterized room or a composed scene. Visual geometry needs a
supported numerical association before simulation. Have the agent explain
coverage/engineering assumptions, validate settings and save without running
when requested. A newer plugin cannot upgrade an older service.

Current inputs and displayed results are independent. **Run simulation** executes
saved current inputs; **Run displayed inputs** explicitly repeats historical
inputs. Configuration shows the source and effective timing. Limited timing
edits preserve explicit sampling/events; out-of-range dependent times require
correction. `recordIntervalS` controls saved sample spacing independently of
integration `dt`. In composed scenes choose it or explicit `timesS`, not both;
for Hall inputs use a multiple of `dt`. Numerical channels can be queried or
plotted without geometry. Coloring requires an actual export or explicit mapping.
Use `focus_hall` with `colorScale` for a comparable legend and `filters.systems`
for circuit visibility; neither changes saved values.

Safety warnings concern sampled checks and declared limits. Missing limits and
unknown absolute pressure are coverage gaps. Energy evidence and requested
accuracy qualification appear in configuration details. Missing reports do not
mean successful checks. Optional qualification can add reference computation;
trajectory-gradient qualification is separate. Availability follows connected
capabilities; Plugin **0.5.12** is paired with Platform **0.13.11** and Engine
**0.12.8**. This pairing does not identify the live service version. When
persistent settings are absent, the agent can explain which explicitly requested
one-run workflows remain available.

The finalized Platform contract has 43 tools (`API_VERSION = 4`) and
orientation in `InitializeResult.instructions`. The single Hall App resource is
`ui://diffliquidtwin/hall/{version}/{digest}`; the host discovers its current URI.
Ask the agent to check `describe_hall(section="readProjections")` on the actual
service before using [bounded reads and compact receipts](skills/diffliquidtwin/references/advanced.md#bounded-mcp-reads-and-compact-receipts).
Use `get_artifact` to read content after publication. `list_simulations` inlines
analysis summaries up to 2,048 UTF-8 bytes; for the full saved summary use
`get_hall(runId=..., includeConfiguration=true).configuration.analysisSummary`.

## Simulation scope and physical evidence

Ask the agent to apply the shared [simulation scope and physical evidence rules](skills/diffliquidtwin/SKILL.md#simulation-scope-and-physical-evidence).
Analysis and publication need a genuine simulation relationship; arbitrary
external BI uploads are unsupported. Missing equipment inventory, suction
geometry or derivative evidence must remain visible before interpreting results.

## Authentication requirements for operators

The service advertises protected-resource metadata, authorization discovery,
PKCE S256 and supported client registration. The host manages its own callback
and client identity; the plugin fixes neither. The protected-resource metadata
advertises the canonical HTTPS `/mcp` endpoint (for example,
`https://service.example.com/mcp`, with issuer `https://id.example.com`). The host
uses that URL as the OAuth `resource`. The access-token audience defaults to
this same URL. If the issuer maps it to a dedicated audience, operators can set
`DLT_OIDC_AUDIENCE` to that value. There is no fallback to the URL when the
override is set, and an empty or whitespace-only value fails startup. The
override does not change the advertised resource.

The service verifies signature, issuer, expiration, subject, audience and
revocation with the configured provider; provider outages fail access checks.
Keep credentials out of plugin files, conversations and model tool arguments.
Viewer attach tokens belong only in the App-private channel, never in model
content or logs. No static-token or local bypass is shipped.

## Restore an experiment

open_hall() creates a workspace and application session. Retain sessionId for
subsequent state tools and restore it with open_hall(sessionId=...). Login and
application sessions have separate lifetimes; reconnecting needs no new
experiment. list_workspaces discovers retained experiments. workspaceId opens
read-only; sourceWorkspaceId copies inputs into an editable experiment without
historical results. The hosted service uses an authorized shared team library,
without individual data isolation.

## Retention and cleanup

Experiments supports search, paging, viewing and explicit deletion. Continue
experiment copies inputs. Closing a panel/session deletes nothing; restarting
retains unexpired data. Keep protects selected results and their dependencies;
new runs/experiments otherwise follow temporary retention. Actual viewing and
queries count as use; background polling/lists do not.

Default retention: empty untouched workspace 24 hours; failed/cancelled/
interrupted jobs 7 days; temporary successful runs 14 days; inactive temporary
workspaces 30 days. The latest successful result is retained at least through
workspace last-use plus 30 days. Retained workspaces still have a finite lifetime;
explicitly kept results/actual analysis dependencies stay protected. Running/
queued jobs and online viewers are protected. The server checks expiration
periodically and capacity before new computation; cleanup never cancels active
jobs automatically.

Clean up previews exact candidates, estimated reclaimable bytes and skip reasons.
Execution rechecks state and uses those explicit IDs, excluding later jobs.
Deleting kept content requires explicit inclusion. Deleting a workspace removes
inputs, scenes, loads, results, analysis and sessions. Agents use the same
get_storage_status/set_retention/cleanup_workspace workflow with sessionId.

Hard-linked snapshots make logical size differ from reclaimable/actually freed
space; source deletion need not free its full logical size. Failed file removal
reports pending cleanup/warnings for retry. Missing displayed sources show
unavailable instead of selecting unrelated results. Report capacity reclaimed
only after actual disk release.

## Troubleshooting

Verify service authorization and reconnect through host connection settings for
sign-in errors. Retain sessionId. Report loaded interface build, service version
and actual job error where available. The package includes no local bridge or
frontend build. Use repository Issues without private data/credentials. Loader
success, backend access and native-panel rendering are distinct checks.
