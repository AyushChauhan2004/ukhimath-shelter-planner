"""
Calibrated Hazard Red-Zone Modeling & Operational Spatial Clustering Engine
Includes:
1. Environmental pseudo-absence sampling using approximate terrain
2. 5-Fold Cross-Validation & Train/Test Gap Evaluation (checks overfitting/underfitting)
3. Probability Calibration (CalibratedClassifierCV)
4. 2.5-km DBSCAN Spatial Clustering (groups proximate red-zone habitations into operational sectors)
"""

import argparse
import os
import json
import math
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.metrics import accuracy_score, brier_score_loss
from sklearn.neighbors import BallTree
from sklearn.cluster import DBSCAN

BASE_DIR = Path(__file__).resolve().parents[1]
HAZARD_CSV = os.path.join(BASE_DIR, "data", "raw", "hazard", "uttarakhand_landslides.csv")
HABITATIONS_GEOJSON = os.path.join(BASE_DIR, "data", "raw", "osm", "rudraprayag_habitations.geojson")
ROADS_GEOJSON = os.path.join(BASE_DIR, "data", "raw", "osm", "rudraprayag_roads.geojson")
HEALTH_GEOJSON = os.path.join(BASE_DIR, "data", "raw", "osm", "rudraprayag_health.geojson")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "processed")

EARTH_RADIUS_KM = 6371.0

# Explicit OSM IDs keep similarly named settlements elsewhere out of this pilot.
# The Chuni/Chunni correspondence is provisional, as are the terrain estimates.
PILOT_NODES = {"Chunni": (7834673859, "Chuni"), "Mangoli": (7834673860, "Mangoli")}

def haversine_distance(lat1, lon1, lat2, lon2):
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = math.sin(delta_phi / 2.0)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0)**2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return EARTH_RADIUS_KM * c

def estimate_elevation(lat, lon):
    lat_min, lat_max = 30.15, 30.75
    norm_lat = max(0.0, min(1.0, (lat - lat_min) / (lat_max - lat_min)))
    base_elev = 600.0 + (norm_lat ** 1.3) * 2900.0
    topo_noise = (math.sin(lon * 75.0) + math.cos(lat * 85.0)) * 180.0
    return round(base_elev + topo_noise, 1)

def estimate_slope(lat, lon):
    elev = estimate_elevation(lat, lon)
    base_slope = 15.0 + (elev / 3500.0) * 35.0
    variation = math.sin(lat * 120.0 + lon * 120.0) * 8.0
    return round(max(4.0, min(65.0, base_slope + variation)), 1)

def load_spatial_layers():
    print("Loading raw spatial layers...")
    for path in (HAZARD_CSV, HABITATIONS_GEOJSON, ROADS_GEOJSON, HEALTH_GEOJSON):
        if not Path(path).is_file():
            raise SystemExit(f"Missing training input: {path}. See README.md for the data layout.")
    df_landslides = pd.read_csv(HAZARD_CSV)
    lat_col = [c for c in df_landslides.columns if "latitude" in c.lower()][0]
    lon_col = [c for c in df_landslides.columns if "longitude" in c.lower()][0]
    landslide_coords = df_landslides[[lat_col, lon_col]].dropna().values

    with open(HABITATIONS_GEOJSON, "r", encoding="utf-8") as f:
        habitations_data = json.load(f)

    road_coords = []
    if os.path.exists(ROADS_GEOJSON):
        with open(ROADS_GEOJSON, "r", encoding="utf-8") as f:
            roads_data = json.load(f)
            for feat in roads_data.get("features", []):
                for pt in feat.get("geometry", {}).get("coordinates", []):
                    road_coords.append([pt[1], pt[0]])
    if not road_coords:
        raise ValueError("No road vertices found in the road layer")
    road_coords = np.array(road_coords)

    health_coords = []
    if os.path.exists(HEALTH_GEOJSON):
        with open(HEALTH_GEOJSON, "r", encoding="utf-8") as f:
            health_data = json.load(f)
            for feat in health_data.get("features", []):
                pt = feat.get("geometry", {}).get("coordinates", [])
                if pt:
                    health_coords.append([pt[1], pt[0]])
    if not health_coords:
        raise ValueError("No health locations found in the health layer")
    health_coords = np.array(health_coords)

    return landslide_coords, habitations_data, road_coords, health_coords

