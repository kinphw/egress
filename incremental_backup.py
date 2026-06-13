import os
import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path
import zipfile

BASE_DIR = Path(__file__).resolve().parent

# Configuration
# SRC_DIR = Path(r"C:\projects\reporting\src")
SRC_DIR = BASE_DIR / "src"
# DELTA_DIR = Path(r"C:\projects\reporting\delta")
DELTA_DIR = BASE_DIR / "delta"
# ARCHIVE_DIR = Path(r"C:\projects\reporting\archives")
ARCHIVE_DIR = BASE_DIR / "archives"
# SNAPSHOT_FILE = Path(r"C:\projects\reporting\snapshot\snapshot.json")
SNAPSHOT_FILE = BASE_DIR / "snapshot" / "snapshot.json"

# Hash function
def hash_file(file_path):
    hasher = hashlib.sha256()
    with open(file_path, 'rb') as f:
        while chunk := f.read(8192):
            hasher.update(chunk)
    return hasher.hexdigest()

# Get file mtime in ISO format
def get_mtime(file_path):
    return datetime.utcfromtimestamp(file_path.stat().st_mtime).isoformat()

# Load previous snapshot
def load_snapshot():
    if SNAPSHOT_FILE.exists():
        with open(SNAPSHOT_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

# Save current snapshot
def save_snapshot(snapshot):
    SNAPSHOT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(SNAPSHOT_FILE, 'w', encoding='utf-8') as f:
        json.dump(snapshot, f, indent=2, ensure_ascii=False)

# Collect changed files
def collect_delta():
    previous = load_snapshot()
    current = {}
    changed_files = []

    for root, _, files in os.walk(SRC_DIR):
        for name in files:
            full_path = Path(root) / name
            rel_path = full_path.relative_to(SRC_DIR)
            file_hash = hash_file(full_path)
            mtime = get_mtime(full_path)

            current[str(rel_path)] = {
                "hash": file_hash,
                "mtime": mtime
            }

            prev_entry = previous.get(str(rel_path))
            if not prev_entry or prev_entry.get("hash") != file_hash:
                changed_files.append((full_path, rel_path))

    return current, changed_files

# Copy changed files to delta folder
def copy_delta(changed_files):
    if DELTA_DIR.exists():
        shutil.rmtree(DELTA_DIR)
    DELTA_DIR.mkdir(parents=True)

    for full_path, rel_path in changed_files:
        target_path = DELTA_DIR / rel_path
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(full_path, target_path)

# Compress delta folder into ZIP
def zip_delta():
    now = datetime.now().strftime('%Y%m%d_%H%M')
    zip_name = ARCHIVE_DIR / f"reporting_delta_{now}.zip"
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, _, files in os.walk(DELTA_DIR):
            for name in files:
                file_path = Path(root) / name
                rel_path = file_path.relative_to(DELTA_DIR)
                zipf.write(file_path, arcname=rel_path)
    return zip_name

# Main logic
def main():
    current, changed_files = collect_delta()

    if not changed_files:
        print("[!] 변경된 파일이 없습니다. 백업을 건너뜁니다.")
        return

    print(f"[+] 변경된 파일 수: {len(changed_files)}")

    # 파일명 출력
    for _, rel_path in changed_files:
        print(f" - {rel_path}")

    copy_delta(changed_files)
    zip_path = zip_delta()
    save_snapshot(current)
    print(f"[✔] 증분 백업 완료: {zip_path.name}")

if __name__ == "__main__":
    main()