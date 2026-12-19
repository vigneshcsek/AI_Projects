from azure.identity import AzureCliCredential
from azure.mgmt.monitor import MonitorManagementClient
import pandas as pd

# ---- STEP 1: Authenticate ----
credential = AzureCliCredential()
subscription_id = "cd033922-2bae-4594-bf1d-a5f1def65715"

client = MonitorManagementClient(credential, subscription_id)

# ---- STEP 2: Your VM's Resource ID ----
resource_id = "/subscriptions/cd033922-2bae-4594-bf1d-a5f1def65715/resourceGroups/ml-vm-project_GenAi-rg/providers/Microsoft.Compute/virtualMachines/ml-test-vm1"

# ---- STEP 3: Query metrics ----
metrics_data = client.metrics.list(
    resource_id,
    timespan="PT2H",           # last 2 hours
    interval="PT1M",           # 1-minute intervals
    metricnames="Percentage CPU,Network In Total,Network Out Total",
    aggregation="Average"
)

# ---- STEP 4: Convert to a clean table ----
rows = []
for item in metrics_data.value:
    metric_name = item.name.value
    for timeserie in item.timeseries:
        for data in timeserie.data:
            if data.average is not None:
                rows.append({
                    "timestamp": data.time_stamp,
                    "metric": metric_name,
                    "value": data.average
                })

df = pd.DataFrame(rows)
df.to_csv("vm_metrics_raw.csv", index=False)
print("Saved", len(df), "rows to vm_metrics_raw.csv")
print(df.head())