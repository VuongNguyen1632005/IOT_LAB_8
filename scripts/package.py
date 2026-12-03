"""Create a small, source-only ZIP for handing in Lab 8."""

import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT.parent
NAMES = ("bai1", "bai2", "bai3", "bai4", "bai5",
         "bai1_vn", "bai2_vn", "bai3_vn")
ROOT_FILES = ("README.md", "TEST_RESULTS.md", "package.json",
              "package-lock.json", "nodered-settings.js", ".gitignore")
WOKWI_FILES = ("config.h", "diagram.json", "libraries.txt",
               "platformio.ini", "sketch.ino", "wokwi.toml")


def files_to_include():
    files = [ROOT / name for name in ROOT_FILES]
    files.append(ROOT / "firmware" / "sketch.ino")
    files.extend(sorted((ROOT / "scripts").glob("*.py")))
    files.extend(sorted((ROOT / "scripts").glob("*.cjs")))
    for name in NAMES:
        files.extend((ROOT / name / item for item in ("README.md", "flows.json")))
        files.extend((ROOT / name / "wokwi" / item for item in WOKWI_FILES))
    for file in files:
        if not file.is_file():
            raise FileNotFoundError(file)
    return files


def main():
    files = files_to_include()
    out = DEST / "lab8_submission.zip"
    number = 2
    while out.exists():
        out = DEST / f"lab8_submission_{number}.zip"
        number += 1
    manifest = []
    with ZipFile(out, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for file in files:
            relative = Path("lab8") / file.relative_to(ROOT)
            data = file.read_bytes()
            archive.writestr(relative.as_posix(), data)
            manifest.append(f"{hashlib.sha256(data).hexdigest()}  {relative.as_posix()}")
        archive.writestr("lab8/MANIFEST.sha256", "\n".join(manifest) + "\n")
    with ZipFile(out) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("ZIP CRC check failed")
    print(f"{out} | {len(files) + 1} files | {out.stat().st_size} bytes")
    print(f"SHA256 {hashlib.sha256(out.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
