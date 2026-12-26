using UnityEngine;

namespace MenuMod
{
    /// <summary>
    /// The main mod menu. A self-contained, Android-compatible overlay drawn with
    /// IMGUI (OnGUI) — no shaders, no native plugins, works on mobile builds.
    ///
    /// Attach this component to any always-active GameObject in your scene.
    /// It draws a floating toggle button; tap it to open the menu. The menu lets
    /// you toggle ESP and tune every ESP option live.
    ///
    /// The ESP drawing itself lives in <see cref="Esp.EspRenderer"/>. This class
    /// owns the UI and forwards toggles/sliders into the renderer's settings.
    /// </summary>
    public sealed class MenuMod : MonoBehaviour
    {
        [Header("ESP")]
        [Tooltip("The ESP renderer this menu controls. Leave empty to auto-find one.")]
        public Esp.EspRenderer EspRenderer;

        [Header("UI")]
        [Tooltip("Color of the floating toggle button.")]
        public Color ToggleButtonColor = new Color(0.1f, 0.1f, 0.1f, 0.85f);
        [Tooltip("Color of the toggle button when the menu is open.")]
        public Color ToggleButtonActiveColor = new Color(0.8f, 0.2f, 0.2f, 0.9f);
        [Tooltip("Menu width in pixels.")]
        public float MenuWidth = 320f;

        private bool _open;
        private Vector2 _scroll;
        private Esp.EspSettings _esp;

        // Floating button position (draggable).
        private Vector2 _buttonPos = new Vector2(Screen.width - 110f, 120f);
        private const float ButtonRadius = 28f;

        private Esp.EspRenderer Renderer
        {
            get
            {
                if (EspRenderer == null)
                    EspRenderer = FindObjectOfType<Esp.EspRenderer>();
                return EspRenderer;
            }
        }

        private void Awake()
        {
            _esp = Esp.EspSettings.Load();
            if (Renderer != null)
                Renderer.Settings = _esp;
        }

        private void Update()
        {
            if (_open)
                return;

            // Tap the floating button to open the menu.
            if (IsPointerOverButton())
            {
                if (Input.GetMouseButtonDown(0) || IsTouchDown())
                {
                    _open = true;
                    _buttonPos = ClampButton(_buttonPos);
                }
            }
        }

        private void OnGUI()
        {
            if (!_open)
            {
                DrawToggleButton();
                return;
            }

            DrawMenu();
        }

        // ---------------- Toggle button ----------------

        private void DrawToggleButton()
        {
            GUI.color = ToggleButtonColor;
            Rect b = new Rect(_buttonPos.x - ButtonRadius, _buttonPos.y - ButtonRadius,
                              ButtonRadius * 2, ButtonRadius * 2);
            DrawCircle(b, ToggleButtonColor);

            GUI.color = Color.white;
            GUI.style = GUI.skin.label;
            GUI.style.fontSize = 18;
            GUI.Label(new Rect(b.center.x - 16, b.center.y - 10, 32, 20), "M");
        }

        private bool IsPointerOverButton()
        {
            Vector2 p = Input.mousePosition;
            float dx = p.x - _buttonPos.x;
            float dy = p.y - _buttonPos.y;
            return dx * dx + dy * dy <= ButtonRadius * ButtonRadius;
        }

        private bool IsTouchDown()
        {
            // Touch input on Android.
            return Input.touchCount > 0 && Input.GetTouch(0).phase == TouchPhase.Began;
        }

        private Vector2 ClampButton(Vector2 pos)
        {
            pos.x = Mathf.Clamp(pos.x, ButtonRadius, Screen.width - ButtonRadius);
            pos.y = Mathf.Clamp(pos.y, ButtonRadius, Screen.height - ButtonRadius);
            return pos;
        }

        private void DrawCircle(Rect r, Color col)
        {
            // Approximate a filled circle with a textured quad clipped via GUI.
            // IMGUI has no circle primitive; use a small square button for reliability.
            GUI.color = col;
            GUI.DrawTexture(r, Esp.EspRenderer.WhiteTexture);
            GUI.color = Color.white;
        }

        // ---------------- Menu ----------------

