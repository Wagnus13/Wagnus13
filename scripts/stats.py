"""
Gera os cards de estatisticas do perfil (stats.svg e langs.svg) a partir
da API GraphQL do GitHub. Precisa do secret STATS_TOKEN com leitura de
repositorios para contar os privados tambem.
"""
import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "Wagnus13")
TOKEN = os.environ["STATS_TOKEN"]
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist"

BG = "#000000"
BORDER = "#00fee3"
GREEN = "#03fc17"
TEXT = "#ffffff"
MUTED = "#8b8b8b"
FONT = "'Fira Code', Consolas, 'Courier New', monospace"
IGNORAR = {"HTML", "CSS", "SCSS", "Batchfile", "PowerShell"}

QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
    }
    repositories(ownerAffiliations: OWNER, isFork: false, first: 100, after: $cursor) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


def gql(cursor=None):
    body = json.dumps({"query": QUERY, "variables": {"login": USER, "cursor": cursor}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def coletar():
    user = gql()
    repos = list(user["repositories"]["nodes"])
    page = user["repositories"]["pageInfo"]
    while page["hasNextPage"]:
        mais = gql(page["endCursor"])["repositories"]
        repos += mais["nodes"]
        page = mais["pageInfo"]

    langs = {}
    for repo in repos:
        for e in repo["languages"]["edges"]:
            nome = e["node"]["name"]
            if nome in IGNORAR:
                continue
            atual = langs.setdefault(nome, [0, e["node"]["color"] or GREEN])
            atual[0] += e["size"]

    c = user["contributionsCollection"]
    stats = [
        ("Commits no último ano", c["totalCommitContributions"] + c["restrictedContributionsCount"]),
        ("Pull requests", c["totalPullRequestContributions"]),
        ("Issues", c["totalIssueContributions"]),
        ("Repositórios", user["repositories"]["totalCount"]),
        ("Estrelas", sum(r["stargazerCount"] for r in repos)),
    ]
    return stats, langs


def card(largura, altura, titulo, corpo):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" viewBox="0 0 {largura} {altura}">
<style>
  text {{ font-family: {FONT}; }}
  .t {{ fill: {GREEN}; font-size: 15px; font-weight: 600; }}
  .l {{ fill: {TEXT}; font-size: 13px; }}
  .v {{ fill: {GREEN}; font-size: 13px; font-weight: 600; }}
  .m {{ fill: {MUTED}; font-size: 11px; }}
  .row {{ opacity: 0; animation: in .5s ease forwards; }}
  @keyframes in {{ to {{ opacity: 1; }} }}
</style>
<rect x="0.5" y="0.5" width="{largura - 1}" height="{altura - 1}" rx="4" fill="{BG}" stroke="{BORDER}"/>
<text x="20" y="32" class="t">{escape(titulo)}</text>
{corpo}
</svg>
"""


def svg_stats(stats):
    linhas = []
    for i, (rotulo, valor) in enumerate(stats):
        y = 66 + i * 28
        linhas.append(
            f'<g class="row" style="animation-delay:{i * 120}ms">'
            f'<text x="20" y="{y}" class="l">&gt; {escape(rotulo)}</text>'
            f'<text x="330" y="{y}" class="v" text-anchor="end">{valor}</text></g>'
        )
    return card(350, 66 + len(stats) * 28, f"{USER} // stats", "\n".join(linhas))


def svg_langs(langs, limite=6):
    top = sorted(langs.items(), key=lambda kv: kv[1][0], reverse=True)[:limite]
    total = sum(v[0] for _, v in top) or 1
    partes, x = [], 20
    for nome, (tam, cor) in top:
        w = 260 * tam / total
        partes.append(f'<rect x="{x:.1f}" y="48" width="{w:.1f}" height="8" fill="{cor}"/>')
        x += w
    for i, (nome, (tam, cor)) in enumerate(top):
        col, lin = i % 2, i // 2
        cx, cy = 20 + col * 140, 84 + lin * 24
        pct = 100 * tam / total
        partes.append(
            f'<g class="row" style="animation-delay:{i * 100}ms">'
            f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{cor}"/>'
            f'<text x="{cx + 16}" y="{cy}" class="l">{escape(nome)}</text>'
            f'<text x="{cx + 128}" y="{cy}" class="m" text-anchor="end">{pct:.1f}%</text></g>'
        )
    altura = 84 + ((len(top) + 1) // 2) * 24
    return card(300, altura, "linguagens", "\n".join(partes))


def main():
    stats, langs = coletar()
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "stats.svg"), "w", encoding="utf-8") as f:
        f.write(svg_stats(stats))
    with open(os.path.join(OUT, "langs.svg"), "w", encoding="utf-8") as f:
        f.write(svg_langs(langs))


if __name__ == "__main__":
    main()
