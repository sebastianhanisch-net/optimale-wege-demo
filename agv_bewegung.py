"""Gleichzeitige Bewegung in einem Takt, Nachweis dauerhaft festsitzender Fahrzeuge und Prüfung jedes Takts.

Folgeregel 'Umlauf' (umlauf=True): ein geschlossener Kreis aus drei oder mehr Fahrzeugen darf gemeinsam weiterrücken.
'Blockregelung' (umlauf=False): nur in ein Feld, das frei wird, ohne dass sich dabei ein Kreis schließt. Ein Platztausch ist nie erlaubt.
Teil des gemeinsamen Rechenkerns: unverändert kopieren."""

from collections import deque


class TaktFehler(Exception):
    """Ein Takt verletzt eine Regel (Doppelbelegung, Sprung, Fahrt gegen die Einbahn, Platztausch, Kreis bei Blockregelung)."""


def wunschkreise(pos, wunsch) -> list:
    """Alle Kreise wartender Fahrzeuge: i will auf das Feld von j, j auf das von k, ..., zurück zu i. Jeder Kreis in Fahrtreihenfolge."""
    belegt = {p: i for i, p in enumerate(pos)}
    farbe = [0] * len(pos)
    kreise = []
    for s in range(len(pos)):
        kette, i = [], s
        while i is not None and farbe[i] == 0 and wunsch[i] != pos[i]:
            farbe[i] = 1
            kette.append(i)
            i = belegt.get(wunsch[i])
        if i is not None and farbe[i] == 1:
            kreise.append(kette[kette.index(i):])
        for j in kette:
            farbe[j] = 2
    return kreise


def blockierende_kreise(pos, wunsch, umlauf=True) -> list:
    """Kreise, die so nie weiterrücken: zu zweit immer (Platztausch), ab drei nur bei Blockregelung."""
    return [k for k in wunschkreise(pos, wunsch) if len(k) == 2 or not umlauf]


def ausfuehren(pos, wunsch, umlauf=True) -> list:
    """Neue Positionen, wenn alle gleichzeitig ziehen: wunsch[i] ist das gewünschte Feld (oder das eigene).

    Wollen mehrere auf dasselbe Feld, gewinnt ein stehendes Fahrzeug, dann (bei Umlauf) wer in einem geschlossenen Kreis ab drei wartet,
    sonst die kleinere Nummer."""
    n = len(pos)
    belegt = {p: i for i, p in enumerate(pos)}
    will = list(wunsch)
    ziel = {pos[i]: i for i in range(n) if will[i] == pos[i]}
    im_kreis = set()
    if umlauf:
        for kreis in wunschkreise(pos, will):
            if len(kreis) > 2:
                im_kreis.update(kreis)
        for i in sorted(im_kreis):
            ziel[will[i]] = i
    for i in range(n):
        if will[i] != pos[i] and i not in im_kreis:
            if will[i] in ziel:
                will[i] = pos[i]
            else:
                ziel[will[i]] = i
    status = [0] * n                                    # 0 offen, 1 in Arbeit, 2 zieht, 3 steht
    for start in range(n):
        if status[start]:
            continue
        kette = []
        i = start
        while True:
            if status[i] == 2 or status[i] == 3:
                zieht = status[i] == 2
                break
            if status[i] == 1:                          # Kreis
                k = kette.index(i)
                kreis = kette[k:]
                zieht = umlauf and len(kreis) > 2
                for j in kreis:
                    status[j] = 2 if zieht else 3
                kette = kette[:k]
                break
            if will[i] == pos[i]:
                status[i] = 3
                zieht = False
                break
            status[i] = 1
            kette.append(i)
            j = belegt.get(will[i])
            if j is None:
                zieht = True
                break
            i = j
        for j in reversed(kette):
            status[j] = 2 if zieht else 3
    return [will[i] if status[i] == 2 else pos[i] for i in range(n)]


def wartende_dahinter(pos, wunsch, menge) -> set:
    """Fahrzeuge außerhalb von `menge`, deren Warteschlange (wunsch -> Besitzer -> wunsch ...) in `menge` endet."""
    belegt = {p: i for i, p in enumerate(pos)}
    drin = set(menge)
    nicht = set()
    for s in range(len(pos)):
        kette, i = [], s
        while i is not None and i not in drin and i not in nicht and i not in kette and wunsch[i] != pos[i]:
            kette.append(i)
            i = belegt.get(wunsch[i])
        if i is not None and i in drin:
            drin.update(kette)
        else:
            nicht.update(kette)
    return drin - set(menge)


