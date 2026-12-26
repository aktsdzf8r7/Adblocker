# -*- coding: utf-8 -*-
"""
Texts of "Extra Planets" (Zeki.ExtraPlanets): the notes of the map-maker Quarz (New Horizons dialogue trees), the Nomai
computers and the ship log. tools/extraplanets_build.py calls write_all(); every text reveals the facts it tells about.

How the log hangs together: ZEKIEP_LISTE (Quarz's list on Winzling) is the root. Each world has a rumor from the list
and one from the world whose note points to it, so reading any note connects its card to others.
"""
import os
from xml.sax.saxutils import escape

import verdornt_shiplog as vs
from verdornt_shiplog import entry, fact, rumor

XSI = 'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="https://raw.githubusercontent.com/Outer-Wilds-New-Horizons/new-horizons/main/NewHorizons/Schemas/'

# world key -> New Horizons name; the order is Quarz's route (each note points to the next one)
WORLDS = {"ZUENDLER": "Zündler", "ATEMSEE": "Atemsee", "KRINGEL": "Kringel", "KLINGSTEIN": "Klingstein", "KANTSTEIN": "Kantstein",
          "SCHEULING": "Scheuling", "SAUSEWIND": "Sausewind", "KEHRSEITE": "Kehrseite", "HUEPFLING": "Hüpfling", "SCHERBENHERZ": "Scherbenherz"}
ROUTE = list(WORLDS)
NEXT = {k: ROUTE[(i + 1) % len(ROUTE)] for i, k in enumerate(ROUTE)}


def plain(name):
    """File names without umlauts: some unzip programs garble them, and the world would be missing."""
    return name.translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"}))


def F(key, tail):
    return f"ZEKIEP_{key}_{tail}"


