import asyncio
import os
import traceback

from dotenv import load_dotenv
load_dotenv()  # must run before any SDK imports so ANTHROPIC_API_KEY is in os.environ

from src.places_agent.agent import industrial_agent
from src.places_agent.config import settings
from src.places_agent.models import NearestIndustrialResult
from src.places_agent.tools import IndustrialSearchDeps
from src.places_agent.utils import print_summary, save_results

# Edit this list to change search locations
COORDINATES: list[tuple[float, float]] = [
    (0.3065927, 32.5138675),
    (0.3099562, 32.5164978),
    (0.3059263, 32.5146994),
    (0.3065186, 32.5149554),
    (0.3098595, 32.5171084),
    (0.2981931, 32.5257828),
    (0.3262662, 32.5347212),
]


async def run() -> list[dict]:
    deps = IndustrialSearchDeps(google_api_key=settings.google_places_api_key)
    all_results: list[dict] = []

    print("\n" + "=" * 80)
    print("INDUSTRIAL FACILITY FINDER")
    print("=" * 80)
    print(f"Search radius : {settings.search_radius_meters}m")
    print(f"Locations     : {len(COORDINATES)}")
    print(f"Model         : {settings.model}")

    for i, (lat, lng) in enumerate(COORDINATES, 1):
        print(f"\n{'='*80}")
        print(f"Location {i}/{len(COORDINATES)}: ({lat}, {lng})")
        print("=" * 80)

        try:
            result = await industrial_agent.run(
                f"""Search for places near latitude {lat}, longitude {lng}.

Use search_nearby_places to fetch all places within the search radius.
Identify ALL industrial facilities and return a complete NearestIndustrialResult
with all_industrial_places sorted by distance (nearest first).""",
                deps=deps,
            )

            if not hasattr(result, "output"):
                raise ValueError("Agent result missing 'output' attribute")

            data = result.output
            if not isinstance(data, NearestIndustrialResult):
                raise TypeError(f"Expected NearestIndustrialResult, got {type(data)}")

            result_dict = data.model_dump()
            all_results.append(result_dict)

            print(f"\nResults:")
            print(f"  Total places       : {result_dict['total_places_found']}")
            print(f"  Industrial found   : {result_dict['total_industrial_found']}")

            industrial = result_dict.get("all_industrial_places", [])
            if industrial:
                print("\nIndustrial facilities (nearest first):")
                conf_tag = {"HIGH": "[H]", "MEDIUM": "[M]", "LOW": "[L]"}
                for rank, place in enumerate(industrial, 1):
                    tag = conf_tag.get(place.get("confidence", ""), "[ ]")
                    marker = ">>>" if rank == 1 else f"  {rank}."
                    print(
                        f"  {marker} {place['name']}  "
                        f"{place['distance_km']} km  "
                        f"{place['industrial_type']}  "
                        f"{tag} {place['confidence']}"
                    )
            else:
                print("  No industrial facilities found")

        except Exception as e:
            print(f"\nERROR: {type(e).__name__}: {e}")
            traceback.print_exc()
            all_results.append({
                "search_center": {"latitude": lat, "longitude": lng},
                "total_places_found": 0,
                "total_industrial_found": 0,
                "nearest_industrial_place": None,
                "all_industrial_places": [],
                "error": f"{type(e).__name__}: {e}",
            })

    return all_results


async def main() -> None:
    results = await run()
    json_path, csv_path = save_results(results, output_dir=settings.output_dir)
    print(f"\nSaved results:")
    print(f"  {json_path}")
    print(f"  {csv_path}")
    print_summary(results)


if __name__ == "__main__":
    asyncio.run(main())
