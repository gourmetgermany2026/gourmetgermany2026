"""Build the static GitHub Pages site without changing source assets."""

import json
import shutil
import sys
from pathlib import Path

import shapely
from PIL import Image
from shapely.geometry import mapping, shape

root = Path(__file__).resolve().parents[1]
output = Path(sys.argv[1])
output.mkdir(parents=True, exist_ok=False)
(output / "assets").mkdir()
(output / "data").mkdir()
shutil.copytree(root / "vendor", output / "vendor")
for filename in (".nojekyll", "impressum.html"):
    shutil.copyfile(root / filename, output / filename)

# Keep the development catalog and all producer photos out of Pages.
shutil.copyfile(root / "data/places.json", output / "data/places.json")

with Image.open(root / "assets/bg.png") as bg:
    bg.save(output / "assets/bg.webp", quality=85, method=6)

html = (root / "index.html").read_text(encoding="utf-8")
if 'data-catalog="local"' not in html or "defaultPlaces" in html:
    raise ValueError("Check catalog isolation before publishing")
html = html.replace('data-catalog="local"', 'data-catalog="empty"')
if "assets/bg.png" not in html:
    raise ValueError("Missing background reference in index.html")
(output / "index.html").write_text(
    html.replace("assets/bg.png", "assets/bg.webp"), encoding="utf-8"
)

# Simplify adjacent states together so their shared borders stay identical.
path = Path("data/germany-adm1.geojson")
geo = json.loads((root / path).read_text(encoding="utf-8"))
features = geo["features"]
original = [shape(feature["geometry"]) for feature in features]
if len(original) != 16 or not shapely.coverage_is_valid(original):
    raise ValueError("Expected 16 states with matching borders")
simplified = shapely.coverage_simplify(original, tolerance=0.0025)
simplified = shapely.set_precision(simplified, grid_size=0.00001)
if not shapely.is_valid(simplified).all() or not shapely.coverage_is_valid(simplified):
    raise ValueError("Invalid simplified boundaries")
for feature, before, after in zip(features, original, simplified, strict=True):
    if abs(after.area / before.area - 1) > 0.001:
        raise ValueError(f"Excessive area change for {feature['properties']['lan_name']}")
    feature["geometry"] = mapping(after)
(output / path).write_text(
    json.dumps(geo, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
)
for file in sorted(output.rglob("*")):
    if file.is_file():
        print(f"{file.relative_to(output)}: {file.stat().st_size:,} bytes")
