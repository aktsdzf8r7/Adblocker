# Das Binäre Mysterium – Entwurf

Mod `Zeki.BinaeresMysterium`, Präfix `ZEKIBM_`, eigene DLL. Freigabe: „mach einfach“ (Nutzervorgabe), die Kernidee und
der Aschestrahl stammen wörtlich vom Nutzer. Jeder Ort dient dem Rätsel; keine Welt ohne Zweck (Lehre aus Extra Planets).

## Welten

| Körper | Art | Maße |
|---|---|---|
| **Schwermut** | Gasriese, graue und schwarze Wolken, sehr dichte Atmosphäre | Wolkenradius 7000, 90 000 m von der Sonne |
| (Kern von Schwermut) | reiner Eisenkern mit Labor, Gezeitenwerk, Gravitationskanone und Shuttle | Radius 120 |
| **Stumm** | Aschewelt, unter der Asche die Stadt Grauwacht | Radius ~200, Asche 222 → 171 |
| **Zank** | Lavawelt, Ritzen, Vulkane, die ununterbrochen Stumm beschießen | Radius ~190, Asche steigt |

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

## Technik

`FocalPoint`, `Sand`, `Funnel`, `Lava`, `volcanoes`, `gravityCannons`, `shuttles` von New Horizons. Eigene DLL: Modelle laden,
Asche-Uhr (Kurven umrechnen), Plattenrätsel, Vulkane zielen auf Stumm, Logbuchplatzierung. Reine Rechenlogik
(Asche-Uhr, XOR, Zielen) liegt in `Logic/` und hat Tests.
