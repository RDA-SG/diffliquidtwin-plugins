# Changelog

## 0.5.12

- **Wave 26 — Hall spatial inspection:** Explains stratum views, selection views, rack focus slots, and peel-away skid enclosures. Keep display-only requests separate from model edits, and confirm what the Hall panel rendered from its reported context.
- Paired with Platform 0.13.11 and Engine 0.12.8. See [source provenance](SOURCE.md#release-pairing) for exact tags and commits. Installing the plugin does not deploy the backend.

## 0.5.11

- **Wave 24 — Conservative thermal modeling:** Engine 0.12.8 separates liquid inventory from mesh preparation, preserves authored passage meshes unless explicitly targeted for remeshing, and uses each heat-exchanger passage's liquid for film properties. Conservative preflight aligns with solver admission, and startup boundaries and the first control command are validated before they commit together. Platform reports preflight warnings and keeps analysis instances independent.
- **Wave 25 — Orthogonal 3D exploded views:** In Hall, use `focus_hall(explode=...)` to separate facility strata vertically (Mode 1A) or open a focused assembly without moving neighboring equipment (Mode 1B). Read `get_hall().context.explode` to verify what the panel rendered. The Editor's ColdPlate3D view separates thermal layers along Z for slice inspection (Mode 2). These views do not change model geometry or simulation results.
- Paired with Platform 0.13.10 and Engine 0.12.8. See [source provenance](SOURCE.md#release-pairing) for exact tags and commits. Installing the plugin does not deploy the backend.

## 0.5.10

- Paired with Platform 0.13.9 (Wave 23 DSE lossless MCP reads through 128 KiB, revision-bound `READ_PAGE` paging, compact write/delete receipts, live floating-island differential pressure, and Editor/Hall closure) and Engine 0.12.7. Clarifies unpaged Named `get_artifact` lossless behavior versus explicit `rowOffset` legacy paging. See [source provenance](SOURCE.md#release-pairing) for exact tags and commits. Installing the plugin does not deploy the backend.

## 0.5.9

- Paired with Platform 0.13.8, which adds surface-anchored zoom and consistent CAD navigation in Hall and the standalone Editor, and Engine 0.12.7. See [source provenance](SOURCE.md#release-pairing) for exact tags and commits. Installing the plugin does not deploy the backend.

## 0.5.8

- Wave 21 MCP guidance documents bounded read selectors and paging, plus compact write/delete receipts. Read back saved content separately instead of expecting it in a receipt.
- Viewer guidance covers display-only `focus_hall` controls: `colorScale` sets the legend range and `filters.systems` controls circuit visibility. The host discovers the single content-addressed Hall bundle at `ui://diffliquidtwin/hall/{version}/{digest}`.
- OAuth guidance explains the canonical MCP resource and token audience, and keeps viewer attach proof private to the App. The [host verification matrix](HARNESS_DEVELOPMENT.md#native-host-setup-and-verification) gives separate instructions for Codex, Claude custom connectors, and Antigravity IDE, distinguishing native OAuth, tool calls, and panel attach. Only Codex is packaged here.
- Paired release: Platform 0.13.7 and Engine 0.12.7. See [source provenance](SOURCE.md#release-pairing) for exact tags and commits. Discover supported capabilities on the connected service; installing the plugin does not deploy the backend.

## 0.5.7

- Wave 18 guidance covers sealed-loop `expansion_tank` and open pressure-boundary solver inputs, conservative `Pipe` bore/length geometry, and generic campus `recordIntervalS` sampling under `MAX_FIELD_CELLS = 8_000_000`.
- Clarifies `role: 'process'` + `parentId` part-coverage modeling versus `unmodeled_context` reference geometry, and documents explicit-versus-omitted `Pipe`/`Tank` initial fluid temperature inheritance.
- Paired release: Platform 0.13.6 and Engine 0.12.6. See [source provenance](SOURCE.md#release-pairing) for the exact tags and commits. Discover supported capabilities on the connected service; installing the plugin does not deploy the backend.

## 0.5.6

- Wave 16 guidance covers staged circuit edits, geometry readiness checks, revision framing with Follow AI, and retrieval of saved Python analysis summaries.
- Wave 17 guidance covers in-place workspace renaming, safe retries for workspace creation, structured equipment design loads, explicit solver readiness states, and engineering units for result fields. It distinguishes schematic topology explanations from solver-backed artifact publication.
- Paired release: Platform 0.13.4 and Engine 0.12.5. See [source provenance](SOURCE.md#release-pairing) for the exact tags and commits. Discover supported capabilities on the connected service; installing the plugin does not deploy the backend.

## 0.5.5

- Default to concise English engineering names in scenes regardless of the conversation language, unless the user explicitly requests another language.
- Use `folder` for organizational groups and `system` for engineering systems without adding physical geometry or solver participation. Use `showLabels` to control scene-label visibility in the 3D viewport.
- Paired release: Platform 0.13.3 and Engine 0.12.4. Installing the plugin does not deploy the backend.

## 0.5.4

- Wave 11 authoring guidance distinguishes spatial groups and equipment lifecycle (`installed`, `planned`, `reserved`) from solver participation. It explains local naming, stable IDs, and process, enclosure, and context roles.
- Wave 13 guidance places ports on equipment outer surfaces with explicit outward directions, separates enclosure geometry from process equipment, and explains 3D routing between real port poses. Discover the connected service's capabilities before using new fields.
- Paired release: Platform 0.13.2 and Engine 0.12.4. Installing the plugin does not deploy the backend.

## 0.5.3

- Defined the Wave 10 vertical-slice workflow: build and validate a hall or pod before joining slices into a campus model. Paired with Platform 0.13.1 and Engine 0.12.3.

## 0.5.2

- Introduced staged cooling-scene co-modeling from a blank workbench, with explicit current versus historical inputs and user-owned modeling decisions. Paired with Platform 0.13.0 and Engine 0.12.2.
