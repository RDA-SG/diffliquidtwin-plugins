# RDA Cooling Lab for Codex

Build cooling models, run simulations and Python analyses, and explore results in linked 3D views and charts with the Red Dot AI hosted service.

## Version 0.5.12

The Hall guide explains how to reveal facility strata, inspect rack focus
slots, and peel away skid enclosures. Read back the rendered view before
reporting what the panel actually showed.

Guidance now covers supported ordinary composed-scene simulations, saved
settings/revisions, explicit current versus historical inputs, numerical/spatial
mapping and truthful safety/energy/accuracy evidence. Advanced Python/task usage
is available separately, including all six task tools and the synchronous versus
asynchronous assimilation modes. Plugin **0.5.12** is paired with Platform
**0.13.11** and Engine **0.12.8**. Guidance also distinguishes spatial hierarchy
and equipment lifecycle from solver participation and explains how to place
and route services between equipment ports in 3D. The co-modeling workflow starts with a blank
workbench, then builds and validates one hall or pod at a time before joining
them into a campus model. Modeling decisions remain with the user. Installing this package
does not deploy its backend. Discover actual connected capabilities
instead of assuming production availability from a version number.

## Simulation scope and physical evidence

Use the skill's shared [simulation scope and physical evidence rules](skills/diffliquidtwin/SKILL.md#simulation-scope-and-physical-evidence)
for solver-backed analysis/publication, declared inventory, NPSH coverage and
derivative diagnostics. Solver-free external BI uploads are outside scope;
installation or static admission alone establishes no safety or accuracy claim.

## Install

Add [RDA-SG/diffliquidtwin-plugins](https://github.com/RDA-SG/diffliquidtwin-plugins) as a marketplace in Codex and install **RDA Cooling Lab**. Complete Casdoor sign-in with an authorized account. Anyone may install; service access requires authorization. See [installation and sign-in](GETTING_STARTED.md).

Ask Codex to open RDA Cooling Lab. Modeling instructions stay in the conversation. Resume an existing experiment using its session ID.

## Connection

The marketplace is `rda-cooling-lab`; the plugin and MCP namespace are `diffliquidtwin`. The remote endpoint is `https://diffliquidtwin-mcp.demo.rda.ai/mcp`.

The plugin contains skills, display assets and a remote HTTP MCP configuration. No local Python, Node or simulation backend is required. Casdoor OAuth credentials are managed by the host and never distributed in this repository. Authorized users currently share team workspaces.

The Platform supplies the viewer, tools, simulations and stored results. Inspect returned model assumptions, solver settings and result provenance when interpreting simulations.

Only the Codex package is currently provided. A future Claude Code package can share this repository while using its own manifest and marketplace entry.

See the [harness development guide](https://github.com/RDA-SG/diffliquidtwin-plugins/blob/main/HARNESS_DEVELOPMENT.md) for OAuth, MCP Apps, session and acceptance requirements.

New experiments use the service's automatic Engine method selection. An automatic thermal-step limit is JSON `null`; positive caps and explicit methods remain available. Read saved execution evidence for actual methods, fallbacks and tolerance scope. The plugin supplies no solver or frontend bundle.