# ------------------------------------------------------------------------------------------ notes
# key -> (title, pages, extra facts). The route's rumor facts are added by note_facts().
NOTES = {
    "ZUENDLER": ("Notiz von Quarz", [
        "WELT NUMMER 1: ZÜNDLER.",
        "Ich bin Quarz, vom Dorf auf Timber Hearth, zwei Hütten neben Marl. Falls das hier jemand Fremdes liest: Hallo!",
        "Ein Mond aus Glut, direkt vor unserer Haustür, und keiner im Dorf hat ihn auf der Karte. Darum zeichne ich ab heute eine eigene.",
        "Der Boden ist in Platten zerbrochen. In den Ritzen steht Lava. Wer springt, sollte wissen, wohin.",
        "Der größte Vulkan heißt bei mir Große Esse. Der Mond dreht ihn immer nach Timber Hearth. Alle halbe Minute spuckt er einen Brocken, und der fliegt nicht zurück auf den Mond, sondern nach HAUSE.",
        "Ich habe mitgezählt: Das Dorf hat er noch nie getroffen. Den Wald schon. Marl hat sich über das Feuerholz gefreut.",
        "Als Nächstes will ich zum ATEMSEE. Von hier sieht man ihn manchmal größer werden und wieder schrumpfen. Ich dachte erst, es liegt an meinen Augen.",
        "– Quarz",
    ], ["ZEKIEP_ESSE_RUMOR"]),
    "ATEMSEE": ("Notiz von Quarz", [
        "WELT NUMMER 2: ATEMSEE.",
        "Der See atmet. Ein und aus, drei Minuten für einen Atemzug. Am Pegelturm habe ich Ringe an die Stange gemalt: zwölf Meter Unterschied!",
        "Bei Flut sind hier nur ein paar Inseln. Bei Ebbe kommen Riffe heraus, und man läuft trockenen Fußes von einer Insel zur nächsten. Trödeln sollte man dabei nicht.",
        "Zwischen meinem Lager und der Nachbarinsel steht etwas unter Wasser. Es hat ein Dach. Bei Ebbe schaut die Tür heraus.",
        "Wer mir folgt: Die nächste Welt ist KRINGEL. Ja, sie sieht wirklich so aus. Nein, ich habe nicht hineingebissen. Nur daran geleckt.",
        "– Quarz",
    ], ["ZEKIEP_VERSUNKEN_RUMOR"]),
    "KRINGEL": ("Notiz von Quarz", [
        "WELT NUMMER 3: KRINGEL.",
        "Ein Planet mit Loch. Ich bin einmal außen herum gelaufen, dann unten durch das Loch und auf der anderen Seite wieder hoch. Die Füße waren immer unten. Mir war trotzdem schlecht.",
        "Der rosa Belag ist Moos. Schmeckt nach Moos.",
        "Meine Theorie: Hier zieht nicht die Mitte, denn da ist ja nichts. Hier zieht der Ring selbst, überall gleich.",
        "Wer mitten durch das Loch fliegt, spürt gar nichts. Von allen Seiten wird gleich stark gezogen. Das ist der ruhigste Ort, den ich kenne.",
        "Nachts höre ich hier Glocken. Sie kommen von einer Welt, die steil über die Bahnen der anderen fliegt: KLINGSTEIN.",
        "– Quarz",
    ], ["ZEKIEP_KRINGEL_MITTE"]),
    "KLINGSTEIN": ("Notiz von Quarz", [
        "WELT NUMMER 4: KLINGSTEIN.",
        "Fünf Glocken stehen um einen Dom aus Kristall. Unter jeder liegt eine Platte. Tritt man darauf, läutet sie.",
        "Alle paar Augenblicke spielt aus dem Dom eine Melodie, fünf Töne lang, und die Glocken leuchten dazu auf. Eine nach der anderen.",
        "Ich glaube, der Dom will, dass man sie NACHSPIELT. Leider habe ich kein Gehör. Gabbro würde das im Liegen schaffen.",
        "Vielleicht hat jemand mit guten Augen mehr Glück. Man muss ja nicht hören, nur hinsehen.",
        "Weit draußen fliegt eine Welt mit Ecken. ECKEN! Ich nenne sie KANTSTEIN, und da will ich hin.",
        "– Quarz",
    ], ["ZEKIEP_DOM_RUMOR"]),
    "KANTSTEIN": ("Notiz von Quarz", [
        "WELT NUMMER 5: KANTSTEIN.",
        "Sechs Seiten, sechs Landschaften. Wiese, Wüste, Eis, eine rote Schlucht, ein Kristallfeld. Und eine Stadt. Eine Nomai-Stadt!",
        "Geht man über eine Kante, kippt die Welt, und die Wand ist der Boden. Beim ersten Mal habe ich mich am Rand festgehalten wie an einer Leiter.",
        "Die Nomai haben das hier nicht gebaut, glaube ich. Sie sind gekommen, weil es das schon gab. In der Stadt läuft noch ein Rechner.",
        "Kleiner Rat: Merk dir, auf welcher Seite dein Schiff steht. Ich habe meines eine Stunde gesucht. Es stand einmal um die Ecke.",
        "Die letzte Welt da draußen ist kaum zu sehen. SCHEULING. Sie mag kein Licht.",
        "– Quarz",
    ], ["ZEKIEP_STADT_RUMOR", "ZEKIEP_LISTE_RUMOR_KANTSTEIN"]),
    "SCHEULING": ("Notiz von Quarz", [
        "WELT NUMMER 6: SCHEULING.",
        "Hier ist alles schüchtern. Leuchte ich die Blumen an, klappen sie zu. Mache ich die Lampe aus, gehen sie wieder auf.",
        "Mit den Steinen im Graben ist es genauso. Die BLAUEN gibt es nur im Dunkeln. Die GOLDENEN sind andersherum: Die gibt es nur, wenn die Taschenlampe an ist.",
        "Schaltet man um, halten sie noch einen Augenblick. Gerade lang genug für einen Sprung. Ich habe es ausprobiert. Der Graben ist tief, aber weich ist er nicht.",
        "Die kleinen Splitter in der Luft zeigen, wo ein Stein wäre, wenn er denn wollte.",
        "Auf der Nadel in der Mitte brennt etwas. Es ist das einzige Licht hier, das keine Angst hat.",
        "Danach: SAUSEWIND. Festhalten!",
        "– Quarz",
    ], ["ZEKIEP_NADEL_RUMOR"]),
    "SAUSEWIND": ("Notiz von Quarz", [
        "WELT NUMMER 7: SAUSEWIND.",
        "Kein Boden, nur Wolken und Blitze. Aber darüber schweben Inseln, und auf einer davon sitze ich gerade und halte meinen Tee fest.",
        "Zwischen den Inseln weht es AUFWÄRTS. Stell dich in so einen Wirbel, und er trägt dich zur nächsten Insel. Oben loslassen, also weiterlaufen, sonst trägt er dich darüber hinaus.",
        "Ganz oben habe ich eine Wetterstation gebaut. Das Wetter ist immer gleich: windig.",
        "Nicht in die Wolken fallen. Weiter unten wird es so eng, dass nicht einmal ein Schiff heil bleibt.",
        "Meine nächste Welt ist von außen langweilig: KEHRSEITE. Aber sie hat ein Loch, und daraus scheint Licht.",
        "– Quarz",
    ], ["ZEKIEP_WARTE_RUMOR"]),
    "KEHRSEITE": ("Notiz von Quarz", [
        "WELT NUMMER 8: KEHRSEITE.",
        "Draußen: Steine. Drinnen: ALLES ANDERE.",
        "Flieg durch das große Loch neben dem Lager. In der Wand schwebst du einen Moment, dann zieht es dich nach außen, und du stehst auf der Innenseite. Mit dem Kopf zur Sonne. Zu einer eigenen, kleinen Sonne!",
        "Drinnen gibt es Bäume, einen See und keinen Horizont. Wenn man nach oben sieht, stehen da Bäume auf dem Kopf.",
        "Die Sonne in der Mitte ist gebaut, nicht gewachsen. Drei Ringe drehen sich darum. Im Haus daneben steht ein Nomai-Rechner.",
        "Jetzt brauche ich etwas zum Lachen. HÜPFLING kreist um Giant's Deep.",
        "– Quarz",
    ], ["ZEKIEP_SONNE_RUMOR"]),
    "HUEPFLING": ("Notiz von Quarz", [
        "WELT NUMMER 9: HÜPFLING.",
        "Hui.",
        "HUI!",
        "Die Pilze werfen einen hoch. Landet man gleich wieder auf einem, wirft der noch höher. Fünfmal hintereinander, dann ist Schluss, höher geht es nicht.",
        "Mein Ziel ist der Riesenpilz. An seinem Stiel wachsen Stufen, aber das wäre ja geschummelt. Ich will von einem Hut zum nächsten und dann ganz hinauf.",
        "(Nachtrag: Geschafft. Oben ist es ganz still. Ich habe eine Fahne aufgestellt.)",
        "Bleibt noch eine Welt, vor der ich mich gedrückt habe: SCHERBENHERZ, dicht an der Sonne.",
        "– Quarz",
    ], ["ZEKIEP_RIESENPILZ_RUMOR", "ZEKIEP_LISTE_RUMOR_HUEPFLING"]),
    "SCHERBENHERZ": ("Notiz von Quarz", [
        "WELT NUMMER 10: SCHERBENHERZ.",
        "Das war einmal ein ganzer Planet. Jetzt sind es neun Scherben, und in der Mitte schlägt, was ihn zerbrochen hat.",
        "Alle vierzig Sekunden schlägt das Herz. Dann lässt es los, und fast alles schwebt, auch ich, auch mein Teekessel. Zwölf Sekunden lang.",
        "In dieser Zeit springt man von Scherbe zu Scherbe. Wer danach noch in der Luft ist, fällt. Und unten ist das Herz.",
        "Auf einer der anderen Scherben blinkt ein Nomai-Rechner. Ob die daran schuld waren?",
        "Damit sind es zehn. Eine hatte ich vergessen, weil sie so klein ist: ZÜNDLER, gleich bei uns um die Ecke, war die erste, und auf der allerkleinsten wohne ich.",
        "– Quarz",
    ], ["ZEKIEP_HERZ_RUMOR", "ZEKIEP_LISTE_RUMOR_SCHERBENHERZ"]),
}

