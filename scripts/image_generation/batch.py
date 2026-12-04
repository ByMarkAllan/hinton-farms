#!/usr/bin/env python3
"""Hinton Farms Gemini photo editor. Dry-run by default; never publishes to site."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import time
from threading import Event

HERE = Path(__file__).resolve().parent
COST = {"1K": 0.067, "2K": 0.101, "4K": 0.151}
DIMENSIONS = {(2400,1350):"16:9", (1800,1200):"3:2", (1200,1600):"3:4"}
SCOPES = ["https://www.googleapis.com/auth/drive"]


def load_manifest(path):
    manifest = json.loads(Path(path).read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 1 or not manifest.get("entries"):
        raise ValueError("Invalid or empty prompt manifest")
    rows = manifest["entries"]
    if len({x["drive_file_id"] for x in rows}) != len(rows):
        raise ValueError("Duplicate Drive source IDs")
    if len({x["id"] for x in rows}) != len(rows):
        raise ValueError("Duplicate prompt IDs")
    for row in rows:
        if (row["width"], row["height"]) not in DIMENSIONS or not row["prompt"].strip():
            raise ValueError("Bad dimensions or empty prompt for " + row["id"])
    return rows


def slug(s):
    return re.sub("[^a-z0-9]+", "-", s.lower()).strip("-")[:65]


def output_file(row, variant, output_dir):
    category = slug(row["category"])
    stem = slug(row["source_name"].split(".")[0])
    return Path(output_dir) / category / (
        row["id"] + "-" + stem + "-" + row["drive_file_id"] + "-v%02d.webp" % variant)


def signature(row, variant, model, size):
    data = [row["drive_file_id"], row["prompt"], row["width"], row["height"],
            variant, model, size]
    return hashlib.sha256(json.dumps(data, ensure_ascii=False).encode()).hexdigest()


def finished(path, key):
    sidecar = path.with_suffix(".json")
    try:
        return (path.stat().st_size > 0 and
                json.loads(sidecar.read_text(encoding="utf-8"))["signature"] == key)
    except (FileNotFoundError, ValueError, KeyError, OSError):
        return False


def drive_client():
    """OAuth user credentials, or a service account with file access."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    token = HERE / ".token.json"
    secret = os.getenv("GOOGLE_DRIVE_CREDENTIALS_JSON")
    account_file = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    credentials = None
    if secret:
        credentials = service_account.Credentials.from_service_account_info(
            json.loads(secret), scopes=SCOPES)
    elif account_file:
        credentials = service_account.Credentials.from_service_account_file(
            account_file, scopes=SCOPES)
    elif token.exists():
        credentials = Credentials.from_authorized_user_file(str(token), SCOPES)
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
            token.write_text(credentials.to_json(), encoding="utf-8")
            token.chmod(0o600)
    if credentials is not None and (secret or account_file):
        credentials.refresh(Request())
    if not credentials or not credentials.valid:
        client = HERE / "oauth-client.json"
        if not client.exists():
            raise RuntimeError("Drive credentials missing. Supply oauth-client.json "
                               "or GOOGLE_APPLICATION_CREDENTIALS; see README.")
        from google_auth_oauthlib.flow import InstalledAppFlow
        flow = InstalledAppFlow.from_client_secrets_file(str(client), SCOPES)
        credentials = flow.run_local_server(
            host="localhost", port=8765, open_browser=False)
        token.write_text(credentials.to_json(), encoding="utf-8")
        token.chmod(0o600)
    return build("drive", "v3", credentials=credentials, cache_discovery=False)


def source_file(row, source_dir, cache_dir, drive):
    source_name = row["source_name"].split(" — ")[0]
    if source_dir:
        root = Path(source_dir)
        candidates = [root / row["drive_file_id"], root / source_name]
        candidates += list(root.glob(row["drive_file_id"] + ".*"))
        for path in candidates:
            if path.is_file():
                return path
        raise FileNotFoundError(source_name + " (" + row["drive_file_id"] + ")")
    from googleapiclient.http import MediaIoBaseDownload
    root = Path(cache_dir)
    root.mkdir(parents=True, exist_ok=True)
    target = root / (row["drive_file_id"] + Path(source_name).suffix)
    if target.exists() and target.stat().st_size:
        return target
    request = drive.files().get_media(fileId=row["drive_file_id"])
    temporary = target.with_suffix(target.suffix + ".part")
    with temporary.open("wb") as stream:
        downloader = MediaIoBaseDownload(stream, request, chunksize=1024 * 1024)
        done = False
        while not done:
            _, done = downloader.next_chunk()
    temporary.replace(target)
    return target


