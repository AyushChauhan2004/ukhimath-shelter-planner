package main

import (
 "bytes"
 _ "embed"
 "encoding/json"
 "flag"
 "fmt"
 "html/template"
 "io"
 "os"
)

//go:embed demo.json
var demo []byte
//go:embed report.html.tmpl
var layout string

// Embed the pinned Leaflet distribution so a saved report also works offline.
// Only these local, static assets are inserted as trusted markup.
//go:embed leaflet/leaflet.js
var leafletJS string
//go:embed leaflet/leaflet.css
var leafletCSS string
//go:embed leaflet/leaflet-license.txt
var leafletLicense string

func mapAssets() template.HTML {
 return template.HTML("<style>" + leafletCSS + "</style>\n<script>/*\n" + leafletLicense + "\n*/\n" + leafletJS + "\n</script>")
}

type Report struct { Data Dataset; Results []Result }
func loadData(raw []byte)(Dataset,error){
 var d Dataset
 dec:=json.NewDecoder(bytes.NewReader(raw));dec.DisallowUnknownFields()
 if err:=dec.Decode(&d);err!=nil{return d,err}
 var extra any
 if err:=dec.Decode(&extra);err!=io.EOF{return d,fmt.Errorf("expected one JSON document")}
 return d,d.validate()
}
func run()error{
 input:=flag.String("input","","dataset JSON; omit for embedded demo")
 format:=flag.String("format","html","html or json")
 output:=flag.String("out","","output file; omit for stdout")
 flag.Parse()
 raw:=demo
 if *input!="" {var err error;raw,err=os.ReadFile(*input);if err!=nil{return err}}
 d,err:=loadData(raw);if err!=nil{return err}
 report:=Report{Data:d};for _,scenario:=range d.Scenarios {report.Results=append(report.Results,analyze(d,scenario))}
 var buf bytes.Buffer
 switch *format {
 case "json": enc:=json.NewEncoder(&buf);enc.SetIndent("","  ");err=enc.Encode(report)
 case "html": var t *template.Template;t,err=template.New("report").Funcs(template.FuncMap{"mapAssets":mapAssets}).Parse(layout);if err==nil {err=t.Execute(&buf,report)}
 default:return fmt.Errorf("use html or json")
 }
 if err!=nil{return err}
 if *output=="" {_,err=os.Stdout.Write(buf.Bytes());return err}
 return os.WriteFile(*output,buf.Bytes(),0644)
}
func main(){if err:=run();err!=nil{fmt.Fprintln(os.Stderr,"planner:",err);os.Exit(1)}}

