# -*- coding: utf-8 -*-
"""
All words of "Das Binäre Mysterium" (Zeki.BinaeresMysterium): Nomai texts (walls, computers, recorders) and ship log.
tools/mysterium_build.py calls write_all().

The story, in the order it happened:
  Schwermut swallowed a third sibling of Zank and Stumm; its iron core is what is left. Its tides knead Zank, Zank spits
  ash and stones at Stumm, and the city Grauwacht sinks. Akelei builds the tide work in the iron core: it pulls the ash
  back. Its blows are answered: three listening stations on splinters of the swallowed sister each catch one tone of what
  knocks back, and Akelei builds a house around it with a door, because a child asked why nobody opens to her.
  So that nobody is buried under the ash, a throttle only opens when both worlds agree. Both crews set out in the same
  hour to bring the other their sign in person - and sat at each other's empty table when the ghost matter came.
  A few days later the Edelweiss arrived: a searching ship of another clan, older than the crash, that had followed the
  knocking. Three stones of Zank hit it. Its crew found everybody dead, laid the ship to sleep and flew on in its boat, to an
  old distress call in the thorns. They never came back, and the message they wanted to send home was never sent.
"""
import os
from xml.sax.saxutils import escape

import verdornt_shiplog as vs
from mysterium_zeichen import STUMM as AUGEN_STUMM, ZANK as AUGEN_ZANK
from verdornt_shiplog import entry, fact, rumor


def eyes(marks):
    """A sign written down for the ship log, so nobody has to copy it by hand."""
    return ", ".join(f"{i + 1} {'offen' if on else 'zu'}" for i, on in enumerate(marks))


XSI = 'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="https://raw.githubusercontent.com/Outer-Wilds-New-Horizons/new-horizons/main/NewHorizons/Schemas/'
TEXTS = {}


def text(name, comment, blocks, *reveals):
    """reveals: (fact, "1,2") - shown in the ship log once these blocks were read"""
    TEXTS[name] = (comment, blocks, reveals)


def chain(*lines):
    """Computers and recorders: one line after another."""
    return [(i + 1, i or None, t) for i, t in enumerate(lines)]


# ================================================================================ Schwermut: the laboratory
text("Labor_Rechner", "Labor im Kern, Werkrechner: was das Werk tut und warum es zu spät fertig wird", chain(
    "GEZEITENWERK, STEUERUNG. ZUSTAND: WACH. HAMMER: SCHLÄGT. LETZTE EINGABE DURCH NOMAI: VOR SEHR LANGER ZEIT.",
    "AUFGABE: ASCHE VON STUMM NACH ZANK HEBEN, BIS GRAUWACHT FREI IST UND ZANKS ESSEN ERSTICKT SIND.",
    "ZEITPLAN DIESES DURCHLAUFS. ASCHESTRAHL BEGINNT: MINUTE 8. ASCHESTRAHL ENDET: MINUTE 26.",
    "WARNUNG: STERN DES SYSTEMS INSTABIL. ERWARTETER KOLLAPS: MINUTE 22. DAS WERK WIRD VIER MINUTEN ZU SPÄT FERTIG.",
    "URSACHE DER VERZÖGERUNG: DROSSEL GESCHLOSSEN. BEI OFFENER DROSSEL: SECHSFACHE GESCHWINDIGKEIT.",
    "DROSSEL ÖFFNEN: ACHT PLATTEN STELLEN, DANN DIE SCHLAGPLATTE BETRETEN. BENÖTIGT: DIE ZEICHEN BEIDER WELTEN. VORHANDEN: KEINES.",
    "UNGEKLÄRT: NACH JEDEM SCHLAG KOMMT ETWAS ZURÜCK. ES IST KEIN ECHO. DREI HORCHWARTEN AUF SPLITTERN IM GAS HÖREN ZU. WEG DORTHIN: BOJEN MIT WARMEM LICHT, SIE ZWEIGEN VON DER BOJENKETTE AB."),
    ("ZEKIBM_STUMM_RUMOR", "2"), ("ZEKIBM_ZANK_RUMOR", "2"), ("ZEKIBM_LABOR_UHR", "3,4"), ("ZEKIBM_LABOR_DROSSEL", "5,6"), ("ZEKIBM_TIEFKAMMER_RUMOR", "2,4"), ("ZEKIBM_WARTEN_RUMOR", "7"))

text("Labor_Wand", "Labor im Kern, Schriftwand: der Fund der dritten Welt", [
    (1, None, "AKELEI: Wir haben den Kern von Schwermut vermessen. Er ist zu schwer, zu rein und zu jung für einen Gasriesen. Er ist nicht hier entstanden."),
    (2, 1, "LINDE: Das Eisen trägt dieselben Spuren wie das Eisen in Zank und in Stumm. Ich habe es dreimal geprüft, weil ich es nicht glauben wollte."),
    (3, 2, "AKELEI: Dann waren sie zu dritt. Schwermut hat eine von ihnen verschluckt, und wir stehen auf dem, was übrig ist."),
    (4, 3, "SALBEI: Unsere Kinder singen seit jeher von drei Geschwistern. Wir dachten, das reimt sich nur besser."),
    (5, 1, "LINDE: Das erklärt auch Zank. Jeder Umlauf an Schwermut vorbei knetet sie durch. Sie speit nicht aus Bosheit. Sie wird gequält.")],
    ("ZEKIBM_KERN_DRITTE", "1,2,3"), ("ZEKIBM_ZANK_VULKANE", "5"), ("ZEKIBM_SCHULE_RUMOR", "4"))

text("Labor_Linde", "Labor im Kern, Lindes Aufnahme neben den Platten: die Regel der Drossel", chain(
    "LINDE: Für alle, die das Werk nach mir bedienen. Die Platten gehorchen einer einzigen Regel, und Akelei wollte sie so.",
    "LINDE: Wo Zank und Stumm einig sind, schweigt die Platte. Wo sie streiten, klingt sie.",
    "LINDE: Jede Welt hat acht Augen, offen oder geschlossen. Beginnt beim Pfeil und lest im Lauf der Uhr. Die Punkte zählen mit, auf den Zeichen wie auf den Platten.",
    "LINDE: Ob ihr es richtig habt, sagt euch nur der Hammer. Schlagt ihn, so oft ihr wollt. Er nimmt es niemandem übel."),
    ("ZEKIBM_LABOR_REGEL", "2,3"))

text("Labor_Akelei", "Labor im Kern, Akeleis Schreibtisch: warum es die Drossel gibt", chain(
    "AKELEIS NOTIZBUCH. EINTRAG 1: Unter vollem Strahl reißt die Asche alles mit, was in ihr steckt. Wer auf Stumm im Freien steht, fliegt mit. Wer auf Zank am Krater steht, wird begraben.",
    "EINTRAG 2: Also darf ich das Werk nicht allein öffnen können. Ich habe die Drossel so gebaut, dass beide Welten Ja sagen müssen.",
    "EINTRAG 3: Zank hat sein Zeichen, Stumm hat seines. Keines verlässt seine Welt, bevor dort alle in Sicherheit sind.",
    "EINTRAG 4: Ginster sagt, ich hätte ein Schloss gebaut, das nur Freunde öffnen können. Ich habe gesagt: Das war der Plan."),
    ("ZEKIBM_LABOR_WARUM", "2,3"), ("ZEKIBM_GLUTWARTE_RUMOR", "4"))

