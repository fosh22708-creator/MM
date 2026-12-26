using System.Collections.Generic;
using UnityEngine;
using Scellecs.Morpeh;

namespace MenuMod.Esp
{
    /// <summary>
    /// Example integration that feeds the <see cref="EspRenderer"/> with targets
    /// taken from the game's Morpeh ECS world.
    ///
    /// This is the file you adapt to your game. It shows how to:
    ///   1. Get the active <see cref="World"/>.
    ///   2. Build a <see cref="Filter"/> for entities that have a Position component.
    ///   3. Classify each entity (player / vehicle / checkpoint) using the
    ///      tag & data components your game already defines.
    ///   4. Push the resulting <see cref="IEspTarget"/> list into the renderer.
    ///
    /// Component names below come from your game's dump (Assembly-CSharp.dll).
    /// Adjust them if your local build names differ slightly.
    /// </summary>
    public sealed class EspIntegrationExample : MonoBehaviour
    {
        [Tooltip("The ESP renderer to feed. Leave empty to auto-find.")]
        public EspRenderer Renderer;

        [Tooltip("Optional: override the world. Leave null to use World.Default.")]
        public World World;

        private Filter _positionFilter;
        private bool _filterBuilt;

        private Stash<Position> _positionStash;
        private Stash<PlayerId> _playerIdStash;
        private TagStash _vehicleViewLocalStash; // marks the local player's vehicle
        private Stash<VehicleView> _vehicleViewStash; // data component on any vehicle
        // private TagStash _checkpointStash = CheckpointTag.GetStash(world); // your checkpoint tag

        private readonly List<IEspTarget> _scratch = new List<IEspTarget>();
        private Vector3 _localPlayerPos;
        private bool _haveLocalPlayer;

        private void Awake()
        {
            if (Renderer == null)
                Renderer = FindObjectOfType<EspRenderer>();

            World = World ?? World.Default;
            if (World == null)
            {
                Debug.LogWarning("[MenuMod] No Morpeh World found. ESP will be disabled.");
                return;
            }

            _positionStash = Position.GetStash(World);
            _playerIdStash = PlayerId.GetStash(World);

            // Typed stashes. These are the real component types from the dump.
            _vehicleViewLocalStash = VehicleViewLocal.GetStash(World);
            _vehicleViewStash = VehicleView.GetStash(World);
        }

        private void Update()
        {
            if (Renderer == null || World == null)
                return;

            if (!_filterBuilt)
                BuildFilter();

            GatherTargets();

            // Hand the list to the renderer (it reads it in OnGUI).
            Renderer.Targets = _scratch;

            // Feed local player position for tracers + distance.
            if (_haveLocalPlayer)
            {
                if (Renderer.LocalPlayer == null)
                {
                    var go = new GameObject("[MenuMod]LocalPlayerAnchor");
                    go.transform.position = _localPlayerPos;
                    Renderer.LocalPlayer = go.transform;
                }
                else
                {
                    Renderer.LocalPlayer.position = _localPlayerPos;
                }
            }
        }

        private void BuildFilter()
        {
            if (World == null) return;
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
                Vector3 world = pos.value;

                EspCategory cat = Classify(e);
                if (cat == EspCategory.Other)
                    continue;

                EspTarget t = new EspTarget
                {
                    Position = world,
                    BoundsSize = EstimateBounds(cat),
                    Label = MakeLabel(cat),
                    Category = cat,
                    Distance = -1f, // computed by renderer from LocalPlayer
                    Health = -1f,   // fill from your Health stash if available
                    Visible = true,
                };
                _scratch.Add(t);

                if (cat == EspCategory.Player && IsLocalPlayer(e))
                {
                    _localPlayerPos = world;
                    _haveLocalPlayer = true;
                }
            }
        }

        private EspCategory Classify(Entity e)
        {
            // Local player's vehicle.
            if (_vehicleViewLocalStash != null && _vehicleViewLocalStash.Has(e))
                return EspCategory.Player;

            // Any vehicle view.
            if (_vehicleViewStash != null && _vehicleViewStash.Has(e))
                return EspCategory.Vehicle;

            // Checkpoint tag (add your real checkpoint tag stash here).
            // if (_checkpointStash != null && _checkpointStash.Has(e))
            //     return EspCategory.Checkpoint;

            // Has a PlayerId -> another player.
            if (_playerIdStash != null && _playerIdStash.Has(e))
                return EspCategory.Player;

            return EspCategory.Other;
        }

        private bool IsLocalPlayer(Entity e)
        {
            return _vehicleViewLocalStash != null && _vehicleViewLocalStash.Has(e);
        }

        private float EstimateBounds(EspCategory cat)
        {
            switch (cat)
            {
                case EspCategory.Player: return 1.8f;
                case EspCategory.Vehicle: return 1.5f;
                case EspCategory.Checkpoint: return 3f;
                case EspCategory.Npc: return 1.8f;
                default: return 1f;
            }
        }

        private string MakeLabel(EspCategory cat)
        {
            switch (cat)
            {
                case EspCategory.Player: return "Player";
                case EspCategory.Vehicle: return "Vehicle";
                case EspCategory.Checkpoint: return "Checkpoint";
                case EspCategory.Npc: return "NPC";
                default: return "Entity";
            }
        }
    }
}
