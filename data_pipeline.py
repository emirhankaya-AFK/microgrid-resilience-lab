"""OPSD fixed-release measured-input pipeline, with explicit exclusions.
No load/PV imputation, no selection on controller performance.
"""
import csv,datetime as dt,hashlib,io,json,math,re,urllib.request
from collections import defaultdict,Counter
from pathlib import Path
BASE="https://data.open-power-system-data.org/household_data/2020-04-15/"
CSV_URL=BASE+"household_data_60min_singleindex.csv"
META_URL=BASE+"datapackage.json"
CANDIDATES=("DE_KN_residential3","DE_KN_residential4","DE_KN_residential6")
UTC=dt.timezone.utc
def download(url,limit):
    req=urllib.request.Request(url,headers={"User-Agent":"Microgrid Resilience Lab research data pipeline"})
    with urllib.request.urlopen(req,timeout=60) as r:
        if not r.geturl().startswith(BASE):raise ValueError("Unexpected data redirect")
        data=r.read(limit+1)
    if not data or len(data)>limit:raise ValueError("Dataset size outside bounds")
    return data
def sha(b):return hashlib.sha256(b).hexdigest()
def parse_timestamp(text):
    t=dt.datetime.fromisoformat(text.replace("Z","+00:00"))
    if t.tzinfo is None or t.utcoffset()!=dt.timedelta(0) or t.minute or t.second or t.microsecond:raise ValueError("Invalid hourly UTC timestamp")
    return t.astimezone(UTC)
def cumulative_interval(before,after):
    # Helper for raw meter data, not applied a second time to interval aggregates.
    if not all(math.isfinite(v) and v>=0 for v in (before,after)) or after<before:raise ValueError("Invalid reading or meter reset")
    return after-before
def windows(raw,prefix):
    fields=[prefix+"_"+k for k in ("grid_import","grid_export","pv")]
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if not set(["utc_timestamp","interpolated",*fields])<=set(reader.fieldnames or []):raise ValueError("Missing required columns")
    days=defaultdict(dict);bad=defaultdict(set);counts=Counter();prev=None;prev_values=None;prev_marked=False
    # Provider's processing notebook resamples cumulative values with .last().
    # Difference consecutive endpoints; reject either marked endpoint.
    number=int(re.search(r"(\d+)$",prefix).group(1))
    aliases=[prefix.lower(),f"residential_{number:03d}",f"residential{number}"]
    for r in reader:
        t=parse_timestamp(r["utc_timestamp"]);date=t.date().isoformat()
        if prev is not None and t<=prev:raise ValueError("Duplicate or nonmonotonic timestamp")
        marker=(r["interpolated"] or "").lower()
        marked=any(alias in marker for alias in aliases)
        try:
            vals=[float(r[k]) for k in fields]
            if not all(math.isfinite(v) and v>=0 for v in vals):raise ValueError()
        except (ValueError,TypeError):
            vals=None
        if prev is None or t-prev!=dt.timedelta(hours=1):
            bad[date].add("missing_previous_endpoint")
        elif marked or prev_marked:
            bad[date].add("provider_interpolated")
        elif vals is None or prev_values is None:
            bad[date].add("missing_or_invalid")
        else:
            try:
                imp,exp,pv=[cumulative_interval(x,y) for x,y in zip(prev_values,vals)]
                load=imp+pv-exp
                if load<-1e-9:raise ValueError()
                days[date][t.hour]={"timestamp":t.isoformat(),"import_kwh":imp,"export_kwh":exp,"solar_kw":pv,"load_kw":max(0.,load)}
            except ValueError:bad[date].add("reset_or_negative_load")
        prev=t;prev_values=vals;prev_marked=marked
    complete=[]
    for date in sorted(set(days)|set(bad)):
        if len(days[date])!=24:bad[date].add("incomplete_day")
        if bad[date]:
            for reason in bad[date]:counts[reason]+=1
        else:complete.append({"date":date,"hours":[days[date][i] for i in range(24)]})
    return complete,dict(counts)
def split(days):
    # Deterministic chronological partition, no evaluation or performance-based selection.
    n=len(days);cut1=n*50//100;cut2=n*70//100
    parts={"train":days[:cut1],"validation":days[cut1:cut2],"test":days[cut2:]}
    if len(parts["train"])<30 or len(parts["validation"])<14 or len(parts["test"])<30:raise ValueError("Insufficient complete disjoint days")
    assert parts["train"][-1]["date"]<parts["validation"][0]["date"]<=parts["validation"][-1]["date"]<parts["test"][0]["date"]
    return parts
def inspect():
    raw=download(CSV_URL,30_000_000);meta_raw=download(META_URL,2_000_000);meta=json.loads(meta_raw)
    assert meta["version"]=="2020-04-15" and any(x["id"]=="CC-BY-4.0" for x in meta["licenses"])
    coverage={};series={}
    for prefix in CANDIDATES:
        d,e=windows(raw,prefix);series[prefix]=d
        coverage[prefix]={"complete_days":len(d),"first":d[0]["date"] if d else None,"last":d[-1]["date"] if d else None,"exclusions":e}
    chosen=max(CANDIDATES,key=lambda x:len(series[x]));parts=split(series[chosen])
    manifest={"source":CSV_URL,"metadata":META_URL,"license":"CC-BY-4.0","sha256":sha(raw),"metadata_sha256":sha(meta_raw),"bytes":len(raw),"coverage":coverage,"chosen":chosen,"selection":"largest number of complete non-interpolated days among residential3/4/6; ties in stated order; 50/20/30 chronological split","splits":{k:{"days":len(v),"first":v[0]["date"],"last":v[-1]["date"]} for k,v in parts.items()}}
    frozen=Path("docs/evidence/data-manifest.json")
    if frozen.exists() and json.loads(frozen.read_text())!=manifest:raise ValueError("Frozen data manifest mismatch")
    return manifest,parts
def main():
    m,p=inspect()
    Path("data-manifest.json").write_text(json.dumps(m,indent=2)+"\n")
    Path("measured-days.json").write_text(json.dumps({"manifest":m,"days":p},separators=(",",":"))+"\n")
    print("DATA_INSPECTION="+json.dumps(m,separators=(",",":")))
if __name__=="__main__":main()
