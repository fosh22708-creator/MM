# ImGui Mod Menu — Native Android `.so` (Dear ImGui)

A **real Dear ImGui** mod menu compiled as a native Android shared library
(`libmenu.so`). It draws a menu + ESP overlay directly into the game's
OpenGL ES context using Dear ImGui, and is driven by Unity via P/Invoke.

This is **not** Unity's IMGUI (`OnGUI`) — it's the C++ **Dear ImGui** library,
compiled natively, rendering through the OpenGL ES 3 backend.

## What's inside

| Path | Purpose |
|------|---------|
| `imgui/` | Vendored Dear ImGui 1.93 source (core + OpenGL3 backend). |
| `src/menu.h` | Public C API (the symbols Unity calls). |
| `src/menu.cpp` | Native implementation: custom ImGui platform backend, menu UI, ESP overlay. |
| `unity/ImGuiMenuBridge.cs` | Unity C# bridge — P/Invokes `libmenu.so`, projects ESP to screen, forwards input. |
| `CMakeLists.txt` | Android NDK build config. |
| `build_android.sh` | One-command NDK build. |

## How it works

- **Native side** (`libmenu.so`): owns a Dear ImGui context. Unity calls
  `menu_init()`, then `menu_render()` each frame in `OnPostRender`. ImGui draws
  the menu and ESP overlay into the game's current GL context, on top of the game.
- **Unity side** (`ImGuiMenuBridge.cs`): loads the `.so`, forwards touch/mouse
  input, projects ESP entity world positions to screen space, and passes them to
  native via `menu_set_targets()`.
- **No GLFW/SDL**: a custom platform backend feeds display size, input, and
  timing to ImGui directly, so it works inside a game's GL context.

## Build the `.so` (you do this on your machine)

You need the **Android NDK** (download from
https://developer.android.com/ndk/downloads). This sandbox cannot produce the
Android `.so` (no NDK, no access to Google's NDK host), so you build it locally.

```bash
# Set the NDK path, then:
export ANDROID_NDK_HOME=/path/to/android-ndk-r27
./build_android.sh                 # builds arm64-v8a, armeabi-v7a, x86_64
./build_android.sh arm64-v8a       # or a single ABI
```

This produces `build/<abi>/libmenu.so`.

> The project is verified to compile and link (a host build succeeds and all
> `menu_*` symbols are exported). The Android build uses the same sources via
> the NDK toolchain.

## Integrate into Unity

1. **Copy the `.so`** into your project:
   ```
   Assets/Plugins/Android/jniLibs/<abi>/libmenu.so
   ```
   (e.g. `Assets/Plugins/Android/jniLibs/arm64-v8a/libmenu.so`)

2. **Copy** `unity/ImGuiMenuBridge.cs` into your project (e.g.
   `Assets/ImGuiMenu/ImGuiMenuBridge.cs`).

3. **Create a GameObject**, add the `ImGuiMenuBridge` component. Set:
   - `Enabled` = true (master toggle)
   - `EspCamera` = your main camera (for ESP projection)
   - `LocalPlayer` = your player Transform (optional, for tracers)

4. **Feed ESP targets** — in your game code, fill the `Targets` array on the
   bridge each frame with the entities you want drawn:
   ```csharp
   // Example:
   bridge.Targets = new[] {
       new ImGuiMenuBridge.EsTarget {
           Position = entityTransform.position,
           Category = ImGuiMenuBridge.EspCategory.Player,
           Health = 1.0f,
           Visible = true,
       },
       // ... vehicles, checkpoints, etc.
   };
   ```
   The bridge projects positions to screen space and pushes them to native.

5. **Build & run on Android.** The menu appears as a Dear ImGui overlay; tap to
   interact. ESP boxes/tracers/labels render on top of the game.

## Native C API (for reference)

```c
void menu_init(void);                      // init ImGui + GL backend
void menu_shutdown(void);                  // cleanup
void menu_set_enabled(int enabled);        // 1=show, 0=hide
int  menu_is_enabled(void);
void menu_set_screen(int w, int h, float dpi);
void menu_set_targets(const float* data, int count); // [x,y,cat,health,dist] * count
void menu_touch(int x, int y, int action); // 0=move,1=down,2=up
void menu_mouse(int x, int y, int down);
void menu_mouse_wheel(float delta);
void menu_render(void);                    // call in OnPostRender
```

ESP target layout (5 floats per target):
`x, y` = screen pixels (top-left origin); `category` = 0 Player, 1 Enemy,
2 Vehicle, 3 Checkpoint, 4 NPC, 5 Item, 6 Other; `health` = 0..1 or -1;
`distance` = meters or -1.
