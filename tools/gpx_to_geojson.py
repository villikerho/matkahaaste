import argparse
import json
import math
from pathlib import Path

import gpxpy


def get_coordinates(point):

    coordinates = [
        point.longitude,
        point.latitude
    ]

    elevation = point.elevation

    if elevation is not None and math.isfinite(elevation):
        coordinates.append(elevation)

    return coordinates


def convert_gpx(input_file, output_file):

    with open(input_file, "r", encoding="utf-8") as f:
        gpx = gpxpy.parse(f)

    segments = []

    # Read GPX tracks
    for track in gpx.tracks:
        for segment in track.segments:
            if segment.points:
                segments.append([
                    get_coordinates(point)
                    for point in segment.points
                ])

    # Read GPX routes if no tracks exist
    if not segments:
        for route in gpx.routes:
            if route.points:
                segments.append([
                    get_coordinates(point)
                    for point in route.points
                ])

    if not segments:
        raise ValueError("No route points found in GPX file")

    if len(segments) > 1:
        print(
            "WARNING: Multiple segments found. "
            "Segments will be connected."
        )

    coordinates = [
        point
        for segment in segments
        for point in segment
    ]

    if len(coordinates) < 2:
        raise ValueError("Not enough route points")

    elevation_count = sum(
        1 for point in coordinates
        if len(point) == 3
    )

    geojson = {
        "type": "Feature",
        "properties": {
            "name": Path(input_file).stem,
            "has_elevation": elevation_count > 0
        },
        "geometry": {
            "type": "LineString",
            "coordinates": coordinates
        }
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(
            geojson,
            f,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        )

    print(f"Segments: {len(segments)}")
    print(f"Route points: {len(coordinates)}")
    print(f"Points with elevation: {elevation_count}")
    print(
        f"Points without elevation: "
        f"{len(coordinates) - elevation_count}"
    )
    print(f"GeoJSON saved to: {output_file}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Convert GPX route to GeoJSON"
    )

    parser.add_argument("input")
    parser.add_argument("output")

    args = parser.parse_args()

    convert_gpx(args.input, args.output)
    