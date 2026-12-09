"""
Capture 2x Retina dark-mode screenshots from any real GitHub repository + GitHub Trending
using Playwright so 2D tutorial screens show 100% authentic software UI instead of PPT cards.
"""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    ap = argparse.ArgumentParser(description="Capture 2x Retina real GitHub repo screenshots")
    ap.add_argument("--repo-url", default="https://github.com/nextlevelbuilder/ui-ux-pro-max-skill",
                    help="Target GitHub repository URL")
    ap.add_argument("--out", required=True, help="Output directory (e.g. ./project/03_视觉设计/real_captures)")
    ap.add_argument("--skill-subpath", default="blob/main/.claude/skills/ui-ux-pro-max/SKILL.md",
                    help="Optional relative blob path to SKILL.md inside repo")
    ap.add_argument("--chrome", default="", help="Optional Chrome executable path")
    args = ap.parse_args()

    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    repo_url = args.repo_url.rstrip("/")

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.chrome, headless=True) if args.chrome else p.chromium.launch(headless=True)
        ctx = browser.new_context(
            viewport={"width": 1200, "height": 1200},
            device_scale_factor=2,
            color_scheme="dark",
            locale="en-US",
        )
        page = ctx.new_page()
        page.set_default_timeout(30000)

        def force_dark():
            page.evaluate("""() => {
                document.documentElement.setAttribute('data-color-mode', 'dark');
                document.documentElement.setAttribute('data-dark-theme', 'dark');
            }""")
            page.wait_for_timeout(450)

        print("1. Loading repo:", repo_url, flush=True)
        page.goto(repo_url, wait_until="domcontentloaded")
        page.wait_for_timeout(3200)
        force_dark()
        page.screenshot(path=str(out / "gh_repo_top.png"), clip={"x": 0, "y": 0, "width": 1200, "height": 1100})

        # README hero
        y_rm = page.evaluate("""() => {
            const el = document.querySelector('#readme') || document.querySelector('article.markdown-body');
            return el ? Math.max(0, el.getBoundingClientRect().top + window.scrollY - 12) : 1450;
        }""")
        page.evaluate(f"window.scrollTo(0, {int(y_rm)})")
        page.wait_for_timeout(700)
        page.screenshot(path=str(out / "gh_readme_hero.png"), clip={"x": 0, "y": 0, "width": 1200, "height": 1100})

        # Prerequisites
        y_pr = page.evaluate("""() => {
            const hs = Array.from(document.querySelectorAll('h1,h2,h3,h4'));
            const hit = hs.find(h => /prerequisit|require|python|node/i.test(h.textContent || ''));
            return hit ? Math.max(0, hit.getBoundingClientRect().top + window.scrollY - 60) : 2500;
        }""")
        page.evaluate(f"window.scrollTo(0, {int(y_pr)})")
        page.wait_for_timeout(700)
        page.screenshot(path=str(out / "gh_readme_prereq.png"), clip={"x": 0, "y": 0, "width": 1200, "height": 1100})

        # Installation
        y_in = page.evaluate("""() => {
            const hs = Array.from(document.querySelectorAll('h1,h2,h3'));
            const hit = hs.find(h => /install|quick start|getting started|usage/i.test(h.textContent || ''));
            return hit ? Math.max(0, hit.getBoundingClientRect().top + window.scrollY - 80) : 1650;
        }""")
        page.evaluate(f"window.scrollTo(0, {int(y_in)})")
        page.wait_for_timeout(700)
        page.screenshot(path=str(out / "gh_readme_install.png"), clip={"x": 0, "y": 0, "width": 1200, "height": 1100})

        # <> Code dropdown (Download ZIP)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(500)
        try:
            page.locator("button:has-text('Code')").first.click(timeout=5000)
            page.wait_for_timeout(700)
            page.screenshot(path=str(out / "gh_code_dropdown.png"), clip={"x": 0, "y": 0, "width": 1200, "height": 900})
        except Exception as e:
            print("Code dropdown warning:", e, flush=True)

        # LICENSE page
        lic_url = page.evaluate("""() => {
            const a = Array.from(document.querySelectorAll('a')).find(el => /license/i.test(el.textContent || '') && (el.getAttribute('href') || '').includes('/blob/'));
            return a ? a.href : '';
        }""") or (repo_url + "/blob/main/LICENSE")
        page.goto(lic_url, wait_until="domcontentloaded")
        page.wait_for_timeout(2800)
        force_dark()
        page.screenshot(path=str(out / "gh_license.png"), clip={"x": 0, "y": 0, "width": 1200, "height": 1000})

        # SKILL.md (optional)
        if args.skill_subpath:
            page.goto(f"{repo_url}/{args.skill_subpath.lstrip('/')}", wait_until="domcontentloaded")
            page.wait_for_timeout(2500)
            if "404" not in (page.title() or ""):
                force_dark()
                page.screenshot(path=str(out / "gh_skill_md.png"), clip={"x": 0, "y": 0, "width": 1200, "height": 1000})

        # GitHub Trending
        page.goto("https://github.com/trending", wait_until="domcontentloaded")
        page.wait_for_timeout(2800)
        force_dark()
        page.screenshot(path=str(out / "gh_trending.png"), clip={"x": 0, "y": 0, "width": 1200, "height": 950})

        browser.close()
        print("CAPTURES_DONE ->", out)


if __name__ == "__main__":
    main()
