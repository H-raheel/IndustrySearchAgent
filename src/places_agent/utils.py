import csv
import json
from pathlib import Path

from .models import NearestIndustrialResult


def save_results(
    results: list[dict],
    output_dir: str = "output",
    prefix: str = "industrial_results",
) -> tuple[Path, Path]:
    """Write results to JSON and CSV files. Returns (json_path, csv_path)."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    json_path = out / f"{prefix}.json"
    csv_path = out / f"{prefix}.csv"

    json_path.write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "location_index", "search_lat", "search_lng",
            "total_places", "industrial_found",
            "rank", "name", "address", "lat", "lng",
            "distance_km", "industrial_type", "confidence", "types", "reasoning",
        ])

        for i, result in enumerate(results, 1):
            center = result.get("search_center", {})
            industrial = result.get("all_industrial_places", [])

            if industrial:
                for rank, place in enumerate(industrial, 1):
                    loc = place.get("location", {})
                    writer.writerow([
                        i,
                        center.get("latitude", 0),
                        center.get("longitude", 0),
                        result.get("total_places_found", 0),
                        result.get("total_industrial_found", 0),
                        rank,
                        place.get("name", ""),
                        place.get("address", ""),
                        loc.get("latitude", 0),
                        loc.get("longitude", 0),
                        place.get("distance_km", 0),
                        place.get("industrial_type", ""),
                        place.get("confidence", ""),
                        "|".join(place.get("types", [])),
                        place.get("reasoning", ""),
                    ])
            else:
                writer.writerow([
                    i,
                    center.get("latitude", 0),
                    center.get("longitude", 0),
                    result.get("total_places_found", 0),
                    0, 0, "NO_INDUSTRIAL_FOUND",
                    "", 0, 0, 0, "", "", "", "",
                ])

    return json_path, csv_path


def print_summary(results: list[dict]) -> None:
    """Print a formatted summary of search results to stdout."""
    from collections import Counter

    total = len(results)
    successful = sum(1 for r in results if "error" not in r)
    failed = total - successful
    locations_with_industrial = sum(
        1 for r in results if r.get("total_industrial_found", 0) > 0
    )
    total_industrial = sum(len(r.get("all_industrial_places", [])) for r in results)

    print(f"\n{'='*80}")
    print("FINAL SUMMARY")
    print("="*80)
    print(f"Locations processed : {total}")
    print(f"Successful searches : {successful}")
    if failed:
        print(f"Failed searches     : {failed}")
    print(f"\nIndustrial facilities:")
    print(f"  Locations with industrial : {locations_with_industrial}/{total}")
    print(f"  Total industrial found    : {total_industrial}")

    type_counts: Counter = Counter()
    confidence_counts: Counter = Counter()
    for result in results:
        for place in result.get("all_industrial_places", []):
            type_counts[place.get("industrial_type", "unknown")] += 1
            confidence_counts[place.get("confidence", "unknown")] += 1

    if type_counts:
        print("\nBy industrial type:")
        for itype, count in type_counts.most_common():
            print(f"  {itype}: {count}")

    if confidence_counts:
        conf_emoji = {"HIGH": "[H]", "MEDIUM": "[M]", "LOW": "[L]"}
        print("\nBy confidence:")
        for conf, count in confidence_counts.most_common():
            print(f"  {conf_emoji.get(conf, '[ ]')} {conf}: {count}")

    print("="*80)
