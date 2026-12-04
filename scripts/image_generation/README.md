# Hinton Farms — Gemini Image Batch

This is an **opt-in, local/Codespaces Python tool** for producing photo-edit variations of authentic Hinton Farms photographs. It does **not** touch Next.js routes, deploy the website, or change original Google Drive files.

## Included

- `prompts.json` — 46 individualized prompts, dimensions, and exact Google Drive **file IDs**, synchronized from the [Scenic Farm Photos prompt library](https://docs.google.com/document/d/1Hi3HfjNbwq5ftE_hdyRibJzbxv7feSw8tK82GhcEcVo/edit).
- `batch.py` — dry-run, Drive downloads, HEIC handling, Gemini reference-image edits, exact-dimension WebP rendering, sequential downloads and parallel generation, resume/sidecars, retry, optional Drive upload.
- `test_batch.py` — offline tests. Tests never call Gemini or Drive.

## Setup in Hinton Farms Codespaces

```bash
git fetch origin
git switch feat/gemini-photo-batch
git pull --ff-only origin feat/gemini-photo-batch
python -m venv .venv
source .venv/bin/activate
pip install -r scripts/image_generation/requirements.txt
python -m unittest discover -s scripts/image_generation -p 'test_*.py'
python scripts/image_generation/batch.py
```

**GEMINI_API_KEY** should be added as a **Codespaces secret** allowed for `ByMarkAllan/hinton-farms` (and the Codespace must be restarted to inherit newly added secrets). Adding a GitHub Actions secret *only* does not provide it to Codespaces. Test presence without printing it:

```bash
python -c 'import os; print("GEMINI_API_KEY available:", bool(os.getenv("GEMINI_API_KEY")))'
```

## Authenticate to your private Google Drive

The Gemini API key is **not** a Google Drive login. The script supports these mechanisms:

1. **Personal My Drive (preferred)**: create a Google Cloud OAuth consent screen and a **Desktop app OAuth client** with Drive API enabled, and place the downloaded client JSON at `scripts/image_generation/oauth-client.json` (gitignored). Start from a local VS Code/Codespaces port-forwarded environment so port `8765` redirects to the session, or run the script on your own computer for first-time OAuth. On first use, complete the Google authorization. The script caches `.token.json` locally and never commits it.
2. **Service account**: set `GOOGLE_APPLICATION_CREDENTIALS` to a local service-account JSON file or supply `GOOGLE_DRIVE_CREDENTIALS_JSON` as a secret. Share the source photos with the service account. Personal My Drive uploads may fail for service accounts; prefer user OAuth for writing to personal Drive, or use a correctly provisioned Shared Drive.
3. **Local source directory**: download the photos manually, then run `--source-dir ./photos`. The script can match exact source filenames or filenames prefixed by their Drive ID. This mode avoids Drive authentication unless uploading output to Drive.

Source folder: [Scenic Farm Photos](https://drive.google.com/drive/folders/1dCtDqR2-6VLbUmo33UeT0IEYs1memOIe).

## Run safely

```bash
# No API calls and no downloads; default is a 5-source pilot plan.
python scripts/image_generation/batch.py

# Generate the first five photos, one variant each (billable).
python scripts/image_generation/batch.py --execute --confirm-spend

# Generate all 46 source photos, 3 variations each (138 planned requests).
# The cost limit is only a rough admission guard, NOT a guaranteed spending cap.
python scripts/image_generation/batch.py --all --variants 3 --workers 5 \
  --max-estimated-cost 25 --execute --confirm-spend

# Use files already downloaded to ./photos.
python scripts/image_generation/batch.py --source-dir ./photos --execute --confirm-spend

# Upload WebP variants to an EXISTING Google Drive folder only.
python scripts/image_generation/batch.py --execute --confirm-spend \
  --upload-to-drive --output-folder-id YOUR_EXISTING_OUTPUT_FOLDER_ID
```

To re-run with a different image model or output size, use `--model MODEL_ID --image-size 2K`. The default model is `gemini-3.1-flash-image` and requested native output is `4K`; availability, billing tier and model names depend on your Gemini API account. See [Gemini image API](https://ai.google.dev/gemini-api/docs/image-generation) and [live pricing](https://ai.google.dev/gemini-api/docs/pricing). Do not assume images are free.

## Review and output

Images go to `scripts/image_generation/output/<category>/...` (gitignored), with matching JSON provenance and `review_status: unapproved`. Raw source downloads go to `source-cache/` (gitignored). Existing matching images are skipped based on a source/prompt/model/size fingerprint; changed prompts produce a new generation even if the filename is reused. Files remain local until `--upload-to-drive` is explicitly enabled. The script does **not** move outputs into the live website, merge PRs, create a Vercel deployment, or claim generated scenes represent actual renovated rooms.

Targets:
- Ranch landscape: `2400×1350` (16:9)
- Historic farmhouse, cattle, activities and stewardship: `1800×1200` (3:2)
- Individual ranch portraits: `1200×1600` (3:4)

Two conceptual items from the prompt document (finished farmhouse interior and full-family group portrait) are **intentionally excluded** from the 46 source-image batch because the source folder lacks verified photographs. Document those as visualizations if generated later.

## Cost and reliability limits

`--max-estimated-cost` uses an approximate public image-output price table (1K $0.067, 2K $0.101, 4K $0.151 per image, **not** including image/text input, extra responses, retries, or future pricing changes). It blocks a planned batch when the *estimate* exceeds the threshold. It cannot enforce a real-time hard account budget; set a Google AI Studio project spending limit independently. Failures with known transient 408/429/5xx statuses can retry and may incur additional costs. A successful response with an image is converted to the exact requested pixel dimensions (crop, never stretch; source composition may be cropped). Inspect native image quality rather than interpreting pixel dimensions as proof of native detail.

## Acceptance

Run `python -m unittest discover -s scripts/image_generation -p 'test_*.py'`, check the five-photo pilot against original architecture/cattle/identity, then authorize any full-batch paid run. Generated assets always require human approval before use. No website merge or production deployment is included.
