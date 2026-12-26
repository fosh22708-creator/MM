using System;
using UnityEngine;

namespace MenuMod.Esp
{
    /// <summary>
    /// Category of an ESP target. Used to pick the color and label styling.
    /// </summary>
    public enum EspCategory
    {
        Player = 0,
        Enemy = 1,
        Vehicle = 2,
        Checkpoint = 3,
        Npc = 4,
        Item = 5,
        Other = 6,
    }

    /// <summary>
    /// One entity the ESP renderer can draw on screen.
    /// Implement this on your game's entity classes, or use the ready-made
    /// <see cref="EspTarget"/> and fill it in from your integration code.
    /// </summary>
    public interface IEspTarget
    {
        /// <summary>World position of the entity (usually its Transform.position).</summary>
        Vector3 Position { get; }

        /// <summary>Approximate size of the box in world units (height used for the 3D box).</summary>
        float BoundsSize { get; }

        /// <summary>Text shown next to the target (name / type).</summary>
        string Label { get; }

        /// <summary>Which category this target belongs to (drives the color).</summary>
        EspCategory Category { get; }

        /// <summary>Distance to the local player in meters. If &lt;= 0 the renderer computes it.</summary>
        float Distance { get; }

        /// <summary>Health 0..1. Use -1 when unknown and the health bar will be skipped.</summary>
        float Health { get; }

        /// <summary>Whether this target should be drawn (on screen, in range, not occluded...).</summary>
        bool Visible { get; }
    }

    /// <summary>
    /// Default, dependency-free implementation of <see cref="IEspTarget"/>.
    /// Build one per entity in your integration provider and fill the fields.
    /// </summary>
    public sealed class EspTarget : IEspTarget
    {
        public Vector3 Position;
        public float BoundsSize = 1f;
        public string Label = string.Empty;
        public EspCategory Category = EspCategory.Other;
        public float Distance = -1f;
        public float Health = -1f;
        public bool Visible = true;

        Vector3 IEspTarget.Position => Position;
        float IEspTarget.BoundsSize => BoundsSize;
        string IEspTarget.Label => Label;
        EspCategory IEspTarget.Category => Category;
        float IEspTarget.Distance => Distance;
        float IEspTarget.Health => Health;
        bool IEspTarget.Visible => Visible;

        /// <summary>
        /// Convenience factory: build a target straight from a Unity Transform.
        /// </summary>
        public static EspTarget FromTransform(Transform t, EspCategory category, string label, float boundsSize = 1f)
        {
            return new EspTarget
            {
                Position = t != null ? t.position : Vector3.zero,
                BoundsSize = boundsSize,
                Label = label ?? string.Empty,
                Category = category,
            };
        }
    }
}
