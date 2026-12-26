using System.Collections.Generic;
using UnityEngine;

namespace MenuMod.Esp
{
    /// <summary>
    /// Renders ESP overlays using IMGUI (OnGUI). IMGUI is fully supported on Android
    /// and needs no shaders or extra native plugins, so this works out of the box
    /// on mobile builds.
    ///
    /// The renderer does not know about your game. It just draws whatever
    /// <see cref="IEspTarget"/> objects your integration feeds it through
    /// <see cref="Targets"/>. See <c>EspIntegrationExample.cs</c> for wiring it to
    /// the game's entities.
    /// </summary>
    public sealed class EspRenderer : MonoBehaviour
    {
        [Header("References")]
        [Tooltip("Camera used to project world positions to screen space. Leave empty for Camera.main.")]
        public Camera RenderCamera;

        [Header("Targets")]
        [Tooltip("The live list of entities to draw. Fill this from your integration each frame.")]
        public List<IEspTarget> Targets = new List<IEspTarget>();

        [Header("Settings")]
        public EspSettings Settings = new EspSettings();

        [Header("Local player (for tracer origin + distance)")]
        [Tooltip("Optional local player position. If empty, tracers start from the bottom of the screen.")]
        public Transform LocalPlayer;

        // Cached camera so we don't call Camera.main every frame.
        private Camera _cam;
        private bool _camResolved;

        private Camera cam
        {
            get
            {
                if (!_camResolved)
                {
                    _cam = RenderCamera != null ? RenderCamera : Camera.main;
                    _camResolved = true;
                }
                return _cam;
            }
        }

        private void OnGUI()
        {
            if (!Settings.Enabled || Targets == null || cam == null)
                return;

            for (int i = 0; i < Targets.Count; i++)
            {
                var t = Targets[i];
                if (t == null || !t.Visible)
                    continue;

                DrawTarget(t);
            }
        }

        private void DrawTarget(IEspTarget t)
        {
            Vector3 world = t.Position;

            // Project world -> screen. z is the distance from the camera.
            Vector3 screen = cam.WorldToScreenPoint(world);

            // Off-screen culling (with a small margin so edge boxes still show).
            float margin = 60f;
            if (screen.z <= 0.01f ||
                screen.x < -margin || screen.x > Screen.width + margin ||
                screen.y < -margin || screen.y > Screen.height + margin)
                return;

            // Distance from local player (fallback: distance from camera).
            float dist;
            if (LocalPlayer != null)
                dist = Vector3.Distance(LocalPlayer.position, world);
            else
                dist = screen.z;

            if (dist < Settings.MinDistance || dist > Settings.MaxDistance)
                return;

            // Occlusion: if disabled, skip targets hidden behind geometry.
            if (!Settings.ShowThroughWalls && IsOccluded(world, dist))
                return;

            Color col = Settings.GetColor(t.Category);

            // Screen coordinates for GUI (y is flipped: screen.y is distance from bottom).
            float sx = screen.x;
            float sy = Screen.height - screen.y;

            float halfHeight = Mathf.Max(0.4f, t.BoundsSize * 0.5f);
            float boxHalf = Mathf.Max(8f, halfHeight * 80f); // scale world size to pixels

            // ---- Tracers ----
            if (Settings.ShowTracer)
            {
                Vector3 from;
                if (LocalPlayer != null)
                {
                    Vector3 playerScreen = cam.WorldToScreenPoint(LocalPlayer.position);
                    from = new Vector3(playerScreen.x, Screen.height - playerScreen.y, 0);
                }
                else
                {
                    // Bottom-center of screen.
                    from = new Vector3(Screen.width * 0.5f, 0f, 0f);
                }

                DrawLine(from, new Vector3(sx, sy, 0), col, Settings.TraceThickness);
            }

            // ---- Box ----
            if (Settings.ShowBox)
            {
                Rect box = new Rect(sx - boxHalf, sy - boxHalf, boxHalf * 2f, boxHalf * 2f);

                GUI.color = col;
                GUI.DrawTexture(box, WhiteTexture);

                // Border.
                GUI.color = new Color(col.r, col.g, col.b, 1f);
                GUI.DrawTexture(new Rect(box.x, box.y, box.width, 2f), WhiteTexture);
                GUI.DrawTexture(new Rect(box.x, box.y + box.height - 2f, box.width, 2f), WhiteTexture);
                GUI.DrawTexture(new Rect(box.x, box.y, 2f, box.height), WhiteTexture);
                GUI.DrawTexture(new Rect(box.x + box.width - 2f, box.y, 2f, box.height), WhiteTexture);
                GUI.color = Color.white;
            }

            // ---- Health bar ----
            if (Settings.ShowHealth && t.Health >= 0f)
            {
                float h = Mathf.Clamp01(t.Health);
                float barW = 40f;
                float barH = 5f;
                Rect bar = new Rect(sx - barW * 0.5f, sy - boxHalf - 14f, barW, barH);

                GUI.color = new Color(0, 0, 0, 0.6f);
                GUI.DrawTexture(bar, WhiteTexture);

                GUI.color = h > 0.5f ? Color.green : (h > 0.25f ? Color.yellow : Color.red);
                GUI.DrawTexture(new Rect(bar.x, bar.y, bar.width * h, bar.height), WhiteTexture);
                GUI.color = Color.white;
            }

            // ---- Label + distance ----
            if (Settings.ShowLabel)
            {
                GUI.color = col;
                GUI.style = GUI.skin.label;
                GUI.style.fontSize = Settings.FontSize;
                GUI.style.normal.textColor = col;

                string text = t.Label;
                if (Settings.ShowDistance)
                    text += "  [" + Mathf.Round(dist) + "m]";

                Vector2 size = GUI.CalcSize(new GUIContent(text));
                Rect labelRect = new Rect(sx - size.x * 0.5f, sy + boxHalf + 4f, size.x, size.y);
                GUI.Label(labelRect, text);
                GUI.color = Color.white;
            }
        }

