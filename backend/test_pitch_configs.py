#!/usr/bin/env python3
"""
Test pitch detection configurations and find optimal settings.
Usage: python test_pitch_configs.py <song_id>
"""
import sys
import json
from pathlib import Path

from app.database import SessionLocal
from app.models import Song
from app.services.pitch_optimizer import PitchConfig, generate_test_report, print_report


def main():
    if len(sys.argv) < 2:
        print("Usage: python test_pitch_configs.py <song_id>")
        print("\nExample song IDs:")
        db = SessionLocal()
        songs = db.query(Song).limit(3).all()
        for song in songs:
            print(f"  {song.id} ({song.title})")
        db.close()
        return

    song_id = sys.argv[1]
    db = SessionLocal()

    try:
        song = db.get(Song, song_id)
        if not song or not song.vocals_path:
            print(f"❌ Song {song_id} not found or has no vocals")
            return

        print(f"📊 Testing pitch detection configs for: {song.title}")
        print(f"   Vocals path: {song.vocals_path}\n")

        # Define test configurations
        configs = [
            PitchConfig("Conservative (0.7)", "htdemucs", 0.7),
            PitchConfig("Balanced (0.5)", "htdemucs", 0.5),
            PitchConfig("Permissive (0.3)", "htdemucs", 0.3),
            PitchConfig("Very Permissive (0.1)", "htdemucs", 0.1),
        ]

        # Run tests
        output_path = Path(f"pitch_test_report_{song_id}.json")
        report = generate_test_report(
            song_id,
            configs,
            song.vocals_path,
            output_path=output_path
        )

        # Print results
        print_report(report)

        print(f"\n💾 Full report saved to: {output_path}")
        print(f"\n📌 NEXT STEPS:")
        print(f"   1. Listen to the song during the time zones listed above")
        print(f"   2. For each zone, determine which config got it right")
        print(f"   3. Tell me which config performs best overall")

    finally:
        db.close()


if __name__ == "__main__":
    main()