text("Kanone_Flugbuch", "Rechner an der Gravitationskanone: beide Zeichen flogen zur selben Stunde", chain(
    "FLUGBUCH DER GRAVITATIONSKANONE. DIE LETZTEN ZWEI EINTRÄGE STAMMEN VOM SELBEN TAG.",
    "GEMELDETER FLUG 1: ZANK NACH STUMM, LANDEPLATZ GRAUWACHT. AN BORD: GINSTER, EIBE. LADUNG: ZEICHENTAFEL ZANK.",
    "GEMELDETER FLUG 2: STUMM NACH ZANK, GLUTWARTE. AN BORD: MOHN, KRESSE. LADUNG: ZEICHENTAFEL STUMM.",
    "HINWEIS: BEIDE FLÜGE STARTETEN IN DERSELBEN STUNDE. KEINE BESATZUNG WUSSTE VON DER ANDEREN.",
    "ANKUNFT IM LABOR: KEINE. SHUTTLE NACH ABLAUF DER FRIST SELBSTTÄTIG ZURÜCKGEHOLT. AN BORD BEI RÜCKKEHR: NIEMAND."),
    ("ZEKIBM_KANONE_FLUG", "2,3,4"), ("ZEKIBM_LANDEPLATZ_RUMOR", "2"), ("ZEKIBM_GLUTWARTE_RUMOR2", "3"))

text("Auge_Distel", "Eisenkern, unter dem Auge des Sturms, Distels Aufnahme am Windmesser: was der Sturm und die Ringe sind", chain(
    "DISTEL: Windbuch, letzter Eintrag. Die Bojen sind für Leute mit Geduld. Ich nehme das Auge: Außen reißt der Sturm alles mit, aber innen trägt er einen hinunter und setzt einen sanft hier ab.",
    "DISTEL: Seit wir messen, steht dieser Sturm über derselben Stelle. Stürme wandern. Wunden nicht.",
    "DISTEL: Hier ist die dritte Schwester hineingefallen. Schwermut dreht sich noch immer um das Loch, das sie gerissen hat.",
    "DISTEL: Und die Ringe draußen? Ich habe einen Brocken mitgebracht, er liegt neben mir. Linde hat ihn geprüft: dasselbe Eisen wie unter unseren Füßen. Was Schwermut ihr beim Fallen abgerissen hat, kreist bis heute.",
    "DISTEL: Der Sturm reicht bis hier herunter, seine Wand steht rings um mein Lager. Die kleinen Wirbel sind seine Kinder: Sie ziehen einen heran, als hätten sie einen gern, und dann werfen sie einen weg, so weit sie nur können.",
    "DISTEL: Der einzige Weg hinaus ist die Wand. Lasst euch werfen und fürchtet euch nicht, das dichte Gas fängt einen wieder auf. Danach geht es dem Klopfen nach zum Labor. Akelei fragt jedes Mal, was mit meinen Haaren passiert ist. Ich sage jedes Mal: Wetter."),
    ("ZEKIBM_STURM_WUNDE", "2,3"), ("ZEKIBM_RINGE_SCHWESTER", "4"), ("ZEKIBM_KERN_TORNADO", "5"), ("ZEKIBM_LABOR_RUMOR", "6"))

# ================================================================================ Schwermut: what knocks back
text("Warte_Enzian", "Äußere Horchwarte, Enzians Aufnahme im Haus: der erste Ton", chain(
    "ENZIAN: Horchwarte eins, ganz außen. Unter mir ist nichts als Grau. Ich habe noch nie so gut gehört.",
    "ENZIAN: Linde glaubt es nicht, also noch einmal fürs Protokoll: Der Hammer schlägt, und danach kommt etwas zurück. Ein Echo wiederholt. Das hier antwortet.",
    "ENZIAN: Bis hier heraus kommt nur ein einziger Ton. Auf unserer Leiter ist es der mit den vier Punkten. Die Platte draußen spielt ihn nach jedem Schlag nach, auch wenn ich schlafe.",
    "ENZIAN: Fenchel und Holunder sitzen tiefer im Gas, auch auf Splittern. Sie hören andere Töne als ich. Wir streiten noch, welcher davon der richtige ist."),
    ("ZEKIBM_WARTEN_ANTWORT", "2"), ("ZEKIBM_WARTEN_TON1", "3"))

text("Warte_Fenchel", "Mittlere Horchwarte, Rechner im Turm: der zweite Ton und die Reihenfolge", chain(
    "HORCHWARTE ZWEI. BESATZUNG: FENCHEL. GEZÄHLTE ANTWORTEN: ZÄHLER VOLL.",
    "TON DIESER WARTE: ZWEI PUNKTE. ABWEICHUNG SEIT BEGINN DER MESSUNG: KEINE.",
    "REGEL, EINGEGEBEN VON FENCHEL: DER ERSTE TON IST DER KRÄFTIGSTE UND KOMMT AM WEITESTEN HINAUS. DER LETZTE SCHAFFT ES KAUM AUS DER TIEFE.",
    "FOLGERUNG: ALLE DREI TÖNE SIND RICHTIG. WER IHRE GANZE ANTWORT WILL, LIEST DIE WARTEN VON AUSSEN NACH INNEN.",
    "ANMERKUNG VON FENCHEL: ICH WEISS, DASS EISEN NICHT SPRICHT. ICH WEISS NUR NICHT, OB DAS EISEN DAS AUCH WEISS."),
    ("ZEKIBM_WARTEN_TON2", "2"), ("ZEKIBM_WARTEN_REGEL", "3,4"))

text("Warte_Holunder", "Innere Horchwarte, Holunders Aufnahme im Haus: der dritte Ton und woher er kommt", chain(
    "HOLUNDER: Horchwarte drei. Wieder eine Saite gerissen. Sie reißen immer beim selben Ton, bei dem mit den fünf Punkten. Den hört niemand außer mir.",
    "HOLUNDER: Ich habe die Harfe gedreht, bis ich wusste, woher er kommt. Nicht vom Labor. Von der Rückseite des Kerns, aus der großen Narbe im Eisen.",
    "HOLUNDER: Akelei baut jetzt dort. Kein Labor, sagt Akelei, sondern ein Haus. Mit fünf Platten vor der Tür und ohne Griff.",
    "HOLUNDER: Der Splitter unter mir gehört übrigens auch zu ihr. Er zieht einen noch ein wenig an sich, als wollte er nicht allein sein. Ich finde das angenehm."),
    ("ZEKIBM_WARTEN_TON3", "1"), ("ZEKIBM_HERZ_RUMOR", "2,3"), ("ZEKIBM_WARTEN_SPLITTER", "4"))

text("Herz_Wand", "Narbe im Eisenkern, Schriftwand vor dem Tor: wem es sich öffnet", [
    (1, None, "AKELEI: Dieses Tor hat keinen Griff. Es öffnet sich nur für jemanden, der ihr zugehört hat. Drei Töne, so wie sie antwortet, vom ersten bis zum letzten."),
    (2, 1, "ENZIAN: Und wer nur bei einer Warte war?"),
    (3, 2, "AKELEI: Der soll auch die anderen besuchen. Zuhören dauert."),
    (4, 1, "LINDE: Ich messe hinter dieser Wand einen Herzschlag in einem Klumpen Eisen. Das schreibe ich hierhin und in keinen einzigen Bericht.")],
    ("ZEKIBM_HERZ_TOR", "1"), ("ZEKIBM_WARTEN_RUMOR3", "2,3"))

text("Herz_Akelei", "Herzkammer, Akeleis Aufnahme: warum es eine Tür gibt und wie die dritte Schwester heißt", chain(
    "AKELEI: Salbei hat mir geschrieben, was Farn beim Lied gefragt hat: Wenn sie klopft, warum macht ihr dann keiner auf? Ich wusste keine Antwort. Also habe ich eine Tür gebaut.",
    "AKELEI: Alle denken, der Hammer hebt nur die Asche. Das tut er auch. Aber ich habe ihn auf ihren Takt gestimmt. Alle sechs Sekunden sagt er ihr: Wir sind hier.",
    "AKELEI: Schwermut tobt, weil sie ruft und niemand kommt. Geh nah zu ihr hin. Enzian schwört, dass es draußen dann still wird.",
    "AKELEI: Eine Welt braucht einen Namen. Sie heißt jetzt Trost. Zank, Stumm und Trost. Farn sagt, das reimt sich nicht. Ich habe gesagt: Noch nicht.",
    "AKELEI: Ihr Zeichen dort ist noch blind. Es öffnet die Augen erst, wenn ihre Schwestern sich geeinigt haben. Nelke meint, sie sieht aus wie beide zusammen. Ich möchte es so gern sehen."),
    ("ZEKIBM_HERZ_TUER", "1,2"), ("ZEKIBM_HERZ_NAME", "4"), ("ZEKIBM_HERZ_BLIND", "5"))

