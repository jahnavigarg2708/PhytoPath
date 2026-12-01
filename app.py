import os
import tempfile

import pandas as pd
import streamlit as st

from pipeline import (
    get_compounds_for_plant,
    get_targets_for_selection,
    get_genes_for_condition,
    compute_overlap,
)

st.set_page_config(page_title="PhytoPath", page_icon="🌿", layout="wide")


def show_table(df):
    """Show a table whose row numbers start at 1, so they match the stated totals."""
    display_df = df.reset_index(drop=True)
    display_df.index = display_df.index + 1
    st.dataframe(display_df)


st.title("PhytoPath")
st.write("A computational pipeline for medicinal-plant target-prioritisation analysis.")

# Area for Step 1 messages (errors/warnings). Always the first block under the intro.
msg = st.empty()

# ---------------------------------------------------------------------------
# Clearing logic.
# Saved results are forgotten and the screen sections BELOW the clicked step are
# wiped the instant a step is re-submitted. Placeholders are created only on
# those runs, and only for sections below the clicked step. On every other run
# the sections are ordinary containers that simply update in place, so the page
# never collapses, flickers or jumps back to the top.
# ---------------------------------------------------------------------------
STATE_AFTER = {
    "fetch":   ["fetched_plant", "compounds_df", "targets_df", "disease_genes_df", "overlap_df", "network_html"],
    "targets": ["targets_df", "disease_genes_df", "overlap_df", "network_html"],
    "genes":   ["disease_genes_df", "overlap_df", "network_html"],
    "overlap": ["overlap_df", "network_html"],
    "network": ["network_html"],
}
# Listed in on-screen order. This order matters.
SECTIONS_AFTER = {
    "fetch":   ["parts", "s2_ctrl", "s2_out", "s3_ctrl", "s3_out", "s4_ctrl", "s4_out", "s5_ctrl", "s5_out"],
    "targets": ["s2_out", "s3_ctrl", "s3_out", "s4_ctrl", "s4_out", "s5_ctrl", "s5_out"],
    "genes":   ["s3_out", "s4_ctrl", "s4_out", "s5_ctrl", "s5_out"],
    "overlap": ["s4_out", "s5_ctrl", "s5_out"],
    "network": ["s5_out"],
}

wiped = {}  # section name -> placeholder; only filled on runs that clear something


def section(name):
    """Return where a section should be drawn: its wiped placeholder, or a normal container."""
    if name in wiped:
        return wiped[name].container()
    return st.container()


def reset_from(step):
    """Forget and hide everything downstream of `step` immediately."""
    for key in STATE_AFTER[step]:
        st.session_state.pop(key, None)
    if step == "fetch":
        msg.empty()
    for name in SECTIONS_AFTER[step]:
        wiped[name] = st.empty()


# ---------------------------------------------------------------------------
# Sidebar + Step 1: fetch compounds
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("🌿 PhytoPath")
    st.caption("Medicinal-plant target-prioritisation pipeline")
    plant_name = st.text_input("Plant's scientific name", placeholder="e.g. Withania somnifera")
    fetch_clicked = st.button("Fetch compounds", use_container_width=True)

if fetch_clicked:
    if not plant_name or not plant_name.strip():
        msg.warning("Please enter a plant name before continuing.")
    else:
        reset_from("fetch")
        plant_clean = plant_name.strip()
        compounds_df = pd.DataFrame()
        fetch_error = None

        with msg.container():
            with st.spinner(f"Retrieving compounds for {plant_clean}..."):
                try:
                    compounds_df = get_compounds_for_plant(plant_clean)
                except Exception as e:
                    fetch_error = e

        if fetch_error is not None:
            msg.error(
                f"Could not retrieve compounds right now ({type(fetch_error).__name__}). "
                "Please try again in a moment."
            )
        elif compounds_df.empty:
            msg.error("No compounds found for this plant. Check the spelling of the scientific name.")
        else:
            st.session_state["compounds_df"] = compounds_df
            st.session_state["fetched_plant"] = plant_clean
            msg.empty()

# ---------------------------------------------------------------------------
# Plant-part choice + Step 2: target prediction
# ---------------------------------------------------------------------------
if "compounds_df" in st.session_state:
    df = st.session_state["compounds_df"]
    fetched_plant = st.session_state["fetched_plant"]  # the plant the compounds actually belong to
    part_counts = df["plant_part"].value_counts()
    available_parts = [p if p else "(not specified)" for p in part_counts.index.tolist()]

    with section("parts"):
        st.success(f"Found {len(df)} compounds for {fetched_plant}.")
        st.subheader("Available plant parts")
        for part, count in part_counts.items():
            st.write(f"- {part if part else '(not specified)'}: {count} compounds")

        chosen_part = st.selectbox("Which plant part do you want to use?", available_parts)
        actual_part = "" if chosen_part == "(not specified)" else chosen_part
        filtered_df = df[df["plant_part"] == actual_part]
        available_count = len(filtered_df)

        st.write(f"{available_count} compounds available for '{chosen_part}'")

        if available_count <= 1:
            max_compounds = available_count
            if available_count == 1:
                st.write("Only 1 compound available for this plant part — it will be used automatically.")
        else:
            max_compounds = st.slider(
                "How many compounds to process? (higher = more thorough, but slower — roughly 1 minute per compound)",
                min_value=1, max_value=min(30, available_count), value=min(10, available_count)
            )

        if max_compounds > 0:
            st.info(f"Estimated time: approximately {max_compounds} minute(s), unless cached")

    with section("s2_ctrl"):
        st.divider()
        st.subheader("🧪 Step 2: Run target prediction")
        run_clicked = st.button("Run pipeline", disabled=(max_compounds == 0))
        s2_status = st.empty()
        s2_bar = st.empty()

    if run_clicked:
        reset_from("targets")
        selected_df = filtered_df.head(max_compounds)

        s2_bar.progress(0)
        s2_status.write("Starting pipeline — fetching chemical structures (SMILES)...")

        def update_progress(current, total, name):
            s2_status.write(f"Processing compound {current} of {total}: {name}...")
            if total:
                s2_bar.progress(current / total)

        targets_df = pd.DataFrame()
        n_cached, n_new = 0, 0
        pipeline_error = None
        try:
            targets_df, n_cached, n_new = get_targets_for_selection(
                selected_df, fetched_plant, chosen_part, progress_callback=update_progress
            )
        except Exception as e:
            pipeline_error = e

        s2_bar.empty()

        if pipeline_error is not None:
            s2_status.error(
                f"Target prediction failed ({type(pipeline_error).__name__}). Please try again."
            )
        elif targets_df.empty:
            s2_status.error("No targets were found. Something may have gone wrong during processing.")
        else:
            st.session_state["targets_df"] = targets_df
            if n_cached:
                s2_status.success(f"Done. Used {n_cached} cached compound(s), fetched {n_new} new.")
            else:
                s2_status.success("Done!")

