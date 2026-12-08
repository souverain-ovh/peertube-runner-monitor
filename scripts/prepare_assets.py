#!/usr/bin/env python3
"""Importation explicite des ressources graphiques, sans dépendance d'exécution."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
REVISION = "1179807583d55291a13604e30b6affd988d08bb4"
BASE = f"https://raw.githubusercontent.com/google/fonts/{REVISION}/ofl/"
LOGO_URL = "https://joinpeertube.org/img/logo.svg"
FONTS = {
    "web/fonts/LibreCaslonDisplay.ttf": (
        "librecaslondisplay/LibreCaslonDisplay-Regular.ttf",
        "85304456a69e0d6bb48255cf8ce73f86dc471f3d",
    ),
    "web/fonts/LibreCaslonDisplay-OFL.txt": (
        "librecaslondisplay/OFL.txt",
        "80e580640e38632d712deebc31a592dee686ec92",
    ),
    "web/fonts/LibreBaskerville.ttf": (
        "librebaskerville/LibreBaskerville%5Bwght%5D.ttf",
        "eae4eba83203138da3a3a7603b598b7ebc5a5238",
    ),
    "web/fonts/LibreBaskerville-OFL.txt": (
        "librebaskerville/OFL.txt",
        "92b1e6ca1cfa6f9dfe4ec67468596606fc334c4f",
    ),
    "web/fonts/SourceSans3.ttf": (
        "sourcesans3/SourceSans3%5Bwght%5D.ttf",
        "d259aa494fe7117141a2752a998a52c172bbd42b",
    ),
    "web/fonts/SourceSans3-OFL.txt": (
        "sourcesans3/OFL.txt",
        "50ee76cf00fbfe42fb7c74a9b95c9508dec5bb8f",
    ),
}
LOGO = "web/peertube-logo.svg"
FAVICON = "web/favicon.png"
LOCK = "docs/assets-lock.json"


def git_blob(data):
    """Empreinte Git du fichier original, comparée au dépôt amont."""
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def validate_svg(data):
    if not 0 < len(data) <= 256 * 1024:
        raise ValueError("Taille SVG inattendue")
    if re.search(rb"<!\s*(DOCTYPE|ENTITY)|<\?xml-stylesheet", data, re.I):
        raise ValueError("Déclaration XML interdite")
    root = ET.fromstring(data)
    if root.tag != "{http://www.w3.org/2000/svg}svg":
        raise ValueError("Ressource non SVG")
    for node in root.iter():
        name = node.tag.rsplit("}", 1)[-1].lower()
        if name in {
            "script",
            "foreignobject",
            "image",
            "feimage",
            "a",
            "animate",
            "animatetransform",
            "set",
        }:
            raise ValueError(f"Élément SVG interdit : {name}")
        values = list(node.attrib.values()) + [node.text or ""]
        for key, value in node.attrib.items():
            local = key.rsplit("}", 1)[-1].lower()
            if local.startswith("on") or (local in {"href", "src"} and not value.startswith("#")):
                raise ValueError("Attribut SVG actif ou externe")
        for value in values:
            if re.search(r"@import|@font-face|url\s*\(\s*['\"]?(?!#)", value, re.I):
                # Accepter uniquement les références internes à une définition SVG.
                stripped = re.sub(r"url\(\s*['\"]?#[\w.-]+['\"]?\s*\)", "", value, flags=re.I)
                if re.search(r"@import|@font-face|url\s*\(", stripped, re.I):
                    raise ValueError("Ressource CSS externe dans le SVG")


def validate_font(path, data):
    if git_blob(data) != FONTS[path][1]:
        raise ValueError(f"Empreinte Git amont incorrecte : {path}")
    if path.endswith(".ttf") and data[:4] not in {b"\x00\x01\x00\x00", b"OTTO", b"true"}:
        raise ValueError(f"Police invalide : {path}")
    if path.endswith("-OFL.txt") and b"SIL OPEN FONT LICENSE" not in data:
        raise ValueError(f"Licence OFL absente : {path}")


def manifest(files):
    return {
        "format": 1,
        "fonts_revision": REVISION,
        "files": {
            path: {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
            for path, data in sorted(files.items())
        },
    }


def check(root):
    files = {path: (root / path).read_bytes() for path in [*FONTS, LOGO, FAVICON]}
    for path in FONTS:
        validate_font(path, files[path])
    validate_svg(files[LOGO])
    if not files[FAVICON].startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Favicon non PNG")
    if json.loads((root / LOCK).read_text(encoding="utf-8")) != manifest(files):
        raise ValueError("Empreintes des ressources différentes du manifeste")


def download(url, target):
    subprocess.run(
        [
            "curl",
            "--fail",
            "--silent",
            "--show-error",
            "--location",
            "--proto",
            "=https",
            "--proto-redir",
            "=https",
            "--connect-timeout",
            "10",
            "--max-time",
            "90",
            "--max-filesize",
            "4000000",
            "--retry",
            "2",
            url,
            "-o",
            str(target),
        ],
        check=True,
    )
    return target.read_bytes()


def prepare(root):
    # Ne jamais renouveler les empreintes automatiquement après le premier import.
    if (root / LOCK).exists():
        check(root)
        print("OK : ressources déjà importées et vérifiées, aucun téléchargement.")
        return
    files = {FAVICON: (root / FAVICON).read_bytes()}
    if not files[FAVICON].startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Favicon non PNG")
    with tempfile.TemporaryDirectory() as temporary:
        target = Path(temporary) / "asset"
        for path, (remote, _) in FONTS.items():
            files[path] = download(BASE + remote, target)
            validate_font(path, files[path])
        files[LOGO] = download(LOGO_URL, target)
        validate_svg(files[LOGO])
    # Vérifier toutes les ressources avant de modifier le dépôt.
    for path, data in files.items():
        if path == FAVICON:
            continue
        dest = root / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() and dest.read_bytes() != data:
            raise ValueError(f"Ressource existante différente : {path}")
    for path, data in files.items():
        if path != FAVICON:
            (root / path).write_bytes(data)
    (root / LOCK).write_text(
        json.dumps(manifest(files), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    check(root)
    print("OK : polices figées, licences et logo importés ; 8 ressources contrôlées.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Contrôle local sans réseau")
    args = parser.parse_args()
    try:
        if args.check:
            check(ROOT)
            print("OK : 8 ressources graphiques et licences conformes.")
        else:
            prepare(ROOT)
    except (OSError, ValueError, ET.ParseError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Erreur : {error}\n")


if __name__ == "__main__":
    main()
