"""
Automated Data Ingestion: Rudraprayag District, Uttarakhand
Fetches settlements, shelters, health centers, and roads from OpenStreetMap via Overpass API.
"""

import os
import json
import time
import urllib.request
import urllib.error

BBOX = {
    "south": 30.15,
    "west": 78.80,
    "north": 30.75,
    "east": 79.35
}

OVERPASS_SERVERS = [
    "https://overpass-api.de/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter"
]

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "raw", "osm")

def execute_overpass_query(query: str, retries: int = 3):
    encoded_data = query.encode("utf-8")
    headers = {
        "User-Agent": "DisasterRelocationPlanner/1.0 (Hackathon SIH26191; Academic Research)",
        "Content-Type": "application/x-www-form-urlencoded"
    }

    for server in OVERPASS_SERVERS:
        for attempt in range(1, retries + 1):
            try:
                print(f"Connecting to {server} (Attempt {attempt})...")
                req = urllib.request.Request(server, data=encoded_data, headers=headers)
                with urllib.request.urlopen(req, timeout=45) as response:
                    res_text = response.read().decode("utf-8")
                    return json.loads(res_text)
            except urllib.error.HTTPError as e:
                print(f"  HTTP error {e.code}: {e.reason}")
                time.sleep(2)
            except Exception as ex:
                print(f"  Connection error: {ex}")
                time.sleep(2)
    raise RuntimeError("All Overpass servers failed or timed out.")

def osm_to_geojson_points(osm_json: dict) -> dict:
    features = []
    for elem in osm_json.get("elements", []):
        lat = elem.get("lat") or (elem.get("center", {}).get("lat"))
        lon = elem.get("lon") or (elem.get("center", {}).get("lon"))
        if lat is None or lon is None:
            continue

        props = elem.get("tags", {})
        props["osm_id"] = elem.get("id")
        props["osm_type"] = elem.get("type")

        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [round(lon, 6), round(lat, 6)]
            },
            "properties": props
        })

    return {
        "type": "FeatureCollection",
        "metadata": {
            "count": len(features),
            "region": "Rudraprayag, Uttarakhand",
            "bbox": BBOX
        },
        "features": features
    }

def fetch_habitations():
    print("\n--- 1. Fetching Habitations (Villages, Hamlets, Towns) ---")
    query = f"""
    [out:json][timeout:35];
    (
      node["place"~"village|hamlet|town|isolated_dwelling"]({BBOX['south']},{BBOX['west']},{BBOX['north']},{BBOX['east']});
    );
    out body;
    """
    res = execute_overpass_query(query)
    geojson = osm_to_geojson_points(res)
    filepath = os.path.join(OUTPUT_DIR, "rudraprayag_habitations.geojson")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(geojson, f, indent=2)
    print(f"Saved {len(geojson['features'])} habitations to {filepath}")
    return geojson

def fetch_shelters():
    print("\n--- 2. Fetching Candidate Safe Shelters (Schools, Colleges, Community Centers) ---")
    query = f"""
    [out:json][timeout:35];
    (
      node["amenity"~"school|college|community_centre"]({BBOX['south']},{BBOX['west']},{BBOX['north']},{BBOX['east']});
      way["amenity"~"school|college|community_centre"]({BBOX['south']},{BBOX['west']},{BBOX['north']},{BBOX['east']});
    );
    out center body;
    """
    res = execute_overpass_query(query)
    geojson = osm_to_geojson_points(res)
    filepath = os.path.join(OUTPUT_DIR, "rudraprayag_shelters.geojson")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(geojson, f, indent=2)
    print(f"Saved {len(geojson['features'])} candidate shelters to {filepath}")
    return geojson

def fetch_health_centers():
    print("\n--- 3. Fetching Health Infrastructure (Hospitals, Clinics, PHCs) ---")
    query = f"""
    [out:json][timeout:35];
    (
      node["amenity"~"hospital|clinic|pharmacy"]({BBOX['south']},{BBOX['west']},{BBOX['north']},{BBOX['east']});
      way["amenity"~"hospital|clinic"]({BBOX['south']},{BBOX['west']},{BBOX['north']},{BBOX['east']});
    );
    out center body;
    """
    res = execute_overpass_query(query)
    geojson = osm_to_geojson_points(res)
    filepath = os.path.join(OUTPUT_DIR, "rudraprayag_health.geojson")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(geojson, f, indent=2)
    print(f"Saved {len(geojson['features'])} health facilities to {filepath}")
    return geojson

def fetch_roads():
    print("\n--- 4. Fetching Primary & Secondary Road Corridors ---")
    query = f"""
    [out:json][timeout:45];
    (
      way["highway"~"trunk|primary|secondary|tertiary"]({BBOX['south']},{BBOX['west']},{BBOX['north']},{BBOX['east']});
    );
    out geom body;
    """
    res = execute_overpass_query(query)
    features = []
    for elem in res.get("elements", []):
        geometry = elem.get("geometry")
        if not geometry:
            continue
        coords = [[round(pt["lon"], 6), round(pt["lat"], 6)] for pt in geometry]
        props = elem.get("tags", {})
        props["osm_id"] = elem.get("id")
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "LineString",
                "coordinates": coords
            },
            "properties": props
        })

    geojson = {
        "type": "FeatureCollection",
        "metadata": {
            "count": len(features),
            "region": "Rudraprayag, Uttarakhand",
            "bbox": BBOX
        },
        "features": features
    }

    filepath = os.path.join(OUTPUT_DIR, "rudraprayag_roads.geojson")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(geojson, f, indent=2)
    print(f"Saved {len(features)} road segments (including NH-107 and NH-7) to {filepath}")
    return geojson

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"Target Directory: {OUTPUT_DIR}")
    print(f"Pilot Bounding Box: {BBOX}")

    habs = fetch_habitations()
    shelters = fetch_shelters()
    health = fetch_health_centers()
    roads = fetch_roads()

    print("\n" + "="*50)
    print("DATA INGESTION SUMMARY: RUDRAPRAYAG, UTTARAKHAND")
    print(f"- Habitations (Villages/Hamlets): {len(habs['features'])}")
    print(f"- Candidate Safe Shelters:       {len(shelters['features'])}")
    print(f"- Hospitals & Health Centers:    {len(health['features'])}")
    print(f"- Key Highway/Road Segments:     {len(roads['features'])}")
    print("="*50)

if __name__ == "__main__":
    main()
