#!/usr/bin/env python3
"""Headless Chrome layout collision, overflow, and screenshot auditor for HTML slide decks."""
import argparse
import html as html_mod
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

CHROME_CANDIDATES = [
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    'google-chrome',
    'chromium',
]

AUDIT_JS = r"""
<script>
window.addEventListener("load", () => {
  const nav = document.querySelector("nav");
  const navRect = nav ? nav.getBoundingClientRect() : {top: window.innerHeight};
  const slides = [...document.querySelectorAll(".slide")];
  const report = [];

  const SELECTOR = [
    "h1", "h2", "pre", "svg", "figure", "table",
    ".sp-lead", ".sp-prompt", ".sp-code", ".sp-out", ".sp-trio", ".sp-ch-wrap",
    ".sp-cmp-col", ".sp-tb-term", ".sp-tb-steps", ".sp-err-grid", ".sp-svg-clean",
    ".sp-fmode-grid", ".sp-3col", ".sp-4col", ".sp-quiz-grid", ".sp-lab-steps",
    ".sp-lab-right", ".sp-fill-btn", ".sp-fill-box", ".sp-cheat-grid", ".sp-notes-block",
    ".s13-lead", ".s13-prompt", ".s13-code", ".s13-out", ".s13-lab-steps", ".s13-lab-right",
    ".s13-fill-btn", ".s13-fill-box", ".s13-sim-cols", ".s13-milestones", ".s13-arch-svg",
    ".s13-visual-box", ".s13-pipeline-svg", ".s13-cover-art", ".s13-cmp-card"
  ].join(", ");

  function checkSlide(slide, label) {
    const sb = slide.getBoundingClientRect();
    const issues = [];
    const stage = slide.querySelector(".sp-stage, .s13-stage");
    if (stage && stage.scrollHeight > stage.clientHeight + 2) {
      issues.push({type: "stage-overflow", scrollH: stage.scrollHeight, clientH: stage.clientHeight});
    }
    if (slide.scrollHeight > slide.clientHeight + 2) {
      issues.push({type: "slide-overflow", scrollH: slide.scrollHeight, clientH: slide.clientHeight});
    }
    const checkEls = [...slide.querySelectorAll(SELECTOR)].filter(el => !el.closest("dialog"));
    const boxes = [];
    for (const el of checkEls) {
      const r = el.getBoundingClientRect();
      if (r.width === 0 || r.height === 0) continue;
      if (r.bottom > navRect.top - 4) {
        issues.push({type: "hits-nav", cls: el.className || el.tagName, bottom: Math.round(r.bottom), navTop: Math.round(navRect.top)});
      }
      if (r.right > sb.right - 2) {
        issues.push({type: "clips-right", cls: el.className || el.tagName, right: Math.round(r.right), slideRight: Math.round(sb.right)});
      }
      if (el.tagName === "PRE" && el.scrollWidth > el.clientWidth + 3) {
        issues.push({type: "pre-hscroll", cls: el.className, scrollW: el.scrollWidth, clientW: el.clientWidth});
      }
      boxes.push({el, r});
    }
    for (let i = 0; i < boxes.length; i++) {
      for (let j = i + 1; j < boxes.length; j++) {
        const a = boxes[i], b = boxes[j];
        if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
        const ox = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left);
        const oy = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
        if (ox > 4 && oy > 4) {
          issues.push({type: "overlap", a: a.el.className || a.el.tagName, b: b.el.className || b.el.tagName, ox: Math.round(ox), oy: Math.round(oy)});
        }
      }
    }
    if (issues.length) report.push({slide: label, id: slide.id, issues});
  }

  slides.forEach((s, idx) => {
    slides.forEach(x => x.classList.remove("active"));
    s.classList.add("active");
    checkSlide(s, `P${String(idx + 1).padStart(2, "0")}`);
    const ft = s.querySelector("[data-fill-toggle]");
    if (ft) {
      ft.click();
      checkSlide(s, `P${String(idx + 1).padStart(2, "0")}-fill-open`);
      ft.click();
    }
    const simBtns = [...s.querySelectorAll(".s13-sim-btn[data-step]")];
    simBtns.forEach((b, k) => {
      b.click();
      checkSlide(s, `P${String(idx + 1).padStart(2, "0")}-sim-${k + 1}`);
    });
  });

  const out = document.createElement("pre");
  out.id = "AUDIT_JSON";
  out.textContent = JSON.stringify({slides: slides.length, issuesCount: report.length, report}, null, 2);
  document.body.appendChild(out);
});
</script>
"""


