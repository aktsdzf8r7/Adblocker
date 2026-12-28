# Das Binäre Mysterium – Entwurf

Mod `Zeki.BinaeresMysterium`, Präfix `ZEKIBM_`, eigene DLL. Freigabe: „mach einfach“ (Nutzervorgabe), die Kernidee und
der Aschestrahl stammen wörtlich vom Nutzer. Jeder Ort dient dem Rätsel; keine Welt ohne Zweck (Lehre aus Extra Planets).

## Welten

| Körper | Art | Maße |
|---|---|---|
| **Schwermut** | Gasriese, graue und schwarze Wolken, sehr dichte Atmosphäre | Wolkenradius 7000, 90 000 m von der Sonne |
| (Kern von Schwermut) | reiner Eisenkern mit Labor, Gezeitenwerk, Gravitationskanone und Shuttle | Radius 120 |
| **Stumm** | Aschewelt, unter der Asche die Stadt Grauwacht | Radius ~200, Asche 222 → 171 |
| **Zank** | Lavawelt, Ritzen, Vulkane, die ununterbrochen Stumm beschießen | Radius ~190, Asche steigt ab Minute 8 von 177,6 m (knapp unter der Lava) auf 200 m |

Stumm und Zank kreisen um einen gemeinsamen Schwerpunkt, dieser in 15 000 m um Schwermut. Beide wenden einander immer
dieselbe Seite zu. Der Strahl trifft Zanks größten Krater.

## Asche-Uhr (Vorgabe des Nutzers)

- Minute 0–8: nichts, Stumm liegt voll unter Asche.
- Minute 8: ein Aschestrahl wie zwischen den Sanduhrzwillingen setzt ein (NH `Funnel`, `Sand` auf beiden Welten).
- Ohne Eingriff endet er in **Minute 26 – vier Minuten nach der Supernova**. Die Tiefkammer liegt also nie frei.
- Löst man die Drossel im Labor, läuft die Asche-Uhr sechsmal so schnell. Vor Minute 8 beginnt der Strahl dann sofort.

Schichten von Grauwacht: Dächer und Landeplatz ab Start; Marktdach ~Minute 12; Straßen ~Minute 17; Tiefkammer nur mit gelöster Drossel.

## Wahrheit hinter dem Rätsel

1. Es waren **drei** Geschwister: Schwermuts Eisenkern ist der Rest einer dritten Welt, die der Riese verschluckt hat.
   Seine Gezeiten kneten Zank, deshalb speit Zank Gestein und Asche auf Stumm.
2. Grauwacht versank über Generationen, die Nomai bauten in die Höhe. Akelei baute im Eisenkern das **Gezeitenwerk**,
   das die Asche zurück nach Zank zieht und die Vulkane erstickt.
3. Auf Zank stand Ginsters **Glutwarte**. Damit niemand verschüttet wird, bekam das Werk eine **Drossel**. Sie löst sich nur,
   wenn beide Welten zustimmen: jede hat acht Zeichen, hell oder dunkel.
4. Regel (binär, XOR): *„Wo Zank und Stumm einig sind, schweigt die Platte. Wo sie streiten, klingt sie.“*
5. Beide Mannschaften wollten der anderen ihr Zeichen **persönlich bringen** und flogen zur selben Stunde los. Stumms
   Zeichen liegt darum in der Glutwarte, Zanks Zeichen auf Stumms Landeplatz. Jede wartete bei der anderen. Dann kam die Geistermaterie.
6. In der Tiefkammer: das Wandbild der drei Geschwister, Briefe beider Mannschaften, Akeleis Bitte.

## Ablauf für den Spieler

Signal „Klopfen“ (Schwermut) → Lotsenbojen führen durch 7000 m Gas zum Kern → Labor: Strahl endet zu spät, Drossel mit
acht Platten, Regel → Zeichen auf Stumms Landeplatz (Zanks) und in der Glutwarte (Stumms) → im Labor die Unterschiede
einstellen → Drossel löst sich, der Strahl brüllt → in den Minuten danach liegt die Tiefkammer frei → letzte Botschaft →
Vulkane ersticken, das Klopfen wird zum Dreiklang.

Falsche Eingabe setzt die Platten nicht zurück; erst der Hammer prüft die Einstellung, und das Werk verrät nicht, wie viele stimmen. Der gelöste Zustand gilt
für eine Schleife; das Wissen bleibt im Logbuch.

## Zustand der Gebäude

Seit 281 000 Jahren verlassen: Dächer und Wände sind eingebrochen, ein Turmhaus ist abgeknickt, Säulen und Lampen liegen
in Stücken darunter (`tools/nomai_ruine.py`). Nur die Kuppel der Tiefkammer ist dicht, sonst läge dort Asche; ihre
Strebepfeiler sind zerbrochen. Was das Rätsel braucht, bleibt lesbar und frei von Schutt.

## Schwermuts Gas

Der Nebel von New Horizons streckt sich über den ganzen Radius und ist bei dieser Größe unsichtbar; außerdem rechnet er
seine Farbe doppelt ein, dunkles Grau wird schwarz. Deshalb baut `GasGiant.cs` das Gas selbst: durchscheinende Schalen vom
Kern bis zu den Wolken, Schwaden um die Kamera, Dunst und ein leuchtender Rand außen, Lichter an den Lotsenbojen. Zahlen
und Bilder stehen in `tools/mysterium_gas.py`, die Rechnung in `Logic/Gas.cs`. Jenseits von 50 km schaltet New Horizons das
Sonnenlicht ab; dort übernimmt `FarSun`. Die Supernova reicht nicht bis hierher, die Zeitschleife endet trotzdem.

