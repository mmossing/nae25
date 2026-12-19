"""
Generate minimal 2D route maps for each NAE25 block using Google Maps Platform.

Outputs written to content/maps/:
  block_<low>_<high>_map_google.html  — interactive 2D terrain route map

Usage:
    python -m scripts.visualization.render_blocks_google
    python -m scripts.visualization.render_blocks_google --block block_083_085
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from dotenv import load_dotenv

from scripts.processing.blocks import get_all_blocks
from scripts.visualization.render_blocks import (
    _stage_streams,
    _load_stages_by_block,
    PALETTE
)

MAPS_DIR = Path("content/maps")

# Load environment variables
load_dotenv()

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Route Map - __BLOCK_TITLE__</title>
  <style>
    html, body, #map {
      width: 100%;
      height: 100%;
      margin: 0;
      padding: 0;
      background-color: #f4f4f5;
    }
    
    /* Clean tooltip card style */
    .map-tooltip {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      padding: 4px 6px;
      font-size: 13px;
      color: #374151;
      line-height: 1.4;
    }
    .map-tooltip strong {
      display: block;
      color: #111827;
      font-size: 14px;
      margin-bottom: 4px;
    }
  </style>
</head>
<body>
  <div id="map"></div>

  <script>
    const stages = __STAGES_JSON__;

    function initMap() {
      const map = new google.maps.Map(document.getElementById("map"), {
        mapTypeId: google.maps.MapTypeId.TERRAIN,
        zoomControl: true,
        mapTypeControl: false,
        scaleControl: true,
        streetViewControl: true,
        fullscreenControl: true,
        // Minimalist style adjustments to reduce map clutter
        styles: [
          {
            featureType: "administrative",
            elementType: "labels.text.fill",
            stylers: [{ color: "#4b5563" }]
          },
          {
            featureType: "poi",
            stylers: [{ visibility: "off" }]
          },
          {
            featureType: "road",
            elementType: "labels",
            stylers: [{ visibility: "simplified" }, { opacity: 0.6 }]
          },
          {
            featureType: "transit",
            stylers: [{ visibility: "off" }]
          }
        ]
      });

      const bounds = new google.maps.LatLngBounds();
      const infoWindow = new google.maps.InfoWindow();

      stages.forEach((stage) => {
        if (!stage.coordinates || stage.coordinates.length === 0) return;

        // Extend map bounds to cover coordinates
        stage.coordinates.forEach(pt => bounds.extend(pt));

        // 1. Draw outer white outline to pop against relief background
        const outline = new google.maps.Polyline({
          path: stage.coordinates,
          geodesic: true,
          strokeColor: "#FFFFFF",
          strokeOpacity: 0.9,
          strokeWeight: 8.5,
          map: map
        });

        // 2. Draw inner color-coded inner stage line
        const line = new google.maps.Polyline({
          path: stage.coordinates,
          geodesic: true,
          strokeColor: stage.color,
          strokeOpacity: 0.95,
          strokeWeight: 4.5,
          map: map
        });

        // 3. Hover tooltip & click popup window content
        const contentString = `
          <div class="map-tooltip">
            <strong>Stage ${stage.stage}: ${stage.depart} &rarr; ${stage.arrive}</strong>
            Distance: <b>${stage.distance_km} km</b><br>
            Elevation Gain: <b>+${stage.elevation_m} m</b>
          </div>
        `;

        const midIndex = Math.floor(stage.coordinates.length / 2);
        const midPoint = stage.coordinates[midIndex];

        // Open InfoWindow on line click
        line.addListener("click", (e) => {
          infoWindow.setContent(contentString);
          infoWindow.setPosition(e.latLng || midPoint);
          infoWindow.open(map);
        });

        // Add a hover tooltip title effect
        line.addListener("mouseover", () => {
          line.setOptions({ strokeOpacity: 1.0, strokeWeight: 5.5 });
        });
        line.addListener("mouseout", () => {
          line.setOptions({ strokeOpacity: 0.95, strokeWeight: 4.5 });
        });

        // 4. Start point indicator dot (white outline + stage color fill)
        const startPt = stage.coordinates[0];
        const startMarker = new google.maps.Marker({
          position: startPt,
          map: map,
          title: `Stage ${stage.stage} Depart: ${stage.depart}`,
          icon: {
            path: google.maps.SymbolPath.CIRCLE,
            fillColor: stage.color,
            fillOpacity: 1.0,
            strokeColor: "#FFFFFF",
            strokeWeight: 2.5,
            scale: 6
          }
        });

        startMarker.addListener("click", () => {
          infoWindow.setContent(contentString);
          infoWindow.setPosition(startPt);
          infoWindow.open(map);
        });
      });

      // Zoom and center map to show entire block path
      map.fitBounds(bounds);
    }

    // Dynamic loading checking
    const apiKey = "__ENV_API_KEY__";
    if (apiKey === "NONE" || apiKey === "") {
      document.addEventListener("DOMContentLoaded", () => {
        document.getElementById("map").innerHTML = 
          `<div style="display: flex; align-items: center; justify-content: center; height: 100%; font-family: -apple-system, BlinkMacSystemFont, sans-serif; color: #ef4444; background: #fee2e2; padding: 20px; text-align: center; border-radius: 6px;">` +
          `<div><strong style="font-size: 15px;">Google Maps API Key Missing</strong><br><span style="font-size: 12px; color: #7f1d1d; margin-top: 4px; display: block;">Please set GOOGLE_MAPS_API_KEY in your .env file to enable the map.</span></div>` +
          `</div>`;
      });
    } else {
      const script = document.createElement("script");
      script.src = `https://maps.googleapis.com/maps/api/js?key=${apiKey}&callback=initMap`;
      script.async = true;
      script.defer = true;
      document.head.appendChild(script);
    }
  </script>
</body>
</html>
"""

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--block", metavar="BLOCK_ID",
                    help="Render only this block (e.g. block_083_085)")
    args = ap.parse_args()

    MAPS_DIR.mkdir(parents=True, exist_ok=True)
    blocks = get_all_blocks()
    stages_by_block = _load_stages_by_block()

    env_api_key = os.getenv("GOOGLE_MAPS_API_KEY", "NONE")

    for block in blocks:
        bid = block["block_id"]
        if args.block and bid != args.block:
            continue
        stages = stages_by_block.get(bid, [])
        if not stages:
            print(f"  {bid}: no stages — skipping")
            continue

        print(f"\n{bid}  {block['route_label']}")

        stages_data = []
        total_dist_km = 0.0
        total_elev_gain = 0.0

        for i, row in enumerate(stages):
            result = _stage_streams(row)
            if not result:
                continue
            dist_m, alt, latlng = result
            color = PALETTE[i % len(PALETTE)]

            total_dist_km += float(row["distance_km"]) if row.get("distance_km") else 0
            total_elev_gain += float(row["elevation_m"]) if row.get("elevation_m") else 0

            # Downsample coordinates (max 800 points per stage is plenty for 2D zoom resolution)
            step = max(1, len(latlng) // 800)
            coordinates = []
            for idx in range(0, len(latlng), step):
                pt = latlng[idx]
                coordinates.append({
                    "lat": pt[0],
                    "lng": pt[1]
                })

            stages_data.append({
                "stage": int(row["stage"]),
                "depart": row["depart"],
                "arrive": row["arrive"],
                "distance_km": f"{float(row.get('distance_km', 0)):.1f}",
                "elevation_m": f"{float(row.get('elevation_m', 0)):.0f}",
                "color": color,
                "coordinates": coordinates
            })

        if not stages_data:
            print("  no coordinate streams — skipping")
            continue

        # Render template
        html_out = (
            HTML_TEMPLATE
            .replace("__BLOCK_TITLE__", block["route_label"])
            .replace("__TOTAL_DISTANCE__", f"{total_dist_km:.0f}")
            .replace("__TOTAL_ELEVATION__", f"{total_elev_gain:.0f}")
            .replace("__STAGES_JSON__", json.dumps(stages_data))
            .replace("__ENV_API_KEY__", env_api_key)
        )

        out_path = MAPS_DIR / f"{bid}_map_google.html"
        out_path.write_text(html_out, encoding="utf-8")
        print(f"  2D map → {out_path}")

    print("\nDone.")

if __name__ == "__main__":
    main()
