import math
import traceback
from dataclasses import dataclass

import requests
from pydantic_ai import RunContext


@dataclass
class IndustrialSearchDeps:
    google_api_key: str

    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Haversine distance in meters between two lat/lng points."""
        R = 6371000
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
        return round(R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def search_nearby_places(
    ctx: RunContext[IndustrialSearchDeps],
    latitude: float,
    longitude: float,
    radius_meters: float = 5000.0,
    max_results: int = 20,
) -> dict:
    """Search for places near a coordinate using the Google Places API (New).

    Returns enriched place data with Haversine distances pre-calculated.
    """
    print(f"  Searching Google Places API at ({latitude}, {longitude})...")

    try:
        response = requests.post(
            "https://places.googleapis.com/v1/places:searchNearby",
            headers={
                "Content-Type": "application/json",
                "X-Goog-Api-Key": ctx.deps.google_api_key,
                "X-Goog-FieldMask": (
                    "places.displayName,places.formattedAddress,"
                    "places.location,places.types,places.primaryType,places.businessStatus"
                ),
            },
            json={
                "locationRestriction": {
                    "circle": {
                        "center": {"latitude": latitude, "longitude": longitude},
                        "radius": radius_meters,
                    }
                },
                "rankPreference": "DISTANCE",
                "maxResultCount": max_results,
            },
            timeout=30,
        )

        if response.status_code != 200:
            msg = f"API returned status {response.status_code}: {response.text[:200]}"
            print(f"  ERROR: {msg}")
            return _empty_result(latitude, longitude, error=msg)

        data = response.json()

        if "error" in data:
            msg = f"API error: {data['error']}"
            print(f"  ERROR: {msg}")
            return _empty_result(latitude, longitude, error=msg)

        places = data.get("places", [])
        if not places:
            print("  WARNING: API returned 0 places (rural/empty area?)")
            return _empty_result(latitude, longitude)

        print(f"  Found {len(places)} places")

        enriched = []
        for place in places:
            try:
                place_lat = place["location"]["latitude"]
                place_lng = place["location"]["longitude"]
                dist_m = ctx.deps.calculate_distance(latitude, longitude, place_lat, place_lng)
                enriched.append({
                    "name": place.get("displayName", {}).get("text", "Unknown"),
                    "address": place.get("formattedAddress", "N/A"),
                    "location": {"latitude": place_lat, "longitude": place_lng},
                    "types": place.get("types", []),
                    "primary_type": place.get("primaryType", ""),
                    "business_status": place.get("businessStatus", "OPERATIONAL"),
                    "distance_meters": dist_m,
                    "distance_km": round(dist_m / 1000, 2),
                })
            except KeyError as e:
                print(f"  WARNING: Skipping place, missing field: {e}")

        return {
            "search_center": {"latitude": latitude, "longitude": longitude},
            "total_found": len(enriched),
            "places": enriched,
        }

    except requests.exceptions.Timeout:
        msg = "Request timeout (>30s)"
        print(f"  ERROR: {msg}")
        return _empty_result(latitude, longitude, error=msg)

    except requests.exceptions.RequestException as e:
        msg = f"Network error: {e}"
        print(f"  ERROR: {msg}")
        return _empty_result(latitude, longitude, error=msg)

    except Exception as e:
        msg = f"{type(e).__name__}: {e}"
        print(f"  ERROR: {msg}")
        traceback.print_exc()
        return _empty_result(latitude, longitude, error=msg)


def _empty_result(lat: float, lng: float, error: str = "") -> dict:
    result: dict = {
        "search_center": {"latitude": lat, "longitude": lng},
        "total_found": 0,
        "places": [],
    }
    if error:
        result["error"] = error
    return result
