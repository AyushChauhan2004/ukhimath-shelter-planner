"""
Packages the complete SIH26191 project (all source code, docs, dashboard, and map data)
into the local dist/SIH26191_Project folder.
"""

import os
import shutil

SRC_ROOT = os.path.dirname(os.path.abspath(__file__))
DEST_ROOT = os.path.join(SRC_ROOT, "dist", "SIH26191_Project")

FILES_TO_COPY = [
    "README.md",
    "requirements.txt",
    "ml/train_redzone_model.py",
    "ml/requirements.txt",
    "demo.json",
    "src/data_ingestion/fetch_osm_data.py",
    "src/data_ingestion/fetch_hazard_data.py",
    "src/redzone_model/train_redzone_model.py",
    "src/carrying_capacity/capacity_engine.py",
    "src/optimization/relocation_solver.py",
    "src/generate_dashboard.py",
    "src/generate_docx.py",
    "dashboard/index.html",
    "dashboard/map_only.html",
    "data/processed/relocation_dispatch_manifest.csv",
    "data/processed/rudraprayag_classified_habitations.geojson",
    "data/processed/rudraprayag_urgent_red_zones.geojson",
    "data/processed/rudraprayag_red_zone_clusters.geojson",
    "data/processed/safe_shelters_capacity.geojson",
    "data/processed/relocation_allocation_plan.json",
    "data/raw/hazard/uttarakhand_landslides.csv",
    "data/raw/osm/rudraprayag_habitations.geojson",
    "data/raw/osm/rudraprayag_roads.geojson",
    "data/raw/osm/rudraprayag_health.geojson",
    "data/raw/osm/rudraprayag_shelters.geojson",
]


def bundle():
    os.makedirs(DEST_ROOT, exist_ok=True)
    copied = 0
    missing = []

    for rel_path in FILES_TO_COPY:
        src_path = os.path.join(SRC_ROOT, rel_path)
        dst_path = os.path.join(DEST_ROOT, rel_path)
        if os.path.exists(src_path):
            os.makedirs(os.path.dirname(dst_path), exist_ok=True)
            shutil.copy2(src_path, dst_path)
            copied += 1
        else:
            missing.append(rel_path)

    print(f"Packaged {copied} files into: {DEST_ROOT}")
    if missing:
        print("Skipped missing files:", ", ".join(missing))


if __name__ == "__main__":
    bundle()
