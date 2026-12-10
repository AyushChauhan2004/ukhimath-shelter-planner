package main
import "testing"
func sample(t *testing.T)Dataset{t.Helper();d,err:=loadData(demo);if err!=nil{t.Fatal(err)};return d}
func TestScenarios(t *testing.T){
 d:=sample(t);want:=[][4]int{{54,54,0,0},{134,80,0,54},{134,62,72,0},{134,40,0,94},{266,80,0,186}}
 for i,s:=range d.Scenarios {r:=analyze(d,s);got:=[4]int{r.Demand,r.Served,r.NoRoute,r.CapacityGap};if got!=want[i] || r.Unserved!=r.NoRoute+r.CapacityGap {t.Errorf("%s got %v expected %v",s.Name,got,want[i])}}
}
func TestWaterAndEligibility(t *testing.T){
 d:=sample(t);s:=d.Sites[0]
 if c:=d.capacity(s,Point{85,18});c.Places!=40 || c.Limit!="toilets"{t.Fatal(c)}
 s.Toilets=4
 if c:=d.capacity(s,Point{85,18});c.Places!=60 || c.Limit!="water"{t.Fatal(c)}
 d.Days=6;if c:=d.capacity(s,Point{85,18});c.Places!=50{t.Fatal(c)}
 if c:=d.capacity(s,Point{10,25});c.Places!=0{t.Fatal(c)}
}
func TestReassignment(t *testing.T){
 // Source, flexible cluster, restricted cluster, site A, site B, sink.
 r:=make([][]int,6);for i:=range r{r[i]=make([]int,6)}
 r[0][1]=1;r[1][3]=1;r[1][4]=1;r[3][5]=1;r[4][5]=1;maxFlow(r,5)
 r[0][2]=1;r[2][3]=1;maxFlow(r,5)
 if r[4][1]!=1 || r[3][2]!=1 {t.Fatal("expected flexible cluster to move to B")}
}
func TestInvalidClosure(t *testing.T){d:=sample(t);d.Scenarios[0].Closed=[]string{"missing"};if d.validate()==nil{t.Fatal("unknown link accepted")}}
func TestBoundaryAndOutside(t *testing.T){d:=sample(t);if !d.red(Point{4,12}) || d.red(Point{85,18}){t.Fatal("polygon classification")}}