def reference_bytes(source):
    from PIL import Image, ImageOps
    import pillow_heif
    pillow_heif.register_heif_opener()
    with Image.open(source) as image:
        converted = ImageOps.exif_transpose(image).convert("RGB")
        converted.thumbnail((3000, 3000), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        converted.save(buf, format="JPEG", quality=92)
        return buf.getvalue()


def gemini_edit(row, reference, variant, model, size):
    from google import genai
    from google.genai import types
    ratio = DIMENSIONS[(row["width"], row["height"])]
    prompt = (row["prompt"] +
              "\nEdit the supplied actual ranch photo. Keep the original farmhouse "
              "structure, true animal anatomy and ear tags, real people and fences. "
              "Do not fabricate finished guestrooms or extra relatives. "
              "No text or watermark. Subtle distinct treatment #" + str(variant) + ".")
    with genai.Client(api_key=os.environ["GEMINI_API_KEY"]) as client:
        response = client.models.generate_content(
            model=model,
            contents=[prompt, types.Part.from_bytes(data=reference, mime_type="image/jpeg")],
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE"],
                image_config=types.ImageConfig(aspect_ratio=ratio, image_size=size)))
    for candidate in response.candidates or []:
        for part in (candidate.content.parts if candidate.content else []) or []:
            if part.inline_data and part.inline_data.data:
                return part.inline_data.data
    raise RuntimeError("Gemini returned no image; check model access and safety response")


def save_webp(raw, path, row):
    from PIL import Image, ImageOps
    path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(io.BytesIO(raw)) as image:
        original = image.size
        fixed = ImageOps.fit(ImageOps.exif_transpose(image).convert("RGB"),
                             (row["width"], row["height"]),
                             method=Image.Resampling.LANCZOS)
        temp = path.with_suffix(".part")
        fixed.save(temp, format="WEBP", quality=90, method=6)
        temp.replace(path)
    return original


def permanent_quota(exc):
    message = str(exc).lower()
    return bool(re.search(r"limit:\s*0\b", message)) or (
        ("quota" in message or "429" in message) and
        any(x in message for x in ("billing disabled", "billing not enabled",
                                   "daily quota", "per day", "insufficient quota")))


def transient(exc):
    if permanent_quota(exc):
        return False
    status = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    return str(status) in {"408", "429", "500", "502", "503", "504"}


