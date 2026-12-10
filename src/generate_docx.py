"""
Generates a formatted Word (.docx) technical documentation file for SIH26191
covering methodology, decision basis, system architecture, and all mathematical formulas used.
"""

import os
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DOCX = os.path.join(BASE_DIR, "SIH26191_Technical_Documentation.docx")


def add_heading_styled(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A) if level == 1 else RGBColor(0x0F, 0x17, 0x2A)
    return h


def add_formula_block(doc, title, formula_lines):
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(2)
    r_title = p_title.add_run(title)
    r_title.bold = True
    r_title.font.size = Pt(10.5)
    r_title.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    for line in formula_lines:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(line)
        run.font.name = "Consolas"
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(0x0F, 0x76, 0x6E)


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    hdr_cells = table.rows[0].cells
    for i, h_text in enumerate(headers):
        hdr_cells[i].text = h_text
        for p in hdr_cells[i].paragraphs:
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(10)

    for r_idx, row_data in enumerate(rows, start=1):
        row_cells = table.rows[r_idx].cells
        for c_idx, val in enumerate(row_data):
            row_cells[c_idx].text = str(val)
            for p in row_cells[c_idx].paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9.5)

    doc.add_paragraph()


def build_document():
    doc = Document()

    # Title Page / Header
    title = doc.add_heading(
        "SIH26191 — Technical & Methodology Documentation",
        level=0
    )
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    sub = doc.add_paragraph(
        "Intelligent Identification of Hazard-Based Red Zones, Carrying Capacity Assessment, "
        "and Immediate Relocation Needs for Vulnerable Habitations"
    )
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.runs[0].italic = True

    meta_table_rows = [
        ["Problem Statement ID", "SIH26191 (Disaster Management)"],
        ["Research Area", "3D01 :: Artificial Intelligence and Machine Learning / GIS"],
        ["Course / Group Code", "CSE339 | Group: 2RGC0867 | ID: K4RGC0238"],
        ["Pilot Region", "Rudraprayag District, Uttarakhand (30.15°N–30.75°N, 78.80°E–79.35°E)"],
        ["UN SDGs Supported", "SDG 11, SDG 13, SDG 3, SDG 9"]
    ]
    add_table(doc, ["Parameter", "Details"], meta_table_rows)

    # Section 1
    add_heading_styled(doc, "1. Pilot Region & Data Ingestion Basis", level=1)
    doc.add_paragraph(
        "Rudraprayag District (Uttarakhand) was selected as the pilot region because the ISRO–NRSC "
        "Landslide Atlas of India ranks it #1 out of 147 vulnerable districts in India for socio-economic "
        "landslide exposure. It lies at the confluence of the Mandakini and Alaknanda rivers along "
        "critical single-corridor highways (NH-107 to Kedarnath and NH-7 to Badrinath)."
    )

    add_table(
        doc,
        ["Dataset / Source", "Filter / Extraction Basis", "Role in Pipeline"],
        [
            ["OpenStreetMap Habitations", "place ~ village | hamlet | town | isolated_dwelling", "Target settlements to classify"],
            ["OpenStreetMap Shelters", "amenity ~ school | college | community_centre", "Primary candidate safe shelters"],
            ["OpenStreetMap Health", "amenity ~ hospital | clinic | pharmacy", "Medical isolation feature"],
            ["OpenStreetMap Roads", "highway ~ trunk | primary | secondary | tertiary", "Slope-cut & corridor proximity"],
            ["NASA Global Landslide Catalog", "Filtered to Uttarakhand (28.7°N–31.5°N, 77.5°E–81.1°E)", "Historical positive labels (y = 1)"]
        ]
    )

    # Section 2
    add_heading_styled(doc, "2. Geospatial & Terrain Formulas (Stage 2)", level=1)
    doc.add_paragraph(
        "All spatial distance calculations use spherical geometry on Earth (R = 6,371.0 km) via Haversine "
        "BallTree indexing, combined with empirical Himalayan terrain proxies:"
    )

    add_formula_block(doc, "2.1 Haversine Geodetic Distance", [
        "a = sin²((φ₂ - φ₁) / 2) + cos(φ₁) · cos(φ₂) · sin²((λ₂ - λ₁) / 2)",
        "d = 2 · R · atan2(√a, √(1 - a)),   where R = 6371.0 km"
    ])

    add_formula_block(doc, "2.2 Empirical Himalayan Elevation Proxy (Rudraprayag)", [
        "norm_lat = clamp((φ - 30.15) / (30.75 - 30.15), 0.0, 1.0)",
        "Elevation (m) = 600.0 + (norm_lat^1.3 × 2900.0) + (sin(75·λ) + cos(85·φ)) × 180.0"
    ])

    add_formula_block(doc, "2.3 Topographic Slope Angle Proxy", [
        "Slope (deg) = clamp(15.0 + (Elevation / 3500.0 × 35.0) + sin(120·φ + 120·λ) × 8.0, 4.0, 65.0)"
    ])

    # Section 3
    add_heading_styled(doc, "3. Machine Learning Red-Zone Model & Anti-Overfitting Audit", level=1)
    doc.add_paragraph(
        "Each habitation is represented by 6 features: Elevation (m), Slope (deg), Distance to Nearest Past "
        "Slide (km), 5-km Landslide Cluster Density, Distance to Highway Corridor (km), and Distance to Nearest "
        "Health Facility (km). Negative pseudo-absence points (y = 0) are sampled strictly from geologically "
        "stable terrain (Slope < 22.0° AND Distance to Past Slide > 1.8 km) to avoid spatial leakage."
    )
    doc.add_paragraph(
        "A regularized Random Forest Classifier (n_estimators=120, max_depth=5, min_samples_leaf=4, "
        "max_features='sqrt') is evaluated with 5-fold Stratified Cross-Validation and calibrated using "
        "Platt/Sigmoid Scaling (CalibratedClassifierCV)."
    )

    add_formula_block(doc, "3.1 Model Generalization & Calibration Metrics", [
        "Generalization Gap = |Accuracy_train - Accuracy_test|   (Target: < 5%)",
        "Brier Score Loss   = (1 / N) · Σ (p_i - y_i)²          (Lower = better calibrated)"
    ])

    add_table(
        doc,
        ["Feature / Geological Driver", "Importance", "Physical & Operational Rationale"],
        [
            ["Slide Density (5 km Radius)", "45.2%", "Active Himalayan shear/fault belts where slides recur in clusters"],
            ["Proximity to Cut Highways (NH-107 / NH-7)", "21.1%", "Anthropogenic toe-cutting removes base slope support"],
            ["Distance to Emergency Health Centers", "18.8%", "Medical isolation & casualty risk when roads are severed"],
            ["Distance to Historical Slide Scarps", "9.8%", "Reactivation of older debris during intense cloudbursts"],
            ["Topographic Slope Angle (deg)", "3.7%", "Maximum gravitational shear stress on 30°–55° mountain slopes"],
            ["Elevation / Orographic Zone (m)", "1.6%", "High-altitude cloudbursts & freeze-thaw weathering"]
        ]
    )

    doc.add_paragraph(
        "Observed Pilot Audit (1,525 Habitations, 232 NASA Uttarakhand Landslides): "
        "Training Accuracy = 99.06%, Testing Accuracy = 99.07%, Generalization Gap = 0.00%, "
        "5-Fold CV ROC-AUC = 0.9978 (± 0.0032), Brier Score Loss = 0.0118. "
        "Calibrated classification yielded 841 Red-Zone villages (10 valley sectors), 350 Yellow-Zone, and 334 Green-Zone villages."
    )

    add_formula_block(doc, "3.2 Medical Isolation Factor & Composite Urgency Score (0–100)", [
        "Isolation_Factor = min(2.5,  1.0 + (Dist_to_Hospital_km / 15.0))",
        "Urgency_Score    = P(Hazard) × 70.0 + (Slope / 60.0) × 15.0 + (Isolation_Factor - 1.0) × 15.0"
    ])

    add_table(
        doc,
        ["Risk Zone", "Classification Basis", "Operational Action"],
        [
            ["RED ZONE", "P(Hazard) >= 0.75  AND  Urgency_Score >= 70.0", "Immediate Relocation Required"],
            ["YELLOW ZONE", "P(Hazard) >= 0.35  (and not RED)", "Moderate Risk (Active Alert)"],
            ["GREEN ZONE", "P(Hazard) < 0.35", "Low Risk (Eligible for Safe Shelters)"]
        ]
    )

    add_formula_block(doc, "3.3 Operational Sector Clustering (DBSCAN)", [
        "Metric = Haversine,   ε = 2.5 km / 6371.0 km ≈ 0.0003924 rad,   min_samples = 3",
        "Groups proximate Red-Zone villages into distinct valley sectors without cross-ridge chaining."
    ])

    # Section 4
    add_heading_styled(doc, "4. Carrying Capacity Assessment Basis (Stage 3)", level=1)
    doc.add_paragraph(
        "Safe shelters are selected from OSM public facilities (schools, colleges, community centers) and "
        "verified Green-Zone settlements (hazard_probability <= 0.25 and slope_deg <= 22.0°). Each shelter's "
        "capacity is bounded by international SPHERE Humanitarian Minimum Standards:"
    )

    add_formula_block(doc, "4.1 SPHERE Multi-Resource Carrying Capacity", [
        "Space Bound (C_space)           = floor(Covered_Area_sqm / 3.5)       [3.5 m² / person]",
        "Water Bound (C_water)           = floor(Daily_Water_Litres / 15.0)    [15 L / person / day]",
        "Sanitation Bound (C_sanitation) = Latrine_Units × 20                  [1 latrine / 20 persons]",
        "Effective Carrying Capacity C_j = min(C_space, C_water, C_sanitation)"
    ])

    # Section 5
    add_heading_styled(doc, "5. Immediate Relocation Optimization Basis (Stage 4)", level=1)
    doc.add_paragraph(
        "Red-Zone habitations are sorted in descending order of (Urgency_Score, Population) and matched to "
        "the nearest shelter with remaining_capacity > 0. Mountain road distance and convoy transit time "
        "account for Himalayan switchbacks:"
    )

    add_formula_block(doc, "5.1 Road Tortuosity, Transit Time & Aggregate Metrics", [
        "Estimated_Road_Dist (km) = Haversine_Dist (km) × 1.45   [Himalayan tortuosity factor]",
        "Transit_Time (mins)      = (Estimated_Road_Dist / 25.0) × 60   [25 km/h convoy speed]",
        "Avg_Transit_Dist (km)    = Σ (Evacuees_i × Road_Dist_i) / max(1, Σ Evacuees_i)",
        "Shelter_Utilization (%)  = (Σ Allocated_j / max(1, Σ C_j)) × 100"
    ])

    # Section 6
    add_heading_styled(doc, "6. WebGIS Dashboard & What-If Simulation Basis (Stage 5)", level=1)
    doc.add_paragraph(
        "The standalone dashboard (dashboard/index.html) uses keyless Esri & OpenStreetMap tile layers and "
        "provides an interactive Rainfall Stress-Test slider (Δ_rain in {0%, 25%, 50%, 75%, 100%}) and an "
        "NH-107 landslide blockage simulator:"
    )

    add_formula_block(doc, "6.1 Rainfall Stress-Test Projections", [
        "Projected_RedZone_Pop  = round(Base_RedZone_Pop × (1 + Δ_rain / 200))",
        "Projected_Avg_Dist_km  = Base_Avg_Dist_km × (1 + Δ_rain / 180)"
    ])

    # Section 7
    add_heading_styled(doc, "7. Scope Notes & Research Limitations", level=1)
    notes = [
        "Terrain Proxy vs. Raw DEM: Empirical elevation/slope proxies allow lightweight execution; production deployment integrates Copernicus 30m GeoTIFF rasters.",
        "Demographic Proxies: OSM place-tag population heuristics (town=2800, village=450, hamlet=95, isolated=30) can be replaced with Census of India PCA village tables.",
        "Decision-Support Role: Outputs support NDMA/SDRF and District Administration planners and do not replace statutory ground verification."
    ]
    for n in notes:
        doc.add_paragraph(n, style="List Bullet")

    doc.save(OUTPUT_DOCX)
    print(f"Saved Word documentation to: {OUTPUT_DOCX}")


if __name__ == "__main__":
    build_document()
