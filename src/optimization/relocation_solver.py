"""
Immediate Relocation Optimization Engine
Solves the multi-destination evacuation allocation problem under strict carrying-capacity bounds.
Prioritizes high-urgency red-zone habitations and minimizes evacuation transit distance.
"""

import os
import json
import math
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
URGENT_REDZONES_PATH = os.path.join(BASE_DIR, "data", "processed", "rudraprayag_urgent_red_zones.geojson")
SAFE_SHELTERS_PATH = os.path.join(BASE_DIR, "data", "processed", "safe_shelters_capacity.geojson")
OUTPUT_PLAN_JSON = os.path.join(BASE_DIR, "data", "processed", "relocation_allocation_plan.json")
OUTPUT_MANIFEST_CSV = os.path.join(BASE_DIR, "data", "processed", "relocation_dispatch_manifest.csv")

EARTH_RADIUS_KM = 6371.0

def haversine(lat1, lon1, lat2, lon2):
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0)**2
    return EARTH_RADIUS_KM * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))

def load_data():
    with open(URGENT_REDZONES_PATH, "r", encoding="utf-8") as f:
        redzones = json.load(f)["features"]

    with open(SAFE_SHELTERS_PATH, "r", encoding="utf-8") as f:
        shelters = json.load(f)["features"]

    return redzones, shelters

def solve_relocation_optimization(redzones, shelters):
    print("\n--- Running Immediate Relocation Optimization Solver ---")

    shelter_nodes = []
    for s in shelters:
        p = s["properties"]
        coords = s["geometry"]["coordinates"]
        shelter_nodes.append({
            "shelter_id": p["shelter_id"],
            "name": p["name"],
            "type": p["shelter_type"],
            "lat": coords[1],
            "lon": coords[0],
            "total_capacity": p["effective_carrying_capacity"],
            "remaining_capacity": p["effective_carrying_capacity"],
            "allocated_evacuees": 0,
            "assigned_villages": []
        })

    sorted_redzones = sorted(
        redzones,
        key=lambda x: (x["properties"]["urgency_score"], x["properties"]["population"]),
        reverse=True
    )

    allocation_results = []
    unassigned_habitations = []
    total_evacuated_pop = 0
    total_transit_person_km = 0.0

    for rank, village in enumerate(sorted_redzones, 1):
        v_props = village["properties"]
        v_coords = village["geometry"]["coordinates"]
        v_lon, v_lat = v_coords[0], v_coords[1]
        v_pop = v_props["population"]
        v_urgency = v_props["urgency_score"]
        v_name = v_props["name"]

        candidate_options = []
        for s in shelter_nodes:
            if s["remaining_capacity"] > 0:
                dist_km = haversine(v_lat, v_lon, s["lat"], s["lon"])
                estimated_road_dist_km = round(dist_km * 1.45, 2)
                candidate_options.append((estimated_road_dist_km, s))

        if not candidate_options:
            unassigned_habitations.append({
                "village_id": v_props["osm_id"],
                "name": v_name,
                "population": v_pop,
                "urgency_score": v_urgency,
                "reason": "District Shelter Capacity Exhausted - Requires Mobile NDMA Field Camp"
            })
            continue

        candidate_options.sort(key=lambda x: x[0])
        best_dist_km, best_shelter = candidate_options[0]

        alloc_count = min(v_pop, best_shelter["remaining_capacity"])
        best_shelter["remaining_capacity"] -= alloc_count
        best_shelter["allocated_evacuees"] += alloc_count
        best_shelter["assigned_villages"].append(v_name)

        total_evacuated_pop += alloc_count
        total_transit_person_km += (alloc_count * best_dist_km)

        allocation_results.append({
            "dispatch_priority": rank,
            "village_id": v_props["osm_id"],
            "village_name": v_name,
            "village_lat": round(v_lat, 5),
            "village_lon": round(v_lon, 5),
            "urgency_score": v_urgency,
            "hazard_probability": v_props["hazard_probability"],
            "village_population": v_pop,
            "evacuated_population": alloc_count,
            "target_shelter_id": best_shelter["shelter_id"],
            "target_shelter_name": best_shelter["name"],
            "shelter_lat": round(best_shelter["lat"], 5),
            "shelter_lon": round(best_shelter["lon"], 5),
            "transit_road_distance_km": best_dist_km,
            "estimated_transit_time_mins": round(best_dist_km / 25.0 * 60, 1),
            "shelter_utilization_pct": round((best_shelter["allocated_evacuees"] / best_shelter["total_capacity"]) * 100, 1),
            "allocation_status": "Fully Relocated" if alloc_count == v_pop else "Partially Relocated"
        })

    avg_transit_dist = round(total_transit_person_km / max(1, total_evacuated_pop), 2)
    overall_shelter_utilization = round(sum(s['allocated_evacuees'] for s in shelter_nodes) / max(1, sum(s['total_capacity'] for s in shelter_nodes)) * 100, 1)

    plan_document = {
        "metadata": {
            "title": "Immediate Relocation & Evacuation Master Plan",
            "region": "Rudraprayag District, Uttarakhand",
            "optimization_method": "Priority-Constrained Multi-Destination Allocation",
            "total_redzone_villages": len(sorted_redzones),
            "total_allocated_villages": len(allocation_results),
            "total_unallocated_villages": len(unassigned_habitations),
            "total_evacuees_sheltered": total_evacuated_pop,
            "average_transit_distance_km": avg_transit_dist,
            "overall_shelter_utilization_pct": overall_shelter_utilization
        },
        "shelter_summary": [
            {
                "shelter_id": s["shelter_id"],
                "name": s["name"],
                "total_capacity": s["total_capacity"],
                "allocated_evacuees": s["allocated_evacuees"],
                "utilization_pct": round(s["allocated_evacuees"] / max(1, s["total_capacity"]) * 100, 1),
                "villages_hosted_count": len(s["assigned_villages"])
            }
            for s in shelter_nodes
        ],
        "allocations": allocation_results,
        "capacity_deficit_advisory": unassigned_habitations[:20]
    }

    with open(OUTPUT_PLAN_JSON, "w", encoding="utf-8") as f:
        json.dump(plan_document, f, indent=2)

    df_manifest = pd.DataFrame(allocation_results)
    df_manifest.to_csv(OUTPUT_MANIFEST_CSV, index=False)

    print("\n" + "="*60)
    print("RELOCATION OPTIMIZATION RESULTS:")
    print(f"  High-Priority Red-Zone Villages Evaluated: {len(sorted_redzones)}")
    print(f"  Villages Allocated to Safe Shelters:       {len(allocation_results)}")
    print(f"  Total Displaced Persons Sheltered:         {total_evacuated_pop:,} persons")
    print(f"  Average Evacuation Road Transit Distance:  {avg_transit_dist} km")
    print(f"  Aggregate Safe Shelter Utilization:        {overall_shelter_utilization}%")
    print("="*60)

    return plan_document

def main():
    redzones, shelters = load_data()
    solve_relocation_optimization(redzones, shelters)

if __name__ == "__main__":
    main()
