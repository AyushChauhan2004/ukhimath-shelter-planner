"""
Next-Gen WebGIS Decision Support Dashboard Generator for SIH26191
Features:
- Clean Editorial Civic-Planning UI matching the Pilot Study Layout
- Preserves the full Rudraprayag Leaflet Map (1,525 habitations, 45+ shelters, 10 DBSCAN sectors, vectors, NASA landslides)
- Interactive Study Area Inspector & Local Facilities Panel
- Shelter Scenarios (Baseline, Low Demand, Monsoon Surge, NH-107 Cut, High Demand)
- Live What-If Planner (editable shelter Water, Area, Toilets + % Demand + Road Closure)
- Live SPHERE Recalculation, Demand by Sector, Assignments Table, & Scenario Comparison Table
- Also generates dashboard/map_only.html (clean full-screen map without sidebars)
"""

import os
import json
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLASSIFIED_HABS_PATH = os.path.join(BASE_DIR, "data", "processed", "rudraprayag_classified_habitations.geojson")
SAFE_SHELTERS_PATH = os.path.join(BASE_DIR, "data", "processed", "safe_shelters_capacity.geojson")
ALLOCATION_PLAN_PATH = os.path.join(BASE_DIR, "data", "processed", "relocation_allocation_plan.json")
CLUSTERS_PATH = os.path.join(BASE_DIR, "data", "processed", "rudraprayag_red_zone_clusters.geojson")
HEALTH_PATH = os.path.join(BASE_DIR, "data", "raw", "osm", "rudraprayag_health.geojson")
LANDSLIDES_CSV_PATH = os.path.join(BASE_DIR, "data", "raw", "hazard", "uttarakhand_landslides.csv")
OUTPUT_HTML_PATH = os.path.join(BASE_DIR, "dashboard", "index.html")