LISTE = ("Quarz' Weltenliste", [
    "WILLKOMMEN AUF WINZLING! Einmal drumherum sind es achtzig Schritte. Ich habe die Tür nicht abgeschlossen, es kommt ja nie jemand.",
    "Hier hängt meine LISTE. Zehn Welten, die auf keiner Karte aus dem Dorf stehen:",
    "ZÜNDLER, um Timber Hearth. Bewirft uns mit Steinen.\nHÜPFLING, um Giant's Deep. Hui.",
    "SCHERBENHERZ, ganz nah an der Sonne. Kaputt, aber es schlägt.\nATEMSEE, zwischen Timber Hearth und Brittle Hollow. Ebbe und Flut.",
    "KRINGEL, hinter Brittle Hollow. Ein Ring.\nKLINGSTEIN, steil über allen Bahnen. Glocken.",
    "KANTSTEIN, hinter Dark Bramble. Ein Würfel.\nKEHRSEITE, noch weiter draußen. Innen besser als außen.",
    "SAUSEWIND, noch weiter. Wind.\nSCHEULING, am weitesten. Lampe aus!",
    "Hinter dem Haus, auf der anderen Seite der Welt, steht meine PLANETENUHR. Für jede Welt, die du besucht hast, wacht eine Kugel auf.",
    "Ich bin wieder unterwegs, eine elfte suchen. Tee steht auf dem Herd.",
    "– Quarz",
], ["ZEKIEP_LISTE_GELESEN", "ZEKIEP_UHR_RUMOR"] + [F(k, "RUMOR_LISTE") for k in ROUTE])

RIESENPILZ = ("Zettel an der Fahne", [
    "GIPFEL! 34 Meter, nur mit Hüpfen.",
    "Von hier sieht man Giant's Deep aufgehen. Wer es auch geschafft hat, darf hier unterschreiben:",
    "Quarz.\nQuarz (zweites Mal).\nQuarz (es macht einfach Spaß).",
], ["ZEKIEP_RIESENPILZ_OBEN"])

WARTE = ("Wetterbuch", [
    "Tag 1: windig. Tag 2: windig. Tag 3: Hut verloren. Windig.",
    "Tag 9: Ein Blitz hat unten in den Wolken etwas beleuchtet. Etwas Festes, tief drin. Da kommt man nicht hin, ohne plattgedrückt zu werden.",
    "Tag 10: Ich habe ausgerechnet, woher der Aufwind kommt. Der Kern schrumpft und drückt die Luft nach oben. Irgendwann ist sie alle.",
    "Tag 11: windig.",
], ["ZEKIEP_WARTE_BUCH"])

