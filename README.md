# Ukhimath shelter planning pilot

## Start here

Open **dashboard.html** to use the Ukhimath planner. In Windows Command Prompt, run `start "" "dashboard.html"` from this folder. The bundled example includes the two settlements' experimental scores, so no Python, Go, API key or server is needed to explore scenarios. The geographic locator and shelter calculations work offline. Satellite, street, terrain, dark maps and live facility searches require internet access.

Expand **Random forest screening** under **Shelter scenarios** to see which settlements contribute demand. The baseline assumes two working toilets at Government Inter College. Both settlements are flagged red, giving 134 people seeking shelter, 80 assigned and 54 unserved. These are simulation results for a research prototype. Verify the locations, hazards, resources and pedestrian routes before making any real decisions.

## Run the Go application

With Go 1.20 or later installed, extract the entire folder, open a terminal there and run:

```sh
go test ./...
go run . -input demo.json -format html -out my-dashboard.html
go run . -input demo.json -format json -out my-results.json
```

No third-party Go modules, API keys or web server are needed. To distribute a native executable, use `go build -o ukhimath.exe .` on Windows. For example, `./ukhimath.exe -format html -out my-dashboard.html` uses the embedded example. Choose a fresh output filename to retain previous results.

## Files

- **planner.go** implements polygon membership, demand, resource limits, walking routes and allocation.
- **main.go** reads and validates JSON, runs all scenarios and exports the report.
- **report.html.tmpl** renders the interactive scenario selector and network diagram.
- **planner_test.go** checks scenario totals, water over time, zone boundaries, invalid closures and reassignment.
- **demo.json** is editable. Its evidence statement appears on the dashboard.
- **evidence.csv** lists the actual case records and outstanding checks. **field_inputs.csv** specifies what to collect for a field-supported run.
- **ml/train_redzone_model.py** trains the district model and exports the two matched Ukhimath records. **ml/requirements.txt** lists tested package versions.
- **papers/** holds local reports, slides and archives. **results/** and **data/processed/** hold generated outputs. Git ignores these directories and **data/raw/**.

## Refresh the experimental screening

The standalone demo already includes results. Retraining requires the following local files, included in the integrated ZIP and excluded from Git.

- `data/raw/hazard/uttarakhand_landslides.csv` from the project's NASA Global Landslide Catalog extract
- `data/raw/osm/rudraprayag_habitations.geojson`
- `data/raw/osm/rudraprayag_roads.geojson`
- `data/raw/osm/rudraprayag_health.geojson`

The three map extracts use [OpenStreetMap contributors' data](https://www.openstreetmap.org/copyright). From this folder in Windows Command Prompt, run the following with Python (tested with 3.14) and Go installed.

```bat
python -m venv .venv
.venv\Scripts\python -m pip install -r ml\requirements.txt
.venv\Scripts\python ml\train_redzone_model.py
go run . -input results\screened.json -format html -out my-dashboard.html
start "" "my-dashboard.html"
```

The trainer writes district GeoJSONs to `data/processed/` and a complete pilot input to `results/screened.json`. Only the two matched settlements within 3 km of Ukhimath enter the planner. To refresh the embedded demo after reviewing the results, run `.venv\Scripts\python ml\train_redzone_model.py --update-demo`, then `go run . -format html -out dashboard.html` and `go test ./...`.

The random forest uses estimated slope and elevation, mapped landslide proximity and density, and distances to road vertices and health facilities. It trains on 232 catalog events and 195 generated comparison points in this dataset. The proximity features use the event inventory itself, so a training event can match its own location. Random-split scores can be optimistic. Independent spatial and temporal testing is needed before interpreting these scores as hazard probabilities.

The **Screening** object maps each settlement to an OSM node, name, score, urgency and zone. Chunni is provisionally linked to Chuni (7834673859). Mangoli uses 7834673860. Red requires score ≥ 0.75 and urgency ≥ 70. Remaining scores ≥ 0.35 are yellow and the rest green. Only red settlements generate shelter demand. The model leaves census populations, priorities, links and site resources unchanged. For legacy inputs without Screening, the polygon selects settlements. The polygon always checks site exclusion.

## Input contract

Use unique node and link IDs. All layers must share the same coordinate system. The example uses schematic XY units. For a GIS run export checked points and simple polygon outer rings from QGIS in one local metric projection, recording its EPSG code in Coordinates. RedZones is a union of simple rings with boundary points included. Split polygons with holes into simple pieces before import. Validate geometry in QGIS. The software screens representative settlement and entrance points. When a village spans both classes, divide it into residential clusters with distinct population counts and source evidence.

Each undirected link has two existing node IDs and a positive walking time in whole minutes. Use pedestrian-accessible links only. Model road crossings and gates as actual nodes. A closed link is removed in both directions. Trips longer than MaxMinutes are excluded. Travel minutes represent assumed or measured free-flow walking times. They omit congestion and assisted transport.

Each cluster has a unique name, a population and a nonnegative priority. Higher numbers get first priority. Input order breaks ties. Document the basis for real weights. DemandPercent is applied to exposed clusters, rounded up individually. For example, 25% of 286 rounds up to 72. The model permits splitting people across sites. Household-level assignments would need household data and a different constraint.

Each site requires usable AreaM2, StoredLitres available at opening, dependable DailyLitres delivered at the start of each day, functional Toilets, and Available status. The formula assumes exclusive resources. Apportion shared water before entry and record the shares. If any critical site input is unknown, set Available to false, use zeros as placeholders and explain the exclusion in the evidence register. Unknown capacity is a data gap. Only include a site in an empirical run after documenting suitability and availability. Each run should retain its JSON and dated evidence register.

Rules such as 4 m²/person, 15 L/person/day, 20 people/toilet, a 40-minute travel limit and a three-day stay are example parameters. Record locally justified rules and units before changing the evidence status.

The network diagram shows place names. JSON files use node IDs. In the demo C = Chunni; M = Mangoli; J = hypothetical junction; G = college; A = ashram. In exported JSON, NearestServed is the comparator total. NoRoute counts demand with no eligible site reachable within the time limit, including exclusions. CapacityGap counts the remaining unserved people who can reach at least one eligible site. Neither value establishes real-time conditions.

## Verification

Run `go test -v ./...`. The example unserved totals are 0 for low demand, 54 at baseline, 72 with the Chunni approach closed, 94 with the college approach closed and 186 for high demand. Tests also cover partial matches, inconsistent classifications, changes to demand, polygon-only inputs, water, toilets and reassignment. The flow solver is designed for small pilot networks.

## Ukhimath map

Open dashboard.html from Windows Explorer or run `start "" "dashboard.html"` in Command Prompt from this folder. The file includes Leaflet 1.9.4. Online styles use Esri World Imagery, OpenStreetMap, Esri World Topographic and Esri Dark Gray Canvas. Offline locator uses a coordinate grid. Use the home button to fit the study area. The style switcher keeps the current view and scenario. Use Map layers to show or hide geographic references, illustrative exposure, candidate sites and the walking network.

The geographic references are [Ukhimath town](https://www.geonames.org/1253905/ukhimath.html) and [Omkareshwar Temple](https://www.wikidata.org/wiki/Q123989540). The colored positions of Chunni, Mangoli, the college and the ashram illustrate the local network. Their positions, the red polygon and the links are synthetic. The planner computes travel from the input walking times. Distances on the background map do not determine those times.

Expand Local facilities to search for education and healthcare features within 3 km of Ukhimath via ohsome and Overpass. Place coordinates may represent feature centers. Verify entrances and shelter suitability locally. The directory links remain listed if a provider is unavailable.

## What-if planner

Choose a scenario beside the map. Select a dashed link on the map to close or reopen it. The planner updates allocations, settlement shortfalls and site occupancy. Export CSV downloads the current settlement results with the closures and assignments.

For a custom run, edit the demand percentage, stay, maximum walk, closures, site availability, area, stored water, daily supply or working toilets. Apply the plan to calculate changes from baseline. To reproduce a downloaded plan, run `go run . -input ukhimath-what-if.json -format json -out custom-results.json`. The dashboard keeps one custom plan in the tab. Download its inputs before replacing it.

Keep the leaflet folder beside main.go when rebuilding the HTML. Its license is included in the folder and embedded in the generated page.

## District Python pipeline

Install the Python dependencies with `python -m pip install -r requirements.txt`.
The original district scripts are under `src/`. Run the two scripts in
`src/data_ingestion/` to fetch public OSM and landslide data, then run
`python ml/train_redzone_model.py` to produce district screening and pilot inputs.
For the original district demo, run the capacity engine, relocation solver and
dashboard generator in that order. The original trainer is also kept under
`src/redzone_model/` for reference. District shelter capacity and relocation outputs
are research examples that require local verification.

The document generator and bundle script are optional. The generated district
dashboard, reports, data, and bundle stay out of Git.
