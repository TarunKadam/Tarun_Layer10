import pandas as pd

# Replace with the path to your downloaded CSV
df = pd.read_csv("enron_emails.csv")
sample_df = df.sample(n=1000, random_state=42)

#Converting 10k emails to JSON format
import pandas as pd
import json

# sample_df is your 10k sampled emails
emails_json = []

for idx, row in sample_df.iterrows():
    email_dict = {
        "Message-ID": str(idx),  # Use row index as a unique ID
        "Date": row.get("Date", ""),
        "From": row.get("From", ""),
        "To": row.get("To", "").split(";") if pd.notnull(row.get("To")) else [],
        "Subject": row.get("Subject", ""),
        "body": row.get("body", "")
    }
    emails_json.append(email_dict)

# Save to JSON file
with open("emails_10k.json", "w", encoding="utf-8") as f:
    json.dump(emails_json, f, ensure_ascii=False, indent=2)

print(f"Saved {len(emails_json)} emails to emails_10k.json")

