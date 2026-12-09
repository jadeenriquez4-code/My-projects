"""End-to-end checks against a disposable RetainIQ instance with local demo roles."""

import argparse
import os
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:3000")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=os.getenv("CHROMIUM_EXECUTABLE"))
        page = browser.new_page(viewport={"width": 1440, "height": 1070})
        page.goto(args.base)
        page.get_by_role("button", name="Open read-only demo").click()
        expect(page.get_by_role("heading", name="Overview", exact=True)).to_be_visible(timeout=20000)
        expect(page.get_by_text("Portfolio health", exact=True)).to_be_visible(timeout=15000)

        def capture(name):
            if args.screenshots:
                args.screenshots.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=args.screenshots / f"{name}.png", animations="disabled")

        capture("overview")
        page.get_by_role("button", name="Switch language").click()
        expect(page.get_by_role("heading", name="Vue d’ensemble", exact=True)).to_be_visible()
        page.get_by_role("button", name="Switch language").click()
        page.get_by_role("button", name="Toggle colour theme").click()
        expect(page.locator("[data-theme=dark]")).to_be_visible()
        page.get_by_role("button", name="Toggle colour theme").click()
        page.get_by_label("Business model").select_option("marketplace")
        expect(page.get_by_text("Subscription MRR")).to_be_visible()
        page.get_by_label("Business model").select_option("")
        page.get_by_role("button", name="Churn Intelligence", exact=True).click()
        expect(page.get_by_role("heading", name="Account directory")).to_be_visible()
        page.locator(".text-button").first.click()
        expect(page.get_by_role("heading", name="Churn drivers")).to_be_visible()
        expect(page.get_by_text("Engagement trend").first).to_be_visible()
        expect(page.get_by_role("button", name="Launch activation")).to_be_disabled()
        capture("customer-360")
        page.get_by_role("button", name="AI Copilot", exact=True).click()
        page.get_by_role("button", name="Generate briefing").click()
        expect(page.get_by_role("heading", name="Verified account context")).to_be_visible()
        capture("copilot")
        download = page.get_by_role("button", name="Download reviewed draft")
        expect(download).to_be_disabled()
        page.get_by_role("checkbox", name="I reviewed this draft for accuracy.").check()
        with page.expect_download() as saved:
            download.click()
        assert saved.value.suggested_filename == "retainiq-draft.txt"

        page.get_by_role("button", name="Sign out").click()
        page.get_by_text("Sign in with a role").click()
        page.get_by_label("Email", exact=True).fill("csm@retainiq.example")
        page.get_by_label("Password", exact=True).fill(os.getenv("DEMO_PASSWORD", "RetainIQ-demo-2026"))
        page.get_by_role("button", name="Sign in", exact=True).click()
        expect(page.get_by_role("heading", name="Overview", exact=True)).to_be_visible()
        page.get_by_role("button", name="Customers", exact=True).click()
        page.get_by_label("Activation").select_option("incomplete")
        expect(page.locator(".text-button").first).to_be_visible()
        page.locator(".text-button").first.click()
        page.get_by_role("button", name="Launch activation").click()
        expect(page.get_by_role("status").filter(has_text="Playbook")).to_be_visible()
        page.get_by_role("button", name="View tasks").click()
        task = page.locator("form.task").first
        task.get_by_label("Task status").select_option("completed")
        task.get_by_label("Outcome").fill("Reviewed activation steps with the account owner.")
        task.get_by_role("button", name="Save task").click()
        expect(task.get_by_text("Saved", exact=True)).to_be_visible()
        capture("playbooks")

        page.get_by_role("button", name="Integrations", exact=True).click()
        event = page.get_by_role("textbox", name="Event JSON")
        event.fill(event.input_value().replace("example-002", f"browser-{time.time_ns()}"))
        page.get_by_role("button", name="Ingest example event").click()
        expect(page.get_by_role("status").filter(has_text="created: true")).to_be_visible()
        page.get_by_role("button", name="Ingest example event").click()
        expect(page.get_by_role("status").filter(has_text="duplicate: true")).to_be_visible()
        page.get_by_role("button", name="Reports", exact=True).click()
        expect(page.get_by_role("heading", name="Weekly leadership brief")).to_be_visible()
        expect(page.get_by_role("heading", name="Cohort retention")).to_be_visible()

        mobile = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True)
        mobile.goto(args.base)
        mobile.get_by_role("button", name="Open read-only demo").click()
        expect(mobile.get_by_role("heading", name="Overview", exact=True)).to_be_visible()
        mobile.get_by_role("button", name="Menu").click()
        mobile.get_by_role("button", name="Onboarding", exact=True).click()
        expect(mobile.get_by_role("heading", name="Activation journey")).to_be_visible()
    print("Desktop and mobile workflows passed.")


if __name__ == "__main__":
    main()