# ================================================================================ the Edelweiss, a searching ship of another clan
text("Labor_Edelweiss", "Labor im Kern, fremde Aufnahme am Eingang: es war noch jemand hier", chain(
    "ARNIKA: An alle, die hier wohnen. Wir sind von der Edelweiß, einem Schiff eines anderen Clans. Wir haben geklopft. Niemand hat aufgemacht.",
    "ARNIKA: Euer Hammer schlägt noch, und alle eure Lampen brennen. Wir haben nichts angefasst. Primel hat den Boden gefegt.",
    "ARNIKA: Unser Schiff treibt weit draußen, noch hinter den beiden kleinen Welten. Stellt euer Signalgerät auf das Klopfen, dann hört ihr es rufen. Wenn ihr zurückkommt, kommt uns bitte besuchen."),
    ("ZEKIBM_EDELWEISS_RUMOR", "1,3"))

text("Edel_Arnika", "Edelweiß, Halle, Arnikas Aufnahme neben dem Tor: wen sie suchten", chain(
    "ARNIKA: Willkommen auf der Edelweiß. Das Tor bleibt offen, solange wir fort sind. Unser Clan sperrt keine Türen zu, hinter denen jemand Hilfe brauchen könnte.",
    "ARNIKA: Vor vielen Generationen ist ein Schiff unseres Volkes gesprungen, ohne jemandem zu sagen, wohin. Meine Großeltern hatten an Bord Freunde. Seitdem suchen wir.",
    "ARNIKA: Wir hatten schon aufgehört zu zählen, wie viele Sterne leer waren. Dann hörte Primel ein Klopfen. Alle sechs Sekunden, so regelmäßig wie ein Herz. Wer klopft, der lebt, haben wir gedacht.",
    "ARNIKA: Der Stein in der Halle gehört nicht zur Einrichtung. Er kam bei der Ankunft durch die Wand. Thymian hat ihm einen Namen gegeben, damit sich niemand vor ihm fürchtet. Er heißt Gast."),
    ("ZEKIBM_EDELWEISS_SUCHE", "2,3"), ("ZEKIBM_EDELWEISS_STEIN", "4"))

text("Edel_Thymian", "Edelweiß, gläserne Kanzel, Thymians Aufnahme: was sie auf den beiden Welten fanden", chain(
    "THYMIAN: Kanzelbuch. Wir waren unten. Auf der grauen Welt sitzen zwei an einem Landeplatz, auf der glühenden sitzen zwei in einer Warte. Alle vier sehen aus, als wären sie beim Warten eingeschlafen.",
    "THYMIAN: Neben jedem Paar steht eine große Tafel mit acht Augen. Die Tafeln sind verschieden. Arnika hat verstanden, dass jede zur anderen Welt gehört.",
    "THYMIAN: Sie haben sich also gegenseitig besucht und verpasst. Ich habe lange überlegt, ob ich die Tafeln tauschen soll. Aber es sind Geschenke. Geschenke bringt man nicht zurück.",
    "THYMIAN: Wir kamen wenige Tage zu spät. Nach all den Generationen: wenige Tage."),
    ("ZEKIBM_LANDEPLATZ_RUMOR4", "1,2"), ("ZEKIBM_GLUTWARTE_RUMOR3", "1,2"), ("ZEKIBM_EDELWEISS_SPAET", "3,4"))

text("Edel_Primel", "Edelweiß, Oberdeck, Primels Aufnahme beim Pflanzbeet: was Primel nach dem Klopfen hört", chain(
    "PRIMEL: Arnika sagt, ich soll schlafen. Aber zwischen den Schlägen ist noch etwas, und das hört man nur, wenn alle anderen schlafen.",
    "PRIMEL: Erst klopft der Hammer. Dann kommen drei ganz leise Töne zurück. Thymian sagt, das ist ein Echo. Ein Echo sagt aber nicht jedes Mal etwas anderes als man selbst.",
    "PRIMEL: Im Gas schweben kleine Häuser mit großen Ohren. Da hat also schon jemand vor mir zugehört. Das hat mich sehr gefreut.",
    "PRIMEL: Ich habe unsere Lampen auf den Hammer gestimmt. Wenn das Schiff wach ist, leuchten sie bei jedem Schlag kurz auf. Dann weiß sie, dass hier auch noch jemand ist."),
    ("ZEKIBM_WARTEN_RUMOR4", "2,3"), ("ZEKIBM_EDELWEISS_LAMPEN", "4"))

text("Edel_Steinbrech", "Edelweiß, Maschinenraum, Steinbrechs Aufnahme: warum das Schiff schläft", chain(
    "STEINBRECH: Wer das hört, steht in meinem Maschinenraum. Bitte nichts drehen. Außer der Platte im Boden, die ist dafür da.",
    "STEINBRECH: Drei Treffer. Einer ging in die Halle, einer unter den Bug, einer hier hinten durch das Dach. Der große Antrieb ist hin. Springen kann sie nie wieder. Leuchten und rufen kann sie noch lange.",
    "STEINBRECH: Ich habe sie schlafen gelegt, damit der Strom reicht, bis wir zurück sind. Wecken geht von hinten nach vorn: erst der Maschinenraum, dann das Oberdeck, zuletzt die Brücke. Auf jedem Boden liegt eine Platte mit unserer Blüte.",
    "STEINBRECH: Sie ist älter als jeder von uns. Sie flog schon, bevor das andere Schiff verschwand. Weiß angestrichen hat man damals alle, die suchen gehen, damit man sie von weitem sieht."),
    ("ZEKIBM_EDELWEISS_WECKEN", "3"), ("ZEKIBM_EDELWEISS_TREFFER", "2,4"))

text("Edel_Bordbuch", "Edelweiß, Brücke, Bordrechner: der Stand der Dinge", chain(
    "BORDRECHNER DER EDELWEISS. BETRIEBSART: SCHLAF. VERBLEIBENDER STROM: AUSREICHEND FÜR EINE SENDUNG.",
    "LETZTER KURSWECHSEL AUF GEHÖR. QUELLE: KLOPFEN, ABSTAND SECHS SEKUNDEN. ENTFERNUNG BEI ERSTEM EMPFANG: SEHR GROSS.",
    "ANKUNFT. DREI EINSCHLÄGE. HERKUNFT DER STEINE: DIE GLÜHENDE WELT. ABSICHT: KEINE ERKENNBAR.",
    "BESATZUNG: ARNIKA, THYMIAN, STEINBRECH, PRIMEL. STATUS: VON BORD GEGANGEN MIT DEM BEIBOOT. ZIEL: DORNEN AM INNEREN HIMMEL. GRUND: VON DORT KOMMT EIN SEHR ALTES NOTSIGNAL.",
    "RÜCKKEHR DES BEIBOOTS: AUSSTEHEND. WARTEZEIT: ZÄHLER VOLL.",
    "EINE NACHRICHT LIEGT BEREIT. STATUS: NICHT GESENDET. ZUM SENDEN SCHIFF WECKEN. REIHENFOLGE: MASCHINENRAUM, OBERDECK, BRÜCKE."),
    ("ZEKIBM_EDELWEISS_BEIBOOT", "4,5"), ("ZEKIBM_EDELWEISS_WECKEN", "6"))