        private void DrawMenu()
        {
            // Draggable button shown at top-right while open (tap to close).
            Rect closeBtn = new Rect(_buttonPos.x - ButtonRadius, _buttonPos.y - ButtonRadius,
                                     ButtonRadius * 2, ButtonRadius * 2);
            GUI.color = ToggleButtonActiveColor;
            GUI.DrawTexture(closeBtn, Esp.EspRenderer.WhiteTexture);
            GUI.color = Color.white;
            GUI.style = GUI.skin.label;
            GUI.style.fontSize = 18;
            if (GUI.Button(closeBtn, "X"))
                _open = false;

            // Menu panel.
            float menuX = Mathf.Clamp(Screen.width - MenuWidth - 20f, 20f, Screen.width - 20f);
            float menuY = 60f;
            Rect panel = new Rect(menuX, menuY, MenuWidth, Screen.height - menuY - 20f);

            GUI.color = new Color(0.08f, 0.08f, 0.1f, 0.92f);
            GUI.DrawTexture(panel, Esp.EspRenderer.WhiteTexture);
            GUI.color = Color.white;

            // Title bar (draggable).
            Rect title = new Rect(panel.x, panel.y, panel.width, 36f);
            GUI.color = new Color(0.2f, 0.2f, 0.25f, 1f);
            GUI.DrawTexture(title, Esp.EspRenderer.WhiteTexture);
            GUI.color = Color.white;
            GUI.style = GUI.skin.label;
            GUI.style.fontSize = 16;
            GUI.Label(new Rect(title.x + 12, title.y + 8, title.width, title.height), "Menu Mod");

            // Drag the panel by its title.
            if (Input.GetMouseButton(0) || (Input.touchCount > 0 && Input.GetTouch(0).phase == TouchPhase.Moved))
            {
                Vector2 p = Input.mousePosition;
                if (p.x >= title.x && p.x <= title.x + title.width &&
                    p.y >= title.y && p.y <= title.y + title.height)
                {
                    panel.x = p.x - panel.width * 0.5f;
                    panel.y = p.y - 18f;
                    panel.x = Mathf.Clamp(panel.x, 20f, Screen.width - panel.width - 20f);
                    panel.y = Mathf.Clamp(panel.y, 60f, Screen.height - panel.height - 20f);
                }
            }

            // Scrollable content area.
            Rect content = new Rect(panel.x + 1, panel.y + title.height + 1,
                                    panel.width - 2, panel.height - title.height - 2);
            GUI.BeginClip(content);
            _scroll = GUI.BeginScrollView(_scroll, content);
            DrawContent(content.x, content.y, content.width);
            GUI.EndScrollView();
            GUI.EndClip();
        }

