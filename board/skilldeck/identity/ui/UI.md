# Skilldeck â€” UI

## Visual Philosophy
A calm ledger. The capability table *is* the product: rows are capabilities (skills and MCP servers), columns are agents, and each cell answers "can this agent use it?". The screen should feel like reading a well-kept manifest â€” quiet, aligned, trustworthy â€” with the eye pulled only to rows that need attention.

## Spatial & Hierarchy Grammar
- **One primary surface, a real working table.** The main view is one grouped table of skills and MCP servers under "What your agents can do". It is a working instrument, not a poster: grouping, filters, search, keyboard navigation (/ j k Enter) and a row action menu are core, never trimmed for minimalism.
- **Row anatomy:** mono name â†’ origin tag (Independent / Plugin / Built-in / MCP server) â†’ version and drift badges (Version Drift, Content Diff, Launch differs, N copies) â†’ muted description; then Budget, Risk (hover for findings), Creator, and one cell per agent.
- **Agent columns** show agents found on this machine ("Show all agents" reveals the rest). The header carries the agent name and, when the agent has its own skills folder, its description budget bar; hovering lists the folders it reads.
- **Cells say what the agent actually has:** the version (`v1.0.3`), `local`, `plugin`, `built-in`, `disabled`, or the MCP transport, with `Ã—N` for duplicates. Never an ambiguous glyph.
- **Marketplaces live in the table:** a plugin row says where it came from ("via heydamir"), carries "Update available" when its catalog is ahead, and updates from its row menu or its Marketplace group header. Fewer trips to other pages is a feature.
- **Grouping is core:** My groups (custom, colour-coded), Plugin (with bundle info), Marketplace (source, status, Update), Creator, Origin, Runtime, Risk, Flat; group headers collapse and carry the group colour as a line accent.
- **Row click opens the action menu** anchored at the click: read or compare copies, inspect a copy in Quarantine, assign/clear a group; for MCP rows, each agent's registration (launch command, env/header names only, config file).
- **The table is its own scroll area:** column lines on every column, header row sticky while scrolling, wide agent lists scroll inside the table, never the page.
- **Controls:** search, filter chips with counts (All, Independent, Plugins & Built-in, MCP servers, Updates, Drifts / Diffs, Risks), a quiet "Marketplaces checked 3h ago Â· Check now" status, group-by segmented control, "Show all agents" switch, and one primary "Import to Quarantine" action. Secondary destinations ('Vet & install', theme) are quiet links in the header.
- **Density over decoration:** hairline borders, 8px radii on containers, 6px on controls, no shadows except the active segment's 1px ring. Whitespace separates; boxes are rare.

## Color & Typography Intent
- **Surfaces:** warm paper in light (`#F7F6F3` canvas, white surface), graphite in dark (`#121315` canvas, `#181A1D` surface). Neutral chrome; the content carries the page.
- **Color is reserved for state.** Red = risk, orange = copies differ / set up differently, amber = broken or missing, green (dimmed) = healthy. Never color for decoration, categories, or kinds. Kind is a neutral outlined tag.
- **Primary action color** is the text color itself (near-black / near-white), used at most once per screen.
- **Type:** Inter for prose and labels; JetBrains Mono for identifiers (skill names, MCP names, paths, counts, versions). Title 20px/600, body 13px, metadata 11â€“12px muted.

## Motion & Tactile Posture
Crisp and functional: 120ms row hover, 180ms drawer slide on `cubic-bezier(0.22, 1, 0.36, 1)`. No bounce, pulse, glow, or animated gradients. Refresh is indicated by a small text status, not motion across the table. Light and dark follow the system by default with a manual toggle; both palettes keep identical hierarchy.

## Evolving the Screen
Improve the existing table rather than replacing it: a mockup sets direction, never a feature list. Before removing any capability of the current UI, list what it does and confirm it is truly unwanted.

## Composing a New Screen
Ask first whether it can be a column, badge, or menu entry. If it truly needs a page (like 'Vet & install'), keep the same header, one title, one primary surface, and the same tokens; the side room may be denser and more technical, but it never moves onto the main table.