def extract_features(coords_array, landslide_tree, road_tree, health_tree):
    dist_ls, _ = landslide_tree.query(coords_array, k=1)
    dist_to_ls_km = dist_ls.flatten() * EARTH_RADIUS_KM

    radius_rad = 5.0 / EARTH_RADIUS_KM
    ls_density_5km = np.array([len(indices) for indices in landslide_tree.query_radius(coords_array, r=radius_rad)])

    dist_rd, _ = road_tree.query(coords_array, k=1)
    dist_to_road_km = dist_rd.flatten() * EARTH_RADIUS_KM

    dist_hl, _ = health_tree.query(coords_array, k=1)
    dist_to_health_km = dist_hl.flatten() * EARTH_RADIUS_KM

    lats_deg = np.degrees(coords_array[:, 0])
    lons_deg = np.degrees(coords_array[:, 1])

    elevations = np.array([estimate_elevation(lat, lon) for lat, lon in zip(lats_deg, lons_deg)])
    slopes = np.array([estimate_slope(lat, lon) for lat, lon in zip(lats_deg, lons_deg)])

    return np.column_stack([
        elevations,
        slopes,
        dist_to_ls_km,
        ls_density_5km,
        dist_to_road_km,
        dist_to_health_km
    ])

def train_and_diagnose_model(landslide_coords, road_coords, health_coords):
    print("\n" + "="*60)
    print("STEP 1: INTERNAL MODEL CHECKS")
    print("="*60)

    ls_rad = np.radians(landslide_coords)
    rd_rad = np.radians(road_coords)
    hl_rad = np.radians(health_coords)

    ls_tree = BallTree(ls_rad, metric='haversine')
    rd_tree = BallTree(rd_rad, metric='haversine')
    hl_tree = BallTree(hl_rad, metric='haversine')

    X_pos = extract_features(ls_rad, ls_tree, rd_tree, hl_tree)
    dist_2nd, _ = ls_tree.query(ls_rad, k=2)
    X_pos[:, 2] = dist_2nd[:, 1] * EARTH_RADIUS_KM
    y_pos = np.ones(len(X_pos))

    np.random.seed(42)
    rand_lats = np.random.uniform(30.15, 30.75, size=len(X_pos) * 6)
    rand_lons = np.random.uniform(78.80, 79.35, size=len(X_pos) * 6)
    rand_rad = np.radians(np.column_stack([rand_lats, rand_lons]))

    X_candidates = extract_features(rand_rad, ls_tree, rd_tree, hl_tree)
    stable_filter = (X_candidates[:, 1] < 22.0) & (X_candidates[:, 2] > 1.8)
    X_neg = X_candidates[stable_filter][:len(X_pos)]
    y_neg = np.zeros(len(X_neg))

    X = np.vstack([X_pos, X_neg])
    y = np.concatenate([y_pos, y_neg])

    print(f"Training examples: {len(X_pos)} mapped events and {len(X_neg)} pseudo-absences")
    if min(len(X_pos), len(X_neg)) < 5:
        raise ValueError("Five-fold training requires at least five records per class.")

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)

    rf_base = RandomForestClassifier(
        n_estimators=120,
        max_depth=5,
        min_samples_leaf=4,
        max_features='sqrt',
        random_state=42
    )

    rf_base.fit(X_train, y_train)
    train_acc = accuracy_score(y_train, rf_base.predict(X_train))
    test_acc  = accuracy_score(y_test, rf_base.predict(X_test))
    test_brier = brier_score_loss(y_test, rf_base.predict_proba(X_test)[:, 1])

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(rf_base, X, y, cv=cv, scoring='roc_auc')

    print("\nRandom split with generated pseudo-absences. No independent spatial validation.")
    print(f"  Training Accuracy:   {train_acc*100:.2f}%")
    print(f"  Testing Accuracy:    {test_acc*100:.2f}%")
    print(f"  Generalization Gap:  {abs(train_acc - test_acc)*100:.2f}%")
    print(f"  5-Fold CV ROC-AUC:   {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")
    print(f"  Base forest Brier loss before calibration: {test_brier:.4f}")

    calibrated_model = CalibratedClassifierCV(rf_base, method='sigmoid', cv=cv)
    calibrated_model.fit(X, y)

    return calibrated_model, ls_tree, rd_tree, hl_tree

