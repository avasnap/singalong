#!/usr/bin/env python3
"""
Test different energy thresholds to find the optimal one.
Usage: python test_energy_threshold.py <song_id>
"""
import sys
import json
from pathlib import Path

from app.database import SessionLocal
from app.models import Song
from app.services.pitch_optimizer import PitchConfig, generate_test_report, print_report
from app.services.pitch import extract_pitch


def main():
    if len(sys.argv) < 2:
        print("Usage: python test_energy_threshold.py <song_id>")
        return

    song_id = sys.argv[1]
    db = SessionLocal()

    try:
        song = db.get(Song, song_id)
        if not song or not song.vocals_path:
            print(f"❌ Song {song_id} not found or has no vocals")
            return

        print(f"🔬 Testing energy thresholds for: {song.title}\n")

        # Test different energy thresholds with voicing_threshold=0.1
        energy_thresholds = [0.01, 0.02, 0.03, 0.05, 0.1]

        configs = [
            PitchConfig(f"Energy {et}", "htdemucs", 0.1)  # voicing=0.1, we'll vary energy
            for et in energy_thresholds
        ]

        # Generate test report with energy variations
        configs_and_pitches = []
        for config, energy_thresh in zip(configs, energy_thresholds):
            print(f"  Testing energy_threshold={energy_thresh}...")
            pitches = extract_pitch(
                song.vocals_path,
                voicing_threshold=0.1,
                energy_threshold=energy_thresh
            )
            configs_and_pitches.append((config, pitches))

        # Find disagreement regions
        from app.services.pitch_optimizer import find_disagreement_regions, print_report
        disagreement_zones = find_disagreement_regions(configs_and_pitches)

        # Build and save report
        from pathlib import Path
        report = {
            "song_id": song_id,
            "num_configs": len(configs),
            "configs": [
                {
                    "name": c.name,
                    "separation_model": c.separation_model,
                    "voicing_threshold": c.voicing_threshold,
                }
                for c in configs
            ],
            "disagreement_zones": disagreement_zones,
            "summary": {
                "total_zones_tested": len(disagreement_zones),
                "highest_disagreement": (
                    disagreement_zones[0]["disagreement_score"]
                    if disagreement_zones else 0
                ),
                "top_problem_zones": disagreement_zones[:10],
            }
        }

        # Save JSON report for HTML tester
        report_path = Path(f"pitch_test_report_{song_id}.json")
        with open(report_path, "w") as f:
            import json
            json.dump(report, f, indent=2)
        print(f"\n✅ Report saved to {report_path}")

        print_report(report)

        print(f"\n📌 NEXT STEPS:")
        print(f"   1. Open http://localhost:8002/pitch_tester.html?song={song_id}&type=energy")
        print(f"   2. Listen to the zones and decide which energy threshold rejects bleed best")
        print(f"   3. Tell me the winning energy threshold (0.01, 0.02, 0.03, 0.05, or 0.1)")

    finally:
        db.close()


if __name__ == "__main__":
    main()
