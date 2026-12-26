using UnityEngine;

namespace MenuMod.Esp
{
    /// <summary>
    /// All tunable ESP settings. Persisted to PlayerPrefs so toggles survive restarts.
    /// </summary>
    [System.Serializable]
    public sealed class EspSettings
    {
        // ---- Master ----
        public bool Enabled = true;

        // ---- Per-category colors ----
        public Color PlayerColor = new Color(0f, 1f, 0f);      // green
        public Color EnemyColor = new Color(1f, 0f, 0f);      // red
        public Color VehicleColor = new Color(0f, 0.8f, 1f); // cyan
        public Color CheckpointColor = new Color(1f, 0.85f, 0f); // orange
        public Color NpcColor = new Color(1f, 0.4f, 1f);      // magenta
        public Color ItemColor = new Color(1f, 1f, 0f);      // yellow
        public Color OtherColor = new Color(0.6f, 0.6f, 0.6f); // grey

        // ---- Drawing toggles ----
        public bool ShowBox = true;
        public bool ShowTracer = true;
        public bool ShowLabel = true;
        public bool ShowDistance = true;
        public bool ShowHealth = true;
        public bool ShowThroughWalls = true; // false = raycast occlusion check

        // ---- Tuning ----
        public float BoxSize = 1.2f;          // world units, height of the 3D box
        public float MaxDistance = 200f;     // targets beyond this are skipped
        public float MinDistance = 0f;       // targets closer than this are skipped
        public int FontSize = 14;            // label font size
        public float TraceThickness = 2f;    // tracer line width (GUI units)

        public Color GetColor(EspCategory category)
        {
            switch (category)
            {
                case EspCategory.Player: return PlayerColor;
                case EspCategory.Enemy: return EnemyColor;
                case EspCategory.Vehicle: return VehicleColor;
                case EspCategory.Checkpoint: return CheckpointColor;
                case EspCategory.Npc: return NpcColor;
                case EspCategory.Item: return ItemColor;
                default: return OtherColor;
            }
        }

        private const string PrefsKey = "MenuMod_EspSettings";

        /// <summary>Save current settings to PlayerPrefs.</summary>
        public void Save()
        {
            PlayerPrefs.SetString(PrefsKey, JsonUtility.ToJson(this));
            PlayerPrefs.Save();
        }

        /// <summary>Load settings from PlayerPrefs (returns defaults if none saved).</summary>
        public static EspSettings Load()
        {
            var s = new EspSettings();
            if (PlayerPrefs.HasKey(PrefsKey))
            {
                var json = PlayerPrefs.GetString(PrefsKey);
                if (!string.IsNullOrEmpty(json))
                {
                    var loaded = JsonUtility.FromJson<EspSettings>(json);
                    if (loaded != null)
                        s = loaded;
                }
            }
            return s;
        }
    }
}
