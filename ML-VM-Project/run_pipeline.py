"""
=================================================================
END-TO-END ML TRAINING PIPELINE
=================================================================
This script does 3 things, in order, in one run:
  1. PULL   -> Discovers every VM in your subscription and pulls
               their CPU/Network metrics from Azure Monitor
  2. LABEL  -> Reshapes the data and marks which time windows
               count as "risk" vs "normal" (this becomes the
               target the model learns to predict)
  3. TRAIN  -> Trains a Random Forest model on the labeled data
               and saves it to disk as vm_failure_model.pkl

Run this whenever you want to refresh/retrain the model with
the latest data from Azure (e.g., after adding a new VM, or
after running more stress tests).

Usage:  python run_pipeline.py
=================================================================
"""

import pandas as pd
from azure.identity import AzureCliCredential
from azure.mgmt.monitor import MonitorManagementClient
from azure.mgmt.compute import ComputeManagementClient
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, confusion_matrix, classification_report
import joblib

# =========================================================
# SETUP: Authenticate once, reuse everywhere below
# =========================================================
# AzureCliCredential reuses the login you already did via `az login`
# in your terminal -- no separate password/token needed here.
credential = AzureCliCredential()

# Your Azure subscription ID (same for all VMs, regardless of
# which resource group they live in)
subscription_id = "cd033922-2bae-4594-bf1d-a5f1def65715"

# Client used to READ METRICS (CPU, network, etc.) for any resource
monitor_client = MonitorManagementClient(credential, subscription_id)

# Client used to LIST VMs that exist in the subscription
compute_client = ComputeManagementClient(credential, subscription_id)


# =========================================================
# STEP 1: PULL METRICS FROM ALL VMs (subscription-wide)
# =========================================================
print("=" * 60)
print("STEP 1: Discovering all VMs and pulling their metrics...")
print("=" * 60)

# list_all() asks Azure "give me every VM in this subscription,
# right now" -- regardless of resource group. This means if you
# create a new VM later, this script picks it up automatically,
# with NO code changes needed.
vms = compute_client.virtual_machines.list_all()

rows = []  # will hold one row per (vm, timestamp, metric)

for vm in vms:
    vm_name = vm.name
    resource_id = vm.id  # full Azure resource ID for this specific VM
    print(f"Pulling metrics for: {vm_name}")

    # Ask Azure Monitor for this VM's metrics over the last 6 hours,
    # in 1-minute intervals (so we get enough granularity to spot
    # short spikes from stress tests)
    metrics_data = monitor_client.metrics.list(
        resource_id,
        timespan="PT6H",                 # last 6 hours
        interval="PT1M",                 # 1 data point per minute
        metricnames="Percentage CPU,Network In Total,Network Out Total",
        aggregation="Average"
    )

    # metrics_data.value contains one entry per metric name
    # (e.g., one for "Percentage CPU", one for "Network In Total", etc.)
    for item in metrics_data.value:
        metric_name = item.name.value
        # Each metric can have multiple time series (usually just 1 here)
        for timeserie in item.timeseries:
            # Each time series has a list of (timestamp, value) points
            for data in timeserie.data:
                if data.average is not None:
                    rows.append({
                        "vm_name": vm_name,
                        "timestamp": data.time_stamp,
                        "metric": metric_name,
                        "value": data.average
                    })

# Convert the collected rows into a DataFrame and save to disk.
# This CSV is "long format" -- one row per single metric reading.
raw_df = pd.DataFrame(rows)
raw_df.to_csv("vm_metrics_raw.csv", index=False)
print(f"Saved {len(raw_df)} raw rows from {raw_df['vm_name'].nunique()} VM(s) to vm_metrics_raw.csv\n")


# =========================================================
# STEP 2: LABEL THE DATA
# =========================================================
print("=" * 60)
print("STEP 2: Labeling data...")
print("=" * 60)

# Re-read the raw CSV (also works if you re-run just this part later)
df = pd.read_csv("vm_metrics_raw.csv", parse_dates=["timestamp"])