        private bool IsOccluded(Vector3 world, float dist)
        {
            if (cam == null) return false;
            Ray ray = cam.ScreenPointToRay(cam.WorldToScreenPoint(world));
            // We want to know if something blocks the line of sight before the target.
            RaycastHit hit;
            float maxDist = dist - 0.5f;
            if (Physics.Raycast(ray, out hit, maxDist))
            {
                // If the first hit is closer than the target, it's occluded.
                return hit.distance < maxDist;
            }
            return false;
        }

        private void DrawLine(Vector2 from, Vector2 to, Color color, float thickness)
        {
            GUI.color = color;
            Vector2 dir = to - from;
            float len = dir.magnitude;
            if (len < 0.5f)
            {
                GUI.color = Color.white;
                return;
            }
            dir /= len;

            // IMGUI has no rotated line primitive; approximate with a thin rectangle
            // aligned to the dominant screen axis (avoids gaps and stays cheap).
            if (Mathf.Abs(dir.x) >= Mathf.Abs(dir.y))
            {
                Rect hr = new Rect(Mathf.Min(from.x, to.x), from.y, len, Mathf.Max(1f, thickness));
                GUI.DrawTexture(hr, WhiteTexture);
            }
            else
            {
                Rect vr = new Rect(from.x, Mathf.Min(from.y, to.y), Mathf.Max(1f, thickness), len);
                GUI.DrawTexture(vr, WhiteTexture);
            }
            GUI.color = Color.white;
        }

        // Unity calls this automatically when the component exists; ensure a white
        // texture exists for GUI.DrawTexture calls.
        private static Texture2D _white;
        public static Texture2D WhiteTexture
        {
            get
            {
                if (_white == null)
                {
                    _white = new Texture2D(2, 2);
                    _white.SetPixels(new Color[] { Color.white, Color.white, Color.white, Color.white });
                    _white.Apply();
                    DontDestroyOnLoad(_white);
                }
                return _white;
            }
        }
    }
}
