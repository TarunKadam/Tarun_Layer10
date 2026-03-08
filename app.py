# app.py
from flask import Flask, render_template, request, jsonify
from neo4j import GraphDatabase

app = Flask(__name__)

# Neo4j connection
uri = "bolt://127.0.0.1:7687"
user = "neo4j"
password = "12345678"

driver = GraphDatabase.driver(uri, auth=(user, password))

# Limits to avoid congestion
MAX_CLAIMS = 25
MAX_EVIDENCE = 5


def shorten(text, length):
    if len(text) > length:
        return text[:length] + "..."
    return text


def get_graph_data(entity_name):

    query = """
    MATCH (e:Entity {name:$name})-[:INVOLVED_IN]->(c:Claim)-[:SUPPORTED_BY]->(ev:Evidence)
    RETURN e.name AS entity,
           collect(DISTINCT c.text)[..$max_claims] AS claims,
           collect(DISTINCT ev.text)[..$max_evidence] AS evidences
    """

    nodes = []
    edges = []

    with driver.session() as session:

        result = session.run(
            query,
            name=entity_name,
            max_claims=MAX_CLAIMS,
            max_evidence=MAX_EVIDENCE
        )

        for record in result:

            entity = record["entity"]

            nodes.append({
                "data": {
                    "id": entity,
                    "label": entity,
                    "full_text": entity,
                    "type": "entity"
                }
            })

            claims = record["claims"]
            evidences = record["evidences"]

            for i, claim in enumerate(claims):

                claim_id = f"claim_{i}"

                nodes.append({
                    "data": {
                        "id": claim_id,
                        "label": shorten(claim, 40),
                        "full_text": claim,
                        "type": "claim"
                    }
                })

                edges.append({
                    "data": {
                        "source": entity,
                        "target": claim_id
                    }
                })

                for j, evidence in enumerate(evidences):

                    evidence_id = f"evidence_{i}_{j}"

                    nodes.append({
                        "data": {
                            "id": evidence_id,
                            "label": shorten(evidence, 35),
                            "full_text": evidence,
                            "type": "evidence"
                        }
                    })

                    edges.append({
                        "data": {
                            "source": claim_id,
                            "target": evidence_id
                        }
                    })

    return {"nodes": nodes, "edges": edges}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/graph", methods=["POST"])
def graph():

    entity_name = request.form.get("entity_name")

    if not entity_name:
        return jsonify({"nodes": [], "edges": []})

    data = get_graph_data(entity_name)

    return jsonify(data)


if __name__ == "__main__":
    app.run(debug=True)