# Reshape from "long" format (one row per metric reading) to
# "wide" format (one row per vm+timestamp, with each metric as
# its own column) -- this is what a model needs as input.
pivot_df = df.pivot_table(
    index=["vm_name", "timestamp"],
    columns="metric",
    values="value"
).reset_index()

# Sort so that, per VM, timestamps are in order (needed for the
# "look into the future" logic below to work correctly)
pivot_df = pivot_df.sort_values(["vm_name", "timestamp"]).reset_index(drop=True)

# Rename the messy Azure metric names into simple column names
pivot_df = pivot_df.rename(columns={
    "Percentage CPU": "cpu_percent",
    "Network In Total": "network_in",
    "Network Out Total": "network_out"
})

# Fill any small gaps in the data (a missing minute here or there)
# by carrying the last known value forward, then backward for any
# gap at the very start
pivot_df = pivot_df.ffill().bfill()

# ---- Labeling rule ----
# For each row (a specific VM at a specific minute), look 5 minutes
# INTO THE FUTURE for that SAME VM. If CPU crosses 70% at any point
# in that window, label the CURRENT row as "risk = 1".
# This simulates "predicting an upcoming spike before it happens".
LOOKAHEAD_MINUTES = 5
CPU_THRESHOLD = 70

# Important: group by vm_name first, so we never look into the
# future of a DIFFERENT VM by mistake when computing this.
def label_group(group):
    group = group.sort_values("timestamp")
    group["future_max_cpu"] = group["cpu_percent"][::-1].rolling(
        window=LOOKAHEAD_MINUTES, min_periods=1
    ).max()[::-1]
    group["risk_label"] = (group["future_max_cpu"] >= CPU_THRESHOLD).astype(int)
    return group.drop(columns=["future_max_cpu"])

pivot_df = pivot_df.groupby("vm_name", group_keys=False).apply(label_group)

# Save the final labeled dataset
pivot_df.to_csv("vm_metrics_labeled.csv", index=False)
print(f"Saved {len(pivot_df)} labeled rows to vm_metrics_labeled.csv")
print(pivot_df["risk_label"].value_counts())
print()


# =========================================================
# STEP 3: TRAIN THE MODEL
# =========================================================
print("=" * 60)
print("STEP 3: Training model...")
print("=" * 60)

# These are the inputs (symptoms) the model learns from.
# Note: vm_name is NOT a feature -- the model predicts risk based
# purely on metric values, not on which VM it came from.
FEATURES = ["cpu_percent", "network_in", "network_out"]
X = pivot_df[FEATURES]
y = pivot_df["risk_label"]

# Split into training data (80%, used to teach the model) and
# test data (20%, held back to check if it actually learned,
# on data it has never seen). stratify=y keeps a fair mix of
# risk/normal rows in both halves, since risk rows are rare.
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# class_weight="balanced" tells the model to pay extra attention
# to the rare "risk" class, so it doesn't just lazily predict
# "normal" every time and still look accurate.
model = RandomForestClassifier(n_estimators=100, random_state=42, class_weight="balanced")
model.fit(X_train, y_train)

# Evaluate on the held-out test set
y_pred = model.predict(X_test)

print("Accuracy:", accuracy_score(y_test, y_pred))
print("Precision:", precision_score(y_test, y_pred, zero_division=0))
print("Recall:", recall_score(y_test, y_pred, zero_division=0))
print("\nConfusion Matrix:\n", confusion_matrix(y_test, y_pred))
print("\nFull Report:\n", classification_report(y_test, y_pred, zero_division=0))

# Save the trained model to disk -- this .pkl file is what the
# FastAPI app (app.py) loads to serve live predictions.
joblib.dump(model, "vm_failure_model.pkl")
print("\nModel saved as vm_failure_model.pkl")

print("\n" + "=" * 60)
print("PIPELINE COMPLETE ✅")
print("=" * 60)