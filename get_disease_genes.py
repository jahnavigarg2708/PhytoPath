import time
import requests
import pandas as pd

OT_URL = "https://api.platform.opentargets.org/api/v4/graphql"

SEARCH_QUERY = """
query($q: String!) {
  search(queryString: $q, entityNames: ["disease"], page: {index: 0, size: 5}) {
    hits { id name entity }
  }
}
"""

ASSOC_QUERY = """
query($id: String!, $size: Int!) {
  disease(efoId: $id) {
    id
    name
    associatedTargets(page: {index: 0, size: $size}) {
      count
      rows {
        score
        target {
          id
          approvedSymbol
          approvedName
          biotype
          proteinIds { id source }
        }
      }
    }
  }
}
"""


def _post(query, variables, max_retries=3):
    """POST a GraphQL query to Open Targets, retrying on network/server errors."""
    wait_times = [2, 5, 10]
    for attempt in range(1, max_retries + 1):
        try:
            r = requests.post(
                OT_URL,
                json={"query": query, "variables": variables},
                timeout=30,
            )
            r.raise_for_status()
            payload = r.json()
            if payload.get("errors") and not payload.get("data"):
                raise ValueError(payload["errors"])
            return payload["data"]
        except Exception as e:
            print(f"Open Targets request failed (attempt {attempt}/{max_retries}): {e}", flush=True)
            if attempt < max_retries:
                time.sleep(wait_times[attempt - 1])
    return None


def _fetch_associations(disease_id, sizes=(200, 50)):
    """Fetch associated targets, falling back to a smaller page size if rejected."""
    for size in sizes:
        data = _post(ASSOC_QUERY, {"id": disease_id, "size": size}, max_retries=2)
        if data and data.get("disease"):
            return data["disease"]
    return None


# Human disease ontologies, tried first. Mouse-phenotype terms (MP_) and others come after.
PREFERRED_PREFIXES = ("MONDO_", "EFO_", "Orphanet_", "OTAR_")


def _rank_hits(hits):
    """Put human disease terms ahead of other ontologies, keeping the original order within each group."""
    preferred = [h for h in hits if str(h.get("id", "")).startswith(PREFERRED_PREFIXES)]
    others = [h for h in hits if not str(h.get("id", "")).startswith(PREFERRED_PREFIXES)]
    return preferred + others


def _build_records(disease):
    """Keep protein-coding targets that have a reviewed (Swiss-Prot) UniProt ID."""
    rows = (disease.get("associatedTargets") or {}).get("rows") or []
    records = []
    skipped = 0
    for row in rows:
        target = row.get("target") or {}
        if target.get("biotype") != "protein_coding":
            continue
        swissprot_ids = [
            p["id"] for p in (target.get("proteinIds") or [])
            if p.get("source") == "uniprot_swissprot"
        ]
        if not swissprot_ids:
            skipped += 1
            continue
        records.append({
            "symbol": target.get("approvedSymbol"),
            "name": target.get("approvedName"),
            "type": "Protein Coding",
            "relevance_score": round(row["score"], 4),
            "uniprot_id": swissprot_ids[0],
            "matched_disease": disease.get("name"),
            "disease_id": disease.get("id"),
        })
    return records, skipped


def get_disease_genes(condition_name, top_n=50):
    """
    Given ANY disease/condition name, returns a DataFrame of its top associated
    protein-coding genes from the Open Targets Platform, ranked by association
    score, each with its reviewed (Swiss-Prot) UniProt accession ID.
    Returns an empty DataFrame (with a printed reason) if nothing usable is found.
    """
    if not condition_name or not condition_name.strip():
        return pd.DataFrame()

    search_data = _post(SEARCH_QUERY, {"q": condition_name.strip()})
    if not search_data:
        return pd.DataFrame()

    hits = (search_data.get("search") or {}).get("hits") or []
    if not hits:
        print(f"No disease match found for '{condition_name}'.", flush=True)
        return pd.DataFrame()

    for hit in _rank_hits(hits):
        disease = _fetch_associations(hit["id"])
        if not disease:
            continue

        records, skipped = _build_records(disease)
        if not records:
            continue

        df = pd.DataFrame(records)
        df = df.sort_values("relevance_score", ascending=False).head(top_n).reset_index(drop=True)
        print(
            f"Matched '{condition_name}' to '{disease.get('name')}' ({disease.get('id')}); "
            f"returning {len(df)} genes ({skipped} skipped for lacking a reviewed UniProt ID).",
            flush=True,
        )
        return df

    print(f"No usable gene associations found for '{condition_name}'.", flush=True)
    return pd.DataFrame()


if __name__ == "__main__":
    condition = input("Enter a disease or condition: ").strip()
    result = get_disease_genes(condition)
    print(result.head(15).to_string())