if "targets_df" in st.session_state:
    tdf = st.session_state["targets_df"]
    with section("s2_out"):
        st.write(f"Currently holding {len(tdf)} predicted targets across {tdf['compound_name'].nunique()} compounds.")
        show_table(tdf)

# ---------------------------------------------------------------------------
# Step 3: disease-associated genes
# ---------------------------------------------------------------------------
if "targets_df" in st.session_state:
    with section("s3_ctrl"):
        st.divider()
        st.subheader("🦠 Step 3: Enter a disease or condition")
        condition_name = st.text_input("Enter a disease/condition", placeholder="e.g. anxiety")
        genes_clicked = st.button("Find associated genes")
        s3_msg = st.empty()

    if genes_clicked:
        if not condition_name or not condition_name.strip():
            s3_msg.warning("Please enter a disease or condition before continuing.")
        else:
            reset_from("genes")
            disease_genes_df = pd.DataFrame()
            gene_error = None

            with s3_msg.container():
                with st.spinner(f"Retrieving genes associated with '{condition_name.strip()}'..."):
                    try:
                        disease_genes_df = get_genes_for_condition(condition_name.strip())
                    except Exception as e:
                        gene_error = e

            if gene_error is not None:
                s3_msg.error(
                    f"Could not retrieve disease genes right now ({type(gene_error).__name__}). "
                    "Please try again in a moment."
                )
            elif disease_genes_df.empty:
                s3_msg.error("No genes found for this condition. Check the spelling, or try a broader term.")
            else:
                s3_msg.empty()
                st.session_state["disease_genes_df"] = disease_genes_df

    if "disease_genes_df" in st.session_state:
        ddf = st.session_state["disease_genes_df"]
        with section("s3_out"):
            if "matched_disease" in ddf.columns and "disease_id" in ddf.columns and not ddf.empty:
                st.caption(
                    f"Matched to disease: **{ddf['matched_disease'].iloc[0]}** "
                    f"({ddf['disease_id'].iloc[0]}) "
                    "· Source: Open Targets Platform (higher score = stronger evidence)"
                )
            st.write(f"Currently holding {len(ddf)} protein-coding genes.")
            show_table(ddf)

# ---------------------------------------------------------------------------
# Step 4: overlap
# ---------------------------------------------------------------------------
if "disease_genes_df" in st.session_state:
    with section("s4_ctrl"):
        st.divider()
        st.subheader("🔗 Step 4: Find overlapping candidates")
        overlap_clicked = st.button("Find overlap")
        s4_msg = st.empty()

    if overlap_clicked:
        reset_from("overlap")
        try:
            st.session_state["overlap_df"] = compute_overlap(
                st.session_state["targets_df"], st.session_state["disease_genes_df"]
            )
        except Exception as e:
            s4_msg.error(f"Overlap analysis failed ({type(e).__name__}). Please try again.")

    if "overlap_df" in st.session_state:
        odf = st.session_state["overlap_df"]
        with section("s4_out"):
            if odf.empty:
                st.warning(
                    "No overlapping targets found. Try a different plant part, "
                    "a larger compound count, or a different condition."
                )
            else:
                st.write(
                    f"Currently holding {len(odf)} matching compound-target pairs, "
                    f"across {odf['common_name'].nunique()} genes and {odf['compound_name'].nunique()} compounds."
                )
                show_table(odf)

# ---------------------------------------------------------------------------
# Step 5: network visualisation
# ---------------------------------------------------------------------------
if "overlap_df" in st.session_state and not st.session_state["overlap_df"].empty:
    with section("s5_ctrl"):
        st.divider()
        st.subheader("🕸️ Step 5: Network visualization")
        network_clicked = st.button("Generate network diagram")

    if network_clicked:
        reset_from("network")
        from network_viz import build_network

        net = build_network(st.session_state["overlap_df"])
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".html")
        temp_file.close()
        net.save_graph(temp_file.name)
        with open(temp_file.name, "r", encoding="utf-8") as f:
            st.session_state["network_html"] = f.read()
        os.remove(temp_file.name)

    if "network_html" in st.session_state:
        import streamlit.components.v1 as components

        with section("s5_out"):
            components.html(st.session_state["network_html"], height=620)

            edge_list = st.session_state["overlap_df"][["compound_name", "common_name", "probability"]].rename(
                columns={"compound_name": "source", "common_name": "target", "probability": "weight"}
            )
            st.download_button(
                "Download network as CSV (importable into Cytoscape)",
                data=edge_list.to_csv(index=False),
                file_name="phytopath_network.csv",
                mime="text/csv"
            )