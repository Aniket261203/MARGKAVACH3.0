from PIL import Image
from PIL.ExifTags import GPSTAGS, TAGS


def get_exif_data(image_path):
    """Returns decoded EXIF metadata, including decoded GPS tags."""
    exif_data = {}
    with Image.open(image_path) as image:
        info = image.getexif()
        if not info:
            return exif_data

        for tag, value in info.items():
            decoded = TAGS.get(tag, tag)
            if decoded == "GPSInfo":
                gps_data = {}
                for gps_tag, gps_value in value.items():
                    sub_tag = GPSTAGS.get(gps_tag, gps_tag)
                    gps_data[sub_tag] = gps_value
                exif_data["GPSInfo"] = gps_data
            else:
                exif_data[decoded] = value

        if "GPSInfo" not in exif_data and hasattr(info, "get_ifd"):
            gps_info = info.get_ifd(0x8825)
            if gps_info:
                exif_data["GPSInfo"] = {
                    GPSTAGS.get(tag, tag): value
                    for tag, value in gps_info.items()
                }

    return exif_data


def convert_to_degrees(value):
    """Converts a GPS coordinate in degrees/minutes/seconds to decimal."""
    degrees, minutes, seconds = (float(component) for component in value)
    return degrees + minutes / 60.0 + seconds / 3600.0


def extract_lat_lon(image_path):
    """
    Extracts latitude and longitude from image EXIF metadata.
    Returns (latitude, longitude), or (None, None) when unavailable.
    """
    exif_data = get_exif_data(image_path)
    gps_info = exif_data.get("GPSInfo")
    if not gps_info:
        return None, None

    gps_latitude = gps_info.get("GPSLatitude")
    gps_latitude_ref = gps_info.get("GPSLatitudeRef")
    gps_longitude = gps_info.get("GPSLongitude")
    gps_longitude_ref = gps_info.get("GPSLongitudeRef")
    if not all(
        (gps_latitude, gps_latitude_ref, gps_longitude, gps_longitude_ref)
    ):
        return None, None

    if isinstance(gps_latitude_ref, bytes):
        gps_latitude_ref = gps_latitude_ref.decode("ascii")
    if isinstance(gps_longitude_ref, bytes):
        gps_longitude_ref = gps_longitude_ref.decode("ascii")

    latitude = convert_to_degrees(gps_latitude)
    longitude = convert_to_degrees(gps_longitude)
    if gps_latitude_ref.upper() != "N":
        latitude = -latitude
    if gps_longitude_ref.upper() != "E":
        longitude = -longitude

    return round(latitude, 6), round(longitude, 6)