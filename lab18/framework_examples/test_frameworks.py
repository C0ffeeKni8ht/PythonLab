import unittest

from fastapi.testclient import TestClient

from .fastapi_app import app as fastapi_app
from .flask_app import app as flask_app


class FrameworkComparison(unittest.TestCase):
    def setUp(self):
        self.flask = flask_app.test_client()
        self.fast = TestClient(fastapi_app)

    def test_same_json_for_list_and_detail(self):
        self.assertEqual(self.flask.get("/devices").get_json(), self.fast.get("/devices").json())
        self.assertEqual(self.flask.get("/devices/1").get_json(), self.fast.get("/devices/1").json())

    def test_missing_device_404_in_both(self):
        self.assertEqual(self.flask.get("/devices/999").status_code, 404)
        self.assertEqual(self.fast.get("/devices/999").status_code, 404)

    def test_wrong_type_flask_404_fastapi_422(self):
        # Flask: <int:...> не збігається з "wrong" -> маршрут не знайдено (404).
        # FastAPI: маршрут збігається, але валідація int не проходить (422).
        self.assertEqual(self.flask.get("/devices/wrong").status_code, 404)
        self.assertEqual(self.fast.get("/devices/wrong").status_code, 422)

    def test_post_not_allowed_in_both(self):
        self.assertEqual(self.flask.post("/devices").status_code, 405)
        self.assertEqual(self.fast.post("/devices").status_code, 405)

    def test_openapi_only_in_fastapi(self):
        schema = self.fast.get("/openapi.json")
        self.assertEqual(schema.status_code, 200)
        self.assertIn("/devices/{device_id}", schema.json()["paths"])
        self.assertEqual(self.flask.get("/openapi.json").status_code, 404)

    def test_copy_isolation(self):
        d = self.flask.get("/devices/1").get_json()
        d["name"] = "змінено"
        self.assertEqual(self.fast.get("/devices/1").json()["name"], "Робот стенд")


if __name__ == "__main__":
    unittest.main()
