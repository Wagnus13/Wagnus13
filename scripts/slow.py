"""
Deixa as animacoes dos SVGs da snake mais lentas multiplicando as duracoes.
"""
import re
import sys

FATOR = 2.0

for caminho in sys.argv[1:]:
    with open(caminho, encoding="utf-8") as f:
        svg = f.read()
    svg = re.sub(
        r"(\d+(?:\.\d+)?)(ms|s)\b",
        lambda m: f"{float(m.group(1)) * FATOR:g}{m.group(2)}",
        svg,
    )
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(svg)
