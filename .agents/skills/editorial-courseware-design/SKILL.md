---
name: editorial-courseware-design
description: >-
  Design, build, and visually verify standalone interactive HTML teaching slide decks
  in the "Swiss Warm Paper x Minimal Keynote" visual language. Use whenever creating,
  redesigning, or visually polishing classroom HTML courseware, standalone concept decks,
  or student cheat-sheet slides in this repository.
---

# Editorial Courseware Design（瑞士暖纸 × 极简 Keynote 课件设计与验收）

Use this skill to produce clean, bookmark-worthy, classroom-ready single-file HTML decks
that avoid generic AI dashboard aesthetics and guarantee zero layout overlap.

## 1. Visual Design Language（严守克制，拒绝 AI 后台模板感）

### Palette（全套只用 3 主阶 + 1 点睛强调色）
- **Light canvas (default)**: warm editorial paper `#f6f4ef`, primary ink `#111315`, secondary `#3f4246`, muted `#76746e`, hairline `rgba(17, 19, 21, 0.11)`.
- **Signature accent**: vermilion `#e84c1e` (chapter covers may use one restrained accent hue: `#d9381e` crimson / `#0f766e` emerald / `#2845b8` indigo). Never stack 4+ bright colors on one slide.
- **Dark covers & section dividers**: matte obsidian `#111318` with one subtle radial glow (`rgba(..., 0.16–0.30)`) and crisp white display type (`48px–56px`).
- **Practice slides**: low-saturation warm parchment `#f3ece1`.
- **Code blocks**: darkroom `#15181e` with PyCharm-like syntax highlighting (`tokenize`-based, never monochrome text) and subtle orange highlight strips (`rgba(232, 76, 30, 0.16)` + `3px solid #e84c1e`).

### Hard Visual Bans（禁止项）
- **Zero system emojis** in slide UI, buttons, headings, or SVGs (no 🗺️ 🛡️ 💾 🔥 ❌ ✅ ⭐). Use crisp typographic numbering (`01`, `02`, `STEP 01`) or clean geometric markers instead.
- **No noisy top pill navbars**: Keep the top of each slide to one quiet hairline kicker (`02 · 主题` on left, `14 / 24` on right). Move chapter quick-jump (`目录`) and self-study notes (`详解`) into a discreet floating dock at bottom-right + slide-out drawer.
- **No nested gray boxes ("box inside box")**: Replace heavy bordered cards with `1px` hairlines, vertical dividers, typography scale (`38px` slide H1, `18px` lead, `15–16px` code), and generous whitespace.
- **Architectural SVGs**: Draw diagrams in monochrome ink + one accent color directly on the paper canvas (no outer white card wrapper, no drop shadows). Always check text width inside SVG boxes with generous horizontal padding.

## 2. Pedagogical Structure for Standalone Concept Decks & Labs

- **Symmetric chapter rhythm**: Dark chapter cover (5-step roadmap) → Pain-point contrast → Interactive mental-model lab → Common pitfalls → Hands-on micro-lab → Copyable pocket cheat-sheet finale.
- **In-place scaffolding**: Practice slides display the real target file, code skeleton with `★` task markers, and a toggleable「关键行填空」button that **replaces** the left-column skeleton & steps in place (never stacks below steps into `<nav>`). Keep complete solutions inside `<dialog>` modals.
- **Rich inline text**: Parse `**bold**` and `` `inline code` `` in lead/prompt/drawer text so raw markdown syntax never leaks onto rendered slides.
- **Offline self-sufficiency**: Single-file HTML with zero external relative `src`/`href`; clipboard copy buttons must include a `textarea` fallback for `file://` URLs.

## 3. CSS Overflow-Prevention Invariants

- Fixed `1280×720` canvas scaled via `classroom.js`: use `.slide { padding: 28px 64px 70px; display: none; flex-direction: column; overflow: hidden; }` and `.slide.active { display: flex; }`.
- Always set `.stage { flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column; justify-content: flex-start; }` — **never** `justify-content: center` on variable-height stages (it bleeds upward into the lead text and downward into `<nav>`).
- Always pair `display: grid` / `display: flex` switchable panels with explicit `[hidden] { display: none; }`.
- Keep projected code lines `<= 62` characters so `<pre>` never triggers horizontal scrollbars.

## 4. Mandatory Verification Gate（交付前两道必检）

1. **Empty-sandbox execution check**: Execute every classroom code example and lab reference solution inside a clean `TemporaryDirectory` with no helper files; assert stdout matches projected output exactly.
2. **Real headless Chrome audit & visual inspection**:
   - Run the bundled layout audit script [audit_deck_layout.py](./scripts/audit_deck_layout.py):
     ```bash
     python3 .agents/skills/editorial-courseware-design/scripts/audit_deck_layout.py <deck.html> --shots /tmp/deck-shots --pages 1,2,3
     ```
   - Verify **0 overlaps, 0 stage/slide overflow, 0 `<nav>` collisions, and 0 `<pre>` horizontal scroll** at both `1280×720` and `1024×768` (including interactive fill-in-the-blank open states).
   - Inspect rendered PNG screenshots of covers, every custom SVG slide, and dense practice slides via `read_file` to catch SVG text grazing or typography defects before marking layout ready.

## Reference Implementation

- Benchmark standalone deck: `courseware/working/课堂展示_专题_异常文件与模块.html`
- Stylesheet & interaction patterns: `assets/courseware/sp01.css`, `assets/courseware/sp01.js`, `tools/courseware/build_sp01_knowledge.py`