text("Edel_Nachricht", "Edelweiß, Brücke, zweiter Rechner, erst nach dem Wecken: die Nachricht", chain(
    "SENDUNG LÄUFT. AN: ALLE SCHIFFE, DIE SUCHEN. VON: EDELWEISS. AUFGENOMMEN VON ARNIKA.",
    "WIR HABEN SIE GEFUNDEN. SIE WAREN NICHT VERLOREN. SIE HATTEN HÄUSER, KINDER, EINE SCHULE UND NACHBARN, MIT DENEN SIE SICH VERTRAGEN WOLLTEN.",
    "SIE HABEN EINER BEGRABENEN WELT EINE TÜR GEBAUT, WEIL EIN KIND DANACH GEFRAGT HAT. ICH GLAUBE, WIR HÄTTEN SIE SEHR GEMOCHT.",
    "WIR SIND ZU SPÄT GEKOMMEN, UM IHNEN DAS ZU SAGEN. DARUM SAGEN WIR ES EUCH: WENN IRGENDWO JEMAND KLOPFT, FLIEGT HIN. AUCH WENN ES WEIT IST.",
    "SENDUNG BEENDET. EMPFANGSBESTÄTIGUNGEN: KEINE. HINWEIS DES BORDRECHNERS: DAS SIGNAL IST UNTERWEGS. ES HAT KEINE EILE."),
    ("ZEKIBM_EDELWEISS_NACHRICHT", "2,3,4"))

# ================================================================================ Krume, the easter egg: no ship log, whoever finds it finds it
text("Krume_Farn", "Krume, winziger Asteroid um Schwermut, Aufnahme neben den Stühlen: wem die Blume gehört", chain(
    "DISTEL: Farn wollte eine Welt, die klein genug ist für eine einzige Blume. Ich habe am Rand der Ringe nachgesehen. Hier ist sie.",
    "FARN: Sie heißt Krume! Sie hat drei Vulkane, und zwei gehen. Den dritten fege ich trotzdem. Vielleicht schläft er nur.",
    "FARN: In der Kiste wohnt ein Tier. Man sieht es nicht, aber man merkt es. Bitte nicht aufmachen, sonst friert es.",
    "DISTEL: Die Dornensprösslinge müssen jeden Morgen weg, sonst sprengen sie Krume. Leider ist hier jede Minute Morgen. Farn hat viel zu tun.",
    "FARN: Ein Stuhl ist für abends und einer für morgens. Wenn die Sonne untergeht, macht die Blume ganz weit auf und singt. Aber nur, wenn einer da ist!",
    "DISTEL: Beim dritten Sonnenuntergang habe ich aufgehört zu messen. Ich glaube, dafür ist diese Welt da."))

# ================================================================================ Stumm: the city Grauwacht
text("Landeplatz_Wand", "Grauwacht, Landeplatz, Schriftwand neben Zanks Zeichen: die Wartenden von Zank", [
    (1, None, "GINSTER: Wir sind da, Grauwacht! Wir haben euch Zanks Zeichen gebracht. Es war schwer, und Eibe hat die ganze Zeit gesungen."),
    (2, 1, "EIBE: Hier ist niemand. Die Türme sind verschlossen und die Asche ist glatt. Alle sitzen wohl schon in der Tiefkammer."),
    (3, 2, "GINSTER: Wie wir es verlangt haben. Sie waren schneller als wir. Das sind gute Nachbarn."),
    (4, 2, "EIBE: Dann muss nur noch Mohn kommen und uns Stumms Zeichen geben. Danach fliegen wir alle vier zu Akelei."),
    (5, 4, "GINSTER: Mohn ist spät. Wir warten. Wer zwei Welten versöhnen will, darf nicht nach einer Stunde beleidigt sein.")],
    ("ZEKIBM_LANDEPLATZ_WARTEN", "1,4,5"), ("ZEKIBM_TIEFKAMMER_RUMOR2", "2"))

text("Markt_Wand", "Grauwacht, Markt, Schriftwand: der Beschluss des Rates", [
    (1, None, "RAT VON GRAUWACHT: Zu entscheiden ist, ob das Gezeitenwerk mit offener Drossel laufen darf. Dies ist die elfte Schicht Asche in meinem Leben, sagt die Älteste. Ich möchte keine zwölfte."),
    (2, 1, "KRESSE: Mein Haus hat sieben Stockwerke. In fünf davon war ich noch nie. Dort wohnten meine Großeltern, jetzt wohnt dort Asche."),
    (3, 1, "MOHN: Wenn der Strahl sechsmal so stark zieht, bleibt niemand auf der Straße stehen. Wir müssen vorher hinunter. Alle, auch die Alten."),
    (4, 3, "RAT VON GRAUWACHT: Beschlossen. Die Stadt geht in die Tiefkammer unter dem Schacht. Erst dann verlässt unser Zeichen die Stadt."),
    (5, 4, "MOHN: Ich bringe es selbst nach Zank. So etwas schickt man nicht. So etwas trägt man hin.")],
    ("ZEKIBM_MARKT_RAT", "1,4"), ("ZEKIBM_MARKT_MOHN", "5"), ("ZEKIBM_TIEFKAMMER_RUMOR3", "4"))

text("Schule_Wand", "Grauwacht, Schule, Schriftwand: das Spiel der Geschwister", [
    (1, None, "SALBEI: Heute spielen wir Einig-oder-Streit. Farn ist Zank, Nelke ist Stumm. Beide halten gleichzeitig eine Hand auf oder zu."),
    (2, 1, "FARN: Sind unsere Hände gleich, müssen alle still sein. Sind sie verschieden, müssen alle schreien!"),
    (3, 2, "NELKE: Beide zu ist auch gleich! Das vergisst Farn immer!"),
    (4, 1, "SALBEI: Und nun das Lied: Drei Schwestern gingen im Kreis herum, die eine war laut, die andre war stumm, die dritte ging zu nah an den Riesen heran. Nun klopft sie von innen, so fest sie nur kann."),
    (5, 4, "FARN: Salbei, wenn sie klopft, warum macht ihr dann keiner auf?")],
    ("ZEKIBM_SCHULE_SPIEL", "2,3"), ("ZEKIBM_SCHULE_LIED", "4"), ("ZEKIBM_HERZ_RUMOR2", "5"))

text("Turm_Kresse", "Grauwacht, oberste Stube eines Turmhauses: Kresses Nachricht an die Nachbarn", chain(
    "KRESSE: An alle, die mein Haus suchen: Ich bin mit Mohn nach Zank geflogen. Der Schlüssel liegt, wo er immer liegt.",
    "KRESSE: Ich habe die Stockwerke gezählt. Wenn das Werk hält, was Akelei verspricht, gehe ich morgen durch meine eigene Haustür. Durch die richtige. Die ganz unten.",
    "KRESSE: Sagt den Kindern, sie sollen in der Tiefkammer nicht rennen."),
    ("ZEKIBM_MARKT_KRESSE", "1,2"))

text("Tief_Rechner", "Tiefkammer, Kammerrechner: sie haben gewartet", chain(
    "TIEFKAMMER GRAUWACHT. ANWESEND: ALLE BEWOHNER BIS AUF ZWEI. ABWESEND: MOHN, KRESSE.",
    "TÜR: VERSCHLOSSEN DURCH ASCHE. LUFT: AUSREICHEND. STIMMUNG LAUT SALBEI: GUT. EINGABE VON FARN: SEHR GUT!!!",
    "WARTE AUF: ENDE DES ASCHESTRAHLS. WARTE AUF: ENDE DES ASCHESTRAHLS. WARTE AUF: ENDE DES ASCHESTRAHLS.",
    "ERSCHÜTTERUNG AUS RICHTUNG DES INNEREN SYSTEMS. ALLE ANWESENDEN: KEINE EINGABEN MEHR. DAUER: EIN AUGENBLICK.",
    "ZÄHLER SEIT LETZTER EINGABE: ÜBERGELAUFEN. TÜR: OFFEN. DIE KAMMER BEGRÜSST DEN ERSTEN BESUCH."),
    ("ZEKIBM_TIEFKAMMER_ENDE", "1,4"))

