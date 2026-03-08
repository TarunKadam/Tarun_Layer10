# extract_memory_graph_entities_claims.txt
from rapidfuzz import fuzz
from transformers import pipeline
import json
import re

# ---------------- CONFIG ----------------

emails_file = "emails_10k.json"
output_file = "memory_graph_entities_claims.txt"

model_name = "dslim/bert-base-NER"

# ---------------- LOAD MODEL ----------------

print("Loading NER model...")

ner = pipeline(
    "ner",
    model=model_name,
    aggregation_strategy="simple",
    device=0
)

print("Model loaded.")

# ---------------- CLEAN EMAIL ----------------

def clean_email(text):

    # remove email headers
    text = re.sub(r"From:.*", "", text)
    text = re.sub(r"Sent:.*", "", text)
    text = re.sub(r"Subject:.*", "", text)
    text = re.sub(r"To:.*", "", text)
    text = re.sub(r"cc:.*", "", text)

    # remove forwarding chains
    text = re.sub(r"-----Original Message-----", "", text)
    text = re.sub(r"----- Forwarded by .*", "", text)

    # remove excessive whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip()

# ---------------- ENTITY FILTER ----------------

def clean_entities(raw_entities):

    entities = set()

    for e in raw_entities:

        word = e["word"]

        # remove subword tokens
        if "##" in word:
            continue

        # remove very short tokens
        if len(word) <= 2:
            continue

        # remove junk
        if word.lower() in ["ect", "hou", "corp"]:
            continue

        entities.add(word)

    return list(entities)

# ---------------- NORMALIZE ENTITIES ----------------

def normalize_entities(entities):

    normalized = []

    for e in entities:
        e = e.lower().strip()
        normalized.append(e)

    return normalized


# ---------------- FUZZY CANONICALIZATION ----------------

def canonicalize_entities(entities, threshold=85):

    canonical = []

    for entity in entities:

        matched = False

        for i, existing in enumerate(canonical):

            similarity = fuzz.ratio(entity, existing)

            if similarity >= threshold:

                # keep the longer entity name
                if len(entity) > len(existing):
                    canonical[i] = entity

                matched = True
                break

        if not matched:
            canonical.append(entity)

    return canonical

# ---------------- SENTENCE SPLIT ----------------

def split_sentences(text):

    sentences = re.split(r'[.!?]', text)

    cleaned = []

    for s in sentences:

        s = s.strip()

        if len(s) > 20:   # remove fragments
            cleaned.append(s)

    return cleaned

# ---------------- CLAIM EXTRACTION ----------------

claim_keywords = [
    "said",
    "stated",
    "reported",
    "confirmed",
    "asked",
    "requested",
    "told",
    "sent",
    "approved",
    "denied",
    "discuss",
    "plan",
    "intend",
    "will",
]

def extract_claims(sentences):

    claims = []

    for s in sentences:

        s_lower = s.lower()

        for k in claim_keywords:

            if k in s_lower:
                claims.append(s)
                break

    return claims

# ---------------- EVIDENCE ----------------

def extract_evidence(sentences, entities):

    evidence = []

    for s in sentences:

        for e in entities:

            if e in s:

                evidence.append(s)
                break

    return evidence[:5]   # keep best 5

# ---------------- BUILD GRAPH ----------------
def build_edges(sentences, entities):

    edges = []

    for s in sentences:

        present_entities = []

        for e in entities:
            if e.lower() in s.lower():
                present_entities.append(e)

        if len(present_entities) >= 2:

            for i in range(len(present_entities)):
                for j in range(i+1, len(present_entities)):

                    edge = {
                        "source": present_entities[i],
                        "relation": "mentioned_with",
                        "target": present_entities[j],
                        "evidence": s
                    }

                    edges.append(edge)

    return edges
# ---------------- PROCESS EMAIL ----------------

def process_email(email_text):

    email_text = email_text[:1500]

    cleaned = clean_email(email_text)

    raw_entities = ner(cleaned)

    entities = clean_entities(raw_entities)

    entities = normalize_entities(entities)

    entities = canonicalize_entities(entities)

    # optional: restore capitalization
    entities = [e.title() for e in entities]

    sentences = split_sentences(cleaned)

    claims = extract_claims(sentences)

    evidence = extract_evidence(sentences, entities)

    edges = build_edges(sentences, entities)

    return {
        "Entities": entities,
        "Claims": claims,
        "Evidence": evidence,
        "Edges": edges
    }

# ---------------- LOAD EMAILS ----------------

print("Loading emails...")

with open(emails_file, "r", encoding="utf-8") as f:
    emails_json = json.load(f)

emails = [e["body"] for e in emails_json]

print(f"{len(emails)} emails loaded")

# ---------------- PROCESS ----------------

results = []

for i, email in enumerate(emails, start=1):

    print(f"Processing {i}/{len(emails)}")

    result = process_email(email)

    results.append(result)

# ---------------- COLLECT ALL EDGES ----------------

all_edges = []

for r in results:
    if "Edges" in r:
        all_edges.extend(r["Edges"])


# save edges separately
with open("memory_graph_edges.json", "w", encoding="utf-8") as f:
    json.dump(all_edges, f, indent=2)

# ---------------- SAVE ----------------

with open(output_file, "w", encoding="utf-8") as f:

    for i, r in enumerate(results, start=1):

        f.write(f"Email {i} Structured Output:\n")

        f.write(json.dumps(r, indent=2))

        f.write("\n\n")

print("Finished processing all emails.")