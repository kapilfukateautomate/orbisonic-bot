"""Public-domain tunes as exact notes (semitones from middle C = 0). Only works whose composers
died long ago, or traditional folk tunes. Each bounce in a melody video plays the next note,
and the name is revealed at the end.

semis_g3(note) turns a note into the sound engine's numbering (semitones above G3).
"""

TUNES = {
    "ode_to_joy": {
        "name": "Ode to Joy", "by": "Beethoven, 1824",
        "notes": [4, 4, 5, 7, 7, 5, 4, 2, 0, 0, 2, 4, 4, 2, 2,
                  4, 4, 5, 7, 7, 5, 4, 2, 0, 0, 2, 4, 2, 0, 0,
                  2, 2, 4, 0, 2, 4, 5, 4, 0, 2, 4, 5, 4, 2, 0, 2, -5,
                  4, 4, 5, 7, 7, 5, 4, 2, 0, 0, 2, 4, 2, 0, 0],
    },
    "fur_elise": {
        "name": "Für Elise", "by": "Beethoven, 1810",
        "notes": [16, 15, 16, 15, 16, 11, 14, 12, 9, 0, 4, 9, 11, 4, 8, 11, 12,
                  4, 16, 15, 16, 15, 16, 11, 14, 12, 9, 0, 4, 9, 11, 4, 12, 11, 9],
    },
    "mountain_king": {
        "name": "In the Hall of the Mountain King", "by": "Grieg, 1875",
        "notes": [-3, -1, 0, 2, 4, 0, 4, 3, -1, 3, 2, -2, 2,
                  -3, -1, 0, 2, 4, 0, 4, 9, 7, 4, 0, 4, 7],
    },
    "twinkle": {
        "name": "Twinkle Twinkle Little Star", "by": "French folk tune, 1761",
        "notes": [0, 0, 7, 7, 9, 9, 7, 5, 5, 4, 4, 2, 2, 0,
                  7, 7, 5, 5, 4, 4, 2, 7, 7, 5, 5, 4, 4, 2,
                  0, 0, 7, 7, 9, 9, 7, 5, 5, 4, 4, 2, 2, 0],
    },
    "canon_d": {
        "name": "Canon in D", "by": "Pachelbel, around 1700",
        "notes": [18, 16, 14, 13, 11, 9, 11, 13, 14, 13, 11, 9, 7, 6, 7, 4],
    },
    "lullaby": {
        "name": "Brahms' Lullaby", "by": "Brahms, 1868",
        "notes": [4, 4, 7, 4, 4, 7, 4, 7, 12, 11, 9, 9, 7,
                  2, 4, 5, 2, 2, 4, 5, 2, 5, 11, 9, 7, 11, 12],
    },
    "jingle_bells": {
        "name": "Jingle Bells", "by": "James Lord Pierpont, 1857",
        "notes": [4, 4, 4, 4, 4, 4, 4, 7, 0, 2, 4, 5, 5, 5, 5, 5, 4, 4, 4, 4, 2, 2, 4, 2, 7],
    },
    "turkish_march": {
        "name": "Turkish March", "by": "Mozart, about 1783",
        "notes": [11, 9, 8, 9, 12, 14, 12, 11, 12, 16, 17, 16, 15, 16, 23, 21, 20, 21, 23, 21, 20, 21, 24],
    },
}
C4_ABOVE_G3 = 5


def semis_g3(note):
    return note + C4_ABOVE_G3


def note(tune, i):
    """The i-th note of a tune (it starts again from the top when it runs out)."""
    seq = TUNES[tune]["notes"]
    return seq[i % len(seq)]


def pitch01(tune, i):
    """The same note as 0..1 (for the sound event's pitch field: low..high)."""
    seq = TUNES[tune]["notes"]
    lo, hi = min(seq), max(seq)
    return (note(tune, i) - lo) / max(1, hi - lo)


def reveal(tune):
    t = TUNES[tune]
    return f"{t['name']} ({t['by']})"