text("Tief_Wand", "Tiefkammer, Schriftwand: Briefe an die, die unterwegs waren", [
    (1, None, "SALBEI: Mohn, Kresse: Die Kinder malen euch ein Bild. Es soll fertig sein, wenn ihr zurück seid. Beeilt euch, sonst bemalen sie auch die Betten."),
    (2, 1, "FARN: Auf dem Bild sind alle DREI. Zank ist rot und Stumm ist grau, und die dritte habe ich nur mit dem Rand gemalt, weil keiner weiß, wie sie aussah."),
    (3, 2, "NELKE: Ich weiß es! Sie sieht aus wie beide zusammen."),
    (4, 1, "SALBEI: Draußen ist es ganz still. Ich habe nie gemerkt, wie laut Zanks Steine waren. Ob Mohn schon bei Ginster am Tisch sitzt?")],
    ("ZEKIBM_TIEFKAMMER_BRIEFE", "1,2,4"))

text("Tief_Akelei", "Tiefkammer, Aufnahme von Akelei: die Bitte an den, der die Drossel gelöst hat", chain(
    "AKELEI: Diese Aufnahme liegt in der Tiefkammer, damit man sie erst hört, wenn alles vorbei ist. Dann ist die Asche fort, und jemand hat beide Zeichen nebeneinandergelegt.",
    "AKELEI: Ich weiß nicht, wer das war. Ich hoffe, es waren Mohn und Ginster, und sie streiten gerade, wer zuerst durch die Tür darf.",
    "AKELEI: Wenn du aber jemand anderes bist: Dann hast du etwas getan, das wir nicht geschafft haben. Du bist zu beiden gegangen.",
    "AKELEI: Eine Bitte habe ich. Geh noch einmal hinaus und sieh nach oben. Zank müsste jetzt still sein. Das hat noch nie jemand gesehen. Sieh es dir für uns an."),
    ("ZEKIBM_TIEFKAMMER_BITTE", "3,4"))

# ================================================================================ Zank: the watch
text("Aussicht_Wand", "Zank, Aussicht: warum Zank speit und wohin", [
    (1, None, "EIBE: Zählung der Essen: zehn. Sechs davon stehen Stumm gegenüber, und jede hat heute dorthin geworfen. Keine Pause seit Beginn der Zählung."),
    (2, 1, "GINSTER: Schwermut zieht an ihr, Stumm zieht an ihr. Irgendwo muss es hinaus. Ich würde auch werfen."),
    (3, 1, "EIBE: Was am großen Krater landet, bleibt liegen: Dort fällt die alte Asche zurück. Wo genug davon liegt, ist die Esse darunter erloschen."),
    (4, 3, "GINSTER: Dann ist das die Lösung! Nicht wir müssen Zank zum Schweigen bringen. Die Asche muss heim.")],
    ("ZEKIBM_ZANK_ESSEN", "1,2"), ("ZEKIBM_ZANK_HEIM", "3,4"))

text("Glut_Rechner", "Glutwarte, Wartenrechner: der letzte Tag der Warte", chain(
    "GLUTWARTE, TAGESBUCH. BESATZUNG: GINSTER, EIBE. HITZESCHILDE: HALTEN. TEE: KALT.",
    "EINTRAG: BEIDE HABEN DIE WARTE VERLASSEN. ZWECK LAUT GINSTER: STUMM SOLL UNSER ZEICHEN NICHT HOLEN MÜSSEN. WIR BRINGEN ES.",
    "EINTRAG, EINE STUNDE SPÄTER: BESUCH. ZWEI PERSONEN, FREMDE SCHUHE, VIEL ASCHE AUF DEM BODEN. NAMEN: MOHN, KRESSE.",
    "MITTEILUNG AN DEN BESUCH: DIE BESATZUNG IST NICHT DA. ANTWORT DES BESUCHS: DANN WARTEN WIR.",
    "EINTRAG: DER BESUCH WARTET. EINTRAG: DER BESUCH WARTET. WEITERE EINTRÄGE: KEINE."),
    ("ZEKIBM_GLUTWARTE_ABFLUG", "2"), ("ZEKIBM_GLUTWARTE_BESUCH", "3,4"), ("ZEKIBM_LANDEPLATZ_RUMOR2", "2"))

text("Glut_Wand", "Glutwarte, Schriftwand neben Stumms Zeichen: die Wartenden von Stumm", [
    (1, None, "MOHN: Ginster, Eibe: Wir haben Stumms Zeichen neben eure Tür gestellt, da kann es Zank gut sehen. Wo seid ihr?"),
    (2, 1, "KRESSE: Der Tee ist noch warm! Weit können sie nicht sein."),
    (3, 2, "MOHN: Vielleicht holen sie gerade ihr Zeichen. Es wäre lustig, wenn sie es zu uns bringen."),
    (4, 3, "KRESSE: Mohn. Was, wenn sie es wirklich zu uns bringen?"),
    (5, 4, "MOHN: Dann sitzen sie jetzt auf unserem Landeplatz und warten höflich. Und wir sitzen hier. Einer muss losgehen. Aber wenn sie auch losgehen?")],
    ("ZEKIBM_GLUTWARTE_WARTEN", "1,3,4"), ("ZEKIBM_LANDEPLATZ_RUMOR3", "4,5"))

text("Glut_Kresse", "Glutwarte, Kresses Aufnahme: der Augenblick davor", chain(
    "KRESSE: Mohn schläft. Ich sitze am Glas und sehe nach Hause. Von hier oben ist Stumm eine graue Kugel, und nur die Spitzen von Grauwacht schauen heraus.",
    "KRESSE: Ich habe immer gedacht, Zank hasst uns. Von hier sieht man, dass sie nur nicht anders kann.",
    "KRESSE: Da ist ein Licht am inneren Himmel, grün und sehr schnell. Schön ist es. Ich wecke Mohn."),
    ("ZEKIBM_GLUTWARTE_LICHT", "2,3"))

