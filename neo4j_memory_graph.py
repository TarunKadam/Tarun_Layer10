# neo4j_memory_graph_updated.py
from neo4j import GraphDatabase
import json
from datetime import datetime
import time

# --- CONNECT TO NEO4J ---
uri = "neo4j://127.0.0.1:7687"
user = "neo4j"
password = "12345678"
driver = GraphDatabase.driver(uri, auth=(user, password), encrypted=False)

def close_driver():
    driver.close()

# --- NODE FUNCTIONS WITH VERSIONING ---
def add_entity(tx, name, aliases=None):
    aliases = aliases or []
    tx.run(
        """
        MERGE (e:Entity {name: $name})
        ON CREATE SET e.aliases = $aliases
        ON MATCH SET e.aliases = $aliases
        """,
        name=name, aliases=aliases
    )

def add_claim(tx, text, timestamp=None, source_email=None, email_id=None):
    now = datetime.utcnow().isoformat()
    
    existing = tx.run(
        "MATCH (c:Claim {email_id:$email_id}) WHERE c.valid_to IS NULL RETURN c.text AS text",
        email_id=email_id
    ).single()

    if existing and existing["text"] == text:
        return

    # Close previous version
    tx.run(
        "MATCH (c:Claim {email_id:$email_id}) WHERE c.valid_to IS NULL SET c.valid_to = $now",
        email_id=email_id, now=now
    )

    # Create new version
    tx.run(
        """
        MERGE (c:Claim {email_id:$email_id, text:$text})
        SET c.timestamp = $timestamp,
            c.source_email = $source_email,
            c.valid_from = $now,
            c.valid_to = NULL,
            c.deleted = false
        """,
        email_id=email_id, text=text, timestamp=timestamp, source_email=source_email, now=now
    )

def add_evidence(tx, text, email_id=None):
    now = datetime.utcnow().isoformat()
    
    existing = tx.run(
        "MATCH (ev:Evidence {email_id:$email_id}) WHERE ev.valid_to IS NULL RETURN ev.text AS text",
        email_id=email_id
    ).single()

    if existing and existing["text"] == text:
        return

    # Close previous version
    tx.run(
        "MATCH (ev:Evidence {email_id:$email_id}) WHERE ev.valid_to IS NULL SET ev.valid_to = $now",
        email_id=email_id, now=now
    )

    # Create new version
    tx.run(
        """
        MERGE (ev:Evidence {email_id:$email_id, text:$text})
        SET ev.valid_from = $now,
            ev.valid_to = NULL,
            ev.deleted = false
        """,
        email_id=email_id, text=text, now=now
    )

# --- RELATIONSHIPS WITH VERSIONING ---
def link_entity_claim(tx, entity_name, claim_email_id):
    now = datetime.utcnow().isoformat()
    
    # Close old relationships
    tx.run(
        """
        MATCH (e:Entity {name:$entity_name})-[r:INVOLVED_IN]->(c:Claim {email_id:$claim_email_id, valid_to:NULL})
        SET r.valid_to = $now
        """,
        entity_name=entity_name, claim_email_id=claim_email_id, now=now
    )
    
    # Create new relationship
    tx.run(
        """
        MATCH (e:Entity {name:$entity_name}), (c:Claim {email_id:$claim_email_id, valid_to:NULL})
        MERGE (e)-[r:INVOLVED_IN]->(c)
        SET r.valid_from = $now, r.valid_to = NULL
        """,
        entity_name=entity_name, claim_email_id=claim_email_id, now=now
    )

def link_claim_evidence(tx, claim_email_id, evidence_email_id):
    now = datetime.utcnow().isoformat()
    
    # Close old relationships
    tx.run(
        """
        MATCH (c:Claim {email_id:$claim_email_id, valid_to:NULL})-[r:SUPPORTED_BY]->(ev:Evidence {email_id:$evidence_email_id, valid_to:NULL})
        SET r.valid_to = $now
        """,
        claim_email_id=claim_email_id, evidence_email_id=evidence_email_id, now=now
    )
    
    # Create new relationship
    tx.run(
        """
        MATCH (c:Claim {email_id:$claim_email_id, valid_to:NULL}), (ev:Evidence {email_id:$evidence_email_id, valid_to:NULL})
        MERGE (c)-[r:SUPPORTED_BY]->(ev)
        SET r.valid_from = $now, r.valid_to = NULL
        """,
        claim_email_id=claim_email_id, evidence_email_id=evidence_email_id, now=now
    )

# --- LOAD EDGES JSON ---
with open("memory_graph_edges.json", "r", encoding="utf-8") as f:
    edges = json.load(f)

# --- POPULATE NEO4J ---
"""BATCH_SIZE = 50
with driver.session(database="neo4j") as session:
    for i in range(0, len(edges), BATCH_SIZE):
        batch = edges[i:i+BATCH_SIZE]
        for j, e in enumerate(batch, start=1):
            claim_id = e.get("email_id", i+j)
            evidence_id = claim_id + 100000
            source_email = e.get("source_email", None)

            session.execute_write(add_entity, e["source"], aliases=e.get("source_aliases", []))
            session.execute_write(add_entity, e["target"], aliases=e.get("target_aliases", []))
            session.execute_write(add_claim, e["relation"], timestamp=None, source_email=source_email, email_id=claim_id)
            session.execute_write(add_evidence, e["evidence"], email_id=evidence_id)
            session.execute_write(link_entity_claim, e["source"], claim_id)
            session.execute_write(link_entity_claim, e["target"], claim_id)
            session.execute_write(link_claim_evidence, claim_id, evidence_id)

        print(f"[INFO] Inserted batch {i//BATCH_SIZE + 1}/{(len(edges)//BATCH_SIZE)+1}")
        time.sleep(0.01)"""
with driver.session() as session:
    result = session.run("MATCH (n) RETURN count(n) AS total_nodes")
    print("Total nodes in graph:", result.single()["total_nodes"])

# --- QUERY CURRENT STATE ---
def query_entity_claims(entity_name):
    """Query all current claims and their evidence for a given entity."""
    with driver.session(database="neo4j") as session:
        result = session.run(
            """
            MATCH (e:Entity {name:$name})-[:INVOLVED_IN]->(c:Claim)-[:SUPPORTED_BY]->(ev:Evidence)
            WHERE c.valid_to IS NULL AND ev.valid_to IS NULL
            RETURN c.text AS claim, collect(ev.text) AS evidence
            """,
            name=entity_name
        )
        found = False
        for record in result:
            found = True
            print("Claim:", record["claim"])
            print("Evidence:", record["evidence"])
            print()
        if not found:
            print(f"No current claims found for entity '{entity_name}'.")



with driver.session() as session:
    # Get a sample entity from the DB
    sample = session.run("MATCH (e:Entity) RETURN e.name AS name LIMIT 1").single()
    if sample:
        name = sample["name"]
        print(f"Querying claims for entity: {name}\n")
        query_entity_claims(name)
    else:
        print("No entities found in DB.")

# --- CLOSE DRIVER ---
close_driver()