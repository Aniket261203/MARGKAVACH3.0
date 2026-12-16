import os

import yaml


DEFAULT_CONFIG_PATH = os.path.join(
    os.path.dirname(__file__),
    "config",
    "priority",
    "_rules.yaml",
)


def load_rules(config_path=None):
    """Safely loads YAML priority configuration rules."""
    path = config_path or DEFAULT_CONFIG_PATH
    if not os.path.exists(path):
        return {
            "confidence_threshold": 0.40,
            "high_priority_road_classes": [
                "National Highway (NH)",
                "State Highway (SH)",
            ],
        }

    with open(path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file) or {}


def calculate_priority(
    pothole_count,
    road_category,
    weather,
    is_wheel_path=False,
    confidence=0.85,
):
    """
    Calculates maintenance priority (P0 to P3) aligned with IRC:82-2023.
    Returns (priority_title, reason_explanation).
    """
    rules = load_rules()
    conf_min = rules.get("confidence_threshold", 0.40)
    high_roads = rules.get(
        "high_priority_road_classes",
        ["National Highway (NH)", "State Highway (SH)"],
    )

    if confidence < conf_min:
        return (
            "P3 - Low / Monitor",
            "Low AI confidence; manual engineer verification required",
        )

    reasons = []
    is_high_road = road_category in high_roads

    if (
        pothole_count >= 3
        or (weather == "Rainy" and pothole_count >= 1)
        or (is_wheel_path and is_high_road)
    ):
        if weather == "Rainy":
            reasons.append("Rainy weather / water ingress risk")
        if pothole_count >= 3:
            reasons.append(
                f"High defect density ({pothole_count} potholes detected)"
            )
        if is_wheel_path:
            reasons.append("Defect in direct wheel path")

        reason_str = " + ".join(reasons) if reasons else "Critical road hazard"
        return "P0 - Urgent Safety Hazard", reason_str

    if pothole_count == 2 or is_high_road:
        return (
            "P1 - High Priority",
            f"High priority road class ({road_category}) with "
            f"{pothole_count} detected defect(s)",
        )

    if pothole_count == 1:
        return (
            "P2 - Medium Priority",
            "Isolated pothole detected; schedule routine repair",
        )

    return "P3 - Low / Monitor", "Minor defect or monitor status"
