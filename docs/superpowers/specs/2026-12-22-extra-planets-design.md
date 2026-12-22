# Extra Planets (Zeki.ExtraPlanets) – Entwurf

Wunsch: neue Mod „Extra Planets“. Ein Lavamond mit Vulkanen, Lavaritzen und Rissen, der ab und zu Meteore auf Timber
Hearth spuckt (wie Hollow's Lantern bei Brittle Hollow), dazu viele weitere Planeten überall im Sonnensystem, jeder
mit einer neuen Funktion. Keine glatten Kugeln, viel Detail, verbundene Logbucheinträge.

| Name | Bahn | Form | Funktion |
|---|---|---|---|
| Zündler | Mond von Timber Hearth | Vulkane, Risse unter dem Lavaspiegel | Große Esse schießt Meteore auf Timber Hearth (nie aufs Dorf) |
| Kringel | Sonne | Ring | Schwerkraft zieht zum Ringkern, man läuft rundherum |
| Kantstein | Sonne | Würfel | Schwerkraft je Seite, sechs Landschaften |
| Kehrseite | Sonne | hohle Schale mit Löchern | innen zieht es nach außen, kleine Sonne in der Mitte |
| Atemsee | Sonne | Meer mit Inseln | Ebbe und Flut alle drei Minuten, versunkenes Haus |
| Hüpfling | Mond von Giant's Deep | Pilzmond | Pilze werfen einen hoch, jeder Sprung höher |
| Scherbenherz | nahe der Sonne | neun Scherben um ein Herz | Schwerkraft setzt im Takt des Herzens aus |
| Scheuling | weit außen | dunkler Fels mit Nadel | Stege gibt es nur ohne bzw. nur mit Taschenlampe |
| Sausewind | außen | Gasriese mit Inseln | Aufwinde tragen von Insel zu Insel |
| Klingstein | steile Bahn | Kristallplanet | Glocken nachspielen öffnet den Dom |
| Winzling | Mond von Brittle Hollow | winzig, 12 m | Planetenuhr zeigt, welche Welten man schon kennt |

Aufbau: `tools/extraplanets_terrain.py` (Gelände, Kacheltexturen), `tools/extraplanets_models.py` (Blender-Modelle),
`tools/extraplanets_build.py` (Configs, placements.json, Texte, Logbuch), `Zeki.ExtraPlanets.Source` (DLL).
Reine Logik (Schwerkraftfelder, Meteorziel, Melodie, Puls) liegt in `Logic/` und hat Tests.
Fehlt die DLL-Funktion, bleibt jeder Planet begehbar: New Horizons gibt jedem eine normale Schwerkraft als Rückfall.
