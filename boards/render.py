"""Run `python3 boards/render.py` to rebuild the self-contained README diagrams."""

from html import escape
from math import atan2, cos, dist, pi, sin
from pathlib import Path


# Pitch coordinates: (0, 0) at the top left, (864, 560) at the bottom right.
# The team attacks right. Player keys distinguish the two CBs, CMs and STs.
ROLES = "GK LB LCB RCB RB CDM LCM RCM CAM LS RS".split()
GOLD = "#ffda55"
WHITE = "#fff"

PITCH = """
<defs>
  <pattern id="grass" width="144" height="560" patternUnits="userSpaceOnUse">
    <rect width="72" height="560" fill="#fff" opacity=".052"/>
  </pattern>
  <linearGradient id="turf" x2="0" y2="1">
    <stop stop-color="#187652"/><stop offset=".5" stop-color="#20865e"/><stop offset="1" stop-color="#146b50"/>
  </linearGradient>
  <pattern id="net" width="5" height="5" patternUnits="userSpaceOnUse">
    <path d="M5 0H0V5" fill="none" stroke="#fff" stroke-width="1"/>
  </pattern>
  <g id="end">
    <rect x="-21" y="249" width="21" height="62" fill="url(#net)"/>
    <path d="M0 114H136V446H0 M0 205H45V355H0 M136 220A75 75 0 0 1 136 340"/>
    <circle cx="91" cy="280" r="2" fill="#fff"/>
    <path d="M0 13A13 13 0 0 0 13 0 M0 547A13 13 0 0 1 13 560"/>
  </g>
  <g id="player">
    <circle cy="3" r="22" fill="#0c302b" opacity=".45"/>
    <circle r="21" fill="#d92743" stroke="#fff" stroke-width="2.5"/>
  </g>
  <g id="opponent">
    <circle cy="2" r="15" fill="#0c302b" opacity=".45"/>
    <circle r="14" fill="#14243b" stroke="#c6d6e7" stroke-width="2"/>
  </g>
  <g id="ball">
    <circle r="10" fill="white" stroke="#112135" stroke-width="1.6"/>
    <path d="M0 -4L4 -1 2.5 3.5H-2.5L-4 -1Z M-4 -9H4L0 -7Z M9 -4L9 3 7 -2Z
             M-9 -4L-9 3 -7 -2Z M3 9L8 6 4 6Z M-3 9L-8 6 -4 6Z" fill="#112135"/>
  </g>
</defs>
<rect x="-48" y="0" width="960" height="728" rx="18" fill="#102437"/>
<g transform="translate(0 84)">
  <rect x="-48" y="-20" width="960" height="600" fill="url(#turf)"/>
  <rect x="-48" y="-20" width="960" height="600" fill="url(#grass)"/>
  <g fill="none" stroke="#fff" opacity=".69" stroke-width="2">
    <rect width="864" height="560"/>
    <path d="M432 0V560"/>
    <circle cx="432" cy="280" r="75"/>
    <circle cx="432" cy="280" r="2" fill="#fff"/>
    <use href="#end"/><use href="#end" transform="translate(864) scale(-1 1)"/>
  </g>
</g>"""


def towards(a, b, gap):
    return tuple(round(x + (y - x) * gap / dist(a, b)) for x, y in zip(a, b))


def arrow(a, b, run=False):
    # Draw the head separately so even short dashed runs finish with a solid tip.
    x, y = towards(b, a, 15)
    dx, dy = (b[0] - x) / 2, (b[1] - y) / 2
    dash = ' stroke-dasharray="9 8"' if run else ""
    color = WHITE if run else GOLD
    return (
        f'<path d="M{a[0]} {a[1]}L{x} {y}" stroke="{color}" stroke-width="4"'
        f' stroke-linecap="round"{dash}/>'
        f'<path d="M{b[0]} {b[1]}L{x-dy} {y+dx} {x+dy} {y-dx}Z" fill="{color}"/>'
    )


def zone(points):
    return (f'<polygon points="{points}" fill="#e0ff93" fill-opacity=".16" '
            'stroke="#d7ff9e" stroke-width="2" stroke-dasharray="5 6"/>')


def turn(ball, centre, start, release):
    """Guide the ball around the receiving marker and into the next pass."""
    end, catch = ball[-1]
    x, y = centre
    first = atan2(catch[1] - y, catch[0] - x)
    last = atan2(release[1] - y, release[0] - x)
    angle = (last - first + pi) % (2 * pi) - pi
    for fraction in (1 / 3, 2 / 3):
        t = round(end + fraction * (start - end), 2)
        a = first + fraction * angle
        ball.append((t, (round(x + 35 * cos(a)), round(y + 35 * sin(a)))))


def board(name, title, team, opponents, passes, runs=(), space=""):
    """Passes: (start, end, from, to). Runs: (start, end, player, destination).

    Times are percentages of the loop. Use @0, @1, ... for opponents.
    """
    assert len(team) == len(opponents) == 11
    positions = dict(zip(ROLES, team))
    positions.update({f"@{i}": p for i, p in enumerate(opponents)})
    targets = {who: dest for _, _, who, dest in runs}
    css, paths, pieces = [], [], []

    def animate(key, frames, attribute, timing="ease-in-out"):
        css.append(f".{key} {{animation: {key} 10s {timing} infinite}}")
        steps = " ".join(f"{t}% {{{attribute}:{v}}}" for t, v in frames)
        css.append(f"@keyframes {key} {{{steps}}}")

    def move(key, frames, timing="ease-in-out"):
        x, y = frames[0][1]
        animate(key, [(t, f"translate({a-x}px,{b-y}px)") for t, (a, b) in frames], "transform", timing)

    def route(start, end, a, b, run=False):
        key = f"route{len(paths)}"
        animate(key, [(0, 1), (start, 1), (end, .18), (97, .18), (100, 1)], "opacity")
        paths.append(f'<g class="{key}">{arrow(a, b, run)}</g>')

    for start, end, who, dest in runs:
        origin = positions[who]
        move(who, [(start, origin), (end, dest), (97, dest), (99, origin)])
        route(start, end, towards(origin, dest, 25), dest, True)

    ball = []
    for start, end, passer, receiver in passes:
        a = targets.get(passer, positions[passer])
        b = receiver if isinstance(receiver, tuple) else targets.get(receiver, positions[receiver])
        release = towards(a, b, 25 if passer.startswith("@") else 31)
        catch = b if isinstance(receiver, tuple) else towards(b, a, 25 if receiver.startswith("@") else 31)
        if ball:
            turn(ball, a, start, release)
        ball.extend([(start, release), (end, catch)])
        route(start, end, release, catch)

    # Hide the reset; the still image and opening hold show the whole pattern.
    move("football", ball + [(97, ball[-1][1]), (99, ball[0][1])], "linear")
    animate("play", [(0, 1), (93, 1), (97, 0), (99, 0), (100, 1)], "opacity")
    pieces.append(f'<use class="football" href="#ball" x="{ball[0][1][0]}" y="{ball[0][1][1]}"/>')
    for who, (x, y) in positions.items():
        if who.startswith("@"):
            pieces.append(f'<use href="#opponent" x="{x}" y="{y}"/>')
        else:
            label = {"LS": "ST", "RS": "ST", "LCB": "CB", "RCB": "CB",
                     "LCM": "CM", "RCM": "CM"}.get(who, who)
            size = 15 if len(label) == 3 else 18
            pieces.append(f'<g transform="translate({x} {y})"><g class="{who}"><use href="#player"/>'
                          f'<text font-size="{size}" y="6">{label}</text></g></g>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="-48 0 960 728" width="960" height="728">
<!-- Generated by boards/render.py. Edit the play there and rerun the script. -->
<title>{escape(title)}</title>
<style>
text {{font-family:Arial,sans-serif;font-weight:bold;fill:white}}
@media (prefers-reduced-motion: no-preference) {{
{chr(10).join(css)}
}}
</style>
{PITCH}
<rect x="-18" y="14" width="56" height="36" rx="7" fill="{GOLD}"/>
<text x="10" y="39" text-anchor="middle" font-size="21" style="fill:#102437">{name[:2].upper()}</text>
<text x="57" y="41" font-size="26">{escape(title)}</text>
<text x="740" y="39" font-size="18" letter-spacing="2">ATTACK</text>
{arrow((833, 32), (883, 32))}
<g transform="translate(0 84)" class="play">
{space}
{chr(10).join(paths)}
<g text-anchor="middle">
{chr(10).join(pieces)}
</g>
</g>
<g font-size="19">
  <use href="#player" transform="translate(20 696) scale(.66)"/><text x="46" y="703">Our team</text>
  <use href="#opponent" x="237" y="696"/><text x="263" y="703">Opponent</text>
  {arrow((449, 696), (509, 696))}<text x="525" y="703">Pass / shot</text>
  {arrow((699, 696), (759, 696), True)}<text x="775" y="703">Run</text>
</g>
</svg>
"""
    Path(__file__).with_name(name + ".svg").write_text(svg, encoding="utf-8")


# 2. Buildup
board(
    "2a-wide", "Release the wide striker",
    [(50, 280), (315, 58), (180, 194), (180, 366), (273, 478),
     (305, 280), (398, 157), (398, 386), (472, 270), (555, 177), (566, 329)],
    [(827, 280), (652, 127), (666, 239), (646, 335), (637, 443),
     (490, 123), (577, 253), (484, 360), (469, 453), (316, 197), (260, 337)],
    [(20, 40, "LCB", "LB"), (49, 76, "LB", "LS")],
    [(14, 50, "LS", (609, 48)), (32, 69, "CAM", (555, 177))],
)

board(
    "2b-pivot", "Switch play through the CDM",
    [(53, 280), (321, 86), (191, 210), (179, 370), (386, 501),
     (311, 286), (398, 157), (430, 396), (521, 279), (601, 50), (595, 336)],
    [(827, 280), (646, 143), (693, 227), (673, 373), (624, 456),
     (525, 186), (464, 263), (518, 374), (513, 478), (312, 203), (327, 395)],
    [(19, 39, "RCB", "CDM"), (49, 79, "CDM", "LS")],
    [(39, 78, "RS", (682, 286))],
)

board(
    "2b-overlap", "Find the advancing RB in the final third",
    [(53, 280), (274, 86), (191, 210), (179, 370), (350, 506),
     (311, 286), (398, 157), (426, 399), (510, 250), (607, 180), (562, 368)],
    [(827, 280), (646, 108), (693, 227), (687, 347), (666, 410),
     (525, 152), (454, 239), (492, 322), (509, 438), (312, 203), (327, 395)],
    [(19, 39, "RCB", "CDM"), (47, 80, "CDM", "RB")],
    [(15, 80, "RB", (748, 506)), (21, 56, "RS", (639, 294))],
)

board(
    "2c-central", "Give the wide striker an inside option",
    [(50, 280), (272, 80), (171, 200), (179, 371), (368, 514),
     (301, 266), (386, 150), (380, 365), (474, 256), (578, 219), (550, 394)],
    [(827, 280), (642, 110), (652, 222), (656, 341), (649, 448),
     (472, 143), (565, 291), (464, 356), (443, 416), (316, 201), (265, 315)],
    [(17, 34, "RCB", "RCM"), (40, 56, "RCM", "RB"), (62, 83, "RB", "RS")],
    [(34, 63, "RS", (600, 510)), (45, 76, "CAM", (550, 394))],
)

# 3. Wide attacks
board(
    "3a-cross", "Far-post knockdown and first-time finish",
    [(64, 280), (780, 55), (366, 196), (366, 362), (472, 484),
     (483, 275), (581, 137), (594, 396), (605, 263), (706, 159), (676, 449)],
    [(833, 262), (689, 91), (747, 219), (705, 347), (639, 373),
     (605, 74), (612, 204), (548, 320), (579, 471), (438, 163), (307, 271)],
    [(30, 54, "LB", "RS"), (59, 69, "RS", "CAM"), (73, 83, "CAM", (874, 303))],
    [(17, 54, "RS", (807, 347)), (33, 66, "CAM", (683, 259))],
)

board(
    "3b-rotation", "Switch through midfield to the advancing RB",
    [(62, 280), (498, 48), (296, 180), (298, 358), (385, 520),
     (425, 276), (550, 193), (550, 340), (631, 255), (677, 58), (663, 343)],
    [(826, 280), (735, 83), (758, 186), (733, 300), (735, 403),
     (640, 117), (592, 195), (557, 286), (631, 409), (410, 135), (366, 314)],
    [(24, 36, "LS", "LCM"), (41, 53, "LCM", "CDM"),
     (58, 70, "CDM", "RCM"), (75, 87, "RCM", "RB")],
    [(13, 34, "LCM", (537, 113)), (23, 54, "RCM", (530, 415)), (40, 87, "RB", (725, 513))],
)

board(
    "3c-diagonal", "Run behind the line, support the second ball",
    [(60, 280), (573, 43), (254, 186), (262, 353), (686, 524),
     (427, 313), (482, 149), (535, 387), (585, 236), (638, 78), (607, 464)],
    [(830, 280), (704, 107), (707, 209), (679, 309), (681, 469),
     (564, 113), (509, 266), (499, 330), (464, 426), (366, 171), (295, 270)],
    [(24, 67, "LCM", "RS")],
    [(19, 67, "RS", (779, 275)), (30, 76, "CAM", (642, 270)), (33, 79, "RCM", (590, 321))],
    zone("542,221 685,221 685,369 542,369"),
)

# 5. Defensive organization
board(
    "5a-compact", "Drop into a compact 4-3-1-2 in our half",
    [(32, 280), (108, 106), (95, 214), (95, 346), (108, 454),
     (162, 280), (192, 182), (192, 378), (309, 280), (355, 184), (355, 357)],
    [(707, 280), (174, 50), (522, 204), (522, 355), (345, 495),
     (278, 155), (404, 270), (264, 411), (287, 338), (145, 150), (144, 390)],
    [(28, 53, "@5", "@1")],
    [(14, 48, "CAM", (242, 280)), (33, 72, "LS", (372, 52))],
    zone("61,143 223,143 283,280 223,417 61,417"),
)

board(
    "5b-cover", "Cover the gap when a centre-back goes wide",
    [(46, 280), (231, 91), (139, 202), (139, 347), (182, 434),
     (248, 266), (327, 162), (318, 375), (410, 259), (478, 69), (508, 330)],
    [(815, 280), (556, 118), (664, 225), (657, 355), (550, 472),
     (316, 48), (371, 235), (413, 415), (151, 41), (207, 181), (209, 344)],
    [(15, 39, "@5", "@8")],
    [(35, 67, "LCB", (130, 94)), (40, 73, "CDM", (137, 236))],
    zone("99,154 172,154 172,299 99,299"),
)

# 6. Pressing
board(
    "6a-mid-block", "Trigger the press on the wide pass",
    [(49, 280), (234, 103), (216, 223), (216, 344), (239, 451),
     (298, 286), (357, 174), (355, 380), (437, 276), (519, 194), (530, 345)],
    [(815, 280), (469, 48), (665, 193), (675, 347), (566, 490),
     (333, 80), (489, 245), (430, 395), (414, 153), (268, 167), (267, 365)],
    [(19, 43, "@2", "@1")],
    [(26, 64, "LS", (526, 65)), (29, 66, "LCM", (391, 64)), (32, 71, "CAM", (466, 127)),
     (34, 74, "RS", (575, 166)), (36, 75, "RCM", (384, 246))],
    zone("350,1 577,1 551,111 387,111"),
)

board(
    "6b-high-press", "Match a back three with a 4-3-3 press",
    [(63, 280), (393, 70), (313, 207), (313, 352), (393, 490),
     (438, 278), (518, 158), (518, 402), (594, 280), (659, 192), (659, 368)],
    [(846, 280), (729, 110), (738, 280), (729, 450), (453, 56),
     (572, 147), (493, 280), (572, 413), (453, 504), (367, 198), (367, 362)],
    [(22, 46, "@0", "@2")],
    [(17, 64, "CAM", (691, 280)), (22, 69, "LS", (678, 111)), (22, 69, "RS", (678, 449))],
)
