# Wiki Tutorial Video â€” Storyboard & QA Gate

**Format:** 1920Ã—1080 (16:9), 30 fps, 1800 frames = **60.0 s**. Composition id `WikiVideo`.
**Subject:** the PersonalJarvis "Wiki" â€” the LLM-maintained long-term memory vault.
**Brand:** near-black charcoal `#0e0d0c`, single gold accent `#e7c46e`, Gigi ghost logo,
Inter + JetBrains Mono. Content is sourced from the real code (see references per scene).

## Scenes (frame budget sums to 1800)

1. **Intro â€” 0â€“240f (8.0 s).** Gigi ghost logo fades/springs in on charcoal; title
   "The Jarvis Wiki", subtitle "How your assistant remembers." One gold hairline.
2. **The idea â€” 240â€“570f (11.0 s).** Karpathy's LLM-Wiki. "The assistant is the *editor*,
   the Markdown files are the codebase, Obsidian is the IDE." Compiled once & maintained â€”
   not re-derived on every query. *(schema.md:13-17; ADR-0013)*
3. **Architecture â€” 570â€“930f (12.0 s).** Three-tier memory (short â†’ mid â†’ long, one-way flow)
   and the two-stage sleep-time curator: Conversation â†’ Stage 1 Extractor (cheap, ADD-only) â†’
   SQLite journal â†’ Stage 2 Consolidator (ADD / UPDATE / NOOP / INVALIDATE) â†’ atomic write â†’
   vault. Runs off the voice path. *(design spec Â§4; extractor.py; consolidator.py)*
4. **A page â€” 930â€“1230f (10.0 s).** A real Markdown page card: YAML frontmatter + sections +
   `[[wikilinks]]` + backlinks. Entity / Concept / Project / Person types. Local, Git-diffable,
   portable. *(schema.md:36-202; page.py)*
5. **Read-back & why â€” 1230â€“1560f (11.0 s).** FTS5 keyword search (never vectors) â†’ injected
   "## Wiki context" before each turn + the wiki-recall tool. Engineered: cheap model by
   default, loud-vs-silent failure contract, key-aware self-healing provider chain.
   *(search.py:225-226; wiki_context.py; provider_chain.py)*
6. **Outro â€” 1560â€“1800f (8.0 s).** Gigi ghost returns; tagline "Local. Private. Portable.
   Self-healing."; wordmark "PersonalJarvis".

## Visual QA checklist (must pass twice in a row)

- [ ] Real Gigi ghost logo visible & undistorted (intro + outro)
- [ ] Brand colors held: near-black BG, exactly one gold accent, no foreign look
- [ ] Text readable, nothing cut off, no overflow, safe margins respected
- [ ] Timing 55â€“65 s, no empty/hanging frames, clean transitions
- [ ] 16:9 / 1920Ã—1080 correct, nothing squished or distorted
- [ ] Content correct (mirrors the real wiki system)