        private void DrawContent(float x, float y, float width)
        {
            float rowH = 30f;
            float cursor = y;

            // ---- ESP master ----
            cursor = Row(x, cursor, width, "ESP", _esp.Enabled, out bool espToggled);
            if (espToggled)
            {
                _esp.Enabled = !_esp.Enabled;
                if (Renderer != null) Renderer.Settings = _esp;
            }

            cursor += 10f;

            // ---- Drawing toggles ----
            cursor = Row(x, cursor, width, "Box", _esp.ShowBox, out var b1);
            if (b1) { _esp.ShowBox = !_esp.ShowBox; Save(); }
            cursor = Row(x, cursor, width, "Tracer", _esp.ShowTracer, out var b2);
            if (b2) { _esp.ShowTracer = !_esp.ShowTracer; Save(); }
            cursor = Row(x, cursor, width, "Label", _esp.ShowLabel, out var b3);
            if (b3) { _esp.ShowLabel = !_esp.ShowLabel; Save(); }
            cursor = Row(x, cursor, width, "Distance", _esp.ShowDistance, out var b4);
            if (b4) { _esp.ShowDistance = !_esp.ShowDistance; Save(); }
            cursor = Row(x, cursor, width, "Health bar", _esp.ShowHealth, out var b5);
            if (b5) { _esp.ShowHealth = !_esp.ShowHealth; Save(); }
            cursor = Row(x, cursor, width, "Through walls", _esp.ShowThroughWalls, out var b6);
            if (b6) { _esp.ShowThroughWalls = !_esp.ShowThroughWalls; Save(); }

            cursor += 10f;

            // ---- Sliders ----
            cursor = Slider(x, cursor, width, "Box size", 0.5f, 5f, _esp.BoxSize, v => _esp.BoxSize = v);
            cursor = Slider(x, cursor, width, "Max dist", 20f, 500f, _esp.MaxDistance, v => _esp.MaxDistance = v);

            cursor += 10f;

            // ---- Colors ----
            cursor = ColorRow(x, cursor, width, "Player", _esp.PlayerColor, v => _esp.PlayerColor = v);
            cursor = ColorRow(x, cursor, width, "Enemy", _esp.EnemyColor, v => _esp.EnemyColor = v);
            cursor = ColorRow(x, cursor, width, "Vehicle", _esp.VehicleColor, v => _esp.VehicleColor = v);
            cursor = ColorRow(x, cursor, width, "Checkpoint", _esp.CheckpointColor, v => _esp.CheckpointColor = v);
            cursor = ColorRow(x, cursor, width, "NPC", _esp.NpcColor, v => _esp.NpcColor = v);

            cursor += 10f;

            // ---- Reset ----
            GUI.color = new Color(0.8f, 0.3f, 0.3f);
            if (GUI.Button(new Rect(x, cursor, width * 0.5f - 6f, rowH), "Reset to defaults"))
            {
                _esp = new Esp.EspSettings();
                if (Renderer != null) Renderer.Settings = _esp;
                _esp.Save();
            }
            GUI.color = new Color(0.3f, 0.6f, 0.9f);
            if (GUI.Button(new Rect(x + width * 0.5f + 6f, cursor, width * 0.5f - 6f, rowH), "Save settings"))
            {
                _esp.Save();
            }
            GUI.color = Color.white;
        }

        private float Row(float x, float y, float w, string label, bool value, out bool clicked)
        {
            clicked = false;
            float rowH = 30f;
            Rect labelRect = new Rect(x, y, w * 0.6f, rowH);
            GUI.style = GUI.skin.label;
            GUI.style.fontSize = 14;
            GUI.Label(labelRect, label);

            Rect btn = new Rect(x + w * 0.6f, y, w * 0.4f - 6f, rowH);
            if (GUI.Button(btn, value ? "ON" : "OFF"))
            {
                clicked = true;
            }
            return y + rowH;
        }

        private float Slider(float x, float y, float w, string label, float min, float max, float value, System.Action<float> onChange)
        {
            float rowH = 30f;
            GUI.style = GUI.skin.label;
            GUI.style.fontSize = 14;
            GUI.Label(new Rect(x, y, w, rowH), label + ": " + value.ToString("0.0"));
            Rect slider = new Rect(x, y + rowH - 12f, w, 16f);
            value = GUI.HorizontalSlider(slider, value, min, max);
            onChange(value);
            return y + rowH;
        }

        private float ColorRow(float x, float y, float w, string label, Color value, System.Action<Color> onChange)
        {
            float rowH = 30f;
            GUI.style = GUI.skin.label;
            GUI.style.fontSize = 14;
            GUI.Label(new Rect(x, y, w * 0.4f, rowH), label);

            Rect sw = new Rect(x + w * 0.4f, y + 4f, 32f, 22f);
            GUI.color = value;
            GUI.DrawTexture(sw, Esp.EspRenderer.WhiteTexture);
            GUI.color = Color.white;

            if (GUI.Button(new Rect(x + w * 0.4f + 40f, y, w * 0.6f - 40f, rowH), "Pick"))
            {
                // Simple color picker via RGB sliders popup is overkill; use a
                // preset palette + RGB. Provide a quick cycle through presets.
                Color[] presets = {
                    Color.red, Color.green, Color.blue, Color.yellow,
                    Color.cyan, Color.magenta, Color.white, Color.gray,
                };
                int idx = 0;
                for (int i = 0; i < presets.Length; i++)
                {
                    if (presets[i] == value) { idx = i; break; }
                }
                value = presets[(idx + 1) % presets.Length];
                onChange(value);
                _esp.Save();
            }
            return y + rowH;
        }

        private void Save()
        {
            _esp.Save();
            if (Renderer != null) Renderer.Settings = _esp;
        }
    }
}
