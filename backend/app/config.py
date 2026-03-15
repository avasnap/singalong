from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BASE_DIR / "storage"
UPLOAD_DIR = STORAGE_DIR / "uploads"
SEPARATED_DIR = STORAGE_DIR / "separated"
RECORDINGS_DIR = STORAGE_DIR / "recordings"
DATABASE_URL = f"sqlite:///{STORAGE_DIR / 'singalong.db'}"

# Pitch detection settings
PYIN_FMIN = 65.0  # C2
PYIN_FMAX = 1047.0  # C6
HOP_LENGTH = 512
SR = 22050

# Scoring
CENT_THRESHOLD = 50  # Half semitone — "in tune" threshold

# Ensure directories exist
for d in [UPLOAD_DIR, SEPARATED_DIR, RECORDINGS_DIR]:
    d.mkdir(parents=True, exist_ok=True)