def generate_one(row, variant, source, args, stop=None):
    target = output_file(row, variant, args.output_dir)
    key = signature(row, variant, args.model, args.image_size)
    if finished(target, key):
        return {"status": "skipped", "path": str(target), "id": row["id"]}
    for attempt in range(args.retries):
        if stop is not None and stop.is_set():
            return {"status": "failed", "id": row["id"], "error": "Stopped after project quota failure"}
        try:
            reference = reference_bytes(source)
            raw = gemini_edit(row, reference, variant, args.model, args.image_size)
            native_size = save_webp(raw, target, row)
            metadata = {
                "signature": key, "original_drive_id": row["drive_file_id"],
                "source_name": row["source_name"], "model": args.model,
                "variant": variant, "native_dimensions": native_size,
                "final_dimensions": [row["width"], row["height"]],
                "review_status": "unapproved",
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            target.with_suffix(".json").write_text(
                json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
            return {"status": "generated", "path": str(target), "id": row["id"]}
        except Exception as exc:
            if permanent_quota(exc) and stop is not None:
                stop.set()
            if attempt + 1 == args.retries or not transient(exc):
                return {"status": "failed", "id": row["id"],
                        "error": str(exc)[:450]}
            time.sleep(min(20, 2 ** (attempt + 1)))
    raise AssertionError("unreachable")


def upload(drive, path, folder, overwrite=False):
    from googleapiclient.http import MediaFileUpload
    escaped = path.name.replace("\\", "\\\\").replace("'", "\\'")
    query = "name = '" + escaped + "' and '" + folder + "' in parents and trashed = false"
    existing = drive.files().list(
        q=query, fields="files(id)", page_size=10,
        supportsAllDrives=True, includeItemsFromAllDrives=True).execute().get("files", [])
    if existing and not overwrite:
        return existing[0]["id"]
    media = MediaFileUpload(str(path), mimetype="image/webp", resumable=True)
    if existing:
        return drive.files().update(fileId=existing[0]["id"], media_body=media,
                                    fields="id", supportsAllDrives=True).execute()["id"]
    return drive.files().create(
        body={"name": path.name, "parents": [folder]}, media_body=media,
        fields="id", supportsAllDrives=True).execute()["id"]


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, default=HERE / "prompts.json")
    p.add_argument("--source-dir", type=Path, help="Local photos instead of Drive download")
    p.add_argument("--output-dir", type=Path, default=HERE / "output")
    p.add_argument("--cache-dir", type=Path, default=HERE / "source-cache")
    p.add_argument("--model", default="gemini-3.1-flash-image")
    p.add_argument("--image-size", choices=COST.keys(), default="4K")
    p.add_argument("--variants", type=int, default=1)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--max-images", type=int, default=5)
    p.add_argument("--all", action="store_true")
    p.add_argument("--max-estimated-cost", type=float, default=2.0)
    p.add_argument("--retries", type=int, default=2)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--confirm-spend", action="store_true")
    p.add_argument("--upload-to-drive", action="store_true")
    p.add_argument("--output-folder-id", default=os.getenv("GOOGLE_DRIVE_OUTPUT_FOLDER_ID"))
    p.add_argument("--overwrite-drive", action="store_true")
    return p


def plan(args):
    rows = load_manifest(args.manifest)
    if not (1 <= args.variants <= 10 and 1 <= args.workers <= 8
            and 1 <= args.retries <= 5 and args.max_images >= 1):
        raise ValueError("Invalid variants, workers, retries or max-images")
    selected = rows if args.all else rows[:args.max_images]
    estimate = len(selected) * args.variants * COST[args.image_size]
    print("Sources: %d/%d | Variants: %d | Requests: %d" %
          (len(selected), len(rows), args.variants, len(selected) * args.variants))
    print("Model: " + args.model + " | size: " + args.image_size)
    print("Approx image-output cost USD %.2f, excluding inputs/retries/pricing changes" %
          estimate)
    if args.execute and estimate > args.max_estimated_cost:
        raise ValueError("Output estimate exceeds --max-estimated-cost")
    return selected


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        rows = plan(args)
        if not args.execute:
            print("PLAN ONLY. No paid calls, downloads or uploads.")
            return 0
        if not args.confirm_spend:
            raise ValueError("--confirm-spend is required for --execute")
        if not os.getenv("GEMINI_API_KEY"):
            raise ValueError("GEMINI_API_KEY is missing from the running environment")
        if args.upload_to_drive and not args.output_folder_id:
            raise ValueError("Drive upload requires --output-folder-id")
        if args.upload_to_drive and args.output_folder_id == json.loads(args.manifest.read_text())["source_folder_id"]:
            raise ValueError("Output folder must differ from original source folder")
        drive = None if args.source_dir else drive_client()
        sources = {row["id"]: source_file(row, args.source_dir, args.cache_dir, drive)
                   for row in rows}
        tasks = [(row, i) for row in rows for i in range(1, args.variants + 1)]
        results = []
        stop = Event()
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            future_map = [pool.submit(generate_one, row, i, sources[row["id"]], args, stop)
                          for row, i in tasks]
            for future in as_completed(future_map):
                result = future.result()
                results.append(result)
                print(json.dumps(result, ensure_ascii=False), flush=True)
        if args.upload_to_drive:
            drive = drive or drive_client()
            for result in results:
                if result["status"] in {"generated", "skipped"}:
                    try:
                        result["uploaded_drive_id"] = upload(
                            drive, Path(result["path"]), args.output_folder_id,
                            overwrite=args.overwrite_drive)
                    except Exception as exc:
                        result["status"] = "failed_upload"
                        result["error"] = str(exc)[:450]
                        print("Drive upload error: " + str(exc), file=sys.stderr)
        counts = {s: sum(r["status"] == s for r in results)
                  for s in ("generated", "skipped", "failed", "failed_upload")}
        print("SUMMARY " + json.dumps(counts))
        return 1 if counts["failed"] or counts["failed_upload"] else 0
    except (ValueError, RuntimeError, KeyError, FileNotFoundError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