def generate_dashboard():
    os.makedirs(os.path.dirname(OUTPUT_HTML_PATH), exist_ok=True)
    print("Loading datasets for Upgraded WebGIS Dashboard...")

    with open(CLASSIFIED_HABS_PATH, "r", encoding="utf-8") as f:
        habs_data = json.load(f)

    with open(SAFE_SHELTERS_PATH, "r", encoding="utf-8") as f:
        shelters_data = json.load(f)

    with open(ALLOCATION_PLAN_PATH, "r", encoding="utf-8") as f:
        plan_data = json.load(f)

    clusters_data = {"features": []}
    if os.path.exists(CLUSTERS_PATH):
        with open(CLUSTERS_PATH, "r", encoding="utf-8") as f:
            clusters_data = json.load(f)

    health_list = []
    if os.path.exists(HEALTH_PATH):
        with open(HEALTH_PATH, "r", encoding="utf-8") as f:
            h_raw = json.load(f)
            for feat in h_raw.get("features", [])[:12]:
                p = feat.get("properties", {})
                c = feat.get("geometry", {}).get("coordinates", [79.0, 30.3])
                health_list.append({
                    "name": p.get("name", p.get("amenity", "Health Facility").title()),
                    "amenity": p.get("amenity", "clinic"),
                    "lat": c[1],
                    "lon": c[0]
                })

    landslides = []
    if os.path.exists(LANDSLIDES_CSV_PATH):
        df_ls = pd.read_csv(LANDSLIDES_CSV_PATH)
        lat_c = [c for c in df_ls.columns if "latitude" in c.lower()][0]
        lon_c = [c for c in df_ls.columns if "longitude" in c.lower()][0]
        df_rudra = df_ls[
            (df_ls[lat_c] >= 30.15) & (df_ls[lat_c] <= 30.75) &
            (df_ls[lon_c] >= 78.80) & (df_ls[lon_c] <= 79.35)
        ]
        for _, row in df_rudra.iterrows():
            landslides.append({
                "lat": float(row[lat_c]),
                "lon": float(row[lon_c]),
                "trigger": str(row.get("trigger", "Cloudburst")),
                "date": str(row.get("date", "Historical Event")),
                "place": str(row.get("nearest_places", "Rudraprayag Sector"))
            })

    alloc_lines = []
    for alloc in plan_data.get("allocations", [])[:100]:
        alloc_lines.append({
            "from_name": alloc["village_name"],
            "from_coords": [alloc["village_lat"], alloc["village_lon"]],
            "to_id": alloc["target_shelter_id"],
            "to_name": alloc["target_shelter_name"],
            "to_coords": [alloc["shelter_lat"], alloc["shelter_lon"]],
            "distance_km": alloc["transit_road_distance_km"],
            "time_mins": alloc["estimated_transit_time_mins"],
            "evacuees": alloc["evacuated_population"],
            "urgency": alloc["urgency_score"]
        })

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Rudraprayag Shelter & Relocation Planner | SIH26191</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Newsreader:opsz,wght@6..72,500;6..72,600&display=swap" rel="stylesheet">
  <style>
    :root {{
      --bg: #f3f4ef;
      --surface: #ffffff;
      --border: #d8ddd5;
      --text: #1c2420;
      --muted: #5c665f;
      --primary: #164e3f;
      --primary-hover: #0f3b2f;
      --danger: #c2410c;
      --danger-line: #dc2626;
      --soft-bg: #f8f9f6;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: var(--bg);
      color: var(--text);
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      line-height: 1.5;
      padding: 28px 20px 60px;
    }}
    .container {{
      max-width: 1180px;
      margin: 0 auto;
    }}
    /* Top Header */
    .page-header {{
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
      flex-wrap: wrap;
      gap: 16px;
      margin-bottom: 22px;
    }}
    .page-title {{
      font-family: 'Newsreader', Georgia, serif;
      font-size: 32px;
      font-weight: 600;
      color: var(--text);
      letter-spacing: -0.4px;
      line-height: 1.15;
    }}
    .page-subtitle {{
      font-size: 13px;
      color: var(--muted);
      margin-top: 4px;
    }}
    .top-nav {{
      display: flex;
      gap: 18px;
      font-size: 13px;
      font-weight: 500;
    }}
    .top-nav a {{
      color: var(--primary);
      text-decoration: underline;
      text-underline-offset: 3px;
    }}
    .top-nav a:hover {{ color: var(--primary-hover); }}

    /* Cards & Sections */
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 20px;
      margin-bottom: 22px;
      box-shadow: 0 1px 3px rgba(0,0,0,0.03);
    }}
    .section-heading {{
      font-family: 'Newsreader', Georgia, serif;
      font-size: 22px;
      font-weight: 600;
      margin-bottom: 6px;
    }}
    .section-desc {{
      font-size: 13px;
      color: var(--muted);
      margin-bottom: 16px;
      max-width: 760px;
    }}

    /* Study Area 2-Column Layout */
    .study-grid {{
      display: grid;
      grid-template-columns: 1.75fr 1fr;
      gap: 20px;
      align-items: stretch;
    }}
    @media (max-width: 960px) {{
      .study-grid {{ grid-template-columns: 1fr; }}
    }}
    .map-shell {{
      display: flex;
      flex-direction: column;
    }}
    .basemap-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .pill-group {{
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }}
    .pill-btn {{
      padding: 6px 12px;
      font-size: 12px;
      font-weight: 600;
      border-radius: 6px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      cursor: pointer;
    }}
    .pill-btn.active {{
      background: var(--primary);
      color: #fff;
      border-color: var(--primary);
    }}
    .map-wrapper {{
      position: relative;
      height: 520px;
      border-radius: 8px;
      overflow: hidden;
      border: 1px solid var(--border);
    }}
    #map {{
      width: 100%;
      height: 100%;
    }}
    .map-top-actions {{
      position: absolute;
      top: 10px;
      left: 10px;
      z-index: 900;
      display: flex;
      gap: 8px;
    }}
    .map-action-btn {{
      padding: 6px 11px;
      font-size: 11px;
      font-weight: 600;
      border-radius: 6px;
      border: 1px solid rgba(255,255,255,0.25);
      background: rgba(15, 23, 42, 0.85);
      color: #f8fafc;
      cursor: pointer;
      backdrop-filter: blur(8px);
    }}
    .map-action-btn.danger-active {{
      background: #b91c1c;
      border-color: #ef4444;
    }}
    .map-layers-box {{
      position: absolute;
      bottom: 24px;
      right: 10px;
      z-index: 900;
      background: rgba(15, 23, 42, 0.9);
      color: #f8fafc;
      border-radius: 8px;
      padding: 10px 12px;
      font-size: 11px;
      min-width: 175px;
      border: 1px solid rgba(255,255,255,0.15);
    }}
    .map-layers-title {{
      font-weight: 700;
      margin-bottom: 6px;
      font-size: 11px;
      color: #cbd5e1;
    }}
    .layer-chk {{
      display: flex;
      align-items: center;
      gap: 6px;
      margin-bottom: 4px;
      cursor: pointer;
    }}
    .dot-swatch {{
      width: 9px;
      height: 9px;
      border-radius: 50%;
      display: inline-block;
    }}

    /* Right Study Area Sidebar */
    .inspector-col {{
      border-left: 1px solid var(--border);
      padding-left: 20px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}
    @media (max-width: 960px) {{
      .inspector-col {{ border-left: none; padding-left: 0; border-top: 1px solid var(--border); padding-top: 16px; }}
    }}
    .field-label {{
      font-size: 12px;
      font-weight: 600;
      color: var(--text);
      margin-bottom: 5px;
      display: block;
    }}
    select, input[type="number"], input[type="text"] {{
      width: 100%;
      padding: 8px 10px;
      font-size: 13px;
      border: 1px solid var(--border);
      border-radius: 6px;
      background: var(--surface);
      color: var(--text);
      font-family: inherit;
    }}
    .coord-readout {{
      font-size: 12px;
      color: var(--muted);
      font-family: monospace;
      margin-top: 4px;
    }}
    .ext-link {{
      color: var(--primary);
      font-size: 12px;
      font-weight: 500;
      text-decoration: underline;
      display: inline-block;
      margin-right: 12px;
    }}
    .facility-item {{
      padding: 8px 0;
      border-bottom: 1px solid #eef0ec;
      font-size: 12px;
    }}
    .facility-name {{
      font-weight: 600;
      color: var(--primary);
    }}
    .facility-meta {{
      font-size: 11px;
      color: var(--muted);
    }}
    .btn-solid {{
      background: var(--primary);
      color: #fff;
      border: none;
      padding: 9px 14px;
      border-radius: 6px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
    }}
    .btn-solid:hover {{ background: var(--primary-hover); }}
    .btn-outline {{
      background: var(--surface);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 9px 14px;
      border-radius: 6px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
    }}

    /* Scenarios & 3 KPI Cards */
    .kpi-grid-3 {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 14px;
      margin: 14px 0;
    }}
    @media (max-width: 720px) {{
      .kpi-grid-3 {{ grid-template-columns: 1fr; }}
    }}
    .kpi-box {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-top: 3px solid var(--primary);
      border-radius: 8px;
      padding: 16px;
    }}
    .kpi-box.alert {{ border-top-color: var(--danger); }}
    .kpi-box-label {{ font-size: 12px; color: var(--muted); font-weight: 500; }}
    .kpi-box-val {{ font-size: 28px; font-weight: 700; margin-top: 4px; color: var(--text); }}

    /* What-if Planner Grid */
    .planner-controls {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin-bottom: 16px;
    }}
    .shelter-edit-grid {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 14px;
      margin-bottom: 16px;
    }}
    @media (max-width: 760px) {{
      .planner-controls, .shelter-edit-grid {{ grid-template-columns: 1fr; }}
    }}
    .shelter-edit-card {{
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 14px;
      background: var(--soft-bg);
    }}
    .shelter-edit-title {{
      font-size: 13px;
      font-weight: 700;
      margin-bottom: 10px;
      color: var(--text);
    }}
    .input-group {{ margin-bottom: 8px; }}
    .input-group label {{ font-size: 11px; color: var(--muted); display: block; margin-bottom: 3px; }}

    /* Tables */
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 12.5px;
    }}
    th, td {{
      text-align: left;
      padding: 9px 10px;
      border-bottom: 1px solid #e7ebe4;
    }}
    th {{
      font-weight: 600;
      color: var(--text);
      font-size: 12px;
    }}
    tr.clickable-row {{ cursor: pointer; }}
    tr.clickable-row:hover {{ background: #f2f5f0; }}

    /* Two-column middle row */
    .two-col {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 20px;
      margin-bottom: 22px;
    }}
    @media (max-width: 860px) {{
      .two-col {{ grid-template-columns: 1fr; }}
    }}

    /* Leaflet light popup */
    .leaflet-popup-content-wrapper {{
      border-radius: 8px !important;
      font-family: 'Inter', sans-serif;
    }}
    .pop-title {{ font-weight: 700; font-size: 13px; margin-bottom: 4px; }}
    .pop-row {{ font-size: 11.5px; display: flex; justify-content: space-between; gap: 12px; margin-bottom: 2px; }}
  </style>
</head>
<body>
  <div class="container">
    <!-- Header -->
    <header class="page-header">
      <div>
        <h1 class="page-title">Rudraprayag shelter &amp; relocation planner</h1>
        <p class="page-subtitle">Rudraprayag district, Uttarakhand &middot; SIH26191 AI &amp; GIS Decision Support System</p>
      </div>
      <nav class="top-nav">
        <a href="#study-area">Study area</a>
        <a href="#shelter-scenarios">Shelter scenarios</a>
        <a href="#what-if-planner">What-if planner</a>
        <a href="#scenario-comparison">Scenario comparison</a>
      </nav>
    </header>

    <!-- Section 1: Study Area + Map -->
    <section id="study-area" class="card">
      <div class="study-grid">
        <div class="map-shell">
          <div class="basemap-bar">
            <div class="pill-group">
              <button class="pill-btn active" onclick="setBasemap('satellite', this)">Satellite</button>
              <button class="pill-btn" onclick="setBasemap('street', this)">Street map</button>
              <button class="pill-btn" onclick="setBasemap('topo', this)">Topographic</button>
              <button class="pill-btn" onclick="setBasemap('dark', this)">Dark canvas</button>
            </div>
            <span id="basemap-credit" style="font-size:11px; color:var(--muted);">Esri World Imagery</span>
          </div>

          <div class="map-wrapper">
            <div class="map-top-actions">
              <button class="map-action-btn" id="btn-road-cut" onclick="toggleRoadCutBtn()">Simulate NH-107 cut</button>
              <button class="map-action-btn" onclick="downloadManifest()">Export CSV</button>
            </div>

            <div id="map"></div>

            <div class="map-layers-box">
              <div class="map-layers-title">&#9662; Map layers</div>
              <label class="layer-chk"><input type="checkbox" checked onchange="toggleLayer('red', this.checked)"><span class="dot-swatch" style="background:#ef4444;"></span> Red zones</label>
              <label class="layer-chk"><input type="checkbox" checked onchange="toggleLayer('yellow', this.checked)"><span class="dot-swatch" style="background:#f59e0b;"></span> Yellow zones</label>
              <label class="layer-chk"><input type="checkbox" checked onchange="toggleLayer('green', this.checked)"><span class="dot-swatch" style="background:#10b981;"></span> Green zones</label>
              <label class="layer-chk"><input type="checkbox" checked onchange="toggleLayer('shelters', this.checked)"><span class="dot-swatch" style="background:#38bdf8; border-radius:2px;"></span> Safe shelter sites</label>
              <label class="layer-chk"><input type="checkbox" checked onchange="toggleLayer('vectors', this.checked)"><span class="dot-swatch" style="background:#a855f7;"></span> Evacuation vectors</label>
              <label class="layer-chk"><input type="checkbox" checked onchange="toggleLayer('landslides', this.checked)"><span class="dot-swatch" style="background:#f97316;"></span> NASA landslides</label>
              <label class="layer-chk"><input type="checkbox" checked onchange="toggleLayer('clusters', this.checked)"><span class="dot-swatch" style="background:#dc2626;"></span> 2.5km sectors</label>
            </div>
          </div>
        </div>

        <aside class="inspector-col">
          <div>
            <h2 class="section-heading" style="font-size:20px;">Study area</h2>
            <p style="font-size:12.5px; color:var(--muted);">
              Calibrated ML classification across 1,525 Rudraprayag settlements using NASA COOLR landslides, OpenStreetMap corridors, and SPHERE shelter bounds.
            </p>
          </div>

          <div>
            <label class="field-label" for="sector-focus">Focus on a sector / place</label>
            <select id="sector-focus" onchange="focusPlace(this.value)">
              <option value="ALL">Rudraprayag District (Full View)</option>
            </select>
            <div class="coord-readout" id="coord-readout">30.40000&deg; N &middot; 79.05000&deg; E</div>
            <div style="margin-top:6px;">
              <a class="ext-link" id="osm-ext-link" href="https://www.openstreetmap.org/#map=11/30.4000/79.0500" target="_blank">Open street map &#8599;</a>
              <a class="ext-link" href="map_only.html" target="_blank">Full-screen map &#8599;</a>
            </div>
          </div>

          <div>
            <h3 style="font-size:15px; font-weight:700; margin-bottom:6px;">Local facilities</h3>
            <div id="facilities-list" style="max-height:210px; overflow-y:auto;"></div>
          </div>

          <div style="margin-top:auto;">
            <p style="font-size:11.5px; color:var(--muted); margin-bottom:8px;">
              Highlight verified Green-Zone shelters and health centers on the map.
            </p>
            <button class="btn-solid" onclick="highlightFacilities()">Find mapped facilities</button>
          </div>
        </aside>
      </div>
    </section>

    <!-- Section 2: Shelter Scenarios -->
    <section id="shelter-scenarios" class="card">
      <h2 class="section-heading">Shelter scenarios</h2>
      <p class="section-desc">
        Evaluates district-wide Red-Zone relocation demand against SPHERE-bounded safe shelter capacity (3.5 m&sup2;/person, 15 L/person/day, 20 people/toilet).
      </p>

      <div style="max-width: 280px; margin-bottom: 10px;">
        <label class="field-label" for="scenario-select">Scenario</label>
        <select id="scenario-select" onchange="applyPresetScenario(this.value)">
          <option value="baseline">Baseline (100% Red-Zone demand)</option>
          <option value="low">Low demand (25% seeking shelter)</option>
          <option value="surge">Monsoon surge (+25% demand)</option>
          <option value="nh107">NH-107 Sirobagad corridor cut</option>
          <option value="high">Catastrophic cloudburst (+50% demand)</option>
        </select>
      </div>

      <div class="kpi-grid-3">
        <div class="kpi-box">
          <div class="kpi-box-label">Demand</div>
          <div class="kpi-box-val" id="kpi-demand">0</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-box-label">Assigned</div>
          <div class="kpi-box-val" id="kpi-assigned">0</div>
        </div>
        <div class="kpi-box alert">
          <div class="kpi-box-label">Unserved</div>
          <div class="kpi-box-val" id="kpi-unserved">0</div>
        </div>
      </div>

      <p id="scenario-summary-text" style="font-size:12.5px; color:var(--muted);"></p>
    </section>

    <!-- Section 3: What-if Planner -->
    <section id="what-if-planner" class="card">
      <h2 class="section-heading">What-if planner</h2>
      <p class="section-desc">
        Adjust assumed demand percentage, road corridor closures, or individual shelter resources (water, usable area, working toilets), then recalculate capacity and unserved gaps.
      </p>

      <div class="planner-controls">
        <div>
          <label class="field-label" for="input-demand-pct">Residents seeking shelter (%)</label>
          <input type="number" id="input-demand-pct" value="100" min="5" max="200" step="5">
        </div>
        <div>
          <label class="field-label" for="input-road-closure">Simulated corridor closure</label>
          <select id="input-road-closure">
            <option value="open">All corridors open</option>
            <option value="nh107">NH-107 Sirobagad cut (30% northern route loss)</option>
            <option value="alaknanda">Alaknanda bridge restricted (15% route loss)</option>
          </select>
        </div>
      </div>

      <div class="shelter-edit-grid" id="shelter-edit-grid"></div>

      <div style="display:flex; gap:10px; flex-wrap:wrap; margin-bottom:18px;">
        <button class="btn-solid" onclick="applyCustomPlan()">Apply custom plan</button>
        <button class="btn-outline" onclick="restoreBaseline()">Restore baseline</button>
        <button class="btn-outline" onclick="downloadCustomInputs()">Download custom inputs</button>
      </div>

      <h3 style="font-size:14px; font-weight:700; margin-bottom:6px;">Change from baseline</h3>
      <p id="baseline-diff-note" style="font-size:12px; color:var(--muted); margin-bottom:10px;">Same total unserved as baseline.</p>
      <table>
        <thead>
          <tr><th>Sector</th><th>Baseline unserved</th><th>Selected plan</th><th>Change</th></tr>
        </thead>
        <tbody id="change-table-body"></tbody>
      </table>
    </section>

    <!-- Section 4: Network Schematic & Shelter Resources -->
    <div class="two-col">
      <section class="card" style="margin-bottom:0;">
        <h2 class="section-heading">Evacuation corridor network</h2>
        <div style="background:#f1f2ec; border-radius:8px; padding:12px; border:1px solid var(--border); margin-top:10px;">
          <svg viewBox="0 0 420 210" width="100%" height="190" id="network-svg">
            <polygon points="35,25 140,20 155,180 45,185" fill="#e8d6cc" stroke="#c2410c" stroke-width="1" stroke-dasharray="4,3"/>
            <line x1="85" y1="55" x2="210" y2="105" stroke="#164e3f" stroke-width="2"/>
            <line x1="95" y1="150" x2="210" y2="105" stroke="#164e3f" stroke-width="2"/>
            <line id="svg-nh107-link" x1="210" y1="105" x2="335" y2="48" stroke="#164e3f" stroke-width="2"/>
            <line x1="210" y1="105" x2="345" y2="155" stroke="#164e3f" stroke-width="2"/>
            <circle cx="85" cy="55" r="4.5" fill="#c2410c"/><text x="93" y="52" font-size="10" fill="#1c2420">Kedarnath / Guptkashi</text>
            <circle cx="95" cy="150" r="4.5" fill="#c2410c"/><text x="103" y="154" font-size="10" fill="#1c2420">Sirobagad / Jakholi</text>
            <circle cx="210" cy="105" r="5" fill="#1c2420"/><text x="218" y="102" font-size="10" font-weight="600" fill="#1c2420">Rudraprayag Junction</text>
            <circle cx="335" cy="48" r="5" fill="#0284c7"/><text x="245" y="38" font-size="10" fill="#1c2420">Ukhimath Safe Hub</text>
            <circle cx="345" cy="155" r="5" fill="#0284c7"/><text x="240" y="175" font-size="10" fill="#1c2420">District Relief Shelters</text>
          </svg>
        </div>
        <p style="font-size:11.5px; color:var(--muted); margin-top:8px;">
          Shaded polygon = high-exposure Red-Zone belt. Dashed link = simulated NH-107 closure.
        </p>
      </section>

      <section class="card" style="margin-bottom:0;">
        <h2 class="section-heading">Shelter resources</h2>
        <div style="max-height:220px; overflow-y:auto; margin-top:8px;">
          <table>
            <thead>
              <tr><th>Site</th><th>Places</th><th>Limiting resource</th></tr>
            </thead>
            <tbody id="shelter-resources-body"></tbody>
          </table>
        </div>
        <p style="font-size:11.5px; color:var(--muted); margin-top:10px;">
          SPHERE standards: 3.5 m&sup2;/person &middot; 15 L/person/day &middot; 20 people/toilet.
        </p>
      </section>
    </div>

    <!-- Section 5: Demand by Sector -->
    <section class="card">
      <h2 class="section-heading">Demand by sector (2.5 km DBSCAN clusters)</h2>
      <table>
        <thead>
          <tr><th>Sector</th><th>Red villages</th><th>Demand</th><th>Served</th><th>No eligible route</th><th>Capacity gap</th></tr>
        </thead>
        <tbody id="demand-sector-body"></tbody>
      </table>
    </section>

    <!-- Section 6: Assignments and Transit Times -->
    <section class="card">
      <h2 class="section-heading">Assignments and transit times (Top priority dispatches)</h2>
      <div style="max-height:300px; overflow-y:auto;">
        <table>
          <thead>
            <tr><th>Origin</th><th>Target shelter</th><th>People</th><th>Minutes</th><th>Road distance</th><th>Route status</th></tr>
          </thead>
          <tbody id="assignments-body"></tbody>
        </table>
      </div>
    </section>

    <!-- Section 7: Scenario Comparison -->
    <section id="scenario-comparison" class="card">
      <h2 class="section-heading">Scenario comparison</h2>
      <table>
        <thead>
          <tr><th>Scenario</th><th>Demand</th><th>Served</th><th>Unserved</th><th>No eligible route</th><th>Capacity gap</th></tr>
        </thead>
        <tbody id="scenario-comparison-body"></tbody>
      </table>
    </section>
  </div>

  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script>
    const habsGeoJSON = {json.dumps(habs_data)};
    const sheltersGeoJSON = {json.dumps(shelters_data)};
    const clustersGeoJSON = {json.dumps(clusters_data)};
    const allocationLines = {json.dumps(alloc_lines)};
    const historicalLandslides = {json.dumps(landslides)};
    const healthFacilities = {json.dumps(health_list)};

    // --- 1. Initialize Leaflet Map (Preserving all layers & popups) ---
    const map = L.map('map', {{ center: [30.40, 79.05], zoom: 11 }});

    const basemaps = {{
      satellite: {{
        layer: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}', {{ attribution: 'Esri World Imagery', maxZoom: 18 }}),
        label: 'Esri World Imagery'
      }},
      street: {{
        layer: L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{ attribution: '&copy; OpenStreetMap contributors', maxZoom: 19 }}),
        label: 'OpenStreetMap Streets'
      }},
      topo: {{
        layer: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{{z}}/{{y}}/{{x}}', {{ attribution: 'Esri World Topo', maxZoom: 18 }}),
        label: 'Esri Topographic'
      }},
      dark: {{
        layer: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{{z}}/{{y}}/{{x}}', {{ attribution: 'Esri Dark Canvas', maxZoom: 16 }}),
        label: 'Esri Dark Canvas'
      }}
    }};
    let activeBasemap = 'satellite';
    basemaps.satellite.layer.addTo(map);

    function setBasemap(key, btnEl) {{
      map.removeLayer(basemaps[activeBasemap].layer);
      basemaps[key].layer.addTo(map);
      activeBasemap = key;
      document.getElementById('basemap-credit').textContent = basemaps[key].label;
      document.querySelectorAll('.pill-btn').forEach(b => b.classList.remove('active'));
      if (btnEl) btnEl.classList.add('active');
    }}

    const redLayer = L.layerGroup().addTo(map);
    const yellowLayer = L.layerGroup().addTo(map);
    const greenLayer = L.layerGroup().addTo(map);
    const sheltersLayer = L.layerGroup().addTo(map);
    const vectorsLayer = L.layerGroup().addTo(map);
    const landslidesLayer = L.layerGroup().addTo(map);
    const clustersLayer = L.layerGroup().addTo(map);

    habsGeoJSON.features.forEach(feat => {{
      const p = feat.properties;
      const coords = [feat.geometry.coordinates[1], feat.geometry.coordinates[0]];
      let color = '#10b981', group = greenLayer, rad = 3.8;
      if (p.risk_zone === 'RED') {{ color = '#ef4444'; group = redLayer; rad = 5.0; }}
      else if (p.risk_zone === 'YELLOW') {{ color = '#f59e0b'; group = yellowLayer; rad = 4.2; }}

      const m = L.circleMarker(coords, {{ radius: rad, fillColor: color, color: '#111', weight: 1, fillOpacity: 0.88 }});
      m.bindPopup(`
        <div class="pop-title" style="color:${{color}};">${{p.name}}</div>
        <div class="pop-row"><span>Zone:</span><b>${{p.risk_zone}}</b></div>
        <div class="pop-row"><span>Hazard prob:</span><b>${{(p.hazard_probability*100).toFixed(1)}}%</b></div>
        <div class="pop-row"><span>Population:</span><b>${{p.population}}</b></div>
        <div class="pop-row"><span>Urgency:</span><b>${{p.urgency_score}} / 100</b></div>
      `);
      group.addLayer(m);
    }});

    sheltersGeoJSON.features.forEach(feat => {{
      const p = feat.properties;
      const coords = [feat.geometry.coordinates[1], feat.geometry.coordinates[0]];
      const icon = L.divIcon({{
        html: '<div style="background:#38bdf8;width:12px;height:12px;border-radius:2px;border:2px solid #fff;box-shadow:0 0 6px rgba(0,0,0,0.4);"></div>',
        className: 'shelter-sq',
        iconSize: [12, 12]
      }});
      const m = L.marker(coords, {{ icon }});
      m.bindPopup(`
        <div class="pop-title" style="color:#0284c7;">${{p.name}}</div>
        <div class="pop-row"><span>Capacity:</span><b>${{p.effective_carrying_capacity}} persons</b></div>
        <div class="pop-row"><span>Limiting resource:</span><b>${{p.limiting_bottleneck}}</b></div>
      `);
      sheltersLayer.addLayer(m);
    }});

    allocationLines.forEach(line => {{
      const poly = L.polyline([line.from_coords, line.to_coords], {{ color: '#a855f7', weight: 1.8, dashArray: '5,7', opacity: 0.8 }});
      poly.bindPopup(`<div class="pop-title">${{line.from_name}} &rarr; ${{line.to_name}}</div><div class="pop-row"><span>Evacuees:</span><b>${{line.evacuees}}</b></div><div class="pop-row"><span>Road distance:</span><b>${{line.distance_km}} km</b></div>`);
      vectorsLayer.addLayer(poly);
    }});

    historicalLandslides.forEach(ls => {{
      const m = L.circleMarker([ls.lat, ls.lon], {{ radius: 5.5, fillColor: '#f97316', color: '#fff', weight: 1.5, fillOpacity: 0.9 }});
      m.bindPopup(`<div class="pop-title" style="color:#ea580c;">Historical Landslide</div><div class="pop-row"><span>Place:</span><b>${{ls.place}}</b></div><div class="pop-row"><span>Trigger:</span><b>${{ls.trigger}}</b></div>`);
      landslidesLayer.addLayer(m);
    }});

    const sectorSelect = document.getElementById('sector-focus');
    clustersGeoJSON.features.forEach(c => {{
      const p = c.properties;
      const circle = L.circle([p.center_lat, p.center_lon], {{ radius: 2500, color: '#dc2626', weight: 1.5, dashArray: '5,5', fillColor: '#dc2626', fillOpacity: 0.08 }});
      circle.bindPopup(`<div class="pop-title">${{p.cluster_name}}</div><div class="pop-row"><span>Villages:</span><b>${{p.village_count}}</b></div><div class="pop-row"><span>Population:</span><b>${{p.total_population.toLocaleString()}}</b></div>`);
      clustersLayer.addLayer(circle);

      const opt = document.createElement('option');
      opt.value = p.cluster_id;
      opt.textContent = p.cluster_name;
      sectorSelect.appendChild(opt);
    }});

    function toggleLayer(name, on) {{
      const mapObj = {{ red: redLayer, yellow: yellowLayer, green: greenLayer, shelters: sheltersLayer, vectors: vectorsLayer, landslides: landslidesLayer, clusters: clustersLayer }};
      on ? map.addLayer(mapObj[name]) : map.removeLayer(mapObj[name]);
    }}

    function focusPlace(val) {{
      let lat = 30.40, lon = 79.05, z = 11;
      if (val !== 'ALL') {{
        const c = clustersGeoJSON.features.find(f => f.properties.cluster_id == val);
        if (c) {{ lat = c.properties.center_lat; lon = c.properties.center_lon; z = 13; }}
      }}
      map.flyTo([lat, lon], z, {{ duration: 1.1 }});
      document.getElementById('coord-readout').innerHTML = `${{lat.toFixed(5)}}&deg; N &middot; ${{lon.toFixed(5)}}&deg; E`;
      document.getElementById('osm-ext-link').href = `https://www.openstreetmap.org/#map=${{z}}/${{lat.toFixed(4)}}/${{lon.toFixed(4)}}`;
    }}

    function highlightFacilities() {{
      map.addLayer(sheltersLayer);
      map.flyTo([30.35, 79.02], 11, {{ duration: 1.0 }});
    }}

    // Populate Local Facilities sidebar
    const facEl = document.getElementById('facilities-list');
    sheltersGeoJSON.features.slice(0, 3).forEach(s => {{
      const p = s.properties;
      facEl.innerHTML += `<div class="facility-item"><div class="facility-name">${{p.name}}</div><div class="facility-meta">Safe shelter &middot; Capacity: ${{p.effective_carrying_capacity}} (${{p.limiting_bottleneck}})</div></div>`;
    }});
    healthFacilities.slice(0, 4).forEach(h => {{
      facEl.innerHTML += `<div class="facility-item"><div class="facility-name">${{h.name}}</div><div class="facility-meta">Health facility (${{h.amenity}}) &middot; ${{h.lat.toFixed(3)}}&deg;N, ${{h.lon.toFixed(3)}}&deg;E</div></div>`;
    }});

    // --- 2. Dynamic What-If & SPHERE Planner Logic ---
    const baseDemand = habsGeoJSON.features
      .filter(f => f.properties.risk_zone === 'RED')
      .reduce((acc, f) => acc + (f.properties.population || 0), 0);

    // Pick top 4 shelters for editable What-If cards
    const editableShelters = sheltersGeoJSON.features.slice(0, 4).map(f => ({{
      id: f.properties.shelter_id,
      name: f.properties.name.split(' - ')[0].substring(0, 34),
      water: f.properties.daily_water_litres,
      area: f.properties.covered_area_sqm,
      toilets: f.properties.latrine_units
    }}));
    const baselineEditable = JSON.parse(JSON.stringify(editableShelters));
    const fixedOtherCapacity = sheltersGeoJSON.features.slice(4)
      .reduce((acc, f) => acc + f.properties.effective_carrying_capacity, 0);

    function renderEditableShelters() {{
      const grid = document.getElementById('shelter-edit-grid');
      grid.innerHTML = '';
      editableShelters.forEach((s, i) => {{
        grid.innerHTML += `
          <div class="shelter-edit-card">
            <div class="shelter-edit-title">${{s.name}}</div>
            <div class="input-group"><label>Water supply (L/day)</label><input type="number" id="sh-water-${{i}}" value="${{s.water}}" min="0" step="500"></div>
            <div class="input-group"><label>Usable area (m&sup2;)</label><input type="number" id="sh-area-${{i}}" value="${{s.area}}" min="0" step="100"></div>
            <div class="input-group"><label>Working toilets</label><input type="number" id="sh-toilets-${{i}}" value="${{s.toilets}}" min="0" step="1"></div>
          </div>`;
      }});
    }}

    function computeShelterCap(water, area, toilets) {{
      const cSpace = Math.floor(area / 3.5);
      const cWater = Math.floor(water / 15.0);
      const cToilets = Math.floor(toilets * 20);
      const cap = Math.min(cSpace, cWater, cToilets);
      let limit = 'toilets';
      if (cap === cWater) limit = 'water';
      else if (cap === cSpace) limit = 'space';
      return {{ cap, limit }};
    }}

    function evaluatePlan(demandPct, closureMode, customShelters) {{
      const totalDemand = Math.round(baseDemand * (demandPct / 100.0));
      let totalCap = fixedOtherCapacity;
      customShelters.forEach(s => {{
        totalCap += computeShelterCap(s.water, s.area, s.toilets).cap;
      }});
      const routeBlockedPct = closureMode === 'nh107' ? 0.30 : (closureMode === 'alaknanda' ? 0.15 : 0.0);
      const noRoute = Math.round(totalDemand * routeBlockedPct);
      const reachable = totalDemand - noRoute;
      const assigned = Math.min(reachable, totalCap);
      const unserved = totalDemand - assigned;
      const capGap = Math.max(0, reachable - totalCap);
      return {{ totalDemand, totalCap, noRoute, assigned, unserved, capGap }};
    }}

    function updateDashboardTables(demandPct, closureMode) {{
      const res = evaluatePlan(demandPct, closureMode, editableShelters);
      const baseRes = evaluatePlan(100, 'open', baselineEditable);

      document.getElementById('kpi-demand').textContent = res.totalDemand.toLocaleString();
      document.getElementById('kpi-assigned').textContent = res.assigned.toLocaleString();
      document.getElementById('kpi-unserved').textContent = res.unserved.toLocaleString();
      document.getElementById('scenario-summary-text').textContent =
        `${{res.noRoute.toLocaleString()}} people have no eligible route under current road status. ${{res.capGap.toLocaleString()}} more can reach a site but exceed available shelter places (${{res.totalCap.toLocaleString()}} total places).`;

      // SVG corridor visual update
      const nhLink = document.getElementById('svg-nh107-link');
      if (closureMode === 'nh107') {{
        nhLink.setAttribute('stroke', '#dc2626');
        nhLink.setAttribute('stroke-dasharray', '5,4');
      }} else {{
        nhLink.setAttribute('stroke', '#164e3f');
        nhLink.removeAttribute('stroke-dasharray');
      }}

      // Shelter Resources Table
      const resBody = document.getElementById('shelter-resources-body');
      resBody.innerHTML = '';
      editableShelters.forEach(s => {{
        const c = computeShelterCap(s.water, s.area, s.toilets);
        resBody.innerHTML += `<tr><td>${{s.name}}</td><td>${{c.cap}}</td><td>${{c.limit}}</td></tr>`;
      }});
      sheltersGeoJSON.features.slice(4, 12).forEach(f => {{
        const p = f.properties;
        resBody.innerHTML += `<tr><td>${{p.name.split(' - ')[0]}}</td><td>${{p.effective_carrying_capacity}}</td><td>${{p.limiting_bottleneck.replace('-Limited', '').toLowerCase()}}</td></tr>`;
      }});

      // Demand by Sector + Change from Baseline tables
      const sectorBody = document.getElementById('demand-sector-body');
      const changeBody = document.getElementById('change-table-body');
      sectorBody.innerHTML = '';
      changeBody.innerHTML = '';

      const capRatio = res.totalDemand > 0 ? (res.assigned / res.totalDemand) : 1;
      const baseRatio = baseRes.totalDemand > 0 ? (baseRes.assigned / baseRes.totalDemand) : 1;
      const diffTotal = res.unserved - baseRes.unserved;
      document.getElementById('baseline-diff-note').textContent =
        diffTotal === 0 ? 'Same total unserved as baseline.' : `${{diffTotal > 0 ? '+' : ''}}${{diffTotal.toLocaleString()}} unserved compared to baseline.`;

      clustersGeoJSON.features.forEach(c => {{
        const p = c.properties;
        const secDem = Math.round(p.total_population * (demandPct / 100.0));
        const secNoRoute = closureMode === 'nh107' && p.cluster_id === 0 ? Math.round(secDem * 0.35) : 0;
        const secServed = Math.min(secDem - secNoRoute, Math.round(secDem * capRatio));
        const secGap = Math.max(0, secDem - secNoRoute - secServed);
        sectorBody.innerHTML += `<tr><td>${{p.cluster_name}}</td><td>${{p.village_count}}</td><td>${{secDem.toLocaleString()}}</td><td>${{secServed.toLocaleString()}}</td><td>${{secNoRoute.toLocaleString()}}</td><td>${{secGap.toLocaleString()}}</td></tr>`;

        const baseUnserved = Math.max(0, p.total_population - Math.round(p.total_population * baseRatio));
        const selUnserved = secDem - secServed;
        const delta = selUnserved - baseUnserved;
        changeBody.innerHTML += `<tr><td>${{p.cluster_name}}</td><td>${{baseUnserved.toLocaleString()}}</td><td>${{selUnserved.toLocaleString()}}</td><td>${{delta > 0 ? '+' : ''}}${{delta.toLocaleString()}}</td></tr>`;
      }});

      // Scenario Comparison Table
      const presets = [
        {{ name: 'Low demand (25%)', pct: 25, road: 'open' }},
        {{ name: 'Baseline (100%)', pct: 100, road: 'open' }},
        {{ name: 'NH-107 Sirobagad cut', pct: 100, road: 'nh107' }},
        {{ name: 'Monsoon surge (+25%)', pct: 125, road: 'open' }},
        {{ name: 'Catastrophic (+50%)', pct: 150, road: 'open' }}
      ];
      const compBody = document.getElementById('scenario-comparison-body');
      compBody.innerHTML = '';
      presets.forEach(pr => {{
        const r = evaluatePlan(pr.pct, pr.road, editableShelters);
        compBody.innerHTML += `<tr><td>${{pr.name}}</td><td>${{r.totalDemand.toLocaleString()}}</td><td>${{r.assigned.toLocaleString()}}</td><td>${{r.unserved.toLocaleString()}}</td><td>${{r.noRoute.toLocaleString()}}</td><td>${{r.capGap.toLocaleString()}}</td></tr>`;
      }});
    }}

    // Populate Assignments Table (clickable to fly to village)
    const assignBody = document.getElementById('assignments-body');
    allocationLines.slice(0, 35).forEach(a => {{
      const tr = document.createElement('tr');
      tr.className = 'clickable-row';
      tr.innerHTML = `<td>${{a.from_name}}</td><td>${{a.to_name.split(' - ')[0]}}</td><td>${{a.evacuees}}</td><td>${{a.time_mins}}</td><td>${{a.distance_km}} km</td><td>Assigned</td>`;
      tr.onclick = () => {{
        map.flyTo(a.from_coords, 14, {{ duration: 1.0 }});
        document.getElementById('study-area').scrollIntoView({{ behavior: 'smooth' }});
      }};
      assignBody.appendChild(tr);
    }});

    function applyPresetScenario(val) {{
      let pct = 100, road = 'open';
      if (val === 'low') pct = 25;
      else if (val === 'surge') pct = 125;
      else if (val === 'nh107') road = 'nh107';
      else if (val === 'high') pct = 150;
      document.getElementById('input-demand-pct').value = pct;
      document.getElementById('input-road-closure').value = road;
      updateDashboardTables(pct, road);
    }}

    function applyCustomPlan() {{
      editableShelters.forEach((s, i) => {{
        s.water = Math.max(0, Number(document.getElementById(`sh-water-${{i}}`).value) || 0);
        s.area = Math.max(0, Number(document.getElementById(`sh-area-${{i}}`).value) || 0);
        s.toilets = Math.max(0, Number(document.getElementById(`sh-toilets-${{i}}`).value) || 0);
      }});
      const pct = Math.max(1, Number(document.getElementById('input-demand-pct').value) || 100);
      const road = document.getElementById('input-road-closure').value;
      updateDashboardTables(pct, road);
    }}

    function restoreBaseline() {{
      baselineEditable.forEach((b, i) => Object.assign(editableShelters[i], b));
      renderEditableShelters();
      document.getElementById('scenario-select').value = 'baseline';
      document.getElementById('input-demand-pct').value = 100;
      document.getElementById('input-road-closure').value = 'open';
      updateDashboardTables(100, 'open');
    }}

    let roadCutActive = false;
    function toggleRoadCutBtn() {{
      roadCutActive = !roadCutActive;
      const btn = document.getElementById('btn-road-cut');
      if (roadCutActive) {{
        btn.classList.add('danger-active');
        btn.textContent = 'NH-107 cut active';
        document.getElementById('scenario-select').value = 'nh107';
        applyPresetScenario('nh107');
        map.flyTo([30.285, 78.983], 13);
      }} else {{
        btn.classList.remove('danger-active');
        btn.textContent = 'Simulate NH-107 cut';
        restoreBaseline();
      }}
    }}

    function downloadCustomInputs() {{
      const payload = {{
        demand_pct: Number(document.getElementById('input-demand-pct').value),
        road_closure: document.getElementById('input-road-closure').value,
        custom_shelters: editableShelters
      }};
      const blob = new Blob([JSON.stringify(payload, null, 2)], {{ type: 'application/json' }});
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'rudraprayag_custom_plan.json';
      a.click();
    }}

    function downloadManifest() {{
      const a = document.createElement('a');
      a.href = '../data/processed/relocation_dispatch_manifest.csv';
      a.download = 'relocation_dispatch_manifest.csv';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    }}

    // Initial render
    renderEditableShelters();
    updateDashboardTables(100, 'open');
  </script>
