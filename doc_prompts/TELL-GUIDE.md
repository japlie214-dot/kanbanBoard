# TELL Authoring Guide (Code-Grounded Engineering Reference)

Deliver documentation so an engineer can understand, modify, build, test, or debug a subsystem **from the page alone** without guessing or opening raw files first.

## Subsystem Sectioning (`parent_section` -> `slug`)
- **Group by durable architecture & reader task, two levels deep:** Organize pages around cohesive runtime subsystems and workflows (e.g., Simulation Engine, Build Pipeline, Verification Harness, Domain Glossary). Split whenever one section mixes distinct runtimes or pipelines, and fold cross-cutting feature tickets into the affected subsystem pages rather than creating ticket-shaped changelog pages.
- **Canonical domain & decision pages:** Keep `glossary` purely as canonical domain vocabulary (`<dl>` definitions shared across code and tests). Record cross-cutting ADRs in `decisions` only when a choice is hard to reverse, surprising without context, and involves a real trade-off.

## Engineering Depth & Structure
Shape each page to fit the subsystem's real mechanics using exact identifiers directly verified in `source_files` and `CONTEXT_BUNDLE`:
1. **Lead invariant:** State the core guarantee or runtime contract in 1–2 direct sentences.
2. **Exact contracts & data model:** Document real symbol/function names, state fields with default/boundary values, DOM IDs/selectors, bundle markers, HTTP/CLI flags, exit codes, and minimal `<pre><code>` / `<table>` / `<dl>` / `stack_diagram` views (`{title, groups:[{id,label,tone,nodes:[{id,title,subtitle,icon}]}], edges:[{from,to,label,tone,style}]}`).
3. **Execution flow & failure bounds:** Trace key runtime steps (`<ol>`) and exact failure modes, rejected inputs, clamp limits, or verification assertions.

## Output Hygiene
- Emit pure HTML fragments in `tell_html` (zero `<script>`, zero `style=""`, zero inline `on*` handlers; vary layout per section rather than repeating a rigid template; optional `overrides_css` when helpful).

<!-- v5.4.1:why-built-this-way -->
## Why Built This Way (ADR-lite, 2–4 Bullets)
When a subsection protects against non-obvious failure modes, include a compact `<h3>Why Built This Way</h3>` bullet list (2–4 one-line bullets):
- Format each bullet as **Naive approach → Failure mode avoided → Chosen safeguard** (1 sentence max).
- Ground bullets in `constraint_evidence` (Cases, agent `Constraint:` notes, Pluto negative tests, or `epic.md`); omit this subsection only for trivial glue code.
