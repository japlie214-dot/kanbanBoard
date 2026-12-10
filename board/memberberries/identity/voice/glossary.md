# memberBerries — Glossary

- **node** — the atomic unit of knowledge: an id, a form, a title, a description, properties and edges. Never "note".
- **form** — the declared shape of a node: its fields, edge rules and limits. It is what an agent writes against. Never "kind" or "type".
- **pocket** — a siloed knowledge graph with its own store file, its own forms attached and its own switch. The **Memory Pocket** is the built-in one.
- **edge** — an arrow from one node to another (out, in or both) with a label of at most 10 characters.
- **label** — the short free text on an edge, such as `about` or `cites`.
- **topic / fact / claim** — the built-in forms: a topic anchors, a fact is `about` a topic, a claim `cites` a fact.
- **supersede** — replace a node with a new one and keep the old one in history. **retract** — withdraw a node; it stays in history.
- **scroll** — the captured record of a session; a **chunk** is a piece of it, readable with `scroll_chunk_read`.
- **curator** — the daemon routine that proposes nodes from scrolls; it only ever writes to the Memory Pocket, and only after preview.
- **kill switch** — an environment variable that turns a part of memb off (`MEMB_NO_MEMORY`, `MEMB_POCKETS`, `MEMB_POCKET_OFF`, `MEMB_OFF`).
- **notice** — the fixed sentence a reply carries when it is partial or degraded.
