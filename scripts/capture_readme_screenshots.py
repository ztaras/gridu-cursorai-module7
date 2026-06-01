#!/usr/bin/env python3
"""Capture Swagger UI, pytest, and coverage screenshots for README docs."""

from __future__ import annotations

import html
import subprocess
import sys
import textwrap
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PROJECTS = [
    {
        "name": "blog-api",
        "dir": ROOT / "ex1-2-backend-blog-api",
        "port": 5001,
        "swagger_url": "http://127.0.0.1:5001/swagger-ui",
        "pythonpath": ".",
        "env": {"FLASK_ENV": "development", "CACHE_TYPE": "SimpleCache"},
    },
    {
        "name": "support-api",
        "dir": ROOT / "ex3-customer-support-prd",
        "port": 5002,
        "swagger_url": "http://127.0.0.1:5002/swagger-ui",
        "pythonpath": ".",
        "env": {"FLASK_ENV": "development"},
    },
]


def run(cmd: list[str], cwd: Path, env: dict | None = None, capture=False) -> subprocess.CompletedProcess:
    import os

    merged = os.environ.copy()
    if env:
        merged.update(env)
    return subprocess.run(
        cmd,
        cwd=cwd,
        env=merged,
        check=True,
        capture_output=capture,
        text=True,
    )


def write_terminal_html(title: str, content: str, output: Path) -> None:
    output.write_text(
        f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>
body {{ margin: 0; background: #1e1e1e; color: #d4d4d4; font-family: Menlo, Monaco, Consolas, monospace; }}
.wrap {{ padding: 24px; }}
h1 {{ color: #fff; font-size: 18px; margin: 0 0 16px; }}
pre {{ white-space: pre-wrap; word-break: break-word; font-size: 12px; line-height: 1.45; margin: 0; }}
.pass {{ color: #4ec9b0; }}
.fail {{ color: #f48771; }}
</style></head><body><div class="wrap"><h1>{html.escape(title)}</h1>
<pre>{html.escape(content)}</pre></div></body></html>""",
        encoding="utf-8",
    )


def capture_url(page, url: str, output: Path, wait_ms: int = 2500) -> None:
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(url, wait_until="networkidle", timeout=30000)
    page.wait_for_timeout(wait_ms)
    page.screenshot(path=str(output), full_page=True)


def capture_file(page, file_path: Path, output: Path) -> None:
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(file_path.as_uri(), wait_until="load", timeout=30000)
    page.wait_for_timeout(1000)
    page.screenshot(path=str(output), full_page=True)


def main() -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Installing playwright...", file=sys.stderr)
        run([sys.executable, "-m", "pip", "install", "playwright", "-q"], cwd=ROOT)
        run([sys.executable, "-m", "playwright", "install", "chromium"], cwd=ROOT)
        from playwright.sync_api import sync_playwright

    for project in PROJECTS:
        project_dir = project["dir"]
        shots = project_dir / "docs" / "screenshots"
        shots.mkdir(parents=True, exist_ok=True)
        venv_python = project_dir / ".venv" / "bin" / "python"
        python = str(venv_python if venv_python.exists() else sys.executable)

        print(f"\n=== {project['name']} ===")

        server = subprocess.Popen(
            [python, "run.py"],
            cwd=project_dir,
            env={**dict(__import__("os").environ), **project["env"]},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            time.sleep(2)
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                capture_url(
                    page,
                    project["swagger_url"],
                    shots / "swagger-ui.png",
                    wait_ms=3000,
                )
                browser.close()
            print("  swagger-ui.png")
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()

        pytest_cmd = [
            python,
            "-m",
            "pytest",
            "--cov=app",
            "--cov-report=term-missing",
            "--cov-report=html:docs/coverage-html",
            "-v",
        ]
        result = subprocess.run(
            pytest_cmd,
            cwd=project_dir,
            env={**dict(__import__("os").environ), "PYTHONPATH": project["pythonpath"]},
            capture_output=True,
            text=True,
        )
        test_output = (result.stdout or "") + (result.stderr or "")
        terminal_html = shots / "test-run.html"
        write_terminal_html(f"{project['name']} — pytest", test_output, terminal_html)

        coverage_index = project_dir / "docs" / "coverage-html" / "index.html"
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            capture_file(page, terminal_html, shots / "test-run.png")
            print("  test-run.png")
            if coverage_index.exists():
                capture_file(page, coverage_index, shots / "coverage-report.png")
                print("  coverage-report.png")
            browser.close()

        if result.returncode != 0:
            print(result.stdout[-2000:])
            print(result.stderr[-2000:], file=sys.stderr)
            return result.returncode

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
