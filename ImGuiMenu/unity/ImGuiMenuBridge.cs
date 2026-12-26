// ImGuiMenuBridge.cs — Unity side of the ImGui mod menu.
//
// Loads libmenu.so and drives the native Dear ImGui menu each frame.
// Attach this to an always-active GameObject. It:
//   - initializes the native ImGui context once the GL context is ready,
//   - forwards touch/mouse input to the native side,
//   - projects ESP entity positions to screen space and passes them to native,
//   - calls menu_render() in OnPostRender so ImGui draws on top of the game.
//
// The native .so must be placed in your Unity project's jniLibs for the target
// ABI (e.g. Assets/Plugins/Android/jniLibs/arm64-v8a/libmenu.so).

using System;
using System.Runtime.InteropServices;
using UnityEngine;

namespace ImGuiMenu
{
    public sealed class ImGuiMenuBridge : MonoBehaviour
    {
        // ---- Native library + entry points ----
        private const string Lib = "menu"; // resolves libmenu.so on Android

        [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
        private static extern void menu_init();
        [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
        private static extern void menu_shutdown();
        [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
        private static extern void menu_set_enabled(int enabled);
        [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
        private static extern int menu_is_enabled();
        [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
        private static extern void menu_set_screen(int width, int height, float dpi);
        [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
        private static extern void menu_set_targets(float[] data, int count);
        [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
        private static extern void menu_touch(int x, int y, int action);
        [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
        private static extern void menu_mouse(int x, int y, int down);
        [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
        private static extern void menu_mouse_wheel(float delta);
        [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
        private static extern void menu_render();

        [Header("ESP sources")]
        [Tooltip("Local player Transform (for tracer origin + distance). Optional.")]
        public Transform LocalPlayer;

        [Tooltip("Camera used to project ESP world positions to screen space.")]
        public Camera EspCamera;

        [Tooltip("Enable the menu overlay (master toggle).")]
        public bool Enabled = true;

        // ESP category enum (matches native EspCategory).
        public enum EspCategory { Player = 0, Enemy = 1, Vehicle = 2, Checkpoint = 3, Npc = 4, Item = 5, Other = 6 }

        // ESP target description (one per entity).
        [System.Serializable]
        public struct EsTarget
        {
            public Vector3 Position;   // world position
            public EspCategory Category;
            public float Health;        // 0..1, or -1
            public bool Visible;
        }

        [Tooltip("Live list of ESP targets. Fill this from your game's entities.")]
        public EsTarget[] Targets = new EsTarget[0];

        private bool _initialized;
        private RenderTexture _rt;
        private float[] _targetBuffer;

        // ---- Lifecycle ----

        private void Awake()
        {
            // Make sure the native library is loaded before first call.
            // (On Android, libmenu.so is loaded automatically from jniLibs when
            // P/Invoke is first used; this just triggers resolution.)
            try { menu_is_enabled(); }
            catch (System.DllNotFoundException)
            {
                Debug.LogError("[ImGuiMenu] libmenu.so not found. Place it in " +
                               "Assets/Plugins/Android/jniLibs/<abi>/libmenu.so");
            }
        }

        private void OnEnable()
        {
            menu_set_enabled(Enabled ? 1 : 0);
        }

        private void OnDisable()
        {
            menu_set_enabled(0);
        }

        private void Update()
        {
            // Forward input to native ImGui.
            if (Enabled && Input.touchCount > 0)
            {
                foreach (var touch in Input.touches)
                {
                    int action;
                    switch (touch.phase)
                    {
                        case TouchPhase.Began: action = 1; break;
                        case TouchPhase.Ended:
                        case TouchPhase.Canceled: action = 2; break;
                        default: action = 0; break;
                    }
                    menu_touch((int)touch.position.x, (int)touch.position.y, action);
                }
            }
            else if (Enabled && Input.mousePresent)
            {
                menu_mouse((int)Input.mousePosition.x, (int)Input.mousePosition.y,
                           Input.GetMouseButton(0) ? 1 : 0);
                if (Input.mouseScrollDelta.y != 0f)
                    menu_mouse_wheel(Input.mouseScrollDelta.y * 100f);
            }
        }

        private void OnPostRender()
        {
            if (!Enabled)
                return;

            if (!_initialized)
            {
                InitOnce();
            }

            // Update screen size (handles rotation).
            menu_set_screen(Screen.width, Screen.height, Screen.dpi);

            // Project ESP targets to screen space and push to native.
            PushTargets();

            // Draw the ImGui menu + ESP overlay on top.
            menu_render();
        }

        private void InitOnce()
        {
            menu_init();
            _initialized = true;
        }

        private void OnApplicationQuit()
        {
            if (_initialized)
                menu_shutdown();
        }

        // ---- ESP projection ----

        private void PushTargets()
        {
            if (Targets == null || Targets.Length == 0)
            {
                // Push an empty buffer to clear native state.
                if (_targetBuffer == null) _targetBuffer = new float[0];
                menu_set_targets(_targetBuffer, 0);
                return;
            }

            Camera cam = EspCamera != null ? EspCamera : Camera.main;
            if (cam == null) return;

            int n = Targets.Length;
            if (_targetBuffer == null || _targetBuffer.Length < n * 5)
                _targetBuffer = new float[n * 5];

            int idx = 0;
            for (int i = 0; i < n; i++)
            {
                var t = Targets[i];
                if (!t.Visible)
                    continue;

                // Project world -> screen (top-left pixel origin).
                Vector3 sp = cam.WorldToScreenPoint(t.Position);
                if (sp.z <= 0.01f)
                    continue; // behind camera

                float dist = LocalPlayer != null
                    ? Vector3.Distance(LocalPlayer.position, t.Position)
                    : sp.z;

                _targetBuffer[idx++] = sp.x;
                _targetBuffer[idx++] = Screen.height - sp.y; // flip to top-left origin
                _targetBuffer[idx++] = (float)(int)t.Category;
                _targetBuffer[idx++] = t.Health;
                _targetBuffer[idx++] = dist;
            }

            int count = idx / 5;
            menu_set_targets(_targetBuffer, count);
        }
    }
}
