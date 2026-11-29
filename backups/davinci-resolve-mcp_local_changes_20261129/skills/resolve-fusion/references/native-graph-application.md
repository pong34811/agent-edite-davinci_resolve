# Applying native Fusion graphs safely

## Procedure after a composition-import refusal

1. Identify the exact timeline and clip, read its composition count/names, and inspect the generated settings. An injected Adjustment Clip can have no Fusion composition yet.
2. Attempt the matching MCP operation on one pilot only. If import fails, inspect that target and settings before choosing another route; do not repeat the failing import across every clip. Serialize live mutations even when clips differ, because they share one Resolve process.
3. When the failure justifies the repository's scripting fallback, connect through `resolve_common.connect_resolve` and wrap mutations in `preserved_state`. Reuse `GetFusionCompByIndex(1)` where appropriate, or create a composition with `AddFusionComp()` and inspect its default tools.
4. Apply the graph with native `AddTool`, `SetInput`, and `ConnectInput` calls. Preserve the clip's default MediaIn/MediaOut context; build nodes before wiring references. Lock during construction and unlock in `finally`.
5. Read back text/scalar values, connections, expressions, node count, and composition range; save. Render a short representative range and inspect actual pixels before expanding the batch.

This route produced a rendered MediaIn → Merge/TextPlus → MediaOut graphic on Studio 21.1.0.17. It does not validate every generated settings import, Paste call, or unrendered batch target.

## Settings and expressions

- When parsing native ordered settings with `DaVinciResolveScript.readfile`, make `collections.OrderedDict` available in the calling Python namespace; the bridge's conversion can reference that name. Validate the returned Tools structure before replacing nodes.
- Check the actual object's method inventory before invoking a settings loader; a Composition need not own methods exposed by a Tool, and dynamic attributes can be non-callable placeholders.
- Read an input's `GetExpression()` after `SetExpression(...)` rather than asserting setter truthiness; the measured setter returned None while storing the expression correctly.
- Parenthesize interpolated signed operands: generate `time-(-10)`, not `time--10`, which introduces Lua comment syntax instead of subtraction.
- Inspect rendered active and boundary frames to test expression evaluation; exact expression-string readback proves storage only.

## Legibility and resumability

- Calibrate TextPlus size on rendered Thai glyphs at the target raster, not a character-count formula alone; a wide card can still contain unreadably small text. Render-check size changes again rather than reusing the pre-change pilot as proof.
- Bound each live batch to a few clips and checkpoint completed targets by stable ID and range. After timeout, inspect composition counts and graphs before resuming; do not rebuild verified clips or assume unlogged targets completed.
- Keep structurally applied, pilot-rendered, and fully QC-approved states separate. Revised typography and later zooms require their own rendered evidence.
