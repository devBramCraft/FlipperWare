"""Install the bundled Windows executable and its two commands through WinGet."""

import argparse
import hashlib
import shutil
import subprocess
import tempfile
import threading
import zipfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate", action="store_true", help="only validate the WinGet manifest")
    args = parser.parse_args()
    binary = Path(__file__).resolve().parent / "dist" / "flipperware.exe"
    winget = shutil.which("winget")
    if not winget or not binary.is_file():
        parser.exit(1, "Install Windows App Installer and ensure dist/flipperware.exe exists.\n")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        public = root / "package"
        public.mkdir()
        package = public / "FlipperWare.zip"
        with zipfile.ZipFile(package, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for alias in ("fw.exe", "flipperware.exe"):
                archive.write(binary, alias)
        with package.open("rb") as data:
            digest = hashlib.file_digest(data, "sha256").hexdigest().upper()
        handler = partial(SimpleHTTPRequestHandler, directory=str(public))
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            manifest = root / "FlipperWare.yaml"
            manifest.write_text(f"""PackageIdentifier: FlipperWare.FlipperWare
PackageVersion: 0.1.0
PackageLocale: en-US
Publisher: FlipperWare
PackageName: FlipperWare
License: Proprietary
ShortDescription: Back up a selected local folder to your OneDrive.
Installers:
  - Architecture: x64
    InstallerType: zip
    NestedInstallerType: portable
    NestedInstallerFiles:
      - RelativeFilePath: fw.exe
        PortableCommandAlias: fw
      - RelativeFilePath: flipperware.exe
        PortableCommandAlias: flipperware
    InstallerUrl: http://127.0.0.1:{server.server_port}/FlipperWare.zip
    InstallerSha256: {digest}
ManifestType: singleton
ManifestVersion: 1.6.0
""", encoding="utf-8")
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                command = ["validate"] if args.validate else ["install", "--scope", "user"]
                return subprocess.run([winget, *command, "--manifest", str(manifest)]).returncode
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    raise SystemExit(main())
