"""Run from repository root with existing service account credentials."""
import io
import json
import os
from pathlib import Path
from PIL import Image, ImageOps, ImageCms
from google.oauth2 import service_account
from googleapiclient.discovery import build

ROOT = Path(__file__).resolve().parents[1]
rows = json.loads((ROOT / "scripts/edited-photos.json").read_text())
credentials = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["GOOGLE_DRIVE_CREDENTIALS_JSON"]),
    scopes=["https://www.googleapis.com/auth/drive.readonly"])
drive = build("drive", "v3", credentials=credentials, cache_discovery=False)
out = ROOT / "public/images/farm"
out.mkdir(parents=True, exist_ok=True)
gallery = []
for row in rows:
    raw = drive.files().get_media(fileId=row["id"], supportsAllDrives=True).execute()
    with Image.open(io.BytesIO(raw)) as source:
        image = ImageOps.exif_transpose(source)
        profile = image.info.get("icc_profile")
        if profile:
            image = ImageCms.profileToProfile(image, ImageCms.ImageCmsProfile(io.BytesIO(profile)), ImageCms.createProfile("sRGB"), outputMode="RGB")
        else:
            image = image.convert("RGB")
        if row["size"]:
            w,h = row["size"]
            scale = min(1, image.width/w, image.height/h)
            image = ImageOps.fit(image, (max(1,int(w*scale)),max(1,int(h*scale))), method=Image.Resampling.LANCZOS)
        else:
            image.thumbnail((1800,1800), Image.Resampling.LANCZOS)
        name = row["key"] + ".webp"
        image.save(out/name, "WEBP", quality=86, method=6)
        gallery.append(dict(src="/images/farm/"+name, alt=row["alt"], caption=row["alt"], width=image.width,height=image.height))
        print(name, image.size, flush=True)
(ROOT/"app/lib/gallery.ts").write_text("export const gallery:{src:string;alt:string;width:number;height:number;caption:string}[]="+json.dumps(gallery,ensure_ascii=False,indent=2)+";\n")
print("Imported",len(gallery),"photos")
