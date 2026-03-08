import json

# ---------------- LOAD GRAPH ----------------

with open("memory_graph_edges.json", "r", encoding="utf-8") as f:
    edges = json.load(f)

print("Memory graph loaded.")
print(f"Total relationships: {len(edges)}")


# ---------------- QUERY FUNCTION ----------------

def query_entity(entity_name):

    matches = []

    for edge in edges:

        source = edge["source"].lower()
        target = edge["target"].lower()

        if entity_name.lower() in source or entity_name.lower() in target:
            matches.append(edge)

    return matches

# ---------------- ALIAS INSPECTION ----------------

def show_aliases(entity):

    try:
        with open("entity_aliases.json", "r", encoding="utf-8") as f:
            aliases = json.load(f)

        entity_lower = entity.lower()

        for canonical, alias_list in aliases.items():

            if entity_lower == canonical.lower() or entity_lower in [a.lower() for a in alias_list]:

                print("\nMerged aliases for this entity:")

                print(f"Canonical entity: {canonical}")

                for a in alias_list:
                    print("-", a)

                return

    except FileNotFoundError:
        pass

# ---------------- INTERACTIVE QUERY ----------------

while True:

    print("\n----------------------------")
    user_query = input("Enter entity to search (or 'exit'): ")

    if user_query.lower() == "exit":
        break

    results = query_entity(user_query)
    with open("query_memory_graph.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print("Query results saved to query_memory_graph.json")

    if not results:
        print("No relationships found.")
        continue

    print(f"\nFound {len(results)} relationships:\n")

    for i, r in enumerate(results, start=1):

        print(f"--- Relationship {i} ---")

        print(f"Source: {r['source']}")
        print(f"Relation: {r['relation']}")
        print(f"Target: {r['target']}")

        print("\nEvidence:")
        print(r['evidence'])

        print("------------------------\n")
    show_aliases(user_query)