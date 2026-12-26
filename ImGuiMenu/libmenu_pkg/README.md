# ImGui Mod Menu — APK drop-in library (libmenu_inject.so) + Unity bridge

A **real Dear ImGui** mod menu, compiled natively into Android shared libraries
(`libmenu_inject.so`). This is the **APK injection variant**: the library hooks
into the game's GL + input pipeline directly, so it works on a **packaged
IL2CPP APK** with no source and no Unity runtime control.

## What it does

- **Hooks `eglSwapBuffers`** — after the game draws each frame, the library
  renders the ImGui menu + ESP overlay on top (no C# needed).
- **Hooks `AInputQueue_getEvent`** — captures touch input and forwards it to
  ImGui, so the menu is interactive on a real device.
- **Reads ESP entity positions from game memory** — reads the game's Morpeh ECS
  `Position` stash directly, so ESP boxes/tracers/labels draw without C#.

## Package contents

```
libmenu_pkg/
├── arm64-v8a/libmenu_inject.so     # 64-bit ARM (most phones) — USE THIS
├── armeabi-v7a/libmenu_inject.so   # 32-bit ARM
├── x86_64/libmenu_inject.so        # 64-bit x86 (emulators)
├── unity/ImGuiMenuBridge.cs        # optional Unity bridge (advanced control)
├── unity/EspTargetProvider.cs      # optional: feed ESP from ECS in C# (source builds only)
└── README.md
```

## How to integrate into an APK (no source)

1. **Pick the `.so` for your device's ABI** (arm64-v8a for most phones).

2. **Inject the library into the APK**:
   - Open the APK (it's a zip).
   - Copy `libmenu_inject.so` into:
     ```
     lib/<abi>/libmenu_inject.so
     ```
     e.g. `lib/arm64-v8a/libmenu_inject.so`
   - **Make the game load it**: since IL2CPP games don't auto-load a random
     `.so`, patch the APK to call `dlopen("libmenu_inject.so")` early. The
     common way is to patch `libil2cpp.so` (add a call at its entry / to a
     known function), or use an injection tool / `LD_PRELOAD` wrapper on
     supported rooted devices.

3. **Set the ESP memory layout** (one-time, optional):
   The library reads entity positions from the game's Morpeh ECS `Stash<Position>`.
   The address of that stash is build-specific. Configure it so ESP finds the
   entities. Two ways:
   - **Call `menu_set_esp_config(stashAddr, dataOffset, slotCount, posOffset)`**
     from a tiny JNI hook or a patched call.
   - **Or leave it**: the library attempts an auto-scan and uses default offsets
     derived from this game's IL2CPP dump. If ESP doesn't show entities, set the
     address explicitly.

   Defaults derived from the dump: `dataOffset = 0x18`, `posOffset = 0`.

4. **Re-sign the APK** and install it.

## ESP memory layout (Morpeh ECS)

The game uses `Scallecs.Morpeh` ECS:
- `World` holds an array of `IStash` objects.
- The `Stash<Position>` has a `Position[] data` array; each `Position` is a
  `Vector3` (12 bytes: x, y, z).
- `menu_set_esp_config` tells the library where the stash lives:
  - `stashAddr`: address of the `Stash<Position>` object in process memory.
  - `dataOffset`: offset of `data` within the Stash (dump says `0x18`).
  - `slotCount`: max slots to read (0 = auto).
  - `posOffset`: offset of Vector3.x within a Position (usually `0`).

## Native C API (exported by the .so)

```c
void menu_init(void);
void menu_shutdown(void);
void menu_set_enabled(int enabled);
int  menu_is_enabled(void);
void menu_set_screen(int w, int h, float dpi);
void menu_set_targets(const float* data, int count);   // [x,y,cat,health,dist]*count
void menu_touch(int x, int y, int action);
void menu_mouse(int x, int y, int down);
void menu_mouse_wheel(float delta);
void menu_render(void);
void menu_install_hooks(void);                          // install GL+input hooks
void menu_set_esp_config(uint64_t stashAddr, size_t dataOffset,
                         int slotCount, size_t posOffset);
```

## Notes

- The `.so` uses the OpenGL ES 3 backend; GL/EGL symbols resolve at runtime
  from the game's GL context.
- Built with Android NDK r25, `android-24`, `c++_shared` STL.
- The Unity bridge (`ImGuiMenuBridge.cs`) is optional — it's for source builds
  where C# drives the menu. In the APK-injection variant the hooks do the work.
