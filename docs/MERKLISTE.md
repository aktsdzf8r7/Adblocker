# Merkliste – kommt NACH „Das Binäre Mysterium“

Vorgabe: Das Binäre Mysterium hat höchste Priorität. Bis es fertig ist, wird hier nur notiert, nichts gebaut.

## Die Aussendungseinheit (Zeki.ISAE) → 1.8.0
- [ ] Module waren viel zu klein, eng und nicht aus Glas wie bei der Sondenkanone um Giant's Deep.
      Der neue Entwurf steht in `tools/isae_module.py` (`glass_hall`: Radius 22–23 m, bis 28 m hoch, Glasfelder, zerbrochene
      Scheiben). Probebilder waren gut. Noch zu tun: Rückseiten der inneren Pulte verzieren, Gesamtexport
      (`tools/isae_models.py`), `tools/isae_build.py`, Prüfungen, Zip. `--nur modul_start,...` exportiert einzelne Modelle.
- [ ] Alle Modelle mit Alterung neu exportieren (DLL kann es schon, `Zeki.Gemeinsam/Alterung.cs`).
- [ ] Große Modelle als `.netz` (binär) statt `.obj` ausliefern, sonst lädt das Spiel zu lange.
- [ ] Fertige DLL liegt schon bei (Glas nimmt das Material der echten Kanone).

## Verdornt
- [x] Modelle mit Alterung ausgeliefert (0.2.4).
- [ ] Props, Platzierung, Planeten und Lore deutlich besser machen.

## Schleiersystem
- [ ] Hat keine eigenen Modelle und keine DLL: eigene gealterte Nomai-Bauten statt nur Vanilla-Kopien.
- [ ] Planeten, Platzierung, Lore, Design auf aktuellen Stand.

## Dornenlabyrinth
- [ ] Props, Räume, Lore auf aktuellen Stand; Alterung für die Nomai-Teile.

## Nach jedem neuen Export von Modellen (alle Mods)
- `python3 tools/wand_check.py <Modelle>.obj --fix` ergänzt fehlende Rückseiten, danach ohne `--fix` prüfen.
  Sonst sind Wände von hinten durchsichtig und durchlässig. Offene Teile vorher mit `seal()` (`tools/nomai_ruine.py`) schließen.

## Extra Planets
- Einseitige Wände sind dort nicht repariert (stillgelegt).
- Stillgelegt, bleibt in `releases/ausser_betrieb/`.

## Gebäude in allen Mods: kaputt, nicht nur dreckig

Hinweis des Nutzers: Nach über 280 000 Jahren sind Gebäude auch kaputt. „Das Binäre Mysterium“ hat dafür
`tools/nomai_ruine.py` (Einstürze, abgeknickte Türme, die Brocken liegen darunter). In den anderen Mods fehlt das noch.