NADEL = ("Zettel an der Laterne", [
    "Ich bin oben. Zitternd, aber oben.",
    "In der Laterne wohnt ein Licht, das nicht wegläuft, wenn man es ansieht. Alle anderen Lichter hier haben sich vor mir versteckt, dieses nicht.",
    "Die Nomai haben das Dach darüber gebaut. Nicht um es einzusperren, die Seiten sind ja offen. Ich glaube, damit es nicht hineinregnet.",
    "– Quarz",
], ["ZEKIEP_NADEL_LICHT"])


# ------------------------------------------------------------------------------------------ Nomai computers
# file -> (comment, [(id, parent, text)], [(fact, "ids")])
COMPUTERS = {
    "Kantstein_Stadtrechner": ("Rechner in der Würfelstadt auf Kantstein", [
        (1, None, "PROTOKOLL FORMENREIHE. Gegenstand: Körper, deren Schwerkraft nicht zu einem Punkt zeigt. Leitung: Sorrel."),
        (2, 1, "FORM 1: WÜRFEL. Kantenlänge: 150 Meter. Herkunft: unbekannt. Prüfung auf Werkzeugspuren: 0 Treffer. Ergebnis: gewachsen, nicht gebaut."),
        (3, 2, "Messung an der Kante: Die Richtung der Schwerkraft dreht sich innerhalb von 9 Schritten um 90 Grad. Gestürzte Mitarbeitende: 4. Verletzte: 0."),
        (4, 3, "Weitere Formen im System. FORM 2: RING. FORM 3: HOHLKUGEL. FORM 4: siehe Unterprotokoll HERZ. Zugriff auf Unterprotokoll: nur am Standort."),
        (5, 4, "Meldung vor Abbruch der Messreihe: Station in der Hohlkugel fordert Leuchtkörper an. Lieferung: bestätigt."),
    ], [("ZEKIEP_STADT_FORMEN", "1,2,3"), ("ZEKIEP_SONNE_RUMOR_STADT", "4,5"), ("ZEKIEP_HERZ_RUMOR_STADT", "4")]),
    "Kehrseite_Innenrechner": ("Rechner im Haus auf der Innenseite von Kehrseite", [
        (1, None, "FORMENREIHE, FORM 3: HOHLKUGEL. Station: Innenseite. Betreuung: Linum."),
        (2, 1, "Ausgangslage: Schwerkraft innen nach außen gerichtet. Licht innen: 0. Pflanzen innen: 0."),
        (3, 2, "Maßnahme: Leuchtkörper im Mittelpunkt eingesetzt. Haltering 1: stabil. Haltering 2: stabil. Haltering 3: stabil. Position hält ohne Antrieb."),
        (4, 3, "Zählung nach 1 Jahr: 212 Bäume. Zählung nach 2 Jahren: abgebrochen. Grund: zu viele Bäume."),
        (5, 4, "Eintrag Linum, als Notiz markiert: Bitte diese Station nicht zurückbauen. Ende der Notiz. Status Rückbau: nie beantragt."),
    ], [("ZEKIEP_SONNE_GEBAUT", "1,2,3"), ("ZEKIEP_SONNE_LINUM", "4,5")]),
    "Klingstein_Domrechner": ("Rechner im Kristalldom auf Klingstein", [
        (1, None, "ZUGANG GEWÄHRT. Tonfolge: korrekt. Willkommen im Speicher KLINGSTEIN."),
        (2, 1, "Speicherart: Kristall. Abrufart: Ton. Jede Schwingung im Stein bleibt erhalten. Älteste Aufzeichnung: nicht datierbar."),
        (3, 2, "Eingelagert durch Tarax: 1 Wiegenlied, 5 Töne. Zweck laut Eingabe: Wer es hören kann, soll hereinkommen. Wer es sehen kann, auch."),
        (4, 3, "Zahl der Besuche seit Einlagerung: 1. Dieser Besuch wurde gezählt."),
    ], [("ZEKIEP_DOM_SPEICHER", "1,2"), ("ZEKIEP_DOM_LIED", "3,4")]),
    "Scherbenherz_Restrechner": ("Rechner auf einer Scherbe von Scherbenherz", [
        (1, None, "UNTERPROTOKOLL HERZ. Warnung: Standort beschädigt. Verfügbare Sektoren: 1 von 9."),
        (2, 1, "FORM 4: KUGEL, WECHSELND. Beobachtung: Schwerkraft setzt regelmäßig aus. Takt: 40 Sekunden. Dauer der Aussetzer: 12 Sekunden."),
        (3, 2, "Berechnung der Belastung: Kruste wird je Takt 1-mal entlastet und 1-mal belastet. Vorhergesagter Bruch: sicher. Zeitpunkt: unbekannt."),
        (4, 3, "Empfehlung an alle: Standort verlassen. Bestätigungen: 9 von 9. Letzter Start: 6 Tage vor dem Bruch."),
        (5, 4, "Ursache des Bruchs: natürlich. Verluste: 0 Personen, 1 Planet."),
    ], [("ZEKIEP_HERZ_BRUCH", "1,2,3"), ("ZEKIEP_HERZ_GERETTET", "4,5")]),
}

