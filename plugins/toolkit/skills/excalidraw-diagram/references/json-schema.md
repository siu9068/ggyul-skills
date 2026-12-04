# Excalidraw JSON Schema

## Element Types

| Type | Use For |
|------|---------|
| `rectangle` | Processes, actions, components |
| `ellipse` | Entry/exit points, external systems |
| `diamond` | Decisions, conditionals |
| `arrow` | Connections between shapes |
| `text` | Labels inside shapes |
| `line` | Non-arrow connections |
| `frame` | Grouping containers |

## Common Properties

All elements share these:

| Property | Type | Description |
|----------|------|-------------|
| `id` | string | Unique identifier |
| `type` | string | Element type |
| `x`, `y` | number | Position in pixels |
| `width`, `height` | number | Size in pixels |
| `strokeColor` | string | Border color (hex) |
| `backgroundColor` | string | Fill color (hex or "transparent") |
| `fillStyle` | string | "solid", "hachure", "cross-hatch" |
| `strokeWidth` | number | 1, 2, or 4 |
| `strokeStyle` | string | "solid", "dashed", "dotted" |
| `roughness` | number | 0 (smooth), 1 (default), 2 (rough) |
| `opacity` | number | 0-100 |
| `seed` | number | Random seed for roughness |

## Text-Specific Properties

| Property | Description |
|----------|-------------|
| `text` | The display text |
| `originalText` | Same as text |
| `fontSize` | Size in pixels (16-20 recommended) |
| `fontFamily` | 6 = Nunito (labels, default), 3 = Cascadia mono (code), 5 = Excalifont (hand-drawn). Legacy: 1 Virgil, 2 Helvetica. Also: 7 Lilita One, 8 Comic Shanns |
| `textAlign` | "left", "center", "right" |
| `verticalAlign` | "top", "middle", "bottom" |
| `containerId` | ID of parent shape |
| `lineHeight` | 1.25 (default) |
| `autoResize` | true (optional; defaults on load) |

## Arrow-Specific Properties

| Property | Description |
|----------|-------------|
| `points` | Array of [x, y] coordinates — first point MUST be [0, 0] |
| `startBinding` | Connection to start shape |
| `endBinding` | Connection to end shape |
| `startArrowhead` | null, "arrow", "bar", "dot", "triangle" |
| `endArrowhead` | null, "arrow", "bar", "dot", "triangle" |
| `elbowed` | true for 90°-routed elbow arrows (arrows only; pair with `roundness: null`). Excalidraw recomputes elbow routes on load — for precise manual routing, prefer a normal arrow with explicit waypoints in `points` |

## Binding Format

```json
{
  "elementId": "shapeId",
  "focus": 0,
  "gap": 2
}
```

## Rectangle Roundness

Add for rounded corners:
```json
"roundness": { "type": 3 }
```
Use `"roundness": null` for sharp corners. Type 2 = curved lines/arrows.

## Optional Fields Filled on Load

Excalidraw normalizes elements when opening a file — these can be omitted when hand-authoring:

- `index` — fractional z-order string (e.g., "a1"); assigned from array order if missing
- `frameId` — null unless the element belongs to a frame
- `updated` — timestamp

Element array order determines z-order (later = on top).

## Output File Format

Two formats. The scene JSON is identical in both — only the wrapper differs.

**Pick `.excalidraw.md`** (Obsidian Excalidraw plugin format) when the project already contains `.excalidraw.md` files, is an Obsidian vault, or the user mentions Obsidian. **Otherwise use `.excalidraw`** (plain JSON, for excalidraw.com / VS Code).

### Scene JSON (both formats)

```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://excalidraw.com",
  "elements": [...],
  "appState": {
    "viewBackgroundColor": "#ffffff",
    "gridSize": 20
  },
  "files": {}
}
```

### `.excalidraw.md` Wrapper (Obsidian)

The exact structure below — frontmatter keys and section headings are parsed by the plugin, so don't alter them:

````markdown
---

excalidraw-plugin: parsed
tags: [excalidraw]

---
==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠==

# Excalidraw Data

## Text Elements
First text element content ^aBc12XyZ

Multi-line text keeps
its line breaks ^Qw9RtY3k

%%
## Drawing
```json
{ ...scene JSON exactly as above... }
```
%%
````

**Wrapper rules:**
- **Text element IDs MUST be EXACTLY 8 alphanumeric characters** (`aBc12XyZ` — nanoid style, `[A-Za-z0-9]{8}`). The plugin parses entries with the regex `/\s\^(.{8})[\n]+/` — an ID of any other length fails to match, and that entry's text (including its `^id`) gets absorbed into the next entry on load, **corrupting the drawing with concatenated text and visible `^id` suffixes**. This applies ONLY to text elements; shapes and arrows never appear in this section and may use descriptive IDs (`gen-rect`, `arr-loop`).
- **`## Text Elements`**: one entry per text element (in element order): the element's text verbatim, then a space and `^<8-char-id>` at the end of the last line, with a blank line between entries. On load the plugin syncs this section back into the JSON (markdown wins), so it MUST match each element's `text` exactly.
- **`%%` markers**: one `%%` line before `## Drawing` and one `%%` as the file's last line — this matches the plugin's save format and hides the JSON in Obsidian's reading view.
- **`## Drawing` block**: write a plain ```` ```json ```` block. The plugin reads it directly and converts it to `compressed-json` on its next save — never attempt to hand-write `compressed-json`.
- **Editing an existing file** whose Drawing block is `compressed-json`: extract the JSON first with `--dump-json` (see Render & Validate), edit it, then write the Drawing section back as a plain ```` ```json ```` block and regenerate `## Text Elements` to match.
- The render script validates all of the above for `.excalidraw.md` inputs and prints `WARN(obsidian):` lines — **fix every warning before delivering**.
