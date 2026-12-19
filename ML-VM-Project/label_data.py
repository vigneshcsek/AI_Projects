import pandas as pd

# ---- STEP 1: Load raw data ----
df = pd.read_csv("vm_metrics_raw.csv", parse_dates=["timestamp"])

# ---- STEP 2: Reshape (pivot) so each timestamp is one row ----
pivot_df = df.pivot_table(index="timestamp", columns="metric", values="value").reset_index()
pivot_df = pivot_df.sort_values("timestamp").reset_index(drop=True)

# Rename columns to simple names
pivot_df = pivot_df.rename(columns={
    "Percentage CPU": "cpu_percent",
    "Network In Total": "network_in",
    "Network Out Total": "network_out"
})

# ---- STEP 3: Fill any missing values (in case a metric had a gap) ----
# pivot_df = pivot_df.fillna(method="ffill").fillna(method="bfill")
pivot_df = pivot_df.ffill().bfill()

# ---- STEP 4: Create the label ----
# Rule: if CPU will cross 70% at ANY point in the NEXT 5 minutes, mark risk = 1
LOOKAHEAD_MINUTES = 5
CPU_THRESHOLD = 70

pivot_df["future_max_cpu"] = pivot_df["cpu_percent"][::-1].rolling(
    window=LOOKAHEAD_MINUTES, min_periods=1
).max()[::-1]

pivot_df["risk_label"] = (pivot_df["future_max_cpu"] >= CPU_THRESHOLD).astype(int)

# Drop helper column
pivot_df = pivot_df.drop(columns=["future_max_cpu"])

# ---- STEP 5: Save labeled dataset ----
pivot_df.to_csv("vm_metrics_labeled.csv", index=False)
print("Saved", len(pivot_df), "labeled rows")
print(pivot_df["risk_label"].value_counts())
print(pivot_df.head(10))