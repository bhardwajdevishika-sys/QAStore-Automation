import json
import os
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = os.environ.get("QA_BASE_URL", "http://127.0.0.1:8000")

def api(path, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    request = Request(BASE + "/api/" + path, data=json.dumps(body).encode() if body is not None else None, headers=headers)
    try:
        with urlopen(request, timeout=5) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)

class APITests(unittest.TestCase):
    def setUp(self):
        code, data = api("login", {"email": "tester@example.com", "password": "TestPass123!"})
        self.assertEqual(code, 200)
        self.token = data["token"]
        self.order = {"name": "Test User", "email": "qa@example.com", "address": "Test Address", "items": [{"id": "nb-01", "quantity": 2}]}

    def test_api_01_catalog_schema(self):
        """API-01 | Catalog returns unique products and valid inventory."""
        code, data = api("products")
        self.assertEqual(code, 200)
        products = data["products"]
        self.assertEqual(len(products), 6)
        self.assertEqual(len({p["id"] for p in products}), 6)
        self.assertTrue(all(p["price"] > 0 and p["stock"] >= 0 for p in products))

    def test_api_02_invalid_credentials(self):
        """API-02 | Invalid password is rejected."""
        code, data = api("login", {"email": "tester@example.com", "password": "wrong"})
        self.assertEqual(code, 401)
        self.assertNotIn("token", data)

    def test_api_03_guest_checkout(self):
        """API-03 | Checkout requires authentication."""
        self.assertEqual(api("checkout", self.order)[0], 401)

    def test_api_04_empty_cart(self):
        """API-04 | Empty cart is rejected."""
        self.order["items"] = []
        self.assertEqual(api("checkout", self.order, self.token)[0], 400)

    def test_api_05_out_of_stock(self):
        """API-05 | Out-of-stock products cannot be ordered."""
        self.order["items"] = [{"id": "ms-05", "quantity": 1}]
        self.assertEqual(api("checkout", self.order, self.token)[0], 400)

    def test_api_06_quantity_boundary(self):
        """API-06 | Zero, negative, float, boolean and excessive quantities fail."""
        for value in (0, -1, 1.5, True, 11):
            with self.subTest(quantity=value):
                self.order["items"][0]["quantity"] = value
                self.assertEqual(api("checkout", self.order, self.token)[0], 400)

    def test_api_07_duplicate_product(self):
        """API-07 | Duplicate cart lines cannot bypass inventory limits."""
        self.order["items"] = [{"id":"nb-01","quantity":8},{"id":"nb-01","quantity":8}]
        self.assertEqual(api("checkout", self.order, self.token)[0], 400)

    def test_api_08_invalid_email(self):
        """API-08 | Invalid customer email is rejected."""
        self.order["email"] = "bad-email"
        self.assertEqual(api("checkout", self.order, self.token)[0], 400)

    def test_api_09_authoritative_total(self):
        """API-09 | Server ignores manipulated client prices."""
        self.order["items"][0]["price"] = 1
        self.order["total"] = 1
        code, data = api("checkout", self.order, self.token)
        self.assertEqual(code, 201)
        self.assertEqual(data["total"], 498)
        self.assertRegex(data["orderId"], r"^QA-[A-F0-9]{6}$")

    def test_api_10_missing_address(self):
        """API-10 | Delivery address is required."""
        self.order["address"] = " "
        self.assertEqual(api("checkout", self.order, self.token)[0], 400)

    def test_api_11_logout_revokes_token(self):
        """API-11 | A logged-out session cannot place an order."""
        self.assertEqual(api("logout", {}, self.token)[0], 200)
        self.assertEqual(api("checkout", self.order, self.token)[0], 401)
