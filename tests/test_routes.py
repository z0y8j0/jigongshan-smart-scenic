import os
import unittest
from unittest.mock import patch

import app


class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()

    def test_all_module_pages_are_reachable_from_the_single_entry(self):
        for path in ["/", "/crowd/", "/consumption/", "/guide/", "/video/"]:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)

    def test_submodule_api_and_asset_paths_include_the_mount_prefix(self):
        crowd_page = self.client.get("/crowd/").get_data(as_text=True)
        self.assertIn("/crowd/api/real-time-data", crowd_page)
        guide_page = self.client.get("/guide/").get_data(as_text=True)
        self.assertIn("/guide/api/chat", guide_page)
        self.assertEqual(self.client.get("/crowd/api/health").status_code, 200)
        with self.client.get("/video/static/images/story1.jpg") as response:
            self.assertEqual(response.status_code, 200)

    def test_missing_coze_configuration_reports_a_clear_error(self):
        with patch.dict(os.environ, {"COZE_API_TOKEN": "", "COZE_BOT_ID": ""}):
            response = self.client.post("/guide/api/chat", json={"prompt": "怎么游览鸡公山"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("COZE_API_TOKEN", response.get_json()["error"])

    def test_consumption_model_trains_with_all_encoders_from_supplied_csv(self):
        predictor = app.consumption.predictor
        self.assertTrue(predictor.is_trained)
        sample = app.consumption.pd.read_csv(app.consumption.CONFIG["DATA_FILE"]).iloc[0]
        amount = predictor.predict({
            "tourist_count": int(sample["同行人数"]),
            "male_count": int(sample["男生人数"]),
            "female_count": int(sample["女生人数"]),
            "occupation": sample["职业"],
            "travel_days": int(sample["旅游天数"]),
            "travel_month": int(sample["旅游月份"]),
            "travel_type": sample["出行类型"],
        })
        self.assertGreater(amount, 0)


if __name__ == "__main__":
    unittest.main()
