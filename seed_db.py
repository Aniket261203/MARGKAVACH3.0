import random
from datetime import datetime, timedelta

from database import init_db, save_detection


def seed_sample_data():
    init_db()

    # Representative locations across major Indian National & State Highways
    locations = [
        ("Delhi NH-44", 28.6139, 77.2090),
        ("Mumbai NH-48", 19.0760, 72.8777),
        ("Bengaluru NH-44", 12.9716, 77.5946),
        ("Kolkata NH-19", 22.5726, 88.3639),
        ("Jaipur NH-48", 26.9124, 75.7873),
    ]

    road_types = [
        "National Highway (NH)",
        "State Highway (SH)",
        "Urban Express Corridor",
        "Arterial City Road",
    ]

    weathers = ["Clear / Dry", "Rainy", "Night / Low Light"]

    priorities = [
        (
            "P0 - Urgent Safety Hazard",
            "High defect density (3 potholes) + Heavy traffic / "
            "water ingress risk",
        ),
        (
            "P1 - High Priority",
            "High priority road class with multiple detected defects",
        ),
        (
            "P2 - Medium Priority",
            "Isolated pothole detected; schedule routine maintenance",
        ),
        ("P3 - Low / Monitor", "Minor defect or monitor status"),
    ]

    statuses = [
        "P0 - Pending Verification",
        "Work Order Issued",
        "Repaired / Closed",
    ]

    print("🌱 Seeding multi-city defect records into database...")
    total_records = 25

    for index in range(1, total_records + 1):
        loc_name, base_lat, base_lon = random.choice(locations)
        road_cat = random.choice(road_types)
        priority, reason = random.choice(priorities)
        weather = random.choice(weathers)
        status = random.choice(statuses)

        rand_days = random.randint(0, 14)
        ts = (
            datetime.now()
            - timedelta(
                days=rand_days,
                hours=random.randint(1, 12),
            )
        ).strftime("%Y-%m-%d %H:%M:%S")

        # Scatter coordinates within ~5 km radius of selected highway hub
        lat = base_lat + random.uniform(-0.05, 0.05)
        lon = base_lon + random.uniform(-0.05, 0.05)

        save_detection(
            {
                "timestamp": ts,
                "source_type": random.choice(["Uploaded Image", "Live Webcam"]),
                "image_name": f"inspection_sample_{index}.jpg",
                "road_category": road_cat,
                "road_name": (
                    f"{loc_name} Segment-{random.randint(1, 9)}"
                ),
                "pothole_count": random.randint(1, 4),
                "confidence": round(random.uniform(0.75, 0.98), 2),
                "latitude": round(lat, 6),
                "longitude": round(lon, 6),
                "priority": priority,
                "priority_reason": reason,
                "status": status,
                "evidence_path": "",
            }
        )

    print(
        f"✅ Successfully inserted {total_records} "
        "multi-location defect records into database!"
    )


if __name__ == "__main__":
    seed_sample_data()
