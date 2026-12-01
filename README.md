# PhytoPath

A reusable computational pipeline and web tool for exploring how the compounds of a medicinal plant might relate to a disease. Enter any medicinal plant and any disease or condition; PhytoPath retrieves the plant's phytochemicals, predicts their likely human protein targets, retrieves genes associated with the disease, and highlights where the two overlap, with an interactive network of the results.

**Live tool:** https://phytopath.streamlit.app

> The live tool runs on a free community cloud. It may take a moment to wake up after inactivity, and target prediction takes roughly a minute per compound the first time (results are cached afterwards).

## What it does

1. **Compounds.** Enter a plant's scientific name. PhytoPath retrieves its known phytochemicals and their structures from IMPPAT, and shows which plant parts they come from. You choose the plant part and how many compounds to analyse.
2. **Targets.** Each compound's structure is submitted to SwissTargetPrediction, returning ranked predicted human protein targets.
3. **Disease genes.** Enter a disease or condition. PhytoPath resolves it to a disease term in the Open Targets Platform and retrieves the top associated protein-coding genes, ranked by association score.
4. **Overlap.** Predicted targets are compared with the disease genes using stable UniProt accession IDs, not gene-name text.
5. **Network.** The overlapping compound-target pairs are drawn as an interactive network, with a CSV export that can be imported into Cytoscape.

Changing any earlier input (plant, compound selection, disease) clears every result that depended on it, so the page never shows results from mixed inputs.

## Run it locally

Requirements: Python (developed with 3.13) and Google Chrome (needed for the target prediction step).

```
git clone https://github.com/jahnavigarg2708/PhytoPath.git
cd PhytoPath
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
streamlit run app.py
```

## Project structure

| File | Purpose |
|---|---|
| `app.py` | Streamlit interface |
| `pipeline.py` | Core pipeline logic used by the interface |
| `get_compounds.py` | IMPPAT compound and structure retrieval |
| `get_targets.py` | SwissTargetPrediction automation |
| `get_disease_genes.py` | Disease-gene retrieval (Open Targets Platform API) |
| `get_overlap.py` | UniProt-ID-based overlap analysis |
| `network_viz.py` | Interactive network diagram |
| `cache.py` | Per-compound result caching |
| `PRD.md` | Product requirements and design notes |

## Data sources

- [IMPPAT](https://cb.imsc.res.in/imppat/): Indian Medicinal Plants, Phytochemistry and Therapeutics.
- [SwissTargetPrediction](http://www.swisstargetprediction.ch/): target prediction for small molecules.
- [Open Targets Platform](https://platform.opentargets.org/): disease-target associations.

### IMPPAT dataset acknowledgement

PhytoPath uses datasets downloaded from the [IMPPAT database](https://cb.imsc.res.in/imppat/download).

The original datasets are retained in their unmodified form and used for non-commercial academic research. IMPPAT's stated licence is CC BY-NC-ND 4.0. The data are intended for research purposes and should not be used for self-diagnosis or medical treatment.

PhytoPath is an independent academic project and is not affiliated with or endorsed by the IMPPAT developers.

Please consult each resource's own citation guidance if you use results from this tool. PhytoPath is intended for low-volume academic use; users should follow each resource's terms of use.

## Known limitations

- Target prediction depends on a third-party web interface rather than a public API. It can be slow, and it may stop working if that site changes. Retries with increasing delays are used to handle temporary failures.
- A free-text disease name is matched to the closest disease term in Open Targets. The matched term is displayed so it can be checked.
- Only protein-coding genes that have a reviewed UniProt ID are kept from the disease results.
- Caching is local to the running instance and is not shared between users or deployments.

## Responsible use

PhytoPath is a hypothesis-generation tool. A predicted compound-target-disease link is a computational suggestion, not evidence that a plant or compound treats a disease. Any finding needs independent experimental or clinical validation.

## Author

Jahnavi Garg, MSc Bioinformatics, Jamia Millia Islamia