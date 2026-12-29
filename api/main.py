from pathlib import Path
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse

DATA = Path(__file__).parent / "data"

icbs = pd.read_csv(DATA / "gold_icb_summary.csv", dtype={"icb_code": str})
medicines = pd.read_csv(DATA / "gold_chemical_summary.csv", dtype={"chemical_code": str})
practices = pd.read_csv(DATA / "gold_gp_antibiotics.csv", dtype={"practice_code": str})

app = FastAPI(title="NHS Prescribing Insights API")


@app.get("/")
def home():
    return {"message": "NHS Prescribing Insights API", "month": "2026-10"}

@app.get("/icbs")
def list_icbs():
    meds = icbs[(icbs["product_type"] == "Medicine") & (icbs["icb_code"] != "-")]
    meds = meds.sort_values("actual_cost", ascending=False)
    columns = ["icb_code", "icb_name", "region_name", "items", "actual_cost", "cost_per_item", "practices"]
    return meds[columns].to_dict(orient="records") 

@app.get("/icbs/{icb_code}")
def get_icb(icb_code: str):
    rows = icbs[(icbs["icb_code"] == icb_code.upper()) & (icbs["product_type"] == "Medicine")]
    if rows.empty:
        raise HTTPException(status_code=404, detail=f"ICB {icb_code} not found")
    return rows.iloc[0].to_dict()

@app.get("/medicines/top")
def top_medicines(limit: int = Query(10, ge=1, le=100)):
    top = medicines.sort_values("actual_cost", ascending=False).head(limit)
    total = medicines["actual_cost"].sum()
    top = top.assign(share_pct=(top["actual_cost"] / total * 100).round(2))
    columns = ["chemical_code", "chemical_name", "bnf_chapter", "items", "actual_cost", "cost_per_item", "share_pct"]
    return top[columns].to_dict(orient="records")

@app.get("/antibiotics/flagged")
def flagged_practices(icb: str | None = None):
    flagged = practices[practices["high_per_patient"] & practices["high_star_pu"]]
    if icb:
        flagged = flagged[flagged["icb_name"].str.contains(icb, case=False, regex=False)]
    flagged = flagged.sort_values("abx_per_1000_star_pu", ascending=False)
    columns = ["practice_code", "practice_name", "icb_name", "list_size",
               "abx_per_1000", "abx_per_1000_star_pu"]
    return {"count": len(flagged), "practices": flagged[columns].to_dict(orient="records")}

@app.get("/app")
def web_page():
    return FileResponse(Path(__file__).parent / "static" / "index.html")