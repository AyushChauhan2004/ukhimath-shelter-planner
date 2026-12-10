# Intelligent Identification of Hazard-Based Red Zones, Carrying Capacity Assessment, and Immediate Relocation Needs for Vulnerable Habitations

## Ukhimath pilot in Rudraprayag, Uttarakhand

### Research question

If a landslide interrupts a walking link near Chunni, how many residents seeking temporary shelter can still reach a site with sufficient usable space, water and sanitation? The primary outcome is unserved people by settlement under a specified scenario. The status of this project is a working computational demonstration with documented historical context. Present-day exposure, route accessibility and shelter capacity remain open empirical questions.

### Evidence and scope

The 2011 District Census Handbook gives 286 residents in 59 households in Chunni and 246 residents in 54 households in Mangoli. The National Remote Sensing Centre documented damage to Chunni and a settlement spelled Mangali in September 2012. Its inventory counts 473 slides across the assessed area. A spatial identity check is needed for the Mangali–Mangoli match. Semla appears in the event report; its population linkage is unresolved and it is excluded from the numerical demonstration. A village code identifies an administrative record. A route requires a checked residential access point. [Census handbook](https://censusindia.gov.in/nada/index.php/catalog/1321/download/4298/DH_2011_0503_PART_B_DCHB_RUDRAPRAYAG.pdf) · [NRSC assessment](https://bhuvan-app1.nrsc.gov.in/disaster/usrtasks/landslide/doc/okhimath_ls.pdf)

Government Inter College, Ukhimath and Bharat Sewa Ashram served as relief locations after the 2012 event. The CBSE directory identifies Atal Utkrisht Government Inter College Ukhimath, affiliation 3520205, in Omkareshwar Ward 3. Institutional identity and a current gate location require separate records. Records describe disruption on the Kund–Ukhimath road. The demo uses a hypothetical approach closure because the damaged section has yet to be matched to today's pedestrian network. [Disaster documentation](https://www.nidm.mha.gov.in/PDF/pubs/ARDSESL_NIDM2022.pdf#page=73) · [CBSE directory](https://saras.cbse.gov.in/SARAS/AffiliatedList/AfflicationDetails/3520205) · [Historical camp record](https://www.greentribunal.gov.in/sites/default/files/news_updates/Original%20Application%20No.%2026-2023-EZ%2C%20part-5%2C%20page%20701-1175.pdf#page=33)

### Methods

1. **Identify exposed clusters.** Test each cluster point for membership in at least one supplied hazard polygon. Include the boundary. The demonstration uses a schematic polygon. A field study must distinguish a mapped historical footprint from a separately validated susceptibility layer. This implementation does spatial screening; it does not train a landslide forecasting model.
2. **Estimate demand.** Multiply the population of each exposed cluster by the scenario's demand percentage and round up. In the 25% scenario, 286 produces 72 people and 246 produces 62. Population records and shelter-seeking fractions have different evidence status.
3. **Screen and size candidate sites.** Exclude unavailable sites and sites inside a planning polygon. For other sites calculate the minimum of floor(area / area allowance), floor((opening water / days + daily water) / daily per-person allowance) and functional toilets × people per toilet. Example college assumptions yield 100 space places, 60 water places and 40 sanitation places assuming both listed toilets work. Sanitation limits this scenario. The second example site's limit is 40 people due to sanitation.
4. **Calculate access.** Remove the specified closed walking links, then use Dijkstra's algorithm to find the least-time path from every cluster to each site. Admit paths within 40 minutes in the demo. Times are synthetic; measured local times would replace them.
5. **Allocate people.** A capacity-constrained maximum-flow model allows reassignment along alternative paths. Add clusters in descending scenario priority and retain the amount assigned to each higher-priority cluster when serving later clusters. Equal priorities use input order. This models a policy choice. It does not minimize total travel time; each chosen origin–site trip uses a shortest walking path.
6. **Compare and explain.** Compare with a priority-ordered nearest-available-site baseline on identical inputs. Separate unserved demand between people without an eligible route and people with a feasible route but insufficient places. The latter includes competition for the same site. Report both heads and rates if comparing settlements of different sizes.

### Demonstration results

The baseline produces 134 people seeking 80 available places. With Chunni first in the priority order, it receives 72 places and Mangoli receives 8. Mangoli has 54 unserved people (about 87% of its demand). The chosen priorities are synthetic. They are not demographic judgments about either village.

Closing the illustrative Chunni approach leaves its 72 people disconnected. Mangoli's 62 can be assigned and 18 places remain unused. Closing the college approach instead leaves the second site reachable but reduces reachable capacity to 40; 94 people are unserved. Under the 50% demand scenario, 266 people seek shelter and the shortage rises to 186. Both allocation methods serve the same total in each of the five fixtures. The comparison provides no evidence of a headcount advantage for optimization in this example.

These examples distinguish two mechanisms. Providing more water at an inaccessible site cannot restore access. Conversely, improving a walking link cannot remove a system-wide shortage when all reachable places are full. The summary CSV and dashboard show all five scenarios; the JSON preserves each assignment and its node sequence.

### Verification and interpretation

Population conservation requires demand = served + unserved for every origin. Allocation cannot exceed site capacity. Trips must use connected, open links within the travel limit. Priority reallocation, boundary classification and water stock over different durations have Go regression cases. An independent NetworkX calculation checked all five reported totals and per-site capacity bounds. A Go compiler was unavailable in the authoring environment, so running the included Go test suite is outstanding.

The illustrative network omits household cohesion, assisted transport, congestion, slope-specific travel speeds, water delivery failures and competing shelter demand from outside the pilot. Daily water is assumed continuously dependable with one delivery at the start of each day. Whole people can be split across sites. A full population assigned to a single origin may conceal differences between habitation clusters. Document overlaps and shared resources when replacing example inputs.

### What makes this an empirical project

The first defensible local result needs a dated settlement origin, a checked college entrance, an observed or substantiated walking route, site availability and facility-level water, toilets and usable area. The historical map also needs georeferencing and alignment to current residences and links. Keep missing items explicitly unknown. Run estimated-resource and locally checked-resource variants with the same population, network and allocation rule. Then vary the closure independently. Report whether a shortage changed because evidence changed, a route disappeared, or demand increased. Preserve a result showing no difference if that is what the comparison produces.

### Conclusion for a viva

The software measures who can reach a shelter with sufficient resources under an explicit disruption scenario. In the synthetic Ukhimath example, a shortage can coexist with unused places when a walking approach is cut. The corresponding number for today's Chunni remains unknown until local records support the inputs.

