from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from core.calculator import calculate, SKU_DATA

app = FastAPI(title="Furlenco Sustainability API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class CalcRequest(BaseModel):
    items: Dict[str, int]
    reuse_rate: float = 2.8

@app.post("/calculate")
def calculate_impact(req: CalcRequest):
    result = calculate(req.items, req.reuse_rate)
    return {
        "co2_avoided_kg": result.co2_avoided_kg,
        "water_saved_liters": result.water_saved_liters,
        "trees_saved": result.trees_saved,
        "waste_diverted_kg": result.waste_diverted_kg,
        "per_item": result.per_item,
        "reuse_rate": result.reuse_rate,
        "amort_factor": result.amort_factor,
    }

@app.get("/skus")
def list_skus():
    return SKU_DATA
