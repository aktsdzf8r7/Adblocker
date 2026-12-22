using HarmonyLib;
using OWML.Common;
using OWML.ModHelper;
using System;
using UnityEngine;

namespace ZekiExtraPlanets;

/// <summary>
/// "Extra Planets": eleven new worlds in the solar system. New Horizons builds the bodies; this DLL adds what it cannot:
/// gravity of rings, cubes and hollow shells, meteors aimed at Timber Hearth, bouncing mushrooms, updrafts, walkways that
/// shy away from the flashlight, bells to play and the orrery on Winzling.
/// Design: docs/superpowers/specs/2026-12-22-extra-planets-design.md
/// </summary>
public class ZekiExtraPlanets : ModBehaviour
{
    public static ZekiExtraPlanets Instance;
    public INewHorizons NewHorizons;

    /// <summary>Whether this scene's star system was built (by the NH event or, failing that, by the watchdog).</summary>
    private bool _built;

    public void Awake() => Instance = this;

    public void Start()
    {
        NewHorizons = ModHelper.Interaction.TryGetModApi<INewHorizons>("xen.NewHorizons");
        if (NewHorizons == null)
        {
            Log("New Horizons nicht gefunden - Extra Planets bleibt aus.", true);
            return;
        }
        NewHorizons.GetStarSystemLoadedEvent().AddListener(OnSystemLoaded);
        NewHorizons.LoadConfigs(this);
        Guard("Harmony", () => new Harmony("Zeki.ExtraPlanets").PatchAll(typeof(ZekiExtraPlanets).Assembly));
        LoadManager.OnStartSceneLoad += (_, _) => _built = false;
        GlobalMessenger.AddListener("WakeUp", () => StartCoroutine(Watchdog()));
        Log("Extra Planets ist geladen.");
    }

    private void OnSystemLoaded(string system)
    {
        if (_built) return;
        _built = true;
        if (system != "SolarSystem") return;
        Placements data = null;
        Guard("placements.json", () => data = Placements.Read(this));
        if (data == null) return;
        // every part on its own: if one fails, the other worlds still work
        Guard("Schwerkraft", () => ShapedGravity.PlaceAll(this, data));
        Guard("Modelle", () => ModelPlacer.PlaceAll(this, data));
        Guard("Aufwinde", () => Updraft.PlaceAll(this, data));
        Guard("Meteore", () => MeteorAim.Setup(this, data));
        Guard("Glocken", () => BellPuzzle.Setup(this, data));
        Guard("Planetenuhr", () => Orrery.Setup(this, data));
        Guard("Funkfrequenz", LearnBeacons);
    }

    /// <summary>
    /// The beacons are the signposts to every world, but a custom frequency only shows up on the signalscope once one of
    /// its signals was identified up close. So it is known from the start.
    /// </summary>
    private void LearnBeacons()
    {
        var signal = NewHorizons.GetPlanet("Winzling")?.GetComponentInChildren<AudioSignal>(true);
        if (signal == null) throw new InvalidOperationException("Winzling hat keine Funkbake");
        if (!PlayerData.KnowsFrequency(signal.GetFrequency())) PlayerData.LearnFrequency(signal.GetFrequency());
    }

    /// <summary>
    /// New Horizons calls its listeners one after another; one that throws stops the rest. If the "system loaded"
    /// event never reached us by the time the player wakes up, build anyway.
    /// </summary>
    private System.Collections.IEnumerator Watchdog()
    {
        yield return new WaitForSeconds(1f);
        if (_built) yield break;
        Log("Das Ladeereignis von New Horizons kam nicht an - baue selbst auf.", true);
        OnSystemLoaded(NewHorizons.GetCurrentStarSystem());
    }

    public void Guard(string what, Action step)
    {
        try
        {
            step();
        }
        catch (Exception e)
        {
            Log($"Fehler ({what}): {e}", true);
        }
    }

    public void Log(string message, bool warning = false) =>
        ModHelper.Console.WriteLine(message, warning ? MessageType.Warning : MessageType.Info);

    public static void Notify(string message, float duration = 5f) =>
        NotificationManager.SharedInstance?.PostNotification(new NotificationData(NotificationTarget.All, message, duration, true), false);

    public static void Reveal(string fact) => Locator.GetShipLogManager()?.RevealFact(fact, true, true);
}
