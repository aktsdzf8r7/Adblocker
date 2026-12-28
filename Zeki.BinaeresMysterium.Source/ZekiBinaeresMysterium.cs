using HarmonyLib;
using OWML.Common;
using OWML.ModHelper;
using System;
using UnityEngine;

namespace ZekiBinaeresMysterium;

/// <summary>
/// "Das Binäre Mysterium": the gas giant Schwermut and its twins Stumm (ash) and Zank (lava). New Horizons builds the
/// bodies; this DLL runs the ash stream, the throttle that holds it back, and Zank's stones aimed at Stumm.
/// Design: docs/superpowers/specs/2026-12-22-binaeres-mysterium-design.md
/// </summary>
public class ZekiBinaeresMysterium : ModBehaviour
{
    public static ZekiBinaeresMysterium Instance;
    public INewHorizons NewHorizons;

    /// <summary>Whether this scene's star system was built (by the NH event or, failing that, by the watchdog).</summary>
    private bool _built;

    public void Awake() => Instance = this;

    public void Start()
    {
        NewHorizons = ModHelper.Interaction.TryGetModApi<INewHorizons>("xen.NewHorizons");
        if (NewHorizons == null)
        {
            Log("New Horizons nicht gefunden - Das Binäre Mysterium bleibt aus.", true);
            return;
        }
        NewHorizons.GetStarSystemLoadedEvent().AddListener(OnSystemLoaded);
        NewHorizons.LoadConfigs(this);
        Guard("Harmony", () => new Harmony("Zeki.BinaeresMysterium").PatchAll(typeof(ZekiBinaeresMysterium).Assembly));
        LoadManager.OnStartSceneLoad += (_, _) => _built = false;
        GlobalMessenger.AddListener("WakeUp", () => StartCoroutine(Watchdog()));
        Log("Das Binäre Mysterium ist geladen.");
    }

    private void OnSystemLoaded(string system)
    {
        if (_built) return;
        _built = true;
        if (system != "SolarSystem") return;
        Placements data = null;
        Guard("placements.json", () => data = Placements.Read(this));
        if (data == null) return;
        // every part on its own: if one fails, the rest still works
        Guard("Asche", () => AshStream.Setup(this, data));
        Guard("Drossel", () => Throttle.Setup(data));
        Guard("Herz", () => Heart.Setup(data));
        Guard("Krume", () => Flower.Setup(data));
        Guard("Edelweiss", () => Edelweiss.Setup(this, data));
        Guard("Modelle", () => ModelPlacer.PlaceAll(this, data));
        Guard("Nebel", () => GasGiant.Setup(this, data));
        Guard("Ferne Sonne", () => FarSun.Setup(this, data));
        Guard("Vulkane", () => MeteorAim.Setup(this, data));
        Guard("Lied", () => Sisters.Setup(this));
        Guard("Funkfrequenz", () => LearnFrequency(data.signalBody));
    }

    /// <summary>
    /// The knocking from Schwermut is what leads there, but a custom frequency only shows up on the signalscope once one
    /// of its signals was identified up close. So it is known from the start.
    /// </summary>
    private void LearnFrequency(string body)
    {
        var signal = NewHorizons.GetPlanet(body)?.GetComponentInChildren<AudioSignal>(true);
        if (signal == null) throw new InvalidOperationException($"{body} hat kein Funksignal");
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

    public static void Notify(string message, float duration = 6f) =>
        NotificationManager.SharedInstance?.PostNotification(new NotificationData(NotificationTarget.All, message, duration, true), false);

    public static void Reveal(string fact) => Locator.GetShipLogManager()?.RevealFact(fact, true, true);
}
