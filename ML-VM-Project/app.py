from fastapi import FastAPI
from pydantic import BaseModel
import joblib
import pandas as pd
from db_helper import insert_prediction

model = joblib.load("vm_failure_model.pkl")

app = FastAPI(title="VM Failure Prediction API")

class VMMetrics(BaseModel):
    vm_name: str
    cpu_percent: float
    network_in: float
    network_out: float

@app.post("/predict")
def predict(metrics: VMMetrics):
    input_df = pd.DataFrame([{
        "cpu_percent": metrics.cpu_percent,
        "network_in": metrics.network_in,
        "network_out": metrics.network_out
    }])

    prediction = model.predict(input_df)[0]
    probability = model.predict_proba(input_df)[0][1]
    risk_level = "High" if prediction == 1 else "Low"

    # ---- Log this prediction into the database ----
    insert_prediction(
        vm_name=metrics.vm_name,
        cpu_percent=metrics.cpu_percent,
        network_in=metrics.network_in,
        network_out=metrics.network_out,
        risk_prediction=int(prediction),
        risk_probability=round(float(probability), 3),
        risk_level=risk_level
    )

    return {
        "vm_name": metrics.vm_name,
        "risk_prediction": int(prediction),
        "risk_probability": round(float(probability), 3),
        "risk_level": risk_level
    }

@app.get("/")
def root():
    return {"status": "VM Failure Prediction API is running"}