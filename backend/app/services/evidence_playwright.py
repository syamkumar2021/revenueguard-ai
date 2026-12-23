"""
Collect evidence from mock billing and ERP portals with Playwright.
"""

from pathlib import Path

from playwright.async_api import async_playwright

ARTIFACT_DIR = Path("/app/artifacts/evidence")


async def collect_portal_evidence(contract_number: str = "CNT-2026-0012") -> dict:
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    billing_shot = str(ARTIFACT_DIR / f"{contract_number}-billing.png")
    erp_shot = str(ARTIFACT_DIR / f"{contract_number}-erp.png")

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.goto("http://127.0.0.1:8090/portals/billing.html")
        billed_amount = await page.locator("#billed-amount").inner_text()
        escalation_applied = await page.locator("#escalation-applied").inner_text()
        await page.screenshot(path=billing_shot, full_page=True)

        await page.goto("http://127.0.0.1:8090/portals/erp.html")
        expected_amount = await page.locator("#expected-amount").inner_text()
        delivered_qty = await page.locator("#delivered-qty").inner_text()
        await page.screenshot(path=erp_shot, full_page=True)

        await browser.close()

    return {
        "contract_number": contract_number,
        "billed_amount": billed_amount,
        "escalation_applied": escalation_applied,
        "expected_amount": expected_amount,
        "delivered_qty": delivered_qty,
        "screenshots": [billing_shot, erp_shot],
    }