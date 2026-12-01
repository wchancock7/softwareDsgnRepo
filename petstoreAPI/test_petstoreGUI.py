import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from petstoreAPI.petstoreGUI import ApiError, PetStoreApp


class PetStoreApiTests(unittest.TestCase):
    def test_load_pets_queries_all_statuses_and_maps_category(self) -> None:
        response = [
            {
                "id": 7,
                "name": "Milo",
                "category": {"name": "Cat"},
                "status": "available",
            }
        ]
        base_url = "http://localhost:8080/v2"

        with patch.object(
            PetStoreApp, "_request", return_value=json.dumps(response).encode()
        ) as request:
            pets = PetStoreApp._load_pets(base_url)

        self.assertEqual(pets, [("7", "Milo", "Cat", "available")])
        request.assert_called_once_with(
            base_url,
            "GET",
            "/pet/findByStatus?status=available&status=pending&status=sold",
        )

    def test_request_encodes_json_payload_and_uses_requested_method(self) -> None:
        payload = {
            "id": 7,
            "name": "Milo",
            "category": {"name": "Cat"},
            "photoUrls": [],
            "status": "available",
        }
        with patch(
            "petstoreAPI.petstoreGUI.urlopen", return_value=io.BytesIO(b"")
        ) as urlopen:
            PetStoreApp._request(
                "http://localhost:8080/v2", "POST", "/pet", payload
            )

        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.full_url, "http://localhost:8080/v2/pet")
        self.assertEqual(json.loads(request.data), payload)

    def test_request_surfaces_http_status_and_response_body(self) -> None:
        error = HTTPError(
            "http://localhost:8080/v2/pet",
            404,
            "Not Found",
            {},
            io.BytesIO(b"pet missing"),
        )
        with patch(
            "petstoreAPI.petstoreGUI.urlopen", side_effect=error
        ):
            with self.assertRaisesRegex(ApiError, "HTTP 404: pet missing"):
                PetStoreApp._request(
                    "http://localhost:8080/v2", "GET", "/pet/7"
                )


if __name__ == "__main__":
    unittest.main()