# ------------------------------------------------------------------------------------------ ship log
FOUND = {
    "ZUENDLER": "Um Timber Hearth kreist ein Lavamond, den im Dorf niemand kennt. Seine Kruste ist in Platten zerbrochen, dazwischen glüht Lava.",
    "ATEMSEE": "Zwischen Timber Hearth und Brittle Hollow zieht ein Meer seine Bahn. Nur ein paar Inseln ragen heraus.",
    "KRINGEL": "Ein Planet in Form eines Rings. Man kann darauf überall stehen, auch innen im Loch.",
    "KLINGSTEIN": "Eine Welt aus Kristall, die steil über die Bahnen aller anderen fliegt. Auf einem ebenen Platz stehen fünf Glocken um einen Dom.",
    "KANTSTEIN": "Weit hinter Dark Bramble fliegt ein Würfel. Jede seiner sechs Seiten ist eine eigene Landschaft mit eigener Schwerkraft.",
    "SCHEULING": "Ganz außen im System liegt eine dunkle Welt mit leuchtenden Adern. Ihre Pflanzen und Steine reagieren auf Licht.",
    "SAUSEWIND": "Ein Gasriese voller Blitze. Über seinen Wolken schweben Inseln.",
    "KEHRSEITE": "Von außen ist Kehrseite nur ein Felsbrocken mit Löchern. Doch er ist hohl, und innen ist es grün.",
    "HUEPFLING": "Um Giant's Deep kreist ein weicher Mond aus Moos und Pilzen.",
    "SCHERBENHERZ": "Dicht an der Sonne schweben neun Scherben eines zerbrochenen Planeten um einen glühenden Kern.",
}
QUARZ = {
    "ZUENDLER": "Quarz aus unserem Dorf hat hier das erste Lager aufgeschlagen und nennt den Mond Zündler.",
    "ATEMSEE": "Der Wasserspiegel steigt und fällt um zwölf Meter. Ein Atemzug dauert drei Minuten.",
    "KRINGEL": "Quarz ist einmal ganz um den Ring gelaufen. Die Schwerkraft zeigt immer zum Ring, nie zur Mitte des Lochs.",
    "KLINGSTEIN": "Aus dem Dom spielt immer wieder dieselbe Melodie, und die Glocken leuchten der Reihe nach dazu auf.",
    "KANTSTEIN": "Geht man über eine Kante, wird die Wand zum Boden.",
    "SCHEULING": "Blaue Stege gibt es nur im Dunkeln, goldene nur bei eingeschalteter Taschenlampe. Beim Umschalten halten sie noch einen Augenblick.",
    "SAUSEWIND": "Aufwinde tragen einen von Insel zu Insel. Tief in den Wolken wird alles zerdrückt.",
    "KEHRSEITE": "Durch ein großes Loch kommt man hinein. In der Wand ist man schwerelos, dahinter zieht es nach außen.",
    "HUEPFLING": "Die Pilze werfen einen hoch. Wer sofort wieder auf einem landet, fliegt noch höher, bis zu fünfmal.",
    "SCHERBENHERZ": "Alle 40 Sekunden schlägt das Herz, und die Schwerkraft setzt zwölf Sekunden lang fast aus. Dann kommt man von Scherbe zu Scherbe.",
}
FROM_LIST = {
    "ZUENDLER": "Auf Quarz' Liste steht ein Mond von Timber Hearth, der das Dorf mit Steinen bewirft.",
    "ATEMSEE": "Auf Quarz' Liste steht eine Welt mit Ebbe und Flut zwischen Timber Hearth und Brittle Hollow.",
    "KRINGEL": "Auf Quarz' Liste steht ein Ring hinter Brittle Hollow.",
    "KLINGSTEIN": "Auf Quarz' Liste steht eine Welt voller Glocken, steil über allen Bahnen.",
    "KANTSTEIN": "Auf Quarz' Liste steht ein Würfel hinter Dark Bramble.",
    "SCHEULING": "Auf Quarz' Liste steht eine Welt ganz außen, bei der man die Lampe ausmachen soll.",
    "SAUSEWIND": "Auf Quarz' Liste steht eine windige Welt weit draußen.",
    "KEHRSEITE": "Auf Quarz' Liste steht eine Welt, die innen besser ist als außen.",
    "HUEPFLING": "Auf Quarz' Liste steht ein Mond von Giant's Deep. Daneben steht nur: Hui.",
    "SCHERBENHERZ": "Auf Quarz' Liste steht eine kaputte Welt nah an der Sonne, die trotzdem schlägt.",
}
FROM_ROUTE = {   # told by the note on the world before
    "ATEMSEE": ("Ein See, der atmet", "Von Zündler aus hat Quarz eine Welt gesehen, die größer wird und wieder schrumpft."),
    "KRINGEL": ("Eine Welt mit Loch", "Nach dem Atemsee wollte Quarz zu einer Welt, die wie ein Kringel aussieht."),
    "KLINGSTEIN": ("Glocken in der Nacht", "Auf Kringel hört Quarz nachts Glocken von einer Welt, die steil über die anderen Bahnen fliegt."),
    "KANTSTEIN": ("Eine Welt mit Ecken", "Von Klingstein aus hat Quarz weit draußen eine eckige Welt entdeckt."),
    "SCHEULING": ("Eine lichtscheue Welt", "Quarz schreibt, die äußerste Welt sei kaum zu sehen, denn sie mag kein Licht."),
    "SAUSEWIND": ("Festhalten!", "Nach Scheuling wollte Quarz zu einer Welt, bei der man sich festhalten muss."),
    "KEHRSEITE": ("Licht aus einem Loch", "Quarz hat eine langweilige Welt gesehen, aus deren Loch Licht scheint."),
    "HUEPFLING": ("Etwas zum Lachen", "Quarz erwähnt einen lustigen Mond von Giant's Deep."),
    "SCHERBENHERZ": ("Die Welt, vor der Quarz sich drückt", "Vor einer Welt dicht an der Sonne hat Quarz sich lange gedrückt."),
    "ZUENDLER": ("Die erste Welt", "Quarz' Reise begann auf einem Mond gleich neben Timber Hearth."),
}
# world -> its second card: (id, name, facts)
PLACES = {
    "ZUENDLER": entry("ZEKIEP_ESSE", "Die Große Esse", [
        rumor("ZEKIEP_ESSE_RUMOR", "Ein Vulkan mit Ziel", "Der größte Vulkan von Zündler zeigt immer nach Timber Hearth und wirft Brocken dorthin.", "ZEKIEP_ZUENDLER"),
        fact("ZEKIEP_ESSE_FOUND", "Im Krater der Großen Esse kocht ein Lavasee. Immer wieder schießt ein glühender Brocken heraus, fliegt nach Timber Hearth und hinterlässt dort einen Krater.")]),
    "ATEMSEE": entry("ZEKIEP_VERSUNKEN", "Das versunkene Haus", [
        rumor("ZEKIEP_VERSUNKEN_RUMOR", "Ein Dach im Wasser", "Zwischen Quarz' Lager und der Nachbarinsel steht ein Haus im Wasser. Bei Ebbe schaut die Tür heraus.", "ZEKIEP_ATEMSEE"),
        fact("ZEKIEP_VERSUNKEN_FOUND", "Ein Nomai-Haus steht auf dem Riff, bewachsen mit Korallen. Bei Ebbe kann man es trocken betreten, bei Flut steht es ganz unter Wasser.")]),
    "KLINGSTEIN": entry("ZEKIEP_DOM", "Der Kristalldom", [
        rumor("ZEKIEP_DOM_RUMOR", "Eine Melodie zum Nachspielen", "Quarz glaubt, dass sich der Dom öffnet, wenn man seine Melodie auf den Glocken nachspielt.", "ZEKIEP_KLINGSTEIN"),
        fact("ZEKIEP_DOM_OFFEN", "Ich habe die Melodie auf den fünf Glocken nachgespielt, und der Dom hat sich geöffnet wie eine Blüte."),
        fact("ZEKIEP_DOM_SPEICHER", "Klingstein ist ein Speicher: Jeder Ton, der je hier erklang, bleibt im Kristall erhalten."),
        fact("ZEKIEP_DOM_LIED", "Die Melodie ist ein Wiegenlied, das Tarax hier hinterlegt hat. Ich war der erste Besuch.")]),
    "KANTSTEIN": entry("ZEKIEP_STADT", "Die Würfelstadt", [
        rumor("ZEKIEP_STADT_RUMOR", "Eine Stadt auf dem Würfel", "Auf einer Seite von Kantstein steht eine Nomai-Stadt, in der noch ein Rechner läuft.", "ZEKIEP_KANTSTEIN"),
        fact("ZEKIEP_STADT_FOUND", "Auf einer Seite von Kantstein stehen Häuser und Türme der Nomai um einen Brunnen, über dem ein kleiner Würfel schwebt."),
        fact("ZEKIEP_STADT_FORMEN", "Die Nomai untersuchten hier Körper mit ungewöhnlicher Schwerkraft. Der Würfel selbst ist gewachsen, nicht gebaut.")]),
    "SCHEULING": entry("ZEKIEP_NADEL", "Die Nadel", [
        rumor("ZEKIEP_NADEL_RUMOR", "Ein Licht ohne Angst", "Auf der Felsnadel mitten im Graben von Scheuling brennt ein Licht, das sich nicht versteckt.", "ZEKIEP_SCHEULING"),
        fact("ZEKIEP_NADEL_FOUND", "Über die scheuen Stege bin ich auf die Nadel gekommen. Unter einem Nomai-Dach leuchtet dort eine Laterne."),
        fact("ZEKIEP_NADEL_LICHT", "Quarz vermutet, dass die Nomai das Licht nicht einsperren, sondern vor dem Regen schützen wollten.")]),
    "SAUSEWIND": entry("ZEKIEP_WARTE", "Die Windwarte", [
        rumor("ZEKIEP_WARTE_RUMOR", "Eine Wetterstation über den Wolken", "Auf der höchsten Insel von Sausewind hat Quarz eine Wetterstation gebaut.", "ZEKIEP_SAUSEWIND"),
        fact("ZEKIEP_WARTE_FOUND", "Auf der obersten Insel stehen eine Hütte und ein Windrad."),
        fact("ZEKIEP_WARTE_BUCH", "Der Kern von Sausewind schrumpft und drückt die Luft nach oben. Daher kommen die Aufwinde.")]),
    "KEHRSEITE": entry("ZEKIEP_SONNE", "Die kleine Sonne", [
        rumor("ZEKIEP_SONNE_RUMOR", "Eine Sonne im Planeten", "Im Inneren von Kehrseite soll eine eigene kleine Sonne scheinen.", "ZEKIEP_KEHRSEITE"),
        rumor("ZEKIEP_SONNE_RUMOR_STADT", "Ein bestellter Leuchtkörper", "Die Nomai haben einen Leuchtkörper in eine hohle Welt geliefert.", "ZEKIEP_STADT"),
        fact("ZEKIEP_SONNE_FOUND", "In der Mitte von Kehrseite schwebt eine kleine Sonne zwischen drei Ringen. Rundherum wachsen Bäume, und alle zeigen auf sie."),
        fact("ZEKIEP_SONNE_GEBAUT", "Linum hat die Sonne eingesetzt, weil es innen kein Licht gab. Sie hält sich ohne Antrieb in der Mitte."),
        fact("ZEKIEP_SONNE_LINUM", "Linum bat darum, die Station nie zurückzubauen, und niemand hat es je beantragt.")]),
    "HUEPFLING": entry("ZEKIEP_RIESENPILZ", "Der Riesenpilz", [
        rumor("ZEKIEP_RIESENPILZ_RUMOR", "Ganz nach oben hüpfen", "Quarz wollte ohne Stufen auf den Riesenpilz von Hüpfling, nur mit Sprüngen.", "ZEKIEP_HUEPFLING"),
        fact("ZEKIEP_RIESENPILZ_OBEN", "Ich stehe auf dem Hut des Riesenpilzes, 34 Meter hoch. Quarz war auch hier. Mehrmals.")]),
    "SCHERBENHERZ": entry("ZEKIEP_HERZ", "Das Herz", [
        rumor("ZEKIEP_HERZ_RUMOR", "Ein Rechner auf den Scherben", "Auf einer der Scherben blinkt ein Nomai-Rechner. Quarz fragt sich, ob die Nomai schuld am Bruch waren.", "ZEKIEP_SCHERBENHERZ"),
        rumor("ZEKIEP_HERZ_RUMOR_STADT", "Unterprotokoll Herz", "Zur vierten Form der Versuchsreihe gibt es ein eigenes Protokoll, das man nur vor Ort lesen kann.", "ZEKIEP_STADT"),
        fact("ZEKIEP_HERZ_BRUCH", "Der ständige Wechsel der Schwerkraft hat den Planeten zerbrochen. Die Nomai haben es kommen sehen."),
        fact("ZEKIEP_HERZ_GERETTET", "Alle neun Nomai haben den Planeten rechtzeitig verlassen. Schuld waren sie nicht.")]),
}
EXTRA = {"KRINGEL": [fact("ZEKIEP_KRINGEL_MITTE", "Genau in der Mitte des Lochs ist man schwerelos, weil der Ring von allen Seiten gleich stark zieht.")]}


