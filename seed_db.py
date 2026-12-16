import random
from datetime import datetime, timedelta

from database import init_db, save_detection


def seed_sample_data():
    """Adds representative sample road-defect records to the database."""
    init_db()

    roads = [
        ("National Highway (NH)", "NH-44 Expressway"),
        ("National Highway (NH)", "NH-48 Corridor"),
        ("State Highway (SH)", "SH-1 State Highway"),
        ("Urban Road", "MG Road Sector 14"),
        ("Rural Road", "Village Link Road 5"),
    ]
    priorities = [
        (
            "P0 - Urgent Safety Hazard",
            "High defect density (3 potholes) + Rainy weather / "
            "water ingress risk",
        ),
        (
            "P1 - High Priority",
            "High priority road class (National Highway (NH)) with "
            "2 detected defect(s)",
        ),
        (
            "P2 - Medium Priority",
            "Isolated pothole detected; schedule routine repair",
        ),
        ("P3 - Low / Monitor", "Minor defect or monitor status"),
    ]
    statuses = [
        "P0 - Pending Verification",
        "Work Order Issued",
        "Repaired / Closed",
    ]
    base_latitude, base_longitude = 28.6139, 77.2090

    print("Seeding sample defect records into the database...")
    for index in range(1, 16):
        road_category, road_name = random.choice(roads)
        priority, reason = random.choice(priorities)
        status = random.choice(statuses)

        random_days = random.randint(0, 14)
        timestamp = (
            datetime.now()
            - timedelta(
                days=random_days,
                hours=random.randint(1, 12),
            )
        ).strftime("%Y-%m-%d %H:%M:%S")
        latitude = base_latitude + random.uniform(-0.08, 0.08)
        longitude = base_longitude + random.uniform(-0.08, 0.08)

        save_detection(
            {
                "timestamp": timestamp,
                "source_type": random.choice(["Uploaded Image", "Live Webcam"]),
                "image_name": f"inspection_sample_{index}.jpg",
                "road_category": road_category,
                "road_name": road_name,
                "pothole_count": random.randint(1, 4),
                "confidence": round(random.uniform(0.72, 0.96), 2),
                "latitude": round(latitude, 6),
                "longitude": round(longitude, 6),
                "priority": priority,
                "priority_reason": reason,
                "status": status,
                "evidence_path": "",
            }
        )

    print("Sample data successfully inserted into the database.")


if __name__ == "__main__":
    seed_sample_data()