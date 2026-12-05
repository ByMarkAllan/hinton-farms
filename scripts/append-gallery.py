import io,json,os
from pathlib import Path
from PIL import Image,ImageOps,ImageCms
from pillow_heif import register_heif_opener
from google.oauth2 import service_account
from googleapiclient.discovery import build
register_heif_opener()
root=Path(__file__).resolve().parents[1]
path=root/'app/lib/gallery.ts'
prefix,body=path.read_text().split('[]=',1)
gallery=json.loads(body.strip().rstrip(';'))
rows=json.loads((root/'scripts/gallery-additions.json').read_text())
credentials=service_account.Credentials.from_service_account_info(json.loads(os.environ['GOOGLE_DRIVE_CREDENTIALS_JSON']),scopes=['https://www.googleapis.com/auth/drive.readonly'])
drive=build('drive','v3',credentials=credentials,cache_discovery=False)
for row in rows:
    src='/images/farm/'+row['key']+'.webp'
    if any(p['src']==src for p in gallery):
        assert (root/('public'+src)).is_file()
        continue
    raw=drive.files().get_media(fileId=row['id'],supportsAllDrives=True).execute(num_retries=3)
    with Image.open(io.BytesIO(raw)) as source:
        im=ImageOps.exif_transpose(source)
        profile=im.info.get('icc_profile')
        im=ImageCms.profileToProfile(im,ImageCms.ImageCmsProfile(io.BytesIO(profile)),ImageCms.createProfile('sRGB'),outputMode='RGB') if profile else im.convert('RGB')
        im.thumbnail((1800,1800),Image.Resampling.LANCZOS)
        im.info.clear()
        im.save(root/('public'+src),'WEBP',quality=86,method=6)
        gallery.append(dict(src=src,alt='Hinton Farms photograph '+row['name'].split('_')[1],caption='From the Hinton Farms photo collection',width=im.width,height=im.height,category='New photos'))
        print(row['name'],im.size,flush=True)
assert len(gallery)==71
tmp=path.with_suffix('.tmp')
tmp.write_text(prefix+'[]='+json.dumps(gallery,ensure_ascii=False,indent=2)+';\n')
tmp.replace(path)
print('Gallery:',len(gallery))
