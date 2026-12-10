package main

import (
 "fmt"
 "math"
 "sort"
)

// Coordinates use one common projected coordinate system, or a local grid for a demo.
type Point struct { X, Y float64 }
type Node struct { ID string; Point }
type Link struct { ID, From, To string; WalkingMinutes int }
type Cluster struct { Name, Node string; Population, Priority int }
type Site struct { Name, Node string; AreaM2, DailyLitres, StoredLitres float64; Toilets int; Available bool }
type Scenario struct { Name string; DemandPercent int; Closed []string }
type ScreeningResult struct {
 OSMID int64
 OSMName string
 Score, Urgency float64
 Zone string
}
type Dataset struct {
 Title, Evidence, Coordinates string
 Nodes []Node
 Links []Link
 RedZones [][]Point
 Clusters []Cluster
 Screening map[string]ScreeningResult `json:",omitempty"`
 Sites []Site
 Days, MaxMinutes int
 AreaPerPerson, LitresPerPersonDay float64
 PeoplePerToilet int
 Scenarios []Scenario
}
type Capacity struct { Name, Limit string; Places int }
type Assignment struct { Site string; People, Minutes int; Via []string }
type Outcome struct { Name string; InZone bool; Priority, Demand, Served, Unserved, NoRoute, CapacityGap int; Trips []Assignment }
type Result struct { Scenario string; Demand, Served, Unserved, NoRoute, CapacityGap, NearestServed int; Villages []Outcome; Sites []Capacity }

func inside(p Point, ring []Point) bool {
 hit:=false
 for i,a:=range ring {
  b:=ring[(i+1)%len(ring)]
  cross:=(b.X-a.X)*(p.Y-a.Y)-(b.Y-a.Y)*(p.X-a.X)
  if math.Abs(cross)<1e-8 && p.X>=math.Min(a.X,b.X) && p.X<=math.Max(a.X,b.X) && p.Y>=math.Min(a.Y,b.Y) && p.Y<=math.Max(a.Y,b.Y) {return true}
  if (a.Y>p.Y)!=(b.Y>p.Y) && p.X<(b.X-a.X)*(p.Y-a.Y)/(b.Y-a.Y)+a.X {hit=!hit}
 }
 return hit
}
func (d Dataset) red(p Point) bool {for _,ring:=range d.RedZones {if inside(p,ring){return true}};return false}

// Older planner inputs use only a polygon. A screened run needs one matched
// prediction per origin. Shelter exclusions still use the planning polygon.
func (d Dataset) exposed(c Cluster, p Point) bool {
 if d.Screening == nil {
  return d.red(p)
 }
 return d.Screening[c.Name].Zone == "RED"
}

func (d Dataset) validateScreening() error {
 if d.Screening == nil {
  return nil
 }
 if len(d.Screening) != len(d.Clusters) {
  return fmt.Errorf("screening must cover every settlement exactly once")
 }
 ids := make(map[int64]bool)
 for _, c := range d.Clusters {
  prediction, ok := d.Screening[c.Name]
  if !ok || prediction.OSMID <= 0 || ids[prediction.OSMID] || prediction.OSMName == "" {
   return fmt.Errorf("missing or duplicate OSM match for %s", c.Name)
  }
  ids[prediction.OSMID] = true
  if prediction.Score < 0 || prediction.Score > 1 || prediction.Urgency < 0 {
   return fmt.Errorf("invalid screening values for %s", c.Name)
  }
  zone := "GREEN"
  if prediction.Score >= 0.75 && prediction.Urgency >= 70 {
   zone = "RED"
  } else if prediction.Score >= 0.35 {
   zone = "YELLOW"
  }
  if prediction.Zone != zone {
   return fmt.Errorf("zone conflicts with screening scores for %s", c.Name)
  }
 }
 return nil
}

