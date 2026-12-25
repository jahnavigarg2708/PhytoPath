import os
import pandas as pd
import get_disease_genes as gdg

OLD = "https://api.platform.opentargets.org/api/v4/graphql"   # 26.09
NEW = "https://api.2612.platform.opentargets.org/graphql"     # 26.12
DISEASES = ["anxiety", "type 2 diabetes", "inflammation", "Alzheimer disease"]
OLD_ANXIETY_HITS = {"OPRM1", "HTR1A", "ADRA2C", "SLC6A2", "DRD2", "ADRA2A"}

results = {}
for tag, url in [("26.09", OLD), ("26.12", NEW)]:
    gdg.OT_URL = url
    folder = f"archive/ot_{tag}"
    os.makedirs(folder, exist_ok=True)
    for d in DISEASES:
        df = gdg.get_disease_genes(d)
        results[(tag, d)] = df
        df.to_csv(f"{folder}/{d.replace(' ', '_')}.csv", index=False)

print("\n=== Release comparison ===")
for d in DISEASES:
    a, b = results[("26.09", d)], results[("26.12", d)]
    if a.empty or b.empty:
        print(f"{d}: one release returned nothing"); continue
    sa, sb = set(a["uniprot_id"]), set(b["uniprot_id"])
    print(f"{d}: concept {a['disease_id'].iloc[0]} vs {b['disease_id'].iloc[0]}; "
          f"shared {len(sa & sb)} of {len(sa)}/{len(sb)} genes")
    if d == "anxiety":
        for tag in ("26.09", "26.12"):
            syms = set(results[(tag, d)]["symbol"])
            print(f"  old hits present in {tag}: {sorted(OLD_ANXIETY_HITS & syms)}")