"""Read-only expiry reminder for the signed catalogues persisted by the publisher."""
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish_registry import CHANNELS, checked_catalogue


def check_expiry(site, now):
    due = []
    for name in CHANNELS:
        path = site / (name + ".json")
        if name != "stable" and not path.exists() and not path.is_symlink():
            continue  # Optional catalogues only need renewal after first publication.
        _, payload = checked_catalogue(path, name, allow_expired=True)
        expires = datetime.fromtimestamp(payload["expires"], timezone.utc).isoformat()
        print(f"{name} sequence {payload['sequence']} expires {expires}")
        if payload["expires"] <= now + 7 * 86400:
            due.append(name)
            print(f"::error::Renew {name} (expires {expires}) with owner approval and a higher "
                  "sequence. See PUBLISHING.md.")
    return due


if __name__ == "__main__":
    sys.exit(bool(check_expiry(Path(sys.argv[1]), int(time.time()))))
