# FlipperWare

`flipperware start` asks for a local data folder, previews the file count, total bytes and destination, then asks for confirmation. It creates a dated ZIP under **OneDrive → FlipperWare Backups**. The signed-in OneDrive desktop app handles upload. To verify the upload or restore a file, open OneDrive online, download the ZIP, and extract it.

## Get FlipperWare for Windows x64

Download [the Windows x64 ZIP from GitHub Releases](https://github.com/devBramCraft/FlipperWare/releases/latest), extract it, and run `fw start` from Command Prompt in the extracted folder. The executable includes Python. Sign in to the OneDrive desktop app on the PC where you want to back up files.

The [WinGet submission](https://github.com/microsoft/winget-pkgs/pull/491478) tracks catalog publication. Once the package is available in the community catalog, install it with the command below. Then open a new Command Prompt and run `fw start` from any folder.

```cmd
winget install --id FlipperWare.FlipperWare --exact --source winget
```

## Run a local build from Command Prompt

After building the executable in `dist`, open Command Prompt in the project folder and run either command.

```cmd
fw start
```

```cmd
flipperware start "C:\path to\your folder"
```

To use the commands from other folders, install with WinGet as described below.

## Install a local development build with WinGet

This workspace includes the executable and a local WinGet package installer. The installer needs Python 3.11 or later and WinGet. On a PC with local manifests disabled, run the following once in an administrator terminal. This changes a machine-wide WinGet setting.

```powershell
winget settings --enable LocalManifestFiles
```

From the project folder, run this as your ordinary user. The helper creates the package and manifest, serves the ZIP on loopback for the duration of installation, and invokes `winget install --scope user --manifest`.

```powershell
python .\install.py
```

Open a new terminal and run `flipperware start`. In Command Prompt, `fw start` also works. PowerShell defines `fw` as an alias for `Format-Wide`, so use `fw.exe start` there. To try the program directly before installation, run `.\dist\flipperware.exe start`.

## Backup scope

Choose a visible local folder, such as a photo collection or project. Each run creates a new archive. FlipperWare skips hidden and system entries, dot-prefixed names, and reparse points such as junctions. It rejects drive and user-profile roots, Windows and application-data directories, and folders that overlap OneDrive. A read or write error stops the run and reports the error. The ZIP contains ordinary file contents and directory structure. Disk imaging, application recovery, permissions, and alternate data streams are outside its scope.

Allow enough local disk space for the ZIP and enough free space in the OneDrive account. When OneDrive is paused or offline, the ZIP waits locally for sync to resume.

## Package maintenance

Validate the local manifest with `python .\install.py --validate`. To uninstall the CLI, run `winget uninstall --id FlipperWare.FlipperWare -e`.

To rebuild the supplied executable on Windows x64 with Python and PyInstaller installed, run the following from the project folder.

```powershell
python -m PyInstaller --noconfirm --onefile --name flipperware --distpath dist --workpath build --specpath build flipperware.py
```