func (d Dataset) validate() error {
 if d.Title=="" || d.Evidence=="" || d.Coordinates=="" || len(d.Scenarios)==0 || len(d.Nodes)==0 || len(d.Clusters)==0 || len(d.Sites)==0 || len(d.RedZones)==0 {return fmt.Errorf("missing dataset identity, evidence, coordinates or required inputs")}
 if d.Days<1 || d.MaxMinutes<1 || d.AreaPerPerson<=0 || d.LitresPerPersonDay<=0 || d.PeoplePerToilet<1 {return fmt.Errorf("planning parameters must be positive")}
 nodes:=map[string]bool{}; links:=map[string]bool{}
 for _,n:=range d.Nodes {if n.ID=="" || nodes[n.ID]{return fmt.Errorf("duplicate or blank node %q",n.ID)};nodes[n.ID]=true}
 for _,e:=range d.Links {if e.ID=="" || links[e.ID] || !nodes[e.From] || !nodes[e.To] || e.From==e.To || e.WalkingMinutes<1 || e.WalkingMinutes>100000 {return fmt.Errorf("invalid link %q",e.ID)};links[e.ID]=true}
 for _,r:=range d.RedZones {if len(r)<3{return fmt.Errorf("polygon requires three vertices")};area:=0.0;for i,a:=range r {b:=r[(i+1)%len(r)];area+=a.X*b.Y-b.X*a.Y};if math.Abs(area)<1e-8{return fmt.Errorf("zero-area polygon")}}
 names:=map[string]bool{}
 for _,c:=range d.Clusters {if !nodes[c.Node] || c.Name=="" || names[c.Name] || c.Population<0 || c.Population>10000000 || c.Priority<0{return fmt.Errorf("invalid cluster %q",c.Name)};names[c.Name]=true}
 names=map[string]bool{}
 for _,s:=range d.Sites {if !nodes[s.Node] || s.Name=="" || names[s.Name] || s.AreaM2<0 || s.Toilets<0 || s.DailyLitres<0 || s.StoredLitres<0 {return fmt.Errorf("invalid site %q",s.Name)};names[s.Name]=true}
 names=map[string]bool{}
 for _,s:=range d.Scenarios {if s.Name=="" || names[s.Name] || s.DemandPercent<0 || s.DemandPercent>100{return fmt.Errorf("invalid scenario %q",s.Name)};names[s.Name]=true;for _,id:=range s.Closed {if !links[id]{return fmt.Errorf("unknown closed link %q",id)}}}
 return d.validateScreening()
}
func (d Dataset) capacity(s Site,p Point) Capacity {
 c:=Capacity{s.Name,"floor area",int(math.Floor(s.AreaM2/d.AreaPerPerson))}
 if !s.Available || d.red(p){return Capacity{s.Name,"unavailable or inside planning zone",0}}
 // Stored water is available at opening. Daily supply arrives at the start of each day.
 water:=int(math.Floor((s.StoredLitres/float64(d.Days)+s.DailyLitres)/d.LitresPerPersonDay))
 toilets:=s.Toilets*d.PeoplePerToilet
 if water<c.Places {c.Places=water;c.Limit="water"} else if water==c.Places {c.Limit+=" + water"}
 if toilets<c.Places {c.Places=toilets;c.Limit="toilets"} else if toilets==c.Places {c.Limit+=" + toilets"}
 return c
}
type arc struct {to string; minutes int}
type path struct {minutes int; nodes []string}
// Dijkstra on a small pilot network. Lexical node order breaks distance ties.
func routes(start string,g map[string][]arc) map[string]path {
 dist:=map[string]int{start:0};previous:=map[string]string{};done:=map[string]bool{}
 for {
  u:="";for n,t:=range dist {if !done[n] && (u=="" || t<dist[u] || (t==dist[u] && n<u)){u=n}}
  if u=="" {break};done[u]=true
  for _,a:=range g[u] {v:=dist[u]+a.minutes;old,ok:=dist[a.to];if !ok || v<old {dist[a.to]=v;previous[a.to]=u}}
 }
 out:=map[string]path{}
 for n,t:=range dist {var seq []string;for u:=n;u!="";u=previous[u]{seq=append(seq,u)};for i,j:=0,len(seq)-1;i<j;i,j=i+1,j-1 {seq[i],seq[j]=seq[j],seq[i]};out[n]=path{t,seq}}
 return out
}

