# export_graph.py
from neo4j import GraphDatabase
import json

# Connect to Neo4j
driver = GraphDatabase.driver("neo4j://127.0.0.1:7687", auth=("neo4j", "12345678"), encrypted=False)

def export_graph(filename="graph_export.json"):
    with driver.session() as session:
        # Fetch nodes
        nodes = session.run("MATCH (n) RETURN n, labels(n) AS labels")
        node_list = []
        node_id_map = {}  # for mapping internal Neo4j IDs to indices
        for i, record in enumerate(nodes):
            n = record["n"]
            node_list.append({
                "id": i,
                "label": n.get("name") or n.get("text") or f"node_{i}",
                "type": record["labels"][0].lower() if record["labels"] else "node",
                **n
            })
            node_id_map[n.id] = i

        # Fetch edges
        edges = session.run("MATCH (a)-[r]->(b) RETURN a, r, b")
        edge_list = []
        for record in edges:
            src_id = node_id_map[record["a"].id]
            tgt_id = node_id_map[record["b"].id]
            edge_list.append({
                "source": src_id,
                "target": tgt_id,
                "type": type(record["r"]).__name__,  # just for readability
                **dict(record["r"])
            })

        # Write JSON
        graph_data = {"nodes": node_list, "edges": edge_list}
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(graph_data, f, indent=2)
        print(f"Graph exported to {filename}")

export_graph()
driver.close() 