def classify_and_cluster_habitations(model, ls_tree, rd_tree, hl_tree, habitations_data):
    print("\n" + "="*60)
    print("STEP 2: PREDICTING CALIBRATED ZONES & SECTOR CLUSTERING")
    print("="*60)

    features_list = habitations_data.get("features", [])
    coords = []
    metadata = []

    for feat in features_list:
        pt = feat["geometry"]["coordinates"]
        lon, lat = pt[0], pt[1]
        coords.append([lat, lon])

        props = feat.get("properties", {})
        place_type = props.get("place", "hamlet")
        pop = 2800 if place_type == "town" else (450 if place_type == "village" else (95 if place_type == "hamlet" else 30))
        name = props.get("name", props.get("name:en", f"Settlement {props.get('osm_id')}"))

        metadata.append({
            "osm_id": props.get("osm_id"),
            "name": name,
            "place_type": place_type,
            "population": pop,
            "lat": lat,
            "lon": lon
        })

    coords_rad = np.radians(np.array(coords))
    X_habs = extract_features(coords_rad, ls_tree, rd_tree, hl_tree)

    calibrated_probs = model.predict_proba(X_habs)[:, 1]

    red_indices = []
    classified_records = []

    for idx, (meta, prob) in enumerate(zip(metadata, calibrated_probs)):
        prob_val = round(float(prob), 4)
        elev = float(X_habs[idx, 0])
        slope = float(X_habs[idx, 1])
        dist_slide = round(float(X_habs[idx, 2]), 2)
        dist_health = round(float(X_habs[idx, 5]), 2)

        isolation_factor = min(2.5, 1.0 + (dist_health / 15.0))
        urgency_score = round(prob_val * 70.0 + (slope / 60.0) * 15.0 + (isolation_factor - 1.0) * 15.0, 1)

        if prob_val >= 0.75 and urgency_score >= 70.0:
            zone = "RED"
            red_indices.append(idx)
        elif prob_val >= 0.35:
            zone = "YELLOW"
        else:
            zone = "GREEN"

        classified_records.append({
            "idx": idx,
            "meta": meta,
            "zone": zone,
            "prob": prob_val,
            "elev": elev,
            "slope": slope,
            "dist_slide": dist_slide,
            "dist_health": dist_health,
            "urgency": urgency_score,
            "cluster_id": -1,
            "cluster_name": "Unclustered"
        })

    print(f"\nInitial Calibrated Counts: RED={len(red_indices)}, YELLOW={sum(1 for r in classified_records if r['zone']=='YELLOW')}, GREEN={sum(1 for r in classified_records if r['zone']=='GREEN')}")

    red_coords_rad = coords_rad[red_indices]
    db = DBSCAN(eps=2.5 / EARTH_RADIUS_KM, min_samples=3, metric='haversine')
    cluster_labels = db.fit_predict(red_coords_rad) if red_indices else []

    SECTOR_NAMES = [
        "Kedarnath - Gaurikund Alpine Sector",
        "Ukhimath - Madhyamaheshwar Valley",
        "Guptkashi - Kalimath Slope Corridor",
        "Augustmuni - Mandakini Basin",
        "Rudraprayag Confluence & Town Sector",
        "Sirobagad - Alaknanda Highway Belt",
        "Chopta - Tungnath Forest Ridge",
        "Jakholi - Western Flank Corridor",
        "Pokhari - Eastern Transition Basin",
        "Tilwara - River Terrace Sector"
    ]

    cluster_stats = {}
    for red_idx_pos, c_label in enumerate(cluster_labels):
        global_idx = red_indices[red_idx_pos]
        record = classified_records[global_idx]

        if c_label == -1:
            record["cluster_id"] = -1
            record["cluster_name"] = "Isolated High-Risk Hamlet"
        else:
            record["cluster_id"] = int(c_label)
            sector_name = SECTOR_NAMES[c_label % len(SECTOR_NAMES)]
            record["cluster_name"] = f"Cluster {c_label + 1}: {sector_name}"

            if c_label not in cluster_stats:
                cluster_stats[c_label] = {
                    "cluster_id": int(c_label),
                    "cluster_name": record["cluster_name"],
                    "villages": [],
                    "total_population": 0,
                    "lats": [],
                    "lons": [],
                    "avg_urgency": []
                }

            cluster_stats[c_label]["villages"].append(record["meta"]["name"])
            cluster_stats[c_label]["total_population"] += record["meta"]["population"]
            cluster_stats[c_label]["lats"].append(record["meta"]["lat"])
            cluster_stats[c_label]["lons"].append(record["meta"]["lon"])
            cluster_stats[c_label]["avg_urgency"].append(record["urgency"])

    final_classified_features = []
    urgent_red_features = []

    for r in classified_records:
        m = r["meta"]
        feat = {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [round(m["lon"], 6), round(m["lat"], 6)]
            },
            "properties": {
                "osm_id": m["osm_id"],
                "name": m["name"],
                "place_type": m["place_type"],
                "population": m["population"],
                "elevation_m": r["elev"],
                "slope_deg": r["slope"],
                "dist_to_past_slide_km": r["dist_slide"],
                "dist_to_hospital_km": r["dist_health"],
                "hazard_probability": r["prob"],
                "risk_zone": r["zone"],
                "urgency_score": r["urgency"],
                "cluster_id": r["cluster_id"],
                "cluster_name": r["cluster_name"],
                "recommendation": "Research screening only"
            }
        }
        final_classified_features.append(feat)
        if r["zone"] == "RED":
            urgent_red_features.append(feat)

    cluster_polygons = []
    for c_id, stats in sorted(cluster_stats.items()):
        center_lat = round(float(np.mean(stats["lats"])), 5)
        center_lon = round(float(np.mean(stats["lons"])), 5)
        avg_urg = round(float(np.mean(stats["avg_urgency"])), 1)
        cluster_polygons.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [center_lon, center_lat]
            },
            "properties": {
                "cluster_id": stats["cluster_id"],
                "cluster_name": stats["cluster_name"],
                "village_count": len(stats["villages"]),
                "total_population": stats["total_population"],
                "center_lat": center_lat,
                "center_lon": center_lon,
                "avg_urgency": avg_urg,
                "radius_km": 2.5
            }
        })

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out_all_path = os.path.join(OUTPUT_DIR, "rudraprayag_classified_habitations.geojson")
    with open(out_all_path, "w", encoding="utf-8") as f:
        json.dump({
            "type": "FeatureCollection",
            "metadata": {
                "region": "Rudraprayag, Uttarakhand",
                "total_settlements": len(final_classified_features),
                "summary": {
                    "RED": len(urgent_red_features),
                    "YELLOW": sum(1 for r in classified_records if r["zone"] == "YELLOW"),
                    "GREEN": sum(1 for r in classified_records if r["zone"] == "GREEN")
                },
                "total_clusters": len(cluster_stats),
                "total_red_zone_population": sum(r["meta"]["population"] for r in classified_records if r["zone"] == "RED")
            },
            "features": final_classified_features
        }, f, indent=2)

    out_clusters_path = os.path.join(OUTPUT_DIR, "rudraprayag_red_zone_clusters.geojson")
    with open(out_clusters_path, "w", encoding="utf-8") as f:
        json.dump({
            "type": "FeatureCollection",
            "metadata": {
                "cluster_criteria": "Habitations within 2.5-km catchment radius",
                "total_clusters": len(cluster_polygons)
            },
            "features": cluster_polygons
        }, f, indent=2)

    out_urgent_path = os.path.join(OUTPUT_DIR, "rudraprayag_urgent_red_zones.geojson")
    with open(out_urgent_path, "w", encoding="utf-8") as f:
        json.dump({
            "type": "FeatureCollection",
            "features": urgent_red_features
        }, f, indent=2)

    print(f"\nSaved calibrated habitations to: {out_all_path}")
    print(f"Saved cluster centers to:        {out_clusters_path}")
    return final_classified_features


