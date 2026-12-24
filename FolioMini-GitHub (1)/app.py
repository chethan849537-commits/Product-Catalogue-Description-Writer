import base64
import os
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from writer import read_products, export, ROOT, demo, groq, validate

st.set_page_config(page_title="Folio • Catalogue Writer", page_icon="✦", layout="wide")
load_dotenv(ROOT / ".env")
key = os.getenv("GROQ_API_KEY", "").strip()
if not key:
    try:
        key = st.secrets.get("GROQ_API_KEY", "").strip()
    except FileNotFoundError:
        pass
art = base64.b64encode((ROOT / "art.svg").read_bytes()).decode()
st.html((ROOT / "design.html").read_text(encoding="utf8").replace("ARTWORK", art))
sample = (ROOT / "data/products.csv").read_bytes()
left, right = st.columns([1, 2], gap="medium")
with left, st.container(key="settings"):
    st.subheader("Catalogue settings")
    source = st.radio("Product source", ["Sample data", "Upload CSV"], horizontal=True)
    raw = sample
    if source == "Upload CSV":
        file = st.file_uploader("Products • UTF-8", type="csv")
        raw = file.getvalue() if file else None
    st.download_button(
        "Download sample CSV",
        sample,
        "products.csv",
        "text/csv",
        icon=":material/download:",
        width="stretch",
    )
    st.divider()
    tone = st.segmented_control(
        "Brand tone",
        ["Premium", "Friendly"],
        default="Premium",
        required=True,
        width="stretch",
    )
    mode = st.selectbox(
        "Writing mode",
        ["Offline demo", "Groq AI"],
    )
    ai = mode == "Groq AI"
    if ai and not key:
        st.warning(
            "Add a [Groq key](https://console.groq.com/keys) to .env and restart the app."
        )
    elif ai:
        st.caption(
            "Each selected product goes to Groq separately. Use public data only."
        )
    else:
        st.caption("Uses local templates. No API key needed.")
    action = st.empty()
    st.caption("Avoid personal or confidential data.")
with right, st.container(key="listings"):
    if raw is None:
        st.info(
            "Upload a CSV to preview your products. Use the sample for column names."
        )
        st.stop()
    try:
        df = read_products(raw)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()
    ready = df[df.issue.eq("")].drop(columns="issue")
    bad = df[df.issue.ne("")]
    state = st.session_state
    if state.get("signature") != (raw, tone, mode):
        state.update(signature=(raw, tone, mode), results={}, errors={})
    done, errors = state.results, state.errors
    st.subheader("Product overview")
    st.html(
        '<div class="statline">'
        + "".join(
            f"<span>{label}<strong>{n}</strong></span>"
            for label, n in [
                ("Products", df.shape[0]),
                ("Ready", ready.shape[0]),
                ("Flagged", bad.shape[0]),
                ("Written", pd.Series(list(done)).size),
            ]
        )
        + "</div>"
    )
    if not bad.empty:
        st.warning(
            "Flagged rows are skipped. Correct them in your file and upload again."
        )
        st.dataframe(bad[["product_id", "issue"]], hide_index=True)
    if ready.empty:
        st.stop()
    category = st.selectbox(
        "Filter by category", ["All categories", *ready.category.unique()]
    )
    selection = (
        ready if category == "All categories" else ready[ready.category.eq(category)]
    )
    pending = selection[~selection.product_id.isin(done.keys())]
    if ai and not pending.empty:
        limit = st.number_input("Products in next batch", 1, pending.shape[0], 1)
        pending = pending.head(limit)
    if action.button(
        (
            f"Generate descriptions ({pending.shape[0]})"
            if not pending.empty
            else "Listings complete"
        ),
        type="primary",
        icon=":material/auto_awesome:",
        width="stretch",
        disabled=pending.empty or (ai and not key),
    ):
        bar = st.progress(0)
        for i, row in enumerate(pending.to_dict("records"), 1):
            pid = row["product_id"]
            try:
                output = groq(row, tone, key) if ai else demo(row, tone)
                done[pid] = validate(row, output)
                errors.pop(pid, None)
            except (ValueError, RuntimeError) as exc:
                errors[pid] = str(exc)
                if isinstance(exc, RuntimeError):
                    break
            bar.progress(
                i / pending.shape[0], text=f"Writing product {i} of {pending.shape[0]}"
            )
        st.rerun()
    if errors:
        st.warning(
            "Some listings could not be generated. Generate again to retry pending rows."
        )
        st.dataframe(
            pd.DataFrame(errors.items(), columns=["Product ID", "Reason"]),
            hide_index=True,
        )
    if done:
        result = pd.DataFrame(done.values()).assign(tone=tone, mode=mode)
        visible = result[result.product_id.isin(selection.product_id)]
        st.download_button(
            "Download results CSV",
            export(result),
            "listings.csv",
            "text/csv",
            type="primary",
            icon=":material/download:",
        )
        st.caption(
            "Download before changing the source, tone or mode. Those changes clear drafts."
        )
        if not visible.empty:
            st.subheader("Review listings")
            pid = st.selectbox("Product ID", visible.product_id)
            item = done[pid]
            st.text(item["title"])
            st.write(
                f"{item['title_chars']} title characters · {item['description_words']} words"
            )
            st.text(item["description"])
            st.text(item["keywords"])
            st.caption("Compare each claim with the source before publishing.")
            st.dataframe(
                visible[
                    [
                        "product_id",
                        "features",
                        "title",
                        "title_chars",
                        "description",
                        "description_words",
                        "keywords",
                    ]
                ],
                hide_index=True,
            )
    st.subheader("Source preview")
    st.dataframe(selection, hide_index=True, height=295, width="stretch")
    st.caption("Title ≤ 70 characters   ·   Description 60–90 words   ·   5 keywords")