# ================================================================================ ship log
SCHWERMUT = (
    entry("ZEKIBM_SCHWERMUT", "Schwermut", [
        rumor("ZEKIBM_SCHWERMUT_KLOPFEN", "Ein Klopfen vom Rand", "Weit draußen, hinter allem, was wir kennen, klopft etwas. Alle sechs Sekunden, immer gleich. Das Signalskop kennt die Frequenz schon."),
        fact("ZEKIBM_SCHWERMUT_FOUND", "Ein riesiger Planet aus grauem und schwarzem Gas, sehr weit weg von der Sonne. Zwei kleine Welten umkreisen ihn und einander."),
        fact("ZEKIBM_SCHWERMUT_LOTSEN", "Lotsenbojen der Nomai führen durch das Gas hinab. Ihre Pfeile zeigen nach unten: Irgendwo dort drin muss fester Boden sein."),
    ], [
        entry("ZEKIBM_STURM", "Das Auge des Sturms", [
            rumor("ZEKIBM_STURM_RUMOR", "Ein Sturm, der stehen bleibt", "Auf Schwermut dreht sich ein riesiger Wirbelsturm. In seiner Mitte ist ein dunkles Loch.", "ZEKIBM_SCHWERMUT"),
            rumor("ZEKIBM_STURM_RUMOR2", "Ein Pfeifen im Sturm", "Auf der Frequenz „Klopfen“ pfeift etwas, genau unter dem Auge des Sturms. Dort unten steht etwas Gebautes.", "ZEKIBM_SCHWERMUT"),
            fact("ZEKIBM_STURM_FOUND", "Der Wirbelsturm ist über fünf Kilometer breit. Seine Wolken türmen sich rings um das Auge auf, und an der Wand reißt der Wind alles mit sich."),
            fact("ZEKIBM_STURM_AUGE", "Im Auge ist die Luft klar. Ein Schacht führt durch das ganze Gas hinunter, und der Wind darin trägt mich zum Kern."),
            fact("ZEKIBM_STURM_WUNDE", "Der Sturm wandert nie. Distel nennt ihn eine Wunde: Hier ist die dritte Schwester in Schwermut hineingefallen."),
        ]),
        entry("ZEKIBM_RINGE", "Die Ringe von Schwermut", [
            rumor("ZEKIBM_RINGE_RUMOR", "Schräge Ringe", "Um Schwermut liegen breite Ringe, schräg zur Bahn der beiden kleinen Welten.", "ZEKIBM_SCHWERMUT"),
            fact("ZEKIBM_RINGE_FOUND", "Die Ringe bestehen aus Staub und zerrissenen Brocken. In den Rissen glänzt blankes Eisen."),
            fact("ZEKIBM_RINGE_SCHWESTER", "Das Eisen in den Ringen ist dasselbe wie im Kern. Schwermut hat es der dritten Schwester beim Fallen abgerissen."),
        ]),
        entry("ZEKIBM_KERN", "Der Eisenkern", [
            rumor("ZEKIBM_KERN_RUMOR", "Etwas Festes im Gas", "Die Bojen in Schwermut zeigen alle auf dieselbe Stelle, tief im Inneren.", "ZEKIBM_SCHWERMUT"),
            rumor("ZEKIBM_KERN_RUMOR2", "Wohin das Auge führt", "Der Schacht im Auge des Sturms führt gerade hinunter, bis zu etwas aus Eisen.", "ZEKIBM_STURM"),
            fact("ZEKIBM_KERN_FOUND", "Tief in Schwermut liegt eine Kugel aus blankem, reinem Eisen, so groß wie ein kleiner Mond."),
            fact("ZEKIBM_KERN_TORNADO", "Über den Kern ziehen Tornados. Sie saugen alles an, wirbeln es einmal herum und schleudern es Hunderte Meter weit weg."),
            fact("ZEKIBM_KERN_DRITTE", "Der Eisenkern ist der Rest einer dritten Welt. Zank, Stumm und sie waren Geschwister, bis Schwermut sie verschluckt hat."),
        ]),
        entry("ZEKIBM_WARTEN", "Die Horchwarten", [
            rumor("ZEKIBM_WARTEN_RUMOR", "Etwas klopft zurück", "Laut Werkrechner kommt nach jedem Hammerschlag etwas zurück. Drei Horchwarten im Gas haben zugehört. Bojen mit warmem Licht führen hin.", "ZEKIBM_LABOR"),
            rumor("ZEKIBM_WARTEN_RUMOR2", "Warmes Licht im Nebel", "Von der Bojenkette in Schwermut zweigen an drei Stellen Bojen mit warmem Licht ab.", "ZEKIBM_SCHWERMUT"),
            rumor("ZEKIBM_WARTEN_RUMOR4", "Kleine Häuser mit großen Ohren", "Auch Primel von der Edelweiß hat die drei leisen Töne nach dem Klopfen gehört und im Gas Häuser gesehen, die zuhören.", "ZEKIBM_EDELWEISS"),
            rumor("ZEKIBM_WARTEN_RUMOR3", "Drei Töne hintereinander", "Das Tor in der Narbe will drei Töne hören. Jede Horchwarte kennt nur einen davon.", "ZEKIBM_HERZ"),
            fact("ZEKIBM_WARTEN_FOUND", "Mitten im Gas schweben drei Splitter aus Eisen. Auf jedem steht eine Horchwarte der Nomai mit einer Platte, die nach jedem Hammerschlag einen Ton spielt."),
            fact("ZEKIBM_WARTEN_ANTWORT", "Enzian war sicher: Was nach dem Hammerschlag zurückkommt, ist kein Echo. Es ist eine Antwort."),
            fact("ZEKIBM_WARTEN_TON1", "Die äußere Warte hört den Ton mit vier Punkten."),
            fact("ZEKIBM_WARTEN_TON2", "Die mittlere Warte hört den Ton mit zwei Punkten."),
            fact("ZEKIBM_WARTEN_TON3", "Die innere Warte hört den Ton mit fünf Punkten."),
            fact("ZEKIBM_WARTEN_REGEL", "Der erste Ton kommt am weitesten hinaus, der letzte kaum aus der Tiefe. Die Antwort liest man von außen nach innen."),
            fact("ZEKIBM_WARTEN_SPLITTER", "Auch die Splitter sind Teile der dritten Schwester. Ihr Eisen zieht noch immer ein wenig."),
        ]),
        entry("ZEKIBM_HERZ", "Das Haus in der Narbe", [
            rumor("ZEKIBM_HERZ_RUMOR", "Die Rückseite des Kerns", "Die Antwort kommt aus einer großen Narbe auf der Rückseite des Eisenkerns. Akelei hat dort ein Haus gebaut, mit fünf Platten vor der Tür.", "ZEKIBM_WARTEN"),
            rumor("ZEKIBM_HERZ_RUMOR2", "Warum macht ihr keiner auf?", "Das Kind Farn fragte: Wenn die dritte Schwester klopft, warum macht ihr dann keiner auf?", "ZEKIBM_SCHULE"),
            fact("ZEKIBM_HERZ_FOUND", "In einer Mulde auf der Rückseite des Kerns steht ein Nomai-Haus. Eisen ist darum herumgewachsen wie Finger."),
            fact("ZEKIBM_HERZ_TOR", "Das Tor öffnet sich nur für jemanden, der zugehört hat: drei Töne, in der Reihenfolge, in der sie antwortet."),
            fact("ZEKIBM_HERZ_OFFEN", "Ich habe ihre Antwort auf den fünf Platten gespielt. Das Tor hat sich geöffnet."),
            fact("ZEKIBM_HERZ_TUER", "Akelei hat diese Tür wegen Farns Frage gebaut. Und der Hammer schlägt in ihrem Takt, damit sie weiß, dass jemand da ist."),
            fact("ZEKIBM_HERZ_NAME", "Die dritte Schwester hat einen Namen bekommen: Trost."),
            fact("ZEKIBM_HERZ_STILLE", "Im Haus schlägt ein Herz aus Eisen. Als ich bei ihm war, wurde es draußen ruhig: Die Tornados haben sich gelegt, und das Gas ist dünn geworden."),
            fact("ZEKIBM_HERZ_BLIND", "In der Kammer steht das Zeichen der dritten Schwester. Es ist blind, solange Zank und Stumm sich nicht einig sind."),
            fact("ZEKIBM_HERZ_ZEICHEN", "Seit die Drossel offen ist, sieht ihr Zeichen. Offen sind genau die Augen, in denen Zank und Stumm sich streiten: Es ist die Einstellung der Platten im Labor."),
        ]),
        entry("ZEKIBM_LABOR", "Das Gezeitenwerk", [
            rumor("ZEKIBM_LABOR_RUMOR", "Woher das Klopfen kommt", "Das Klopfen wird lauter, je tiefer man in Schwermut hineinfliegt.", "ZEKIBM_SCHWERMUT"),
            fact("ZEKIBM_LABOR_FOUND", "Ein Nomai-Labor auf dem Eisenkern. In der Mitte schlägt ein großer Hammer zwischen drei Ringen: Er macht das Klopfen."),
            fact("ZEKIBM_LABOR_UHR", "Das Gezeitenwerk hebt ab Minute 8 die Asche von Stumm nach Zank. Fertig wird es erst in Minute 26, vier Minuten nachdem die Sonne explodiert."),
            fact("ZEKIBM_LABOR_DROSSEL", "Eine Drossel bremst das Werk. Offen wäre es sechsmal so schnell. Dazu muss man acht Platten stellen und den Hammer schlagen lassen."),
            fact("ZEKIBM_LABOR_WARUM", "Akelei hat die Drossel so gebaut, dass beide Welten zustimmen müssen. Zank und Stumm haben je ein eigenes Zeichen."),
            fact("ZEKIBM_LABOR_REGEL", "„Wo Zank und Stumm einig sind, schweigt die Platte. Wo sie streiten, klingt sie.“ Gelesen wird vom Pfeil aus im Uhrzeigersinn."),
            fact("ZEKIBM_LABOR_GELOEST", "Ich habe die Drossel gelöst. Der Aschestrahl stürzt jetzt sechsmal so schnell nach Zank."),
        ], curiosity=True),
        entry("ZEKIBM_EDELWEISS", "Die Edelweiß", [
            rumor("ZEKIBM_EDELWEISS_RUMOR", "Es war noch jemand hier", "Im Labor liegt eine Aufnahme von einem fremden Schiff. Es treibt weit draußen um Schwermut, noch hinter Zank und Stumm, und ruft auf der Frequenz „Klopfen“.", "ZEKIBM_LABOR"),
            rumor("ZEKIBM_EDELWEISS_RUMOR2", "Eine Stimme von weit draußen", "Auf der Frequenz „Klopfen“ ruft etwas, das nicht zu Schwermut, Zank oder Stumm gehört.", "ZEKIBM_SCHWERMUT"),
            fact("ZEKIBM_EDELWEISS_FOUND", "Ein weißes Nomai-Raumschiff treibt um Schwermut. Drei Löcher klaffen darin. An seinem offenen Tor hängt ein Landeplatz, auf dem Platz für mein Schiff ist."),
            fact("ZEKIBM_EDELWEISS_SUCHE", "Die Besatzung gehörte zu einem anderen Clan. Sie suchte ein Schiff, das vor vielen Generationen verschwunden war, und folgte dem Klopfen hierher."),
            fact("ZEKIBM_EDELWEISS_STEIN", "In der Halle liegt ein Stein, der durch die Wand kam. Die Besatzung hat ihn Gast genannt."),
            fact("ZEKIBM_EDELWEISS_TREFFER", "Drei Steine von Zank haben die Edelweiß getroffen. Springen kann sie nicht mehr. Sie flog schon, bevor das andere Schiff verschwand."),
            fact("ZEKIBM_EDELWEISS_SPAET", "Sie kamen wenige Tage nach dem Ende an. Auf Zank und auf Stumm fanden sie je zwei Wartende."),
            fact("ZEKIBM_EDELWEISS_BEIBOOT", "Alle vier flogen mit dem Beiboot zu einem alten Notsignal in den Dornen. Sie sind nie zurückgekommen."),
            fact("ZEKIBM_EDELWEISS_LAMPEN", "Primel hat die Lampen des Schiffs auf den Hammer gestimmt. Ist es wach, leuchten sie bei jedem Schlag."),
            fact("ZEKIBM_EDELWEISS_WECKEN", "Das Schiff schläft. Wecken geht von hinten nach vorn, mit drei Bodenplatten: erst Maschinenraum, dann Oberdeck, zuletzt Brücke."),
            fact("ZEKIBM_EDELWEISS_WACH", "Ich habe die Edelweiß geweckt. Alle Lampen brennen, und auf der Brücke geht ihre Nachricht hinaus."),
            fact("ZEKIBM_EDELWEISS_NACHRICHT", "„Wir haben sie gefunden. Sie waren nicht verloren. Wenn irgendwo jemand klopft, fliegt hin. Auch wenn es weit ist.“"),
        ]),
        entry("ZEKIBM_KANONE", "Die Gravitationskanone im Kern", [
            fact("ZEKIBM_KANONE_FOUND", "Neben dem Labor steht eine Gravitationskanone mit einem Shuttle. So kamen die Nomai aus Schwermut heraus."),
            fact("ZEKIBM_KANONE_FLUG", "Das Flugbuch nennt zwei Flüge in derselben Stunde: Ginster und Eibe brachten Zanks Zeichen nach Stumm, Mohn und Kresse brachten Stumms Zeichen nach Zank. Niemand kam je im Labor an."),
        ]),
    ]),
)

