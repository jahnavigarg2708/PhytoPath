import os
from functools import lru_cache

import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
ASSOC_FILE = os.path.join(DATA_DIR, "imppat_plant_phytochemical.tsv")  # IMPPAT download file 7
CHEM_FILE = os.path.join(DATA_DIR, "imppat_phytochemicals.tsv")        # IMPPAT download file 2


def _read_tsv(path):
    return pd.read_csv(path, sep="\t", dtype=str, keep_default_na=False, encoding="utf-8")


def _find_col(df, *keys):
    """Find a column whose name contains all keys, ignoring case, spaces and underscores."""
    for col in df.columns:
        norm = col.lower().replace(" ", "").replace("_", "")
        if all(k in norm for k in keys):
            return col
    raise KeyError(f"No column matching {keys} in {list(df.columns)}")


@lru_cache(maxsize=1)
def _load():
    """Read both IMPPAT files once and return tidy tables."""
    assoc = _read_tsv(ASSOC_FILE)
    chem = _read_tsv(CHEM_FILE)

    assoc = assoc.rename(columns={
        _find_col(assoc, "medicinal", "plant"): "plant",
        _find_col(assoc, "plantpart"): "plant_part",
        _find_col(assoc, "phytochemical", "identifier"): "impphy_id",
    })[["plant", "plant_part", "impphy_id"]]

    chem = chem.rename(columns={
        _find_col(chem, "phytochemical", "identifier"): "impphy_id",
        _find_col(chem, "phytochemical", "name"): "compound_name",
        _find_col(chem, "canonical"): "SMILES",
    })[["impphy_id", "compound_name", "SMILES"]]
    chem = chem.drop_duplicates("impphy_id")

    return assoc, chem


@lru_cache(maxsize=1)
def _smiles_map():
    _, chem = _load()
    return dict(zip(chem["impphy_id"], chem["SMILES"]))


def get_compounds(plant_name):
    """
    Given a plant's scientific name, returns a DataFrame of its known
    phytochemicals from the local IMPPAT files, including plant part and IMPPAT ID.
    """
    assoc, chem = _load()
    key = plant_name.strip().lower()
    hits = assoc[assoc["plant"].str.strip().str.lower() == key]

    if hits.empty:
        print(f"No IMPPAT entry for {plant_name}")
        return pd.DataFrame()

    df = (
        hits.drop_duplicates(["plant_part", "impphy_id"])
        .merge(chem[["impphy_id", "compound_name"]], on="impphy_id", how="left")
        [["plant", "plant_part", "impphy_id", "compound_name"]]
        .reset_index(drop=True)
    )
    print(f"Found {len(df)} compounds for {plant_name}")
    return df


def get_smiles(compound_id):
    """Given an IMPPAT phytochemical ID, returns its SMILES string (or None)."""
    smiles = _smiles_map().get(compound_id, "")
    return smiles if smiles else None


def add_smiles(compounds_df, max_compounds=20):
    """Adds a SMILES column for up to max_compounds rows of a get_compounds() DataFrame."""
    df = compounds_df.head(max_compounds).copy()
    df["SMILES"] = [get_smiles(i) for i in df["impphy_id"]]
    return df


# Quick test, only runs when this file is executed directly
if __name__ == "__main__":
    tulsi_df = get_compounds("Ocimum tenuiflorum")
    tulsi_root = tulsi_df[tulsi_df["plant_part"] == "root"]
    print(add_smiles(tulsi_root, max_compounds=5))