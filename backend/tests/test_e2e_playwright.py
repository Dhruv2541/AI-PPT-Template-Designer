import pytest
from playwright.sync_api import Page, expect

@pytest.fixture(scope="session")
def frontend_url():
    """URL where the frontend is served (requires a local dev server to be running)."""
    return "http://localhost:3000"

@pytest.fixture(scope="session")
def test_user():
    return {"email": "test@example.com", "password": "password123"}

def test_login_scenario(page: Page, frontend_url, test_user):
    """Scenario 1: Open application, Login, Load dashboard"""
    page.goto(frontend_url)
    page.fill('input[type="email"]', test_user["email"])
    page.fill('input[type="password"]', test_user["password"])

    with page.expect_response("**/auth/login") as response_info:
        page.click('button:has-text("Sign In")')

    response = response_info.value
    assert response.status in [200, 201], f"Login failed with status {response.status}"

    expect(page.locator(".studio-navbar")).to_be_visible()
    page.screenshot(path="login_dashboard_success.png")

def test_create_save_template_scenario(page: Page, frontend_url):
    """Scenario 2: Create template, Save template"""
    page.goto(f"{frontend_url}/dashboard.html")
    page.click('button:has-text("+ Create New Template")')
    expect(page.locator(".canvas-container")).to_be_visible()

    # Trigger a save by typing in an element or triggering autosave manually
    with page.expect_response("**/save-template") as response_info:
        # Assuming there is a save button or autosave triggered
        # (This is a simplified interaction)
        page.keyboard.press("Control+S")

    response = response_info.value
    assert response.status == 200, f"Save failed with status {response.status}"
    page.screenshot(path="create_save_template_success.png")

def test_gallery_scenario(page: Page, frontend_url):
    """Scenario 3: Open template gallery"""
    page.goto(f"{frontend_url}/dashboard.html")
    # Navigate to gallery
    page.click('a:has-text("Gallery")')

    with page.expect_response("**/prebuilt-templates") as response_info:
        pass # The click above triggers the load, or page load does

    response = response_info.value
    assert response.status == 200
    expect(page.locator(".template-gallery")).to_be_visible()
    page.screenshot(path="gallery_success.png")

def test_usage_tracking_scenario(page: Page, frontend_url):
    """Scenario 4: Open usage tracking"""
    page.goto(f"{frontend_url}/dashboard.html")

    with page.expect_response("**/usage") as response_info:
        page.click('button:has-text("API Usage")')

    response = response_info.value
    assert response.status == 200
    expect(page.locator("#usage-modal")).to_be_visible()
    page.screenshot(path="usage_tracking_success.png")

def test_export_template_scenario(page: Page, frontend_url):
    """Scenario 5: Export template"""
    page.goto(f"{frontend_url}/editor.html")

    with page.expect_response("**/export-ppt") as response_info:
        page.click('button:has-text("Export")')

    response = response_info.value
    assert response.status == 200
    page.screenshot(path="export_template_success.png")