STUMM = (
    entry("ZEKIBM_STUMM", "Stumm", [
        rumor("ZEKIBM_STUMM_RUMOR", "Eine graue Welt", "Das Gezeitenwerk soll eine Stadt auf Stumm von der Asche befreien.", "ZEKIBM_LABOR"),
        fact("ZEKIBM_STUMM_FOUND", "Eine Welt voller Asche. Nur die Spitzen von Türmen schauen heraus: Darunter liegt eine ganze Stadt, Grauwacht."),
        fact("ZEKIBM_STUMM_STIMME", "Auch Stumm ist auf der Frequenz „Klopfen“ zu hören: ein leises Flötenlied. Es hält denselben Takt wie das Klopfen."),
        fact("ZEKIBM_STUMM_ASCHE", "Als die Asche stieg, bauten die Nomai von Grauwacht in die Höhe, Stockwerk auf Stockwerk. Die ältesten Straßen liegen ganz unten."),
    ], [
        entry("ZEKIBM_LANDEPLATZ", "Der Landeplatz von Grauwacht", [
            rumor("ZEKIBM_LANDEPLATZ_RUMOR", "Zanks Zeichen flog nach Stumm", "Laut Flugbuch brachten Ginster und Eibe Zanks Zeichen zum Landeplatz von Grauwacht.", "ZEKIBM_KANONE"),
            rumor("ZEKIBM_LANDEPLATZ_RUMOR2", "Sie wollten es selbst bringen", "Ginster und Eibe haben die Glutwarte verlassen, um ihr Zeichen nach Stumm zu bringen.", "ZEKIBM_GLUTWARTE"),
            rumor("ZEKIBM_LANDEPLATZ_RUMOR3", "Auf dem falschen Landeplatz", "Mohn und Kresse ahnten, dass Ginster und Eibe zur selben Zeit bei ihnen zu Hause warteten.", "ZEKIBM_GLUTWARTE"),
            rumor("ZEKIBM_LANDEPLATZ_RUMOR4", "Zwei, die warten", "Thymian von der Edelweiß fand auf Stumm zwei Nomai an einem Landeplatz, neben sich eine Tafel mit acht Augen.", "ZEKIBM_EDELWEISS"),
            fact("ZEKIBM_LANDEPLATZ_FOUND", "Hoch am Rand der Stadt, über der Asche, liegt ein Landeplatz mit einem großen Zeichen: Zanks Zeichen, acht Augen, offen oder geschlossen."),
            fact("ZEKIBM_LANDEPLATZ_ZEICHEN", f"Zanks Zeichen, vom Pfeil aus im Uhrzeigersinn: {eyes(AUGEN_ZANK)}."),
            fact("ZEKIBM_LANDEPLATZ_WARTEN", "Ginster und Eibe haben hier auf Mohn gewartet, damit alle vier zusammen zu Akelei fliegen. Mohn kam nicht."),
        ]),
        entry("ZEKIBM_MARKT", "Der Markt von Grauwacht", [
            rumor("ZEKIBM_MARKT_RUMOR", "Unter der sinkenden Asche", "Wenn der Strahl die Asche von Stumm abträgt, kommt nach den Dächern zuerst der Markt zum Vorschein.", "ZEKIBM_STUMM"),
            fact("ZEKIBM_MARKT_FOUND", "Ein achteckiger Markt mit Ständen und Tüchern, auf einer Terrasse über den Gassen."),
            fact("ZEKIBM_MARKT_RAT", "Der Rat hat beschlossen: Bevor Stumms Zeichen die Stadt verlässt, gehen alle hinunter in die Tiefkammer."),
            fact("ZEKIBM_MARKT_MOHN", "Mohn wollte Stumms Zeichen selbst nach Zank tragen: „So etwas schickt man nicht.“"),
            fact("ZEKIBM_MARKT_KRESSE", "Kresse flog mit. Kresse wollte am nächsten Tag durch die eigene Haustür gehen, die ganz unten."),
        ]),
        entry("ZEKIBM_SCHULE", "Die Schule von Grauwacht", [
            rumor("ZEKIBM_SCHULE_RUMOR", "Ein Lied von drei Geschwistern", "Salbei sagt, die Kinder von Grauwacht singen seit jeher von drei Geschwistern.", "ZEKIBM_KERN"),
            fact("ZEKIBM_SCHULE_FOUND", "In den Gassen liegt eine Schule. Papierwelten hängen von der Decke, und eine Tafel zeigt drei Planeten statt zwei."),
            fact("ZEKIBM_SCHULE_SPIEL", "Das Spiel Einig-oder-Streit: Sind beide Hände gleich, ob offen oder zu, ist es still. Sind sie verschieden, schreien alle."),
            fact("ZEKIBM_SCHULE_LIED", "„Die dritte ging zu nah an den Riesen heran. Nun klopft sie von innen, so fest sie nur kann.“"),
        ]),
        entry("ZEKIBM_TIEFKAMMER", "Die Tiefkammer", [
            rumor("ZEKIBM_TIEFKAMMER_RUMOR", "Zu tief für diese Schleife", "Das Gezeitenwerk legt Grauwacht frei, aber der tiefste Ort kommt erst nach der Supernova zum Vorschein. Es muss schneller gehen.", "ZEKIBM_LABOR"),
            rumor("ZEKIBM_TIEFKAMMER_RUMOR2", "Wo sind alle?", "Eibe glaubte, die Bewohner von Grauwacht säßen schon in der Tiefkammer.", "ZEKIBM_LANDEPLATZ"),
            rumor("ZEKIBM_TIEFKAMMER_RUMOR3", "Alle hinunter", "Die ganze Stadt sollte in die Tiefkammer am Grund des Schachts gehen.", "ZEKIBM_MARKT"),
            fact("ZEKIBM_TIEFKAMMER_FOUND", "Am Grund des Schachts, unter der letzten Asche, steht die Tiefkammer. An der Rückwand ist ein Bild der drei Geschwister."),
            fact("ZEKIBM_TIEFKAMMER_ENDE", "Alle Bewohner bis auf Mohn und Kresse haben hier auf das Ende des Strahls gewartet. Dann kam in einem Augenblick das Ende für alle."),
            fact("ZEKIBM_TIEFKAMMER_BRIEFE", "Salbei und die Kinder schrieben Briefe an Mohn und Kresse. Das Bild sollte fertig sein, wenn beide zurückkommen."),
            fact("ZEKIBM_TIEFKAMMER_BITTE", "Akelei bittet, noch einmal hinauszugehen und nach oben zu sehen: Zank müsste jetzt still sein."),
            fact("ZEKIBM_TIEFKAMMER_STILLE", "Die letzte Asche ist auf Zank angekommen und hat die Vulkane erstickt. Zum ersten Mal wirft Zank nicht mehr nach Stumm."),
        ]),
    ]),
)