def export_pilot(features, update_demo):
    demo_path = BASE_DIR / "demo.json"
    pilot = json.loads(demo_path.read_text(encoding="utf-8"))
    screening = {}
    for name, (osm_id, osm_name) in PILOT_NODES.items():
        matches = [f for f in features if f["properties"]["osm_id"] == osm_id]
        if len(matches) != 1 or matches[0]["properties"]["name"] != osm_name:
            raise ValueError(f"Review the OSM match for {name} before updating the planner.")
        lon, lat = matches[0]["geometry"]["coordinates"]
        if haversine_distance(30.51572, 79.09180, lat, lon) > 3:
            raise ValueError(f"{name} falls outside the 3 km Ukhimath study area.")
        props = matches[0]["properties"]
        screening[name] = {
            "OSMID": osm_id, "OSMName": osm_name,
            "Score": props["hazard_probability"], "Urgency": props["urgency_score"],
            "Zone": props["risk_zone"]
        }
    if {c["Name"] for c in pilot["Clusters"]} != set(screening):
        raise ValueError("The pilot clusters differ from the two configured OSM matches.")
    pilot["Screening"] = screening
    target = demo_path if update_demo else BASE_DIR / "results" / "screened.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(pilot, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(target)
    print(f"Ukhimath planner input: {target}")

def main():
    parser = argparse.ArgumentParser(description="Train the district prototype and export Ukhimath screening.")
    parser.add_argument("--update-demo", action="store_true", help="Refresh the screening in demo.json")
    args = parser.parse_args()
    ls_coords, habs_data, rd_coords, hl_coords = load_spatial_layers()
    model, ls_tree, rd_tree, hl_tree = train_and_diagnose_model(ls_coords, rd_coords, hl_coords)
    features = classify_and_cluster_habitations(model, ls_tree, rd_tree, hl_tree, habs_data)
    export_pilot(features, args.update_demo)

if __name__ == "__main__":
    main()
