// menu.h — Public C API for the ImGui mod menu native library (libmenu.so).
//
// Unity (C#) calls these functions via P/Invoke (DllImport). The native side
// owns a Dear ImGui context and renders the menu + ESP overlay directly into
// the game's current OpenGL ES context, so it shows up on top of the game.
//
// All functions are extern "C" so they have a stable, predictable symbol name
// that Unity's IL2CPP/Mono P/Invoke can resolve.

#ifndef MENU_H
#define MENU_H

#include <cstdint>
#include <cstddef>

#ifdef __cplusplus
extern "C" {
#endif

// ---- Lifecycle ----

// Initialize ImGui and the OpenGL backend. Call once after the GL context is
// available (e.g. right after the game's first frame). Safe to call again.
void menu_init(void);

// Shut down ImGui and free GL resources. Call on app exit (optional).
void menu_shutdown(void);

// ---- Menu state ----

// Enable/disable the whole menu (1 = show, 0 = hide). When disabled, nothing
// is drawn and input is ignored.
void menu_set_enabled(int enabled);

// Returns 1 if the menu is currently enabled, 0 otherwise.
int menu_is_enabled(void);

// ---- Display / sizing ----

// Update the display size and DPI. Call when the screen rotates or resizes.
void menu_set_screen(int width, int height, float dpi);

// ---- ESP targets ----
//
// Pass ESP entity data as a flat float array. Each target is 5 floats:
//   [ x, y, category, health, distance ]
//   x, y       : screen-space pixel coordinates (top-left origin)
//   category   : 0=Player, 1=Enemy, 2=Vehicle, 3=Checkpoint, 4=NPC, 5=Item, 6=Other
//   health     : 0..1, or -1 if unknown
//   distance   : meters, or -1 if unknown
// Unity computes the screen positions (it has the camera); the native side only
// draws. count is the number of targets (array length = count * 5).
void menu_set_targets(const float* data, int count);

// ---- Input ----
// Forward touch/mouse to ImGui. Coordinates are in pixels (top-left origin).
// action: 0 = move, 1 = down, 2 = up, 3 = wheel (dx,dy via menu_mouse_wheel).
void menu_touch(int x, int y, int action);
void menu_mouse(int x, int y, int down);
void menu_mouse_wheel(float delta);

// ---- Rendering ----
//
// Draw one frame. Call this from Unity's OnPostRender (after the game has
// rendered, so ImGui draws on top). The GL context must be current.
void menu_render(void);

// ---- Injection-mode API (APK drop-in variant) ----
//
// These are used when the library self-hooks the game's GL/input pipeline
// (MENU_AUTO_HOOK). The Unity-source variant does not need them.

// Install the GL + input hooks. Called automatically on load when MENU_AUTO_HOOK
// is defined; can also be called manually.
void menu_install_hooks(void);

// Configure the ESP memory layout so the native side can read entity positions
// straight from the game's Morpeh ECS memory (no C# needed).
//   stashAddr  : address of the Stash<Position> object in process memory
//   dataOffset : offset of `data` (Position[]) within the Stash object
//   slotCount  : max number of slots to read (0 = read whole array)
//   posOffset  : offset of Vector3.x within a Position (usually 0)
void menu_set_esp_config(uint64_t stashAddr, size_t dataOffset,
                         int slotCount, size_t posOffset);

// Internal bridge used by the injection hook: read ESP targets from game
// memory into `buf` (capacity `max` targets), set the internal count.
void menu_read_esp_into(float* buf, int max);
int  menu_get_esp_count(void);

#ifdef __cplusplus
}
#endif

#endif // MENU_H
