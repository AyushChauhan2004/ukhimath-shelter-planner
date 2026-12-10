# Ukhimath shelter planning pilot

## Start here

Open **dashboard.html** in a browser for the worked demonstration. It runs offline. Select a scenario to inspect exposed clusters, schematic routes, shelter limits and allocations. Open **presentation.html** for presentation slides. Read **REPORT.md** for the research explanation. The supplied dashboard and numerical comparison were produced independently for the included dataset.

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
- **demo-results.json** and **scenario-summary.csv** are independently calculated reference results. **REPORT.md** explains their interpretation.

## Input contract

Use unique node and link IDs. All layers must share the same coordinate system. The example uses schematic XY units. For a GIS run export checked points and simple polygon outer rings from QGIS in one local metric projection, recording its EPSG code in Coordinates. RedZones is a union of simple rings with boundary points included. Split polygons with holes into simple pieces before import. Validate geometry in QGIS. The software screens representative settlement and entrance points. When a village spans both classes, divide it into residential clusters with distinct population counts and source evidence.

Each undirected link has two existing node IDs and a positive walking time in whole minutes. Use pedestrian-accessible links only. Model road crossings and gates as actual nodes. A closed link is removed in both directions. Trips longer than MaxMinutes are excluded. Travel minutes represent assumed or measured free-flow walking times. They omit congestion and assisted transport.

Each cluster has a unique name, a population and a nonnegative priority. Higher numbers get first priority; input order breaks ties. Document the basis for real weights. DemandPercent is applied to exposed clusters, rounded up individually. For example, 25% of 286 rounds up to 72. The model permits splitting people across sites; household-level assignments would need household data and a different constraint.

Each site requires usable AreaM2, StoredLitres available at opening, dependable DailyLitres delivered at the start of each day, functional Toilets, and Available status. The formula assumes exclusive resources. Apportion shared water before entry and record the shares. If any critical site input is unknown, set Available to false, use zeros as placeholders and explain the exclusion in the evidence register. Unknown capacity is a data gap. Only include a site in an empirical run after documenting suitability and availability. Each run should retain its JSON and dated evidence register.

Rules such as 4 m²/person, 15 L/person/day, 20 people/toilet, a 40-minute travel limit and a three-day stay are example parameters. Record locally justified rules and units before changing the evidence status.

The network diagram displays node IDs. In the demo C = Chunni; M = Mangoli; J = hypothetical junction; G = college; A = ashram. In exported JSON, NearestServed is the comparator total. NoRoute counts demand with no eligible site reachable within the time limit, including exclusions. CapacityGap counts the remaining unserved people who can reach at least one eligible site. Neither value establishes real-time conditions.

## Verification

The supplied numerical reference uses an independent flow solver and checks mass balance, capacity and reachability. Go compilation and tests require a Go toolchain. Compare the scenario totals and constraints; equally good assignments may differ when sites tie. The example is small by design; the dense flow matrix is intended for pilot-scale networks of shelters and settlements.