## Was zurückklopft (0.1.5, Grund zum Bleiben auf Schwermut)
- Nach jedem Hammerschlag antwortet das Eisen der dritten Schwester mit drei Tönen. Jede Horchwarte hat genau einen davon aufgefangen.
- Drei Splitter schweben bei 3900, 2200 und 900 m Abstand zum Kern, 520 bis 620 m neben der Lotsenkette. Je eine Reihe warmer Seitenbojen führt hin. Eigener Zug nach unten (6 m/s², 64 m Reichweite), weil Schwermuts Schwerkraft dort oben zu schwach zum Laufen ist.
- Warten von außen nach innen: Enzian (vier Punkte), Fenchel (zwei Punkte), Holunder (fünf Punkte). Fenchels Rechner nennt die Regel: von außen nach innen lesen. Lösung: 4, 2, 5.
- Herzkammer in der Narbe auf der Rückseite des Kerns (Breite −58, Länge −135): fünf Klangplatten, ein Tor ohne Griff. Drei Lampen am Tor zeigen, wie viele Töne es gehört hat. Nach drei falschen Tönen beginnt es neu.
- Drinnen schlägt ein Herz aus Eisen. Wer nah herangeht, beruhigt Schwermut bis zum Ende der Zeitschleife: Der Nebel wird dünn, die umherziehenden Tornados legen sich.
- Akelei hat die Tür wegen Farns Frage gebaut und die Schwester Trost genannt. Ihr Zeichen bleibt blind, bis die Drossel gelöst ist, denn es zeigt genau die Lösung der Platten im Labor.
- Die Kammer darf nirgends ein Loch haben, durch das ein Spieler passt.

## Krume, das Easter Egg (0.1.6)
- Asteroid mit 13 m Radius auf 13 600 m Abstand zu Schwermut, zwischen Ringen (bis 12 900 m) und Zwillingen (ab etwa 14 200 m). Keine Karte, kein Logbuch, nur ein leises Signal bis 5000 m und eine Zielmarke bis 3000 m.
- Eine Umdrehung pro Minute, also jede Minute ein Sonnenuntergang.
- Eine Blume unter einer zerbrochenen Glasglocke, drei kniehohe Vulkane (einer kalt), eine Kiste mit drei Löchern, Dornensprösslinge mit Schaufel, ein Stuhl für abends und einer für morgens. Verbeugung vor dem Kleinen Prinzen, mit eigener Geschichte: Distel hat die Welt für das Kind Farn gefunden.
- Bei jedem Sonnenuntergang, den man bei der Blume erlebt, singt sie eine Zeile des Kinderlieds. Nach dem dritten bleibt sie offen. Die Kiste hüpft, wenn man nah herangeht.

## Die Edelweiß (0.1.8)
- Suchschiff eines anderen Nomai-Clans, gebaut vor dem Absturz, deshalb weiß, silbern und nachtblau. Eigener Entwurf (`props/edelweiss`), kein Nachbau.
- Bahn: 17 000 m um Schwermut, 11° geneigt, außerhalb der Zwillinge (bis etwa 16 000 m) und innerhalb von Schwermuts Einfluss (18 000 m). Sie liegt die ganze Schleife über in der Sonne. Keine Karte, Signal „Edelweiß“ auf „Klopfen“ bis 30 km.
- Geschichte: Arnika, Thymian, Steinbrech und Primel suchten das Schiff, das ohne Abschied gesprungen war, folgten dem Klopfen und kamen wenige Tage zu spät. Drei Steine von Zank trafen sie. Sie legten das Schiff schlafen und flogen im Beiboot zum Notsignal in den Dornen. Ihre Nachricht nach Hause ging nie hinaus.
- Aufgabe: drei Bodenplatten in der Reihenfolge Maschinenraum, Oberdeck, Brücke. Jede weckt einen Teil des Schiffs. Danach geht die Nachricht hinaus, ein zweiter Rechner zeigt sie, und die Lampen antworten auf jeden Hammerschlag. Eine falsche Platte sagt, welches Deck zuerst dran ist.
- Hinweise nach außen: Thymian auf Landeplatz und Glutwarte, Primel auf die Horchwarten. Hinweis zum Schiff: Aufnahme am Eingang des Labors.
- Bordschwerkraft 7 m/s² aus zwei Kästen (`directionalVolumes`), der Körper selbst zieht nicht.
- `tools/mysterium_edelweiss.py` macht die Spielmodelle, `edelweiss_stoss` ist die unsichtbare Kollision. `tools/mysterium_edelweiss_weg.py` läuft alle Wege mit 0,5 m Radius ab.

## Technik

`FocalPoint`, `Sand`, `Funnel`, `Lava`, `volcanoes`, `gravityCannons`, `shuttles` von New Horizons. Eigene DLL: Modelle laden,
Asche-Uhr (Kurven umrechnen), Plattenrätsel, Vulkane zielen auf Stumm, Logbuchplatzierung. Reine Rechenlogik
(Asche-Uhr, XOR, Zielen) liegt in `Logic/` und hat Tests.
