# ImGui Mod Menu — Prebuilt `libmenu.so` (Android) + Unity Bridge

A **real Dear ImGui** mod menu, compiled natively into Android shared libraries
(`libmenu.so`) for all major ABIs. Drop the `.so` into your Unity project and
the menu + ESP overlay render via Dear ImGui on top of the game.

## What's in this package

```
libmenu_pkg/
├── arm64-v8a/libmenu.so        # 64-bit ARM (most phones)
├── armeabi-v7a/libmenu.so      # 32-bit ARM
├── x86_64/libmenu.so           # 64-bit x86 (emulators/tablets)
├── unity/ImGuiMenuBridge.cs    # Unity C# bridge (P/Invoke)
└── README.md
```

The `.so` files are **prebuilt** — no NDK needed on your side.

## How to integrate (3 steps)

1. **Copy the `.so` for your target ABI** into your Unity project:
   ```
   Assets/Plugins/Android/jniLibs/<abi>/libmenu.so
   ```
   Example (arm64 phone):
   ```
   Assets/Plugins/Android/jniLibs/arm64-v8a/libmenu.so
   ```

2. **Copy** `unity/ImGuiMenuBridge.cs` into your project
   (e.g. `Assets/ImGuiMenu/ImGuiMenuBridge.cs`).

3. **Create a GameObject**, add the `ImGuiMenuBridge` component, and set:
   - `Enabled` = true
   - `EspCamera` = your main camera (for ESP screen projection)
   - `LocalPlayer` = your player Transform (optional, for tracers)
   - Fill the `Targets` array each frame with the entities to draw (ESP).

   Build & run on Android. The Dear ImGui menu appears as an overlay; ESP boxes,
   tracers, labels, and health bars render on top of the game.

## Feeding ESP targets

```csharp
// In your game code, each frame:
bridge.Targets = new[] {
    new ImGuiMenuBridge.EsTarget {
        Position = entity.transform.position,
        Category = ImGuiMenuBridge.EspCategory.Player,
        Health = 1.0f,
        Visible = true,
    },
    new ImGuiMenuBridge.EsTarget {
        Position = checkpointTransform.position,
        Category = ImGuiMenuBridge.EspCategory.Checkpoint,
        Health = -1f,
        Visible = true,
    },
};
```
The bridge projects world positions to screen space and pushes them to native.

## Native C API (the symbols the .so exports)

```c
void menu_init(void);
void menu_shutdown(void);
void menu_set_enabled(int enabled);
int  menu_is_enabled(void);
void menu_set_screen(int w, int h, float dpi);
void menu_set_targets(const float* data, int count); // [x,y,cat,health,dist]*count
void menu_touch(int x, int y, int action);
void menu_mouse(int x, int y, int down);
void menu_mouse_wheel(float delta);
void menu_render(void);   // call from Unity OnPostRender
```

## Notes

- The `.so` uses the OpenGL ES 3 backend; GL/EGL symbols are left undefined and
  resolved at runtime from the game's GL context (the game already has them).
- ESP screen positions are computed by Unity (it has the camera); native only
  draws. This keeps the integration simple and camera-agnostic.
- Built with Android NDK r25 (clang), `android-24`, `c++_shared` STL.
