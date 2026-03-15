#!/usr/bin/env python
"""Reprocess uploaded songs with BS-RoFormer."""

from app.services.separation import separate_vocals

songs = [
    ('storage/uploads/3edb24fb-ece2-466e-99ff-7b297a5c57d7.mp3', '3edb24fb-ece2-466e-99ff-7b297a5c57d7'),
    ('storage/uploads/6344921d-0e51-4b5a-ac20-10f15dea01f2.mp3', '6344921d-0e51-4b5a-ac20-10f15dea01f2'),
]

for upload_path, song_id in songs:
    print(f"\n{'='*60}")
    print(f"Processing: {song_id}")
    print(f"{'='*60}")
    try:
        instrumental_path, vocals_path = separate_vocals(upload_path, song_id)
        print(f"✓ Success!")
        print(f"  Vocals: {vocals_path}")
        print(f"  Instrumental: {instrumental_path}")
    except Exception as e:
        print(f"✗ Failed: {e}")
        import traceback
        traceback.print_exc()

print("\n" + "="*60)
print("Reprocessing complete!")
print("="*60)
