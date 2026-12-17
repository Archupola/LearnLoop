"""Browser end-to-end test: built frontend + real backend + SQLite, AI in mock mode.
Needs: `npm run build` in frontend/, `pip install playwright`, `playwright install chromium`.
Run from the project root: python e2e/e2e_test.py"""
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:8765"
SHOTS = os.getenv("SHOTS")


def shot(page, name):
    if SHOTS:
        page.screenshot(path=f"{SHOTS}/{name}.png")


def run(page):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.goto(URL + "/login")
    page.get_by_role("button", name="Try the demo").click()
    expect(page.get_by_text("Demo account.")).to_be_visible()
    page.get_by_role("navigation", name="Main").get_by_role("link", name="My Notebook").click()
    expect(page.locator(".notecard")).to_have_count(2)
    page.get_by_role("button", name="Exit demo").click()
    page.goto(URL + "/register")
    page.get_by_label("Name").fill("Ada")
    page.get_by_label("Email").fill("ada@example.com")
    page.get_by_label("Password").fill("password123")
    page.get_by_role("button", name="Create account").click()
    expect(page.get_by_text("Welcome, Ada")).to_be_visible()

    page.get_by_role("link", name="Coding Problems", exact=True).click()
    expect(page.locator("a.listrow")).to_have_count(15)
    page.get_by_text("1. Two Sum").click()
    editor = page.locator(".monaco-editor")
    expect(editor).to_be_visible(timeout=20000)
    expect(editor).to_contain_text("two_sum")
    page.get_by_role("button", name="Mark solved").click()
    expect(page.get_by_text("Marked solved")).to_be_visible()

    page.get_by_role("button", name="AI Mentor").click()
    page.get_by_role("button", name="Hint 1 of 3").click()
    expect(page.get_by_text("Hint 1 of 3 for Two Sum")).to_be_visible()
    shot(page, "workspace")
    page.get_by_role("button", name="Close panel").click()

    page.get_by_role("button", name="Notes", exact=True).click()
    page.get_by_label("Note", exact=True).fill("hashmap complement v1")
    expect(page.get_by_text("Saved", exact=True)).to_be_visible()
    page.get_by_role("navigation", name="Main").get_by_role("link", name="My Notebook").click()
    page.get_by_role("button", name="hashmap complement v1").click()
    page.get_by_label("Note", exact=True).fill("hashmap complement v2")
    expect(page.get_by_text("Saved", exact=True)).to_be_visible()
    page.get_by_role("link", name="Go to problem").click()
    page.get_by_role("button", name="Notes", exact=True).click()
    expect(page.get_by_label("Note", exact=True)).to_have_value("hashmap complement v2")
    page.get_by_role("button", name="Summarize My Notes").click()
    expect(page.locator(".revision .msg.assistant")).to_contain_text("Summary of your Two Sum notes")
    page.get_by_role("button", name="Explain My Notes").click()
    expect(page.locator(".revision .msg.assistant").last).to_contain_text("explained simply")
    page.get_by_role("button", name="Generate Revision Questions").click()
    expect(page.get_by_text("Revision questions for Two Sum")).to_be_visible()

    page.get_by_role("button", name="Teach AI").click()
    page.get_by_role("button", name="Start teaching session").click()
    for i, text in enumerate(["I store each value with its index in a hash map",
                              "Nested loops are O(n^2) while lookup is O(1) average",
                              "Space is O(n) and I check duplicates before inserting"]):
        page.get_by_label("Message").fill(text)
        page.get_by_role("button", name="Send").click()
        expect(page.locator(".msg.user")).to_have_count(i + 1)
    page.get_by_role("button", name="Get assessment").click()
    expect(page.get_by_label("Assessment")).to_contain_text("not a real evaluation")
    shot(page, "teaching")
    page.get_by_role("button", name="Finish session").click()
    expect(page.get_by_text("Finished")).to_be_visible()

    page.get_by_role("link", name="Learning History").click()
    expect(page.get_by_text("Got an assessment for")).to_be_visible()
    expect(page.get_by_text("Started teaching")).to_be_visible()
    page.get_by_role("link", name="Learning Progress").click()
    expect(page.get_by_role("heading", name="Concepts needing revision")).to_be_visible()
    page.get_by_role("link", name="Dashboard").click()
    expect(page.get_by_text("Recent activity")).to_be_visible()
    shot(page, "dashboard")

    page.get_by_role("link", name="Profile and Settings").click()
    page.get_by_label("Theme").select_option("light")
    page.get_by_role("button", name="Save changes").click()
    expect(page.get_by_text("Profile saved")).to_be_visible()
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-theme", "light")

    # approved layout on a laptop: problem, editor, tool panel and icon rail side by side
    page.set_viewport_size({"width": 1366, "height": 768})
    page.goto(URL + "/problems/1")
    for tool in ("AI Mentor", "Notes", "Teach AI"):
        page.get_by_role("navigation", name="Problem tools").get_by_role("button", name=tool).click()
        boxes = [page.get_by_role("region", name="Problem").bounding_box(), page.get_by_role("region", name="Editor").bounding_box(),
                 page.get_by_role("complementary", name=tool).bounding_box(), page.get_by_role("navigation", name="Problem tools").bounding_box()]
        assert all(a["x"] + a["width"] <= b["x"] + 1 for a, b in zip(boxes, boxes[1:])), (tool, boxes)
        assert boxes[-1]["x"] + boxes[-1]["width"] <= 1366 and boxes[1]["width"] > 250, boxes
        shot(page, "layout-" + tool.split()[0])
    page.get_by_role("button", name="Collapse sidebar").click()
    shot(page, "collapsed")
    page.get_by_role("button", name="Expand sidebar").click()

    page.set_viewport_size({"width": 390, "height": 800})
    page.goto(URL + "/problems/1")
    page.get_by_role("button", name="Notes", exact=True).click()
    expect(page.get_by_label("Note", exact=True)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth") <= 390, "horizontal overflow on phones"
    shot(page, "mobile")
    page.get_by_role("button", name="Close panel").click()
    page.get_by_role("button", name="Log out").first.click()
    expect(page.get_by_role("button", name="Sign in")).to_be_visible()

    # a second user sees none of the first user's data
    page.goto(URL + "/register")
    page.get_by_label("Name").fill("Bob")
    page.get_by_label("Email").fill("bob@example.com")
    page.get_by_label("Password").fill("password123")
    page.get_by_role("button", name="Create account").click()
    expect(page.get_by_text("Welcome, Bob")).to_be_visible()
    page.goto(URL + "/notebook")
    expect(page.get_by_text("No notes yet")).to_be_visible()
    assert not errors, errors


def main():
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tempfile.mkdtemp()}/e2e.db", "AI_MODE": "mock",
           "JWT_SECRET": "e2e-secret-e2e-secret-e2e-secret-1234"}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8765", "--log-level", "warning"],
                              cwd=ROOT / "backend", env=env)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(URL + "/api/health")
                break
            except OSError:
                time.sleep(0.2)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            run(browser.new_page(viewport={"width": 1400, "height": 850}))
            browser.close()
        print("E2E PASSED")
    finally:
        server.terminate()


if __name__ == "__main__":
    main()
