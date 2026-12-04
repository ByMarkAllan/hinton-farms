"""Offline regression checks: never contact Gemini or Google Drive."""
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

MODULE = Path(__file__).with_name("batch.py")
spec = importlib.util.spec_from_file_location("hf_photo_batch", MODULE)
batch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(batch)


class PhotoBatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = batch.load_manifest(MODULE.with_name("prompts.json"))

    def test_all_prompts_present_and_unique(self):
        self.assertEqual(len(self.rows), 46)
        self.assertEqual(len({r["drive_file_id"] for r in self.rows}), 46)
        self.assertTrue(all(r["prompt"].startswith("Using the linked Hinton Farms")
                            for r in self.rows))

    def test_dimensions_and_categories(self):
        self.assertTrue(all((r["width"], r["height"]) in batch.DIMENSIONS
                            for r in self.rows))
        self.assertIn("Historic farmhouse", {r["category"] for r in self.rows})
        self.assertIn("Ranch landscape", {r["category"] for r in self.rows})

    def test_outputs_do_not_collide_on_similar_filenames(self):
        self.assertEqual(len({
            str(batch.output_file(row, 1, Path("build"))) for row in self.rows
        }), len(self.rows))

    def test_fingerprint_changes_with_model_or_prompt(self):
        row = self.rows[0]
        a = batch.signature(row, 1, "model-a", "2K")
        b = batch.signature(row, 1, "model-b", "2K")
        self.assertNotEqual(a, b)

    def test_plan_is_not_billable(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertEqual(batch.main([]), 0)

    def test_execute_requires_explicit_acknowledgement(self):
        self.assertEqual(batch.main(["--execute"]), 2)

    def test_budget_cap_before_credentials(self):
        self.assertEqual(batch.main(["--execute", "--confirm-spend", "--all",
                                     "--variants", "3"]), 2)

    def test_resume_recognizes_matching_sidecar_only(self):
        row = self.rows[0]
        with tempfile.TemporaryDirectory() as temp:
            path = batch.output_file(row, 1, Path(temp))
            path.parent.mkdir(parents=True)
            path.write_bytes(b"fake-image")
            key = batch.signature(row, 1, "gemini", "4K")
            path.with_suffix(".json").write_text(json.dumps({"signature": key}))
            self.assertTrue(batch.finished(path, key))
            self.assertFalse(batch.finished(path, "stale"))

    def test_service_account_refresh(self):
        creds = Mock()
        creds.valid = False
        def refresh(request):
            creds.valid = True
        creds.refresh.side_effect = refresh
        with patch.dict("os.environ", {"GOOGLE_DRIVE_CREDENTIALS_JSON": "{}"}, clear=True), \
             patch("google.oauth2.service_account.Credentials.from_service_account_info", return_value=creds), \
             patch("googleapiclient.discovery.build") as build:
            batch.drive_client()
            creds.refresh.assert_called_once()
            self.assertIs(build.call_args.kwargs["credentials"], creds)

    def test_zero_quota_not_retried(self):
        exc = RuntimeError("429 quota exceeded, limit: 0, model: image")
        self.assertTrue(batch.permanent_quota(exc))
        self.assertFalse(batch.transient(exc))
        temporary = RuntimeError("429 temporary rate limit")
        temporary.code = 429
        self.assertTrue(batch.transient(temporary))

    def test_quota_stops_queued_generation(self):
        from threading import Event
        with tempfile.TemporaryDirectory() as temp:
            args = batch.parser().parse_args(["--output-dir", temp])
            stop = Event()
            with patch.object(batch, "reference_bytes", return_value=b"reference"), \
                 patch.object(batch, "gemini_edit", side_effect=RuntimeError("429 quota limit: 0")) as edit:
                first = batch.generate_one(self.rows[0], 1, None, args, stop)
                second = batch.generate_one(self.rows[1], 1, None, args, stop)
                self.assertEqual(first["status"], "failed")
                self.assertEqual(second["status"], "failed")
                self.assertTrue(stop.is_set())
                edit.assert_called_once()

    def test_webp_dimensions(self):
        from PIL import Image
        row = self.rows[0]
        image = Image.new("RGB", (500, 500), (110, 90, 70))
        output = io.BytesIO()
        image.save(output, format="PNG")
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "output.webp"
            original = batch.save_webp(output.getvalue(), dest, row)
            self.assertEqual(original, (500, 500))
            with Image.open(dest) as finished:
                self.assertEqual(finished.size, (row["width"], row["height"]))


if __name__ == "__main__":
    unittest.main()
