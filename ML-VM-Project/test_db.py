from db_helper import insert_prediction

insert_prediction("test-vm", 85.0, 50000, 60000, 1, 0.87, "High")
print("Test row inserted successfully!")