ZANK = (
    entry("ZEKIBM_ZANK", "Zank", [
        rumor("ZEKIBM_ZANK_RUMOR", "Eine glühende Welt", "Alles, was das Gezeitenwerk von Stumm hebt, soll nach Zank zurück.", "ZEKIBM_LABOR"),
        fact("ZEKIBM_ZANK_FOUND", "Eine Lavawelt voller Risse und Vulkane. Sie wirft ununterbrochen glühende Brocken auf ihre Schwester Stumm."),
        fact("ZEKIBM_ZANK_STIMME", "Zank zupft und brummt auf der Frequenz „Klopfen“. Hört man Zank, Stumm und das Klopfen zugleich, wird ein einziges Lied daraus."),
        fact("ZEKIBM_ZANK_ESSEN", "Sechs von zehn Vulkanen stehen Stumm gegenüber. Eibe hat gezählt: Es gab nie eine Pause."),
        fact("ZEKIBM_ZANK_VULKANE", "Schwermuts Schwerkraft knetet Zank durch, deshalb speit sie. Linde: „Nicht aus Bosheit. Sie wird gequält.“"),
        fact("ZEKIBM_ZANK_HEIM", "Unter genug Asche erlischt eine Esse. Ginsters Einfall: Die Asche muss zurück nach Zank."),
    ], [
        entry("ZEKIBM_GLUTWARTE", "Die Glutwarte", [
            rumor("ZEKIBM_GLUTWARTE_RUMOR", "Ginster auf Zank", "Akelei nennt Ginster: Auf Zank gab es Nomai, die Zanks Zeichen hüteten.", "ZEKIBM_LABOR"),
            rumor("ZEKIBM_GLUTWARTE_RUMOR2", "Stumms Zeichen flog nach Zank", "Laut Flugbuch brachten Mohn und Kresse Stumms Zeichen zur Glutwarte auf Zank.", "ZEKIBM_KANONE"),
            rumor("ZEKIBM_GLUTWARTE_RUMOR3", "Zwei andere, die warten", "Thymian von der Edelweiß fand auch auf Zank zwei Nomai mit einer Tafel. Sie gehört zur anderen Welt.", "ZEKIBM_EDELWEISS"),
            fact("ZEKIBM_GLUTWARTE_FOUND", "Hinter einem Fächer aus Hitzeschilden steht eine Nomai-Warte. Daneben steht Stumms Zeichen, acht Augen, offen oder geschlossen."),
            fact("ZEKIBM_GLUTWARTE_ZEICHEN", f"Stumms Zeichen, vom Pfeil aus im Uhrzeigersinn: {eyes(AUGEN_STUMM)}."),
            fact("ZEKIBM_GLUTWARTE_ABFLUG", "Ginster und Eibe haben die Warte verlassen, um Zanks Zeichen selbst nach Stumm zu bringen."),
            fact("ZEKIBM_GLUTWARTE_BESUCH", "Eine Stunde nach ihrem Abflug kamen Mohn und Kresse an. Sie beschlossen zu warten."),
            fact("ZEKIBM_GLUTWARTE_WARTEN", "Beide Mannschaften hatten dieselbe freundliche Idee zur selben Zeit. Jede saß bei der anderen vor leerer Tür."),
            fact("ZEKIBM_GLUTWARTE_LICHT", "Kresse sah von hier ein grünes, sehr schnelles Licht am inneren Himmel. Danach gibt es keine Aufnahme mehr."),
        ]),
    ]),
)
WORLDS = {"Schwermut": SCHWERMUT, "Stumm": STUMM, "Zank": ZANK}


def write_all(mod):
    out = os.path.join(mod, "planets", "text")
    os.makedirs(out, exist_ok=True)
    for name, (comment, blocks, facts) in TEXTS.items():
        xml = ['<?xml version="1.0" encoding="utf-8"?>', f"<!-- {comment} -->", f'<NomaiObject {XSI}text_schema.xsd">']
        for i, parent, t in blocks:
            xml += ["  <TextBlock>", f"    <ID>{i}</ID>"] + ([f"    <ParentID>{parent}</ParentID>"] if parent else []) + [f"    <Text>{escape(t)}</Text>", "  </TextBlock>"]
        xml.append("  <ShipLogConditions>")
        for fid, cond in facts:
            xml += ["    <RevealFact>", f"      <FactID>{fid}</FactID>", f"      <Condition>{cond}</Condition>", "    </RevealFact>"]
        with open(os.path.join(out, name + ".xml"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(xml + ["  </ShipLogConditions>", "</NomaiObject>"]) + "\n")
    vs.MOD = mod
    for name, entries in WORLDS.items():
        vs.write(f"{name}.xml", f"ZEKIBM_WELT_{name.upper()}", "Das Binäre Mysterium, geschrieben von tools/mysterium_texts.py", entries, tree="ZEKIBM_LABOR")


def cards():
    """id -> (name, ids of its facts)"""
    out = {}

    def walk(e):
        out[e[0]] = (e[1], [f[1] for f in e[2]])
        for c in e[3]:
            walk(c)
    for entries in WORLDS.values():
        for e in entries:
            walk(e)
    return out
