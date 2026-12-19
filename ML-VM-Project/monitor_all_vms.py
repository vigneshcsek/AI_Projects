from azure.identity import DefaultAzureCredential
from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.monitor import MonitorManagementClient
import requests
import os
from dotenv import load_dotenv

load_dotenv()
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL")

credential = DefaultAzureCredential()
subscription_id = "cd033922-2bae-4594-bf1d-a5f1def65715"

compute_client = ComputeManagementClient(credential, subscription_id)
monitor_client = MonitorManagementClient(credential, subscription_id)

# Internal cluster address instead of the public IP -
# Kubernetes lets services reach each other by service name
API_URL = "http://vm-failure-api-service/predict"


def send_alert(vm_name, cpu_percent, risk_probability):
    message = {
        "text": f"🚨 *HIGH RISK ALERT* 🚨\nVM: `{vm_name}`\nCPU: {cpu_percent:.1f}%\nRisk Probability: {risk_probability}\nAction recommended: investigate immediately."
    }
    try:
        requests.post(SLACK_WEBHOOK_URL, json=message)
    except Exception as e:
        print(f"Failed to send Slack alert: {e}")


vms = compute_client.virtual_machines.list_all()

print("=" * 60)
print("Scanning ALL VMs across subscription:", subscription_id)
print("=" * 60)

for vm in vms:
    vm_name = vm.name
    resource_id = vm.id

    try:
        metrics_data = monitor_client.metrics.list(
            resource_id,
            timespan="PT10M",
            interval="PT1M",
            metricnames="Percentage CPU,Network In Total,Network Out Total",
            aggregation="Average"
        )

        latest = {"cpu_percent": 0, "network_in": 0, "network_out": 0}
        name_map = {
            "Percentage CPU": "cpu_percent",
            "Network In Total": "network_in",
            "Network Out Total": "network_out"
        }

        for item in metrics_data.value:
            key = name_map.get(item.name.value)
            for ts in item.timeseries:
                points = [d.average for d in ts.data if d.average is not None]
                if points and key:
                    latest[key] = points[-1]

        payload = {"vm_name": vm_name, **latest}
        response = requests.post(API_URL, json=payload)
        result = response.json()

        print(f"VM: {vm_name:20s} | CPU: {latest['cpu_percent']:.1f}% | Risk: {result['risk_level']} ({result['risk_probability']})")

        if result["risk_level"] == "High":
            send_alert(vm_name, latest['cpu_percent'], result['risk_probability'])

    except Exception as e:
        print(f"VM: {vm_name:20s} | ERROR pulling/predicting: {e}")

print("=" * 60)
print("Scan complete.")