def world_entry(key):
    before = next(k for k in ROUTE if NEXT[k] == key)
    name, text = FROM_ROUTE[key]
    facts = [rumor(F(key, "RUMOR_LISTE"), "Ein Eintrag auf der Liste", FROM_LIST[key], "ZEKIEP_LISTE"),
             rumor(F(key, "RUMOR_WEG"), name, text, f"ZEKIEP_{before}"),
             fact(F(key, "FOUND"), FOUND[key]), fact(F(key, "QUARZ"), QUARZ[key])] + EXTRA.get(key, [])
    return entry(f"ZEKIEP_{key}", WORLDS[key], facts, [PLACES[key]] if key in PLACES else [])


WINZLING = entry("ZEKIEP_LISTE", "Quarz' Weltenliste", [
    rumor("ZEKIEP_LISTE_RUMOR_KANTSTEIN", "Wer ist Quarz?", "Quarz aus unserem Dorf auf Timber Hearth reist mit Zelt und Teekessel von Welt zu Welt und zeichnet eine Karte.", "ZEKIEP_KANTSTEIN"),
    rumor("ZEKIEP_LISTE_RUMOR_HUEPFLING", "Eine Karte der unbekannten Welten", "Quarz führt über die besuchten Welten Buch.", "ZEKIEP_HUEPFLING"),
    rumor("ZEKIEP_LISTE_RUMOR_SCHERBENHERZ", "Quarz wohnt ganz klein", "Quarz wohnt auf der allerkleinsten Welt.", "ZEKIEP_SCHERBENHERZ"),
    fact("ZEKIEP_WINZLING_FOUND", "Um Brittle Hollow kreist Winzling, eine Welt, kaum größer als ein Haus. Darauf steht: ein Haus."),
    fact("ZEKIEP_LISTE_GELESEN", "Quarz hat zehn Welten gefunden, die auf keiner Karte aus dem Dorf stehen, und sucht jetzt eine elfte."),
], [entry("ZEKIEP_UHR", "Die Planetenuhr", [
    rumor("ZEKIEP_UHR_RUMOR", "Zehn Kugeln", "Auf der anderen Seite von Winzling steht Quarz' Planetenuhr. Für jede besuchte Welt wacht eine Kugel auf.", "ZEKIEP_LISTE"),
    fact("ZEKIEP_UHR_FOUND", "Die Planetenuhr hat zehn Arme mit zehn Kugeln, für jede Welt auf der Liste eine."),
    fact("ZEKIEP_UHR_FERTIG", "Alle zehn Kugeln sind wach, und in der Mitte leuchtet ein Stein. Ich habe jede Welt auf Quarz' Liste besucht.")])], curiosity=True)

COMMENT = "Logbuch von Extra Planets (tools/extraplanets_texts.py)"


def note_facts(key):
    """Reading a world's note tells about the world, the next one and the list, so the cards are linked at once."""
    return [F(key, "FOUND"), F(key, "QUARZ"), F(NEXT[key], "RUMOR_WEG")] + NOTES[key][2]


def dialogues():
    out = {f"Quarz_{WORLDS[k]}": (t, pages, note_facts(k)) for k, (t, pages, _) in NOTES.items()}
    return out | {"Quarz_Weltenliste": LISTE, "Quarz_Riesenpilz": RIESENPILZ, "Quarz_Wetterbuch": WARTE, "Quarz_Nadel": NADEL}


def write_all(mod):
    def put(rel, lines):
        path = os.path.join(mod, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")

    for name, (title, pages, facts) in dialogues().items():
        xml = ['<?xml version="1.0" encoding="utf-8"?>', f'<DialogueTree {XSI}dialogue_schema.xsd">', f"  <NameField>{escape(title)}</NameField>",
               "  <DialogueNode>", "    <Name>START</Name>", "    <EntryCondition>DEFAULT</EntryCondition>", "    <Dialogue>"]
        xml += [f"      <Page>{escape(p)}</Page>" for p in pages] + ["    </Dialogue>", "    <RevealFacts>"]
        xml += [f"      <FactID>{f}</FactID>" for f in facts] + ["    </RevealFacts>", "  </DialogueNode>", "</DialogueTree>"]
        put(f"planets/dialogue/{plain(name)}.xml", xml)
    for name, (comment, blocks, facts) in COMPUTERS.items():
        xml = ['<?xml version="1.0" encoding="utf-8"?>', f"<!-- {comment} -->", f'<NomaiObject {XSI}text_schema.xsd">']
        for i, parent, text in blocks:
            xml += ["  <TextBlock>", f"    <ID>{i}</ID>"] + ([f"    <ParentID>{parent}</ParentID>"] if parent else []) + [f"    <Text>{escape(text)}</Text>", "  </TextBlock>"]
        xml.append("  <ShipLogConditions>")
        for fid, cond in facts:
            xml += ["    <RevealFact>", f"      <FactID>{fid}</FactID>", f"      <Condition>{cond}</Condition>", "    </RevealFact>"]
        put(f"planets/text/{plain(name)}.xml", xml + ["  </ShipLogConditions>", "</NomaiObject>"])
    vs.MOD = mod
    for key, name in WORLDS.items():
        vs.write(f"{plain(name)}.xml", f"ZEKIEP_WELT_{key}", COMMENT, (world_entry(key),), tree="ZEKIEP_LISTE")
    vs.write("Winzling.xml", "ZEKIEP_WELT_WINZLING", COMMENT, (WINZLING,))


def all_entries():
    """id -> name of every card"""
    out = {}

    def walk(e):
        out[e[0]] = e[1]
        for c in e[3]:
            walk(c)

    for e in [WINZLING] + [world_entry(k) for k in WORLDS]:
        walk(e)
    return out


def all_facts():
    out = set()

    def walk(e):
        out.update(f[1] for f in e[2])
        for c in e[3]:
            walk(c)

    for e in [WINZLING] + [world_entry(k) for k in WORLDS]:
        walk(e)
    return out
