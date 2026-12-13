#!/usr/bin/env python3
import hashlib
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

KODI_ADDONS = Path("/home/jakob/.kodi/addons")
REPO_OUT = Path("/home/jakob/repo.victoria")

# Map each add-on ID to its source folder
ADDON_SOURCES = {
    "skin.victoria": KODI_ADDONS / "skin.victoria",
    "plugin.video.victoria.helper": KODI_ADDONS / "plugin.video.victoria.helper",
    "repository.victoria": REPO_OUT / "src_repo",
}

EXCLUDE_DIRS = {"__pycache__", ".git", ".github", ".vscode"}
EXCLUDE_EXTS = {".pyc", ".pyo", ".bak"}

def build():
    REPO_OUT.mkdir(parents=True, exist_ok=True)
    addons_xml_parts = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n']

    for addon_id, src_dir in ADDON_SOURCES.items():
        addon_xml_path = src_dir / "addon.xml"
        if not addon_xml_path.exists():
            print(f"[SKIP] Missing {addon_xml_path}")
            continue

        raw_xml = addon_xml_path.read_text(encoding="utf-8")
        root = ET.fromstring(raw_xml)
        version = root.attrib["version"]

        clean_xml = re.sub(r"<\?xml[^>]+\?>\s*", "", raw_xml).strip()
        addons_xml_parts.append(clean_xml + "\n")

        out_subdir = REPO_OUT / addon_id
        out_subdir.mkdir(parents=True, exist_ok=True)

        for old_zip in out_subdir.glob(f"{addon_id}-*.zip"):
            old_zip.unlink()

        zip_path = out_subdir / f"{addon_id}-{version}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for root_dir, dirs, files in os.walk(src_dir):
                dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
                for file in files:
                    if Path(file).suffix in EXCLUDE_EXTS:
                        continue
                    full_path = Path(root_dir) / file
                    arcname = Path(addon_id) / full_path.relative_to(src_dir)
                    zf.write(full_path, arcname)

        print(f"[OK] Packaged {zip_path.name}")

    addons_xml_parts.append("</addons>\n")
    addons_xml_content = "".join(addons_xml_parts)

    (REPO_OUT / "addons.xml").write_text(addons_xml_content, encoding="utf-8")
    md5_hash = hashlib.md5(addons_xml_content.encode("utf-8")).hexdigest()
    (REPO_OUT / "addons.xml.md5").write_text(md5_hash + "\n", encoding="utf-8")
    print(f"[OK] Generated addons.xml and addons.xml.md5 ({md5_hash})")

if __name__ == "__main__":
    build()
