import os
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASE = os.environ.get("QA_BASE_URL", "http://127.0.0.1:8000")

class UITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        executable = os.environ.get("CHROMIUM_PATH")
        options = {"headless": True}
        if executable:
            options["executable_path"] = executable
        try:
            cls.browser = cls.pw.chromium.launch(**options)
        except Exception:
            cls.pw.stop()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.context = self.browser.new_context(viewport={"width": 1280, "height": 900})
        self.page = self.context.new_page()
        self.page.goto(BASE)
        expect(self.page.locator(".product")).to_have_count(6)
        self.addCleanup(self.context.close)

    def tearDown(self):
        if self._outcome and self._outcome.result and any(test is self for test, _ in self._outcome.result.failures + self._outcome.result.errors):
            target = Path("reports/screenshots") / f"{self._testMethodName}.png"
            target.parent.mkdir(parents=True, exist_ok=True)
            self.page.screenshot(path=str(target), full_page=True)

    def login(self, password="TestPass123!"):
        self.page.get_by_role("button", name="Sign in", exact=True).click()
        self.page.locator("#login-dialog").get_by_label("Email", exact=True).fill("tester@example.com")
        self.page.locator("#login-dialog").get_by_label("Password").fill(password)
        self.page.locator("#login-form").get_by_role("button", name="Sign in", exact=True).click()

    def add_notebook(self):
        self.page.get_by_role("button", name="Add Studio Notebook to cart").click()
        expect(self.page.locator("#cart-count")).to_have_text("1")

    def open_cart(self):
        self.page.locator("#cart-toggle").click()

    def test_ui_01_valid_login(self):
        """UI-01 | Valid login and logout."""
        self.login()
        expect(self.page.get_by_role("button", name="Sign out")).to_be_visible()
        self.page.get_by_role("button", name="Sign out").click()
        expect(self.page.get_by_role("button", name="Sign in", exact=True)).to_be_visible()

    def test_ui_02_invalid_login(self):
        """UI-02 | Incorrect password shows feedback."""
        self.login("invalid")
        expect(self.page.locator("#login-error")).to_have_text("Invalid email or password.")

    def test_ui_03_search(self):
        """UI-03 | Search is case-insensitive and displays empty results."""
        search = self.page.get_by_role("searchbox", name="Search products")
        search.fill("NOTEBOOK")
        expect(self.page.locator(".product")).to_have_count(1)
        expect(self.page.get_by_role("heading", name="Studio Notebook")).to_be_visible()
        search.fill("notfound")
        expect(self.page.get_by_text("No products match your search.")).to_be_visible()

    def test_ui_04_category_and_sort(self):
        """UI-04 | Category filter and price sort work together."""
        self.page.get_by_label("Category", exact=True).select_option("Tech")
        expect(self.page.locator(".product")).to_have_count(2)
        self.page.get_by_label("Sort products").select_option("price-asc")
        expect(self.page.locator(".product h3").first).to_have_text("Wireless Mouse")

    def test_ui_05_cart_total_and_remove(self):
        """UI-05 | Add, increase, decrease and remove update the cart total."""
        self.add_notebook()
        self.open_cart()
        expect(self.page.locator("#cart-total")).to_have_text("₹249")
        self.page.get_by_role("button", name="Increase Studio Notebook").click()
        expect(self.page.locator("#cart-total")).to_have_text("₹498")
        expect(self.page.locator("[data-quantity]")).to_have_text("2")
        self.page.get_by_role("button", name="Decrease Studio Notebook").click()
        expect(self.page.locator("#cart-total")).to_have_text("₹249")
        self.page.get_by_role("button", name="Remove Studio Notebook").click()
        expect(self.page.get_by_text("Your bag is empty.")).to_be_visible()
        expect(self.page.locator("#checkout-open")).to_be_disabled()

    def test_ui_06_out_of_stock(self):
        """UI-06 | Out-of-stock product cannot be added."""
        expect(self.page.get_by_role("button", name="Add Wireless Mouse to cart")).to_be_disabled()

    def test_ui_07_guest_checkout(self):
        """UI-07 | Guest checkout is blocked with clear guidance."""
        self.add_notebook()
        self.open_cart()
        self.page.locator("#checkout-open").click()
        expect(self.page.locator("#cart-message")).to_have_text("Please sign in before checking out.")

    def test_ui_08_checkout_success(self):
        """UI-08 | End-to-end authenticated checkout creates an order and clears cart."""
        self.login()
        expect(self.page.get_by_role("button", name="Sign out")).to_be_visible()
        self.add_notebook()
        self.open_cart()
        self.page.locator("#checkout-open").click()
        self.page.get_by_label("Full name").fill("Demo Tester")
        self.page.locator("#checkout-dialog").get_by_label("Email", exact=True).fill("qa@example.com")
        self.page.get_by_label("Delivery address").fill("Demo address")
        self.page.get_by_role("button", name="Place test order").click()
        expect(self.page.get_by_role("heading", name="Order confirmed")).to_be_visible()
        expect(self.page.locator("#order-summary")).to_contain_text("₹249")
        expect(self.page.locator("#cart-count")).to_have_text("0")

    def test_ui_09_checkout_required_fields(self):
        """UI-09 | Missing checkout fields prevent submission."""
        self.login()
        expect(self.page.get_by_role("button", name="Sign out")).to_be_visible()
        self.add_notebook()
        self.open_cart()
        self.page.locator("#checkout-open").click()
        self.page.get_by_role("button", name="Place test order").click()
        expect(self.page.locator("#checkout-dialog")).to_be_visible()
        self.assertFalse(self.page.locator("#customer-name").evaluate("(el) => el.validity.valid"))

    def test_ui_10_stock_limit(self):
        """UI-10 | Cart quantity cannot exceed available stock."""
        self.page.get_by_role("button", name="Add Focus Headphones to cart").click()
        self.open_cart()
        for _ in range(2):
            self.page.get_by_role("button", name="Increase Focus Headphones").click()
        expect(self.page.locator("[data-quantity]")).to_have_text("3")
        expect(self.page.get_by_role("button", name="Increase Focus Headphones")).to_be_disabled()

    def test_ui_11_mobile_layout(self):
        """UI-11 | Mobile viewport has no horizontal overflow and supports cart."""
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"))
        self.add_notebook()
        self.open_cart()
        expect(self.page.get_by_role("dialog", name="Your bag")).to_be_visible()

    def test_ui_12_keyboard_dialog(self):
        """UI-12 | Sign-in works with keyboard activation and Escape dismissal."""
        self.page.locator("#login-toggle").focus()
        self.page.keyboard.press("Enter")
        expect(self.page.get_by_role("dialog", name="Welcome back")).to_be_visible()
        self.page.keyboard.press("Escape")
        expect(self.page.get_by_role("dialog", name="Welcome back")).not_to_be_visible()
        expect(self.page.locator("#login-toggle")).to_be_focused()
