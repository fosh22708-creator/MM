// EspTargetProvider.cs — Feeds the ImGuiMenuBridge with ESP targets taken from
// the game's Morpeh ECS world. Drop this next to ImGuiMenuBridge.cs.
//
// It scans the active World for entities with a Position component and
// classifies them (player / vehicle / checkpoint) using the tag & data
// components your game already defines, then fills bridge.Targets each frame.
//
// Component names come from your game's dump (Assembly-CSharp.dll). Adjust
// them if your local build names differ slightly.

using System.Collections.Generic;
using ImGuiMenu;
using UnityEngine;
using Scellecs.Morpeh;

namespace ImGuiMenu
{
    /// <summary>
    /// Attach to the same GameObject as <see cref="ImGuiMenuBridge"/> (or any
    /// always-active object). It fills the bridge's Targets from the ECS world.
    /// </summary>
    public sealed class EspTargetProvider : MonoBehaviour
    {
        [Tooltip("The bridge to feed. Leave empty to auto-find.")]
        public ImGuiMenuBridge Bridge;

        [Tooltip("Optional: override the world. Leave null to use World.Default.")]
        public World World;

        private Filter _positionFilter;
        private bool _filterBuilt;

        private Stash<Position> _positionStash;
        private Stash<PlayerId> _playerIdStash;
        private TagStash _vehicleViewLocalStash;   // local player's vehicle
        private Stash<VehicleView> _vehicleViewStash; // any vehicle
        // private TagStash _checkpointStash = YourCheckpointTag.GetStash(world); // your checkpoint tag

        // Reusable list to avoid per-frame allocations.
        private List<ImGuiMenuBridge.EsTarget> _scratch = new List<ImGuiMenuBridge.EsTarget>();

        private void Awake()
        {
            if (Bridge == null)
                Bridge = FindObjectOfType<ImGuiMenuBridge>();

            World = World ?? World.Default;
            if (World == null)
            {
                Debug.LogWarning("[EspTargetProvider] No Morpeh World found.");
                return;
            }

            _positionStash = Position.GetStash(World);
            _playerIdStash = PlayerId.GetStash(World);
            _vehicleViewLocalStash = VehicleViewLocal.GetStash(World);
            _vehicleViewStash = VehicleView.GetStash(World);
        }

        private void Update()
        {
            if (Bridge == null || World == null)
                return;

            if (!_filterBuilt)
                BuildFilter();

            GatherTargets();

            // Hand the list to the bridge (it reads it in OnPostRender).
            Bridge.Targets = _scratch.ToArray();
        }

        private void BuildFilter()
        {
            // Entities that have a Position component are drawable.
            _positionFilter = World.Filter.With<Position>().Build();
            _filterBuilt = true;
        }

        private void GatherTargets()
        {
            _scratch.Clear();
            if (_positionFilter == null || _positionFilter.IsEmpty())
                return;

            int count = _positionFilter.GetLengthSlow();
            for (int i = 0; i < count; i++)
            {
                Entity e = _positionFilter.GetEntity(i);
                if (e.IsNullOrDisposed())
                    continue;

                // Every drawable entity has a Position.
                ref Position pos = ref _positionStash.Get(e);

                var cat = Classify(e);
                if (cat == ImGuiMenuBridge.EspCategory.Other)
                    continue;

                _scratch.Add(new ImGuiMenuBridge.EsTarget
                {
                    Position = pos.value,
                    Category = cat,
                    Health = -1f,   // fill from your Health stash if available
                    Visible = true,
                });
            }
        }

        private ImGuiMenuBridge.EspCategory Classify(Entity e)
        {
            // Local player's vehicle -> Player (drawn as the local player).
            if (_vehicleViewLocalStash != null && _vehicleViewLocalStash.Has(e))
                return ImGuiMenuBridge.EspCategory.Player;

            // Any vehicle view -> Vehicle.
            if (_vehicleViewStash != null && _vehicleViewStash.Has(e))
                return ImGuiMenuBridge.EspCategory.Vehicle;

            // Checkpoint tag (add your real checkpoint tag stash here).
            // if (_checkpointStash != null && _checkpointStash.Has(e))
            //     return ImGuiMenuBridge.EspCategory.Checkpoint;

            // Has a PlayerId -> another player.
            if (_playerIdStash != null && _playerIdStash.Has(e))
                return ImGuiMenuBridge.EspCategory.Player;

            return ImGuiMenuBridge.EspCategory.Other;
        }
    }
}
