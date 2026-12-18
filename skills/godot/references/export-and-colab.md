# Godot export & Colab workflow

## Getting Godot 4 headless (works in Colab AND this sandbox)
Godot official binaries live on GitHub (godotengine/godot-builds) — GitHub access is
enough, no godotengine.org needed:
```bash
GODOT_VER=4.3   # check latest: github.com/godotengine/godot-builds/releases
wget -q https://github.com/godotengine/godot-builds/releases/download/${GODOT_VER}-stable/Godot_v${GODOT_VER}-stable_linux.x86_64.zip
unzip -q Godot_v${GODOT_VER}-stable_linux.x86_64.zip -d /opt/godot
ln -sf /opt/godot/Godot_v${GODOT_VER}-stable_linux.x86_64 /usr/local/bin/godot
```
Validate: `godot --headless --path <project> --quit` (exit 0 = clean).

## Export templates (needed for HTML5 / APK export)
```bash
wget -q https://github.com/godotengine/godot-builds/releases/download/${GODOT_VER}-stable/Godot_v${GODOT_VER}-stable_export_templates.tpz
mkdir -p ~/.local/share/godot/export_templates/${GODOT_VER}.stable
unzip -q Godot_v${GODOT_VER}-stable_export_templates.tpz -d /tmp/tpl
cp -r /tmp/tpl/templates/* ~/.local/share/godot/export_templates/${GODOT_VER}.stable/
```

## HTML5 export (playable in the phone browser!)
```bash
godot --headless --path <project> --export-release "Web" build/web/index.html
# then serve: python3 -m http.server 8060 -d build/web  (Colab: serve_kernel_port)
```
Notes: browser games need `--export-release` with an `export_presets.cfg` named "Web"
(template provided by the editor on first export — create via GUI once, or write minimal
preset). COOP/COEP headers: for SharedArrayBuffer features set
`thread_support` off to keep it simple.

## Android APK (real installable game)
- Requires Android SDK + debug keystore (Colab: `apt install openjdk-17-jdk` +
  cmdline-tools; one-time ~1GB).
- Editor: Project → Export → Android → Install SDK → Export Project → .apk.
- Sign with debug key for personal installs (enable "Unknown sources" on phone).

## Delivery checklist
1. zip the project folder (source) → Drive.
2. Upload exported build (web folder zipped / .apk) → Drive share link.
3. Arabic instructions: how to open, play, edit.
