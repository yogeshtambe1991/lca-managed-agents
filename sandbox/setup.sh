set -e
pip install resvg-py==0.5.0

# Bake the brand fonts where skills/render/scripts/render.py looks first, so renders
# don't depend on reaching Google Fonts at run time.
python - <<'PY'
import re
import urllib.parse
import urllib.request
from pathlib import Path

fonts = Path("/usr/share/fonts/truetype/brand")
fonts.mkdir(parents=True, exist_ok=True)
for family in ("Baloo 2", "Mukta"):
    url = f"https://fonts.googleapis.com/css2?family={urllib.parse.quote_plus(family)}:wght@400;500;600;700;800"
    css = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"})).read().decode()
    weights = re.findall(r"font-weight:\s*(\d+);.*?src:\s*url\((.*?)\)", css, re.S)
    if not weights:
        raise SystemExit(f"Google Fonts returned no TTF files for {family!r}")
    for weight, src in weights:
        (fonts / f"{family.replace(' ', '')}-{weight}.ttf").write_bytes(urllib.request.urlopen(src).read())
PY