def festsitzende(pos, wunsch, umlauf=True) -> set:
    """Für Regeln mit festem Wunsch (nur warten): alle Fahrzeuge, die nie mehr fahren, also die blockierenden Kreise und wer dahinter wartet."""
    kern = {i for k in blockierende_kreise(pos, wunsch, umlauf) for i in k}
    return kern | wartende_dahinter(pos, wunsch, kern) if kern else set()


def _weg_frei(nach, start, ziel, gesperrt) -> bool:
    """Gibt es von `start` zum Ziel einen Weg, der keines der gesperrten Felder betritt (das Zielfeld selbst ist erlaubt)?"""
    if start == ziel:
        return True
    if start in gesperrt:
        return False
    gesehen = {start}
    q = deque([start])
    while q:
        a = q.popleft()
        for b in nach[a]:
            if b == ziel:
                return True
            if b not in gesehen and b not in gesperrt:
                gesehen.add(b)
                q.append(b)
    return False


def _grosse_komponenten(knoten, kanten) -> list:
    """Stark zusammenhängende Komponenten ab drei Knoten (nur dort kann ein Kreis ab drei entstehen)."""
    def erreichbar(s):
        gesehen, q = set(), deque([s])
        while q:
            a = q.popleft()
            for b in kanten[a]:
                if b not in gesehen:
                    gesehen.add(b)
                    q.append(b)
        return gesehen

    vor = {a: erreichbar(a) for a in knoten}
    fertig, komponenten = set(), []
    for a in knoten:
        if a in fertig:
            continue
        k = {a} | {b for b in vor[a] if a in vor[b]}
        fertig |= k
        if len(k) >= 3:
            komponenten.append(k)
    return komponenten


def festsitzende_mit_umweg(karte, pos, wunsch, ziele, umlauf=True) -> set:
    """Für die Regel 'ausweichen': Fahrzeuge, die beweisbar nie mehr fahren (vorsichtig: es kann mehr festsitzen, als gemeldet wird).

    Gesucht ist die größte Menge S, in der jedes Mitglied (1) auf ein Feld eines Mitglieds wartet und (2) jedes Nachbarfeld entweder von einem
    Mitglied belegt ist oder keinen Weg zum Ziel an allen Mitgliedern vorbei hat (ein Umweg nimmt dieses Feld also nie), und in der (3) bei
    Umlauf kein Kreis ab drei entstehen kann. Solange S so bleibt, kann kein Mitglied als erstes fahren."""
    belegt = {p: i for i, p in enumerate(pos)}
    s = {i for i in range(len(pos)) if wunsch[i] != pos[i] and wunsch[i] in belegt}
    nach = karte.nach
    while s:
        gesperrt = {pos[k] for k in s}
        raus = set()
        for i in s:
            if belegt[wunsch[i]] not in s:
                raus.add(i)
                continue
            for c in nach[pos[i]]:
                if belegt.get(c) not in s and ziele[i] is not None and _weg_frei(nach, c, ziele[i], gesperrt):
                    raus.add(i)
                    break
        if not raus and umlauf:
            kanten = {}
            for i in s:
                k = {belegt[wunsch[i]]}
                z = ziele[i]
                if z is not None and z in nach[pos[i]] and belegt.get(z) in s:
                    k.add(belegt[z])
                kanten[i] = k
            for komp in _grosse_komponenten(sorted(s), kanten):
                raus |= komp
        if not raus:
            return s
        s -= raus
    return s


def pruefe_takt(karte, alt, neu, umlauf=True) -> None:
    """Wirft TaktFehler, wenn der Übergang alt -> neu eine Regel verletzt."""
    if len(alt) != len(neu):
        raise TaktFehler("andere Fahrzeugzahl")
    if len(set(neu)) != len(neu):
        raise TaktFehler("zwei Fahrzeuge auf einem Feld")
    belegt = {p: i for i, p in enumerate(alt)}
    for i, (a, b) in enumerate(zip(alt, neu)):
        if a == b:
            continue
        if b not in karte.nach[a]:
            raise TaktFehler("Sprung oder Fahrt gegen die Einbahn (Fahrzeug %d)" % i)
        j = belegt.get(b)
        if j is not None and j != i and neu[j] == a:
            raise TaktFehler("Platztausch (Fahrzeuge %d und %d)" % (i, j))
    if not umlauf:
        fahren = [neu[i] if neu[i] != alt[i] else alt[i] for i in range(len(alt))]
        if wunschkreise(alt, fahren):
            raise TaktFehler("Kreis rückt trotz Blockregelung weiter")