def find_chrome():
    for candidate in CHROME_CANDIDATES:
        p = Path(candidate)
        if p.exists():
            return str(p)
    raise FileNotFoundError('Could not locate Google Chrome or Chromium binary.')


def run_audit(chrome, audit_html, user_dir, width, height):
    cmd = [
        chrome, '--headless=new', '--no-sandbox', '--disable-gpu',
        f'--user-data-dir={user_dir}',
        f'--window-size={width},{height}',
        '--virtual-time-budget=2000',
        '--dump-dom',
        audit_html.as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    m = re.search(r'<pre id="AUDIT_JSON">(.*?)</pre>', proc.stdout, re.S)
    if not m:
        raise RuntimeError(f'Chrome audit produced no JSON output (rc={proc.returncode}).')
    return json.loads(html_mod.unescape(m.group(1)))


def capture_shots(chrome, deck_path, user_dir, out_dir, pages):
    out_dir.mkdir(parents=True, exist_ok=True)
    for page_no in pages:
        shot = out_dir / f'p{page_no:02d}.png'
        cmd = [
            chrome, '--headless=new', '--no-sandbox', '--disable-gpu',
            f'--user-data-dir={user_dir}',
            '--window-size=1280,860',
            f'--screenshot={shot}',
            f'{deck_path.as_uri()}?slide={page_no}',
        ]
        subprocess.run(cmd, capture_output=True, timeout=20, check=True)
    print(f'Saved {len(pages)} screenshots to {out_dir}')


def main():
    parser = argparse.ArgumentParser(description='Audit HTML slide deck for overlaps and overflow in headless Chrome.')
    parser.add_argument('deck', type=Path, help='Path to standalone HTML slide deck.')
    parser.add_argument('--shots', type=Path, default=None, help='Optional directory to save PNG screenshots.')
    parser.add_argument('--pages', type=str, default='1,2,3', help='Comma-separated 1-based slide numbers to screenshot.')
    args = parser.parse_args()

    deck_path = args.deck.resolve()
    chrome = find_chrome()
    html_src = deck_path.read_text(encoding='utf-8')

    total_issues = 0
    with TemporaryDirectory(prefix='deck-audit-') as tmp:
        tmp_path = Path(tmp)
        audit_html = tmp_path / 'audit.html'
        user_dir = tmp_path / 'chrome-profile'
        audit_html.write_text(html_src.replace('</body>', AUDIT_JS + '</body>'), encoding='utf-8')

        for w, h in ((1280, 720), (1024, 768)):
            result = run_audit(chrome, audit_html, user_dir, w, h)
            print(f'[{w}x{h}] slides={result["slides"]} issues={result["issuesCount"]}')
            if result['issuesCount']:
                print(json.dumps(result['report'], ensure_ascii=False, indent=2))
                total_issues += result['issuesCount']

        if args.shots:
            page_nums = [int(x.strip()) for x in args.pages.split(',') if x.strip()]
            capture_shots(chrome, deck_path, user_dir, args.shots, page_nums)

    if total_issues:
        sys.exit(1)
    print('PASS: 0 overlaps, 0 overflows, 0 nav collisions across 1280x720 and 1024x768.')


if __name__ == '__main__':
    main()
