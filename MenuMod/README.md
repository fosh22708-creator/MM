# MenuMod — ESP Menu Library (Android-compatible)

A self-contained, dependency-free **mod menu library** for Unity games, built from
your IL2CPP dump. It provides a floating on-screen menu and a **complete ESP**
(entity visualization: boxes, tracers, labels, distance, health bars) that works
on **Android** out of the box — it uses IMGUI (`OnGUI`) only, so no shaders, no
native plugins, no extra dependencies.

## Files

| File | Purpose |
|------|---------|
| `MenuMod.cs` | The menu UI (floating toggle button + draggable panel with ESP toggles, sliders, color presets). |
| `Esp/EspTarget.cs` | `IEspTarget` interface + ready-made `EspTarget` struct-like class. |
| `Esp/EspSettings.cs` | All ESP settings, persisted to `PlayerPrefs`. |
| `Esp/EspRenderer.cs` | The ESP drawing engine (IMGUI). Reads a list of targets and draws them. |
| `Esp/EspIntegrationExample.cs` | **Adapt this one file** to feed your game's entities into the renderer. |

## How to integrate (you do this part)

1. **Drop the files** into your Unity project (e.g. under an `Assets/MenuMod/` folder).

2. **Create a GameObject** in your scene and add both components:
   - `MenuMod`
   - `Esp/EspRenderer`
   Leave the `EspRenderer` field on `MenuMod` empty (it auto-finds it), or wire it manually.

3. **Feed the ESP with your entities.** The renderer doesn't know your game — it
   just draws whatever `IEspTarget` list you give it. Use
   `Esp/EspIntegrationExample.cs` as a template:
   - It targets the game's Morpeh ECS (`Scellecs.Morpeh`) using the real
     component types found in your dump (`Position`, `PlayerId`, `VehicleView`,
     `VehicleViewLocal`).
   - In `Update()`, it builds a `Filter` for entities with a `Position` component,
     classifies each as Player / Vehicle / Checkpoint, and pushes an `EspTarget`
     into `Renderer.Targets`.
   - **Adapt** the classification (`Classify`), labels, bounds sizes, and the
     local-player detection to your exact game types. Add your checkpoint tag
     stash and any health stash you want to show.

4. **Build for Android.** No extra setup needed. The menu is drawn with IMGUI,
   which is fully supported on mobile. Toggle the menu with the floating "M"
   button (works with touch).

## ESP features

- Per-category colors (Player / Enemy / Vehicle / Checkpoint / NPC / Item)
- Box outlines, screen-space tracers (from local player or screen bottom)
- Labels with distance, optional health bars
- Max/min distance filtering, off-screen culling
- Optional occlusion check (`Through walls` off = raycast against geometry)
- All settings persisted via `PlayerPrefs` and adjustable live in the menu

## Notes

- `EspRenderer.WhiteTexture` is created lazily and marked `DontDestroyOnLoad`.
- The integration example references Morpeh types (`World`, `Filter`, `Stash`,
  `TagStash`, `Entity`). If your build uses a different ECS or the component names
  differ, adjust `EspIntegrationExample.cs` — the menu + renderer themselves are
  ECS-agnostic.