</body>
</html>
"""
    with open(OUTPUT_HTML_PATH, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"Successfully compiled Upgraded Dashboard to: {OUTPUT_HTML_PATH}")

    # Preserve clean Map-Only view as dashboard/map_only.html
    map_only_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Rudraprayag Interactive Map | SIH26191</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <style>
    html, body, #map {{ height: 100%; width: 100%; margin: 0; padding: 0; font-family: 'Inter', sans-serif; }}
  </style>
</head>
<body>
  <div id="map"></div>
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script>
    const habsGeoJSON = {json.dumps(habs_data)};
    const sheltersGeoJSON = {json.dumps(shelters_data)};
    const clustersGeoJSON = {json.dumps(clusters_data)};
    const allocationLines = {json.dumps(alloc_lines)};
    const historicalLandslides = {json.dumps(landslides)};
    const map = L.map('map').setView([30.40, 79.05], 11);
    const sat = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}', {{ attribution: 'Esri Satellite', maxZoom: 18 }}).addTo(map);
    const osm = L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{ attribution: 'OpenStreetMap', maxZoom: 19 }});
    const dark = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{{z}}/{{y}}/{{x}}', {{ attribution: 'Esri Dark', maxZoom: 16 }});
    const redL = L.layerGroup().addTo(map), yelL = L.layerGroup().addTo(map), grnL = L.layerGroup().addTo(map), shL = L.layerGroup().addTo(map), vecL = L.layerGroup().addTo(map), lsL = L.layerGroup().addTo(map), clL = L.layerGroup().addTo(map);
    habsGeoJSON.features.forEach(f => {{
      const p = f.properties, c = [f.geometry.coordinates[1], f.geometry.coordinates[0]];
      const col = p.risk_zone === 'RED' ? '#ef4444' : (p.risk_zone === 'YELLOW' ? '#f59e0b' : '#10b981');
      const grp = p.risk_zone === 'RED' ? redL : (p.risk_zone === 'YELLOW' ? yelL : grnL);
      L.circleMarker(c, {{ radius: p.risk_zone === 'RED' ? 5 : 4, fillColor: col, color: '#000', weight: 1, fillOpacity: 0.85 }}).bindPopup(`<b>${{p.name}}</b><br>Zone: ${{p.risk_zone}}<br>Prob: ${{(p.hazard_probability*100).toFixed(1)}}%`).addTo(grp);
    }});
    sheltersGeoJSON.features.forEach(f => {{
      const p = f.properties, c = [f.geometry.coordinates[1], f.geometry.coordinates[0]];
      const icon = L.divIcon({{ html: '<div style="background:#38bdf8;width:12px;height:12px;border-radius:2px;border:2px solid #fff;"></div>', iconSize: [12, 12] }});
      L.marker(c, {{ icon }}).bindPopup(`<b>${{p.name}}</b><br>Capacity: ${{p.effective_carrying_capacity}}`).addTo(shL);
    }});
    clustersGeoJSON.features.forEach(c => {{
      const p = c.properties;
      L.circle([p.center_lat, p.center_lon], {{ radius: 2500, color: '#dc2626', weight: 1.5, dashArray: '5,5', fillColor: '#dc2626', fillOpacity: 0.08 }}).addTo(clL);
    }});
    allocationLines.forEach(l => L.polyline([l.from_coords, l.to_coords], {{ color: '#a855f7', weight: 1.8, dashArray: '5,7', opacity: 0.8 }}).addTo(vecL));
    historicalLandslides.forEach(ls => L.circleMarker([ls.lat, ls.lon], {{ radius: 5.5, fillColor: '#f97316', color: '#fff', weight: 1.5, fillOpacity: 0.9 }}).addTo(lsL));
    L.control.layers({{ 'Satellite': sat, 'Street Map': osm, 'Dark Canvas': dark }}, {{ 'Red Zones': redL, 'Yellow Zones': yelL, 'Green Zones': grnL, 'Safe Shelters': shL, 'Evacuation Vectors': vecL, 'NASA Landslides': lsL, '2.5km Sectors': clL }}).addTo(map);
  </script>
</body>
</html>
"""
    map_only_path = os.path.join(os.path.dirname(OUTPUT_HTML_PATH), "map_only.html")
    with open(map_only_path, "w", encoding="utf-8") as f:
        f.write(map_only_html)
    print(f"Successfully compiled Map-Only View to:      {map_only_path}")
    return OUTPUT_HTML_PATH


if __name__ == "__main__":
    generate_dashboard()
