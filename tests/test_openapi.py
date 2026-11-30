import json
import unittest

from api.export_openapi import TARGET, schema


class OpenApiSchemaTest(unittest.TestCase):
    def test_should_keep_the_frontend_schema_in_sync_with_the_api(self):
        committed = json.loads(TARGET.read_text(encoding="utf-8"))

        self.assertEqual(
            committed, schema(),
            "The API changed. Run `python -m api.export_openapi`, then `npm run types:generate` in frontend/.",
        )


if __name__ == "__main__":
    unittest.main()
