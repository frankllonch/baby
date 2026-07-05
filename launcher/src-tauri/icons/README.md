# baby AI — App Icons

Place a 1024×1024 PNG source image here as `icon-source.png`, then run:

```bash
./scripts/install.sh --tauri
```

The install script runs `npx tauri icon icon-source.png` which generates all
required icon sizes (32×32, 128×128, 128×128@2×, .icns, .ico).

## Required files for Tauri build

```
icons/
  32x32.png
  128x128.png
  128x128@2x.png
  icon.icns          (macOS)
  icon.ico           (Windows)
```

Until icons are generated, the Tauri build will fail. You can use any square
PNG as the source — Tauri will resize it to all required dimensions.
