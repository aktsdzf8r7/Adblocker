# Merkliste – kommt NACH „Das Binäre Mysterium“

Vorgabe: Das Binäre Mysterium hat höchste Priorität. Hier wird nur notiert, gebaut wird auf ausdrücklichen Wunsch.

## Die Aussendungseinheit (Zeki.ISAE)
- [x] Module groß und aus Glas (`glass_hall` in `tools/isae_module.py`), alle Modelle gealtert, `.netz` statt `.obj` (1.8.0).
- [x] Gebäude der Samenkammer auch kaputt, nicht nur gealtert (`tools/nomai_ruine.py`, 1.8.1).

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