// Edmonds-Karp residual flow. Reverse edges let a flexible village switch sites
// when another village can reach only one. Earlier priorities retain their service.
func maxFlow(res [][]int, sink int) {
 for {
  parent:=make([]int,len(res));for i:=range parent {parent[i]=-1};parent[0]=0
  q:=[]int{0};for len(q)>0 && parent[sink]<0 {u:=q[0];q=q[1:];for v,c:=range res[u] {if c>0 && parent[v]<0 {parent[v]=u;q=append(q,v)}}}
  if parent[sink]<0{return}
  amount:=res[parent[sink]][sink];for v:=sink;v!=0;v=parent[v]{if res[parent[v]][v]<amount{amount=res[parent[v]][v]}}
  for v:=sink;v!=0;v=parent[v]{u:=parent[v];res[u][v]-=amount;res[v][u]+=amount}
 }
}
func analyze(d Dataset,s Scenario) Result {
 pos:=map[string]Point{};for _,n:=range d.Nodes {pos[n.ID]=n.Point}
 closed:=map[string]bool{};for _,id:=range s.Closed{closed[id]=true}
 graph:=map[string][]arc{};for _,e:=range d.Links {if !closed[e.ID]{graph[e.From]=append(graph[e.From],arc{e.To,e.WalkingMinutes});graph[e.To]=append(graph[e.To],arc{e.From,e.WalkingMinutes})}}
 clusters:=append([]Cluster(nil),d.Clusters...);sort.SliceStable(clusters,func(i,j int)bool{return clusters[i].Priority>clusters[j].Priority})
 r:=Result{Scenario:s.Name};base:=1+len(clusters);sink:=base+len(d.Sites)
 res:=make([][]int,sink+1);for i:=range res{res[i]=make([]int,sink+1)}
 for j,site:=range d.Sites {cap:=d.capacity(site,pos[site.Node]);r.Sites=append(r.Sites,cap);res[base+j][sink]=cap.Places}
 paths:=make([]map[string]path,len(clusters))
 for i,c:=range clusters {
  v:=Outcome{Name:c.Name,Priority:c.Priority,InZone:d.exposed(c,pos[c.Node])}
  if v.InZone {v.Demand=(c.Population*s.DemandPercent+99)/100}
  paths[i]=routes(c.Node,graph)
  reachable:=false
  for j,site:=range d.Sites {p,ok:=paths[i][site.Node];if ok && p.minutes<=d.MaxMinutes && site.Available && !d.red(pos[site.Node]) {res[i+1][base+j]=v.Demand;reachable=true}}
  if !reachable {v.NoRoute=v.Demand}
  res[0][i+1]=v.Demand
  maxFlow(res,sink)
  r.Villages=append(r.Villages,v)
 }
 for i:=range r.Villages {v:=&r.Villages[i];for j,site:=range d.Sites {n:=res[base+j][i+1];if n>0{p:=paths[i][site.Node];v.Trips=append(v.Trips,Assignment{site.Name,n,p.minutes,p.nodes});v.Served+=n}}
  v.Unserved=v.Demand-v.Served;v.CapacityGap=v.Unserved-v.NoRoute
  r.Demand+=v.Demand;r.Served+=v.Served;r.Unserved+=v.Unserved;r.NoRoute+=v.NoRoute;r.CapacityGap+=v.CapacityGap
 }
 // Compare identical inputs with priority-ordered nearest-available assignment.
 remaining:=make([]int,len(d.Sites))
 for j,site:=range r.Sites {remaining[j]=site.Places}
 for i,v:=range r.Villages {
  need:=v.Demand
  for need>0 {
   best:=-1
   for j,site:=range d.Sites {p,ok:=paths[i][site.Node];if remaining[j]>0 && ok && p.minutes<=d.MaxMinutes && (best<0 || p.minutes<paths[i][d.Sites[best].Node].minutes){best=j}}
   if best<0 {break}
   count:=remaining[best];if need<count {count=need}
   r.NearestServed+=count;remaining[best]-=count;need-=count
  }
 }
 return r
}

