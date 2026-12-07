# Getting started with RDA Cooling Lab

Follow the [packaged installation and sign-in guide](plugins/diffliquidtwin/GETTING_STARTED.md#install)
to connect Codex. For another host, see [Harness Development](HARNESS_DEVELOPMENT.md).
The plugin does not upgrade the backend; check the connected tool schemas
before using newer options.

1. **Open or resume an experiment.** Keep the `sessionId` from `open_hall`
   and reuse it. A displayed saved result is not the source of the next job.
   For Python analysis, explicitly select a current scene with `sceneId` or a
   saved run with `sourceRunId`. If an ordinary scene is selected in model mode,
   return to the Hall draft before submitting an analysis of draft inputs.
   See [source selection and revision guards](plugins/diffliquidtwin/skills/diffliquidtwin/SKILL.md#sessions-sources-and-recovery).
2. **Validate inputs before running.** Review the
   [physical assumptions](plugins/diffliquidtwin/skills/diffliquidtwin/SKILL.md#simulation-scope-and-physical-evidence):
   a two-port `Tank` can derive liquid inventory from geometry; a one-port
   `ExpansionTank` uses separate cushion parameters. Missing pump suction
   evidence is not a default bore or a safety pass. For imported loads,
   preview the source and validate the proposed binding before applying.
   If the source or draft changes, retain the proposed target and review the
   current revisions rather than retrying automatically. For scene edits,
   follow the [port target rules](plugins/diffliquidtwin/skills/diffliquidtwin/SKILL.md#author-3d-geometry)
   and [property patch rules](plugins/diffliquidtwin/skills/diffliquidtwin/SKILL.md#naming-and-group-kinds).
3. **Read the evidence you need.** Use `describe_hall(section="readProjections")`
   to discover narrow reads and revision-bound pages. Compact write receipts
   do not include full readbacks. Read saved analysis summaries via
   `get_hall(runId=..., includeConfiguration=true).configuration.analysisSummary`,
   not the retired Named `get_configuration`. Use `get_artifact` for saved
   content; PNG pixels arrive in MCP `ImageContent`, not `structuredContent`.
   See the [read and receipt reference](plugins/diffliquidtwin/skills/diffliquidtwin/references/advanced.md#bounded-mcp-reads-and-compact-receipts)
   for paging. The default request body limit and separate record write cap
   are each 32 MiB; the uncompressed Named MCP reply budget is 64 MiB.
4. **Keep important results explicitly.** Workspace Keep captures the draft
   and selected content and its dependencies, not future runs. The latest
   unkept success has finite protection even in a kept workspace. Keep later
   results individually when needed, and preview cleanup before deleting.
   See [retention and cleanup](plugins/diffliquidtwin/skills/diffliquidtwin/SKILL.md#present-retain-and-clean).
