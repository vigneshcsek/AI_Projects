import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, confusion_matrix, classification_report
import joblib

# ---- STEP 1: Load labeled data ----
df = pd.read_csv("vm_metrics_labeled.csv")

# ---- STEP 2: Define features (X) and target (y) ----
FEATURES = ["cpu_percent", "network_in", "network_out"]
X = df[FEATURES]
y = df["risk_label"]

# ---- STEP 3: Split into train/test sets ----
# stratify=y ensures both risk and normal rows are represented in both sets
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# ---- STEP 4: Train the model ----
model = RandomForestClassifier(n_estimators=100, random_state=42, class_weight="balanced")
model.fit(X_train, y_train)

# ---- STEP 5: Evaluate ----
y_pred = model.predict(X_test)

print("Accuracy:", accuracy_score(y_test, y_pred))
print("Precision:", precision_score(y_test, y_pred, zero_division=0))
print("Recall:", recall_score(y_test, y_pred, zero_division=0))
print("\nConfusion Matrix:\n", confusion_matrix(y_test, y_pred))
print("\nFull Report:\n", classification_report(y_test, y_pred, zero_division=0))

# ---- STEP 6: Save the trained model ----
joblib.dump(model, "vm_failure_model.pkl")
print("\nModel saved as vm_failure_model.pkl")