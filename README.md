# GEE Layer Viewer

A local web app that fetches Google Earth Engine (GEE) tile layers and displays them on an interactive Leaflet map. Currently configured to show **TerraClimate** annual composites clipped to Colombia.

## What it does

- Python/Flask backend authenticates with GEE via a service account and generates tile URLs
- Leaflet frontend renders those tiles on a dark basemap
- Controls: variable (tmmx, tmmn, pdsi, ro) and year — both driven by data actually available in the collection

---

## Requirements

- [uv](https://docs.astral.sh/uv/) for Python dependency management
- A Google Earth Engine **service account key** (JSON file) — see below

---

## Setup

**1. Clone the repo**
```bash
git clone <repo-url>
cd GET_GEE_LAYERS
```

**2. Add your service account key**

You need a GCP service account with access to Earth Engine. Create one at [console.cloud.google.com](https://console.cloud.google.com) → IAM & Admin → Service Accounts, then download the JSON key and place it in the project root.

The service account needs these IAM roles:
- `Service Usage Consumer`
- `Earth Engine Resource Writer`

**3. Point `server.py` to your key**

Edit the top of `server.py`:
```python
KEY_FILE        = os.path.join(BASE_DIR, "your-key-file.json")
SERVICE_ACCOUNT = "your-sa@your-project.iam.gserviceaccount.com"
PROJECT_ID      = "your-gcp-project-id"
```

**4. Install dependencies and run**
```bash
uv sync
uv run server.py
```

Open [http://localhost:5000](http://localhost:5000) in your browser.

---

## Changing the dataset

Edit `build_image()` in `server.py` to swap the ImageCollection, band selection, and visualization parameters. The rest of the app adapts automatically.
