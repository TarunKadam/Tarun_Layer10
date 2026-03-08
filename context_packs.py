# context_packs.py
from neo4j import GraphDatabase
import json

driver = GraphDatabase.driver("neo4j://127.0.0.1:7687", auth=("neo4j", "12345678"), encrypted=False)

def generate_context_pack(entities, filename="context_packs.json"):
    packs = []
    with driver.session() as session:
        for entity in entities:
            result = session.run("""
                MATCH (e:Entity {name:$entity})-[:INVOLVED_IN]->(c:Claim)-[:SUPPORTED_BY]->(ev:Evidence)
                RETURN collect(c.text) AS claims, collect(ev.text) AS evidence
            """, entity=entity).single()

            if result:
                claims = result["claims"]
                evidence = result["evidence"]
                for i, claim in enumerate(claims):
                    packs.append({
                        "question": f"What claims involve {entity}?",
                        "context": [{
                            "claim": claim,
                            "evidence": evidence,  # for simplicity, attach all evidence
                            "entity": entity
                        }]
                    })

    # Write JSON
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(packs, f, indent=2)
    print(f"Context packs exported to {filename}")

# Example usage:
generate_context_pack(["Enroncredit", "Jeff Skilling"])
driver.close()