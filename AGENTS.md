# AGENTS.md

## Project status

Updated: 2026-10-17 CST.

This repository maintains the teaching materials for the vocational course《Python编程基础 / Python快速编程入门》. The course is practice-oriented: theory is kept light, students operate in class with their own PyCharm, and progress is checked via the classroom exercise system.

- Course focus: 输入输出、运算符、判断、循环、字符串、列表/元组/字典、函数、项目实战。
- Teaching principle: 以课堂操练为主，讲练比约 2:8，不照 PPT 讲。
- Primary design sources: `course-design/00_整体教学计划.md`, `course-design/00_课堂操练方案.md`, and `course-design/course-breakdown/`.
- Official inputs: curriculum standard, teaching plan, original lesson-plan document, and teaching calendar under `sources/official-docs/`.
- Draft classroom HTML decks live under `courseware/working/`; `courseware/released/` is intentionally empty until a deck passes review and a live-teaching check.
- Reusable visual components live under `courseware/templates/`.

## Repository map

| Path | Purpose | Editing rule |
|---|---|---|
| `sources/` | Local-only original/reference materials: official docs, teaching calendar, downloaded course materials | Git-ignored. Read mostly; preserve provenance and never commit large courseware. |
| `course-design/` | Current teaching plan, classroom-operation scheme, and course breakdowns; `learning-records/` is teacher self-study notes | Main editing area for teaching design. |
| `courseware/working/` | Draft slides, classroom HTML, and unfinished exports | Main editing area for courseware. |
| `courseware/released/` | Reviewed, classroom-ready decks | Add only after content and layout review. |
| `courseware/templates/` | Reusable classroom-deck template and shared components | Keep generic and stable. |
| `lessons/` | Teacher self-study and experimental HTML pages (not classroom student decks) | Keep isolated from classroom courseware; reuse only as source material. |
| `quick-reference/` | Standalone quick-reference pages | Keep pages small and linkable. |
| `assets/` | Shared CSS, JS, and images | Do not duplicate assets inside individual decks. |
| `docs/project/` | Mission, teaching notes, resource index | Update when course direction changes. |
| `docs/agents/` | Agent process docs and skills | Follow documented process rules. |

## Teaching design rules

1. Use the practice-first line as the primary teaching line; PPT is only a reference tool, not the main sequence.
2. Each session should start with a map or positioning page before detailed tasks.
3. Follow the classroom rhythm: 总览/定位 → 示范 → 跟练 → 纠偏 → 独立完成 → 提交验收.
4. Organize subtasks from surface to depth: 现象 → 拆开 → 概念 → 迁移.
5. Prefer observable outcomes over term memorization: running output, submitted task, fixed error, working small program.
6. Every practice task must have a verification standard and an explicit artifact to submit via the classroom exercise system.
7. If a task fails, map the troubleshooting path (报错类型 → 出错行 → 改哪里) rather than encouraging random retries.
8. Each courseware slide should carry one primary "evidence + question" unit; avoid four parallel dry text boxes with no observable anchor.
9. For practice slides, prefer a left-right split: left = code to type / guidance, right = expected output or a large `?` for what the student must observe.
10. Every teacher demo step must be followed by a practice step; after hands-on practice, summarize what the output/result means rather than only naming concepts.
11. If content can be practiced hands-on, use a real operation instead of a single-choice quiz; keep quizzes only for content that cannot be practiced.
12. Teach brand-new foundational concepts (such as exception handling, file I/O, or modules) in a dedicated, bookmarkable concept deck before integrating them into a comprehensive project; do not scatter first-time concept introductions across multi-file project labs.
13. All projected demo code must be 100% self-contained and executable in an empty directory (never import teacher-only helper files), syntax-highlighted, and paired with real verified output; every coding practice slide must display its real target file, code anchor, and an in-place toggleable fill-in-the-blank scaffold.
14. When building or redesigning HTML courseware, follow the workspace `editorial-courseware-design` skill and verify zero overlap/overflow in headless Chrome at both 1280×720 and 1024×768 plus screenshot inspection before reporting layout complete.

## Courseware lifecycle

```text
sources/
  raw/reference input, usually read-only
    ↓
course-design/
  teaching decisions, task breakdown, lesson plan
    ↓
courseware/working/
  drafts and classroom HTML under review
    ↓
courseware/released/
  reviewed and classroom-ready
```

### Placement rules

- New official documents, old decks, and teaching-calendar exports go to local-only `sources/official-docs/`; keep `sources/` ignored by Git.
- New task breakdowns, lesson plans, and reflective notes go to `course-design/`.
- New classroom HTML and slide drafts go to `courseware/working/`.
- Move a deck to `courseware/released/` only after review and a live-teaching check.
- Shared visual components go to `courseware/templates/`; do not copy the same component repeatedly unless the deck must be standalone.
- Do not add Office lock files, `.DS_Store`, temporary exports, or oversized media to version control.

## Naming and links

- Keep meaningful Chinese file names for teaching artifacts.
- Classroom decks use the pattern: `课堂展示_第N课_主题.html`.
- The reusable template lives at `courseware/templates/课堂展示模板/课堂展示_模板.html`.
- After moving or renaming a file, search and update relative links in Markdown, HTML, CSS, JS, and documentation.
- Do not leave placeholders such as `TODO` in a released deck.

## Current design and production entry points

- Creating or changing teaching content: read `course-design/课程设计规范.md`, the two overall plans, and the relevant official breakdown; use the current lesson plan to decide classroom sequence.
- Writing or changing slides: read `course-design/课件体例规范.md` and `course-design/课件制作与验收流程.md`; locate the current source and status in `courseware/README.md`, the sole slide-status index.
- Writing lecture notes or regenerating HTML: read `course-design/讲稿MD编写标准.md`; change MD first. For S01 run `python3 tools/courseware/build_first_session.py`, then `--check`. Check browser layout separately; automated checks do not establish live-teaching readiness.
- S01 is four 45-minute sections including course orientation. Current notes are in `course-design/teaching-notes/S01-首次课4小节/`; old S00 and three-section S01 materials are reference only. Do not add a separate orientation hour to the current S01.
- Record scope changes and deferred topics in the current lesson plan and `course-design/08-迭代日志.md`; keep teaching insights in `learning-records/`. Preserve official source documents and distinguish original goals from implementation changes.

## Reference workflow

Before creating or changing teaching content:

1. Read `course-design/00_整体教学计划.md` and `course-design/00_课堂操练方案.md`.
2. Check the relevant course breakdown under `course-design/course-breakdown/`.
3. Compare with official inputs under `sources/official-docs/` when scope or assessment is unclear.
4. Reuse patterns from `courseware/templates/课堂展示模板/` and existing `courseware/working/` decks where possible.
5. Record a teacher self-study note or teaching insight in `course-design/learning-records/`; do not treat it as a student learning record.
