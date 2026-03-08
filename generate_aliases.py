import json
from rapidfuzz import fuzz

# Load extracted entities
with open("memory_graph_edges.json", "r", encoding="utf-8") as f:
    edges = json.load(f)

entities = set()

for e in edges:
    entities.add(e["source"])
    entities.add(e["target"])

entities = list(entities)

alias_map = {}
visited = set()

THRESHOLD = 90

for i, e1 in enumerate(entities):

    if e1 in visited:
        continue

    aliases = []

    for e2 in entities:

        if e1 == e2 or e2 in visited:
            continue

        score = fuzz.ratio(e1.lower(), e2.lower())

        if score > THRESHOLD:
            aliases.append(e2)
            visited.add(e2)

    if aliases:
        alias_map[e1] = aliases

    visited.add(e1)

# save aliases
with open("entity_aliases.json", "w", encoding="utf-8") as f:
    json.dump(alias_map, f, indent=2)

print("Alias file generated: entity_aliases.json")