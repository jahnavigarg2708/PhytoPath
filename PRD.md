# PhytoPath: Product Requirements Document

## 1. Overview
PhytoPath is a general-purpose, deployed web tool for medicinal-plant phytochemical-target-disease association analysis. Given any plant and any disease or condition, it automates compound retrieval, target prediction, disease-gene retrieval, overlap analysis and network visualisation.

## 2. Problem
Network pharmacology analyses of medicinal plants are usually carried out by hand, for one plant and one condition at a time. The underlying workflow is the same each time but is rarely packaged as reusable software. PhytoPath automates the workflow so it can be applied to any plant and condition without repeating the manual process.

## 3. Intended users
Students and researchers who want a starting hypothesis about the possible molecular basis of a medicinal plant's traditional use. It is not a diagnostic or clinical decision tool.

## 4. Architecture

### 4.1 Data flow
```
Plant name -> IMPPAT -> compounds, plant parts, structures (SMILES)
                              |
                              v
        SwissTargetPrediction -> predicted human protein targets (UniProt IDs)

Condition name -> Open Targets Platform -> disease-associated genes (UniProt IDs)
                              |
                              v
              Overlap analysis (UniProt-ID matching)
                              |
                              v
        Interactive network + Cytoscape-compatible CSV export
```

### 4.2 Modules
| Module | Responsibility |
|---|---|
| `get_compounds.py` | Retrieves compounds and structures from IMPPAT. The compound table is identified by its content, so layout changes do not break parsing. |
| `get_targets.py` | Automates SwissTargetPrediction with headless Chrome, using explicit element waits and retries with increasing delays. |
| `get_disease_genes.py` | Resolves a disease name to an Open Targets disease term, then retrieves its top associated protein-coding genes (reviewed UniProt IDs only), ranked by association score. Uses the public GraphQL API with retries. |
| `get_overlap.py` | Matches predicted targets to disease genes by UniProt accession ID. |
| `network_viz.py` | Builds the interactive compound-target network. |
| `cache.py` | Caches target-prediction results per compound, so repeated or partly overlapping selections reuse earlier results. |
| `pipeline.py` | Orchestration layer; the single source of pipeline logic. |
| `app.py` | Streamlit interface. Calls `pipeline.py`, manages session state, and clears dependent results when an earlier input changes. |

### 4.3 Stack
Python, Streamlit, Selenium (headless Chrome), BeautifulSoup, pandas, requests, pyvis.

### 4.4 Deployment
Hosted on Streamlit Community Cloud. Chromium is installed through `packages.txt`. Chrome runs headless with container-safe flags (`--no-sandbox`, `--disable-dev-shm-usage`, `--disable-gpu`). The Chromium path is set only when it exists, so the same code runs locally on Windows, macOS and Linux and on the cloud.

## 5. Functional requirements (implemented)
- Accept any plant scientific name; show available plant parts and let the user choose the part and number of compounds, with a time estimate.
- Show live progress during target prediction and reuse cached results where possible.
- Accept any disease or condition; display which disease term it was matched to.
- Compute overlap by UniProt ID; display results as a table and an interactive network; export the network as CSV.
- Validate inputs; show clear messages when an external service fails.
- When an earlier input changes, immediately clear all results that depend on it.

## 6. Known limitations
- Target prediction relies on a third-party web interface (no public API), so it is slow (about one minute per uncached compound) and sensitive to site changes. Retries mitigate temporary failures but do not remove the dependency.
- IMPPAT retrieval depends on the structure of its web pages.
- Free-text disease names resolve to the top-matching Open Targets term; very broad or misspelled terms may match unexpectedly.
- Genes without a reviewed UniProt ID are excluded from disease results.
- Association scores from Open Targets are bunched closely for some diseases, so a top-N cutoff separates genes less sharply there.
- Caching is local to each running instance.

## 7. Roadmap
1. Systematic validation across several plant-condition pairs, with recorded counts and runtimes.
2. Formal step-by-step (pseudocode) specification of the algorithm.
3. Optional second disease-gene source, for cross-checking and added resilience.
4. Shareable links to saved results.
5. Optional display of plant-part therapeutic-use context from IMPPAT.
6. Interface polish.

## 8. Out of scope (current version)
Molecular docking, AI or chatbot features, wet-lab validation, multi-user shared caching.

## 9. Responsible use
Outputs are computational hypotheses. A predicted association does not establish efficacy or safety; independent validation is required.

## Author
Jahnavi Garg, MSc Bioinformatics, Jamia Millia Islamia