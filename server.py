import os
import ee
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from datetime import date

app = Flask(__name__)
CORS(app)

# ── GEE auth ──────────────────────────────────────────────────────────────────
BASE_DIR        = os.path.dirname(os.path.abspath(__file__))
KEY_FILE        = os.path.join(BASE_DIR, "mapbiomas-colombia-283814d8ff71.json")
SERVICE_ACCOUNT = "getlayersvisor@mapbiomas-colombia.iam.gserviceaccount.com"
PROJECT_ID      = "mapbiomas-colombia"

credentials = ee.ServiceAccountCredentials(email=SERVICE_ACCOUNT, key_file=KEY_FILE)
ee.Initialize(credentials, project=PROJECT_ID)

# ── Map defaults ───────────────────────────────────────────────────────────────
CENTER = [-74.095, 4.732]   # [lng, lat]
ZOOM   = 7


# Visualization params for each supported band (units: tmmx/tmmn in 0.1°C, pdsi dimensionless, ro in mm)
VIS = {
    "tmmx": {"min": -300, "max": 300,  "palette": ["1a3678","2955bc","5699ff","8dbae9","acd1ff","caebff","e5f9ff","fdffb4","ffe6a2","ffc969","ffa12d","ff7c1f","ca531a","ff0000","ab0000"]},
    "tmmn": {"min": -300, "max": 300,  "palette": ["1a3678","2955bc","5699ff","8dbae9","acd1ff","caebff","e5f9ff","fdffb4","ffe6a2","ffc969","ffa12d","ff7c1f","ca531a","ff0000","ab0000"]},
    "pdsi": {"min": -5,   "max": 5,    "palette": ["ab0000","ff0000","ff7c1f","ffa12d","ffc969","ffe6a2","fdffb4","e5f9ff","caebff","acd1ff","8dbae9","5699ff","2955bc","1a3678"]},
    "ro":   {"min": 0,    "max": 300,  "palette": ["ffffff","d4f5ff","a0d8f1","6bb8e8","3a8bc8","1060a0","003060"]},
}

# Cached on first request; cleared on server restart to pick up new images
_dates_cache = None

def get_available_dates():
    """Return sorted list of unique years from the collection's system:index values."""
    global _dates_cache
    if _dates_cache is None:
        indices = (
            ee.ImageCollection("IDAHO_EPSCOR/TERRACLIMATE")
            .aggregate_array("system:index")
            .getInfo()
        )
        _dates_cache = sorted({int(s[:4]) for s in indices})
    return _dates_cache


def build_image(year: int, band: str) -> tuple[ee.Image, dict]:
    """Filter TerraClimate to a full year, select the requested band, clip to RAISG boundary."""
    dataset = (
        ee.FeatureCollection('FAO/GAUL_SIMPLIFIED_500m/2015/level0')
        .filter(ee.Filter.eq("ADM0_NAME", 'Colombia'))
    )

    image = (
        ee.ImageCollection("IDAHO_EPSCOR/TERRACLIMATE")
        .filterDate(f"{year}-01-01", f"{year + 1}-01-01")
        .select(band)
        .mean()
        .clip(dataset)
    )
    return image, VIS[band]


@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/api/earth-engine/dates")
def get_dates():
    # Returns [{year, month}, ...] — used by the frontend to populate dropdowns
    try:
        return jsonify(get_available_dates())
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/earth-engine")
def get_layer():
    # Returns a GEE tile URL template for the requested year/month/band
    try:
        year = int(request.args.get("year", 2023))
        band = request.args.get("band", "tmmx")
        if band not in VIS:
            return jsonify({"error": f"band must be one of {list(VIS)}"}), 400
        image, vis = build_image(year, band)
        map_id   = image.getMapId(vis)
        tile_url = map_id["tile_fetcher"].url_format
        return jsonify({"url": tile_url, "center": CENTER, "zoom": ZOOM, "year": year, "band": band})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
