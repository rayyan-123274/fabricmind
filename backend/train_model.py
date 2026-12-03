import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.preprocessing import LabelEncoder
import joblib
from pathlib import Path

# Demo training dataset
data = {
    "fabric_type": [
        "Cotton", "Cotton", "Cotton", "Polyester",
        "Polyester", "Polyester", "Silk", "Silk",
        "Wool", "Wool", "Blended", "Blended",
        "Cotton", "Polyester", "Silk", "Wool",
        "Blended", "Cotton", "Polyester", "Wool"
    ],
    "gsm": [
        180, 220, 150, 160, 200,
        190, 100, 120, 300, 280,
        200, 210, 170, 180, 110,
        320, 190, 230, 210, 290
    ],
    "temperature": [
        30, 45, 28, 32, 42,
        35, 29, 44, 31, 43,
        33, 46, 27, 30, 31,
        29, 34, 41, 33, 30
    ],
    "humidity": [
        60, 85, 55, 65, 90,
        70, 50, 88, 62, 86,
        68, 91, 58, 66, 52,
        64, 69, 87, 61, 63
    ],
    "machine_speed": [
        1200, 1500, 1000, 1100, 1600,
        1250, 900, 1400, 1000, 1550,
        1150, 1650, 950, 1200, 850,
        1050, 1300, 1450, 1100, 1000
    ],
    "quality": [
        "Good", "Needs Inspection", "Good",
        "Good", "Needs Inspection", "Good",
        "Good", "Needs Inspection", "Good",
        "Needs Inspection", "Good", "Needs Inspection",
        "Good", "Good", "Good", "Good",
        "Good", "Good", "Needs Inspection",
        "Good"
    ]
}

df = pd.DataFrame(data)

# Encode fabric type
encoder = LabelEncoder()
df["fabric_type"] = encoder.fit_transform(df["fabric_type"])

X = df[
    ["fabric_type", "gsm", "temperature", "humidity", "machine_speed"]
]

y = df["quality"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.25,
    random_state=42,
    stratify=y
)

model = RandomForestClassifier(
    n_estimators=100,
    random_state=42
)

model.fit(X_train, y_train)

predictions = model.predict(X_test)

accuracy = accuracy_score(y_test, predictions)

backend_folder = Path(__file__).resolve().parent

joblib.dump(
    {
        "model": model,
        "encoder": encoder,
        "features": list(X.columns)
    },
    backend_folder / "fabricmind_model.joblib"
)

print("FabricMind AI model trained successfully!")
print(f"Test accuracy on demo data: {accuracy:.2%}")
print("Model saved as fabricmind_model.joblib")
print("IMPORTANT: This is a demonstration dataset, not real factory data.")