"""Génère card.svg : carte façon neofetch (avatar ASCII + infos + stats GitHub).

Lancé chaque nuit par l'Action. En local : GITHUB_TOKEN=... python card.py
"""
import datetime
import json
import os
import urllib.request
from html import escape

USER = os.environ.get("USERNAME", "amex-32")
WIDTH = 58  # largeur de la colonne de droite, en caractères

INFOS = [
    ("OS", "Windows 11 / Linux"),
    ("Uptime", None),  # calculé depuis la création du compte
    ("Host", "alexandre-k.vercel.app"),
    ("Kernel", "OSINT | Outils de bureau"),
    ("Shell", "PowerShell"),
    None,
    ("Languages.Programming", "Python, Go, JavaScript"),
    ("Languages.Computer", "HTML, CSS, SQL, JSON"),
    ("Languages.Real", "Français, English"),
    None,
    ("Hobbies.Software", "OSINT, apps hors ligne"),
    ("Hobbies.Real", "Musique"),
    ("Project", "Noctule"),
]
CONTACT = [
    ("Website", "alexandre-k.vercel.app"),
    ("GitHub", f"github.com/{USER}"),
]

QUERY = """query($login: String!) { user(login: $login) {
  createdAt
  followers { totalCount }
  pullRequests { totalCount }
  issues { totalCount }
  contributionsCollection { totalCommitContributions restrictedContributionsCount }
} }"""


def get_json(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_stats():
    # Dépôts et étoiles via REST : le jeton d'Action renvoie des nœuds vides en GraphQL pour les autres dépôts.
    repos = get_json(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        u = json.load(r)["data"]["user"]
    c = u["contributionsCollection"]
    return {
        "created": u["createdAt"],
        "Repos": len(repos),
        "Stars": sum(r["stargazers_count"] for r in repos),
        "Commits": c["totalCommitContributions"] + c["restrictedContributionsCount"],
        "Followers": u["followers"]["totalCount"],
        "PRs": u["pullRequests"]["totalCount"],
        "Issues": u["issues"]["totalCount"],
    }


def uptime(created, today):
    start = datetime.date.fromisoformat(created[:10])
    months = (today.year - start.year) * 12 + today.month - start.month
    if today.day < start.day:
        months -= 1
    anchor_m = start.month + months
    anchor = datetime.date(start.year + (anchor_m - 1) // 12, (anchor_m - 1) % 12 + 1, min(start.day, 28))
    years, months = divmod(months, 12)
    parts = ([f"{years} yr(s)"] if years else []) + [f"{months} mo(s)", f"{(today - anchor).days} day(s)"]
    return ", ".join(parts)


# Une ligne = liste de (texte, classe). Classes : k clé, v valeur, d pointillés/décor.
def kv(key, value, width=WIDTH):
    dots = "." * max(1, width - len(key) - len(str(value)) - 4)
    return [(". ", "d"), (key.replace(".", "\x00"), "k"), (": ", "d"), (dots, "d"), (" " + str(value), "v")]


def title(text, width=WIDTH):
    return [("- ", "d"), (text, "t"), (" " + "-" * (width - len(text) - 6), "d")]


def build_lines(stats, today):
    lines = [[(f"amex@{USER}", "t"), (" " + "-" * (WIDTH - len(USER) - 10), "d")], [(".", "d")]]
    for item in INFOS:
        if item is None:
            lines.append([(".", "d")])
            continue
        key, val = item
        lines.append(kv(key, val if val else uptime(stats["created"], today)))
    lines += [[(".", "d")], title("Contact")] + [kv(k, v) for k, v in CONTACT]
    lines += [[(".", "d")], title("GitHub Stats")]
    half = (WIDTH - 3) // 2
    for a, b in (("Repos", "Stars"), ("Commits", "Followers"), ("PRs", "Issues")):
        lines.append(kv(a, stats[a], half + 2) + [(" | ", "d")] + kv(b, stats[b], half)[1:])
    return lines


def render(ascii_art, lines):
    fs, lh, cw = 14, 20, 8.4  # taille de police, interligne, largeur d'un caractère
    art_w = max(len(l) for l in ascii_art)
    x_info = 30 + (art_w + 4) * cw
    rows = max(len(ascii_art), len(lines))
    w = int(x_info + WIDTH * cw + 30)
    h = rows * lh + 50
    y0 = 25 + (rows - len(ascii_art)) * lh // 2 + fs
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Carte de profil de {USER}">',
        "<style>text{font-family:Consolas,'DejaVu Sans Mono',Menlo,monospace;font-size:%dpx;white-space:pre}"
        ".a{fill:#9fb3c8}.k{fill:#a3e635}.v{fill:#e8f1f8}.d{fill:#4b5d73}.t{fill:#2ee6a6}</style>" % fs,
        f'<rect width="{w}" height="{h}" rx="12" fill="#0b1320"/>',
    ]
    for i, line in enumerate(ascii_art):
        out.append(f'<text x="30" y="{y0 + i * lh}" class="a" xml:space="preserve">{escape(line)}</text>')
    yi = 25 + (rows - len(lines)) * lh // 2 + fs
    for i, parts in enumerate(lines):
        spans = []
        for text, cls in parts:
            if cls == "k" and "\x00" in text:  # Languages.Programming : la partie après le point en clair
                head, tail = text.split("\x00", 1)
                spans.append(f'<tspan class="k">{escape(head)}</tspan><tspan class="d">.</tspan><tspan class="k">{escape(tail)}</tspan>')
            else:
                spans.append(f'<tspan class="{cls}">{escape(text)}</tspan>')
        out.append(f'<text x="{x_info:.0f}" y="{yi + i * lh}" xml:space="preserve">{"".join(spans)}</text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "ascii.txt"), encoding="utf-8") as f:
        art = f.read().rstrip("\n").split("\n")
    lines = build_lines(fetch_stats(), datetime.date.today())
    for parts in lines:  # garde-fou : aucune ligne ne doit dépasser la colonne
        assert len("".join(t for t, _ in parts)) <= WIDTH + 4, parts
    with open(os.path.join(here, "card.svg"), "w", encoding="utf-8") as f:
        f.write(render(art, lines))


if __name__ == "__main__":
    assert uptime("2026-10-27T15:11:57Z", datetime.date(2026, 12, 10)) == "1 mo(s), 13 day(s)"
    assert uptime("2024-01-05T00:00:00Z", datetime.date(2026, 3, 1)) == "2 yr(s), 1 mo(s), 24 day(s)"
    main()
