import os
import sys
import tempfile
from pathlib import Path
from typing import List, Optional

import streamlit as st

# Ensure your local package can be imported (adjust if needed)
# Example assumes your package is in src/robot_analyzer
ROOT = Path(__file__).resolve().parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

try:
    from robot_analyzer import KeywordAnalyzer
except Exception as e:
    st.error(
        "Could not import 'robot_analyzer'. Make sure it's installed (pip install -e .) "
        "and that your project structure has src/robot_analyzer."
    )
    st.stop()


# ---------------------------
# Helpers
# ---------------------------
def analyze_target(analyzer: KeywordAnalyzer, path: str, is_directory: bool) -> None:
    """Analyze a file or directory with the analyzer."""
    if is_directory:
        analyzer.analyze_directory(path)
    else:
        analyzer.analyze_file(path)


def ensure_temp_dir() -> Path:
    """Get or create a shared temp directory for uploaded files."""
    if "upload_tmpdir" not in st.session_state:
        st.session_state["upload_tmpdir"] = tempfile.mkdtemp(prefix="rf_streamlit_")
    return Path(st.session_state["upload_tmpdir"])


def persist_uploads(uploaded_files: List["UploadedFile"]) -> Optional[Path]:
    """Persist uploaded robot/resource files to a temp directory, return that directory."""
    if not uploaded_files:
        return None
    tmpdir = ensure_temp_dir()
    for uf in uploaded_files:
        # Keep original name
        out_path = tmpdir / uf.name
        out_path.write_bytes(uf.getvalue())
    return tmpdir


def init_analyzer(debug: bool = False) -> KeywordAnalyzer:
    """Initialize or return existing analyzer from session state."""
    if "analyzer" not in st.session_state:
        st.session_state["analyzer"] = KeywordAnalyzer(debug=debug)
    else:
        # Update debug on re-use
        st.session_state["analyzer"].debug = debug
        if debug:
            st.info("Analyzer debug is ON")
    return st.session_state["analyzer"]


def reset_index():
    """Clear analyzer and related session data."""
    for key in ["analyzer", "selected_keyword", "analysis_done", "upload_tmpdir"]:
        if key in st.session_state:
            del st.session_state[key]


# ---------------------------
# UI
# ---------------------------
st.set_page_config(page_title="Robot Keyword Search", layout="wide")
st.title("Robot Framework Keyword Search")

with st.sidebar:
    st.header("Data Source")
    mode = st.radio(
        "Choose source",
        options=["File path", "Directory path", "Upload files"],
        index=0,
    )
    debug = st.toggle("Enable debug logs", value=False)
    st.divider()

    if mode in {"File path", "Directory path"}:
        path = st.text_input(
            "Path",
            help="Enter a .robot file path (File) or a directory path (Directory).",
            placeholder="/path/to/tests or /path/to/main.robot",
        )
        is_directory = mode == "Directory path"
        if st.button("Analyze"):
            if not path:
                st.warning("Please enter a valid path.")
            else:
                try:
                    reset_index()
                    analyzer = init_analyzer(debug=debug)
                    analyze_target(analyzer, path, is_directory)
                    st.session_state["analysis_done"] = True
                    st.success("Analysis complete.")
                except Exception as e:
                    st.error(f"Analysis failed: {e}")

    else:
        uploaded = st.file_uploader(
            "Upload .robot or .txt files (you can select multiple)",
            type=["robot", "txt"],
            accept_multiple_files=True,
        )
        if st.button("Analyze uploads"):
            if not uploaded:
                st.warning("Please upload at least one file.")
            else:
                try:
                    reset_index()
                    tmpdir = persist_uploads(uploaded)
                    if not tmpdir:
                        st.warning("Upload persist failed.")
                    else:
                        analyzer = init_analyzer(debug=debug)
                        analyze_target(analyzer, str(tmpdir), is_directory=True)
                        st.session_state["analysis_done"] = True
                        st.success(f"Analysis complete. Indexed {tmpdir}")
                except Exception as e:
                    st.error(f"Analysis failed: {e}")

    st.divider()
    if st.button("Clear Index"):
        reset_index()
        st.info("Cleared in-memory index.")


st.divider()
st.subheader("Search Keywords")

if "analysis_done" not in st.session_state:
    st.info("Analyze your Robot files first (use the sidebar).")
    st.stop()

analyzer = init_analyzer(debug=debug)

col1, col2, col3 = st.columns([3, 2, 2])
with col1:
    query = st.text_input(
        "Search",
        placeholder="E.g., Login With Valid Credentials, login_with_valid, Verify...",
    )
with col2:
    mode = st.selectbox("Search mode", ["Exact", "Contains", "Fuzzy"], index=1)
with col3:
    threshold = st.slider(
        "Fuzzy threshold",
        min_value=0.5,
        max_value=0.95,
        value=0.65,
        step=0.05,
        help="Higher = stricter matches (used only in Fuzzy mode)",
    ) if mode == "Fuzzy" else None

st.caption(
    "Robot keyword matching is case-insensitive and ignores spaces vs underscores. "
    "Fuzzy mode also tolerates typos."
)

results: List[str] = []
if query:
    try:
        if mode == "Exact":
            info = analyzer.get_keyword_info(query, allow_fuzzy=False)
            results = [info["name"]] if info else []
        elif mode == "Contains":
            results = analyzer.search_keywords(query)
        else:
            results = analyzer.search_keywords_fuzzy(query, threshold=threshold or 0.65)
    except Exception as e:
        st.error(f"Search failed: {e}")

# Suggestions if nothing found
if query and not results:
    try:
        suggestions = analyzer.get_keyword_suggestions(query)
        if suggestions:
            st.warning("No exact matches. Did you mean:")
            st.write(", ".join(suggestions[:10]))
    except Exception:
        pass

# Show results
if results:
    st.write(f"Found {len(results)} keyword(s).")
    # Limit for display
    max_show = st.number_input("Max results to display", min_value=5, max_value=1000, value=100, step=5)
    show = results[: max_show]

    # Results table with basic info
    rows = []
    for name in show:
        info = analyzer.get_keyword_info(name, allow_fuzzy=False) or analyzer.get_keyword_info(name, allow_fuzzy=True)
        if info:
            rows.append({
                "Keyword": info["name"],
                "Signature": info["signature"],
                "Type": info["keyword_type"],
                "Usage Count": info["usage_count"],
                "File": info.get("file_path", ""),
            })
    if rows:
        st.dataframe(rows, use_container_width=True)
    else:
        st.info("No details to display for the matched keywords.")

    # Select and inspect a keyword
    st.markdown("### Inspect a Keyword")
    selected = st.selectbox("Choose a keyword to inspect", options=show)
    if selected:
        info = analyzer.get_keyword_info(selected, allow_fuzzy=True)
        if info:
            st.markdown(f"#### {info['name']}")
            cols = st.columns(3)
            with cols[0]:
                st.write(f"Type: {info['keyword_type']}")
                st.write(f"Usage: {info['usage_count']}")
            with cols[1]:
                st.write(f"File: {info.get('file_path', '')}")
            with cols[2]:
                st.write(f"Line: {info.get('line_number', '')}")

            st.write(f"Signature: `{info['signature']}`")
            if info["documentation"]:
                st.markdown(f"**Documentation**: {info['documentation']}")

            if info["arguments"]:
                st.markdown("**Arguments:** " + ", ".join(info["arguments"]))
            if info["return_values"]:
                st.markdown("**Returns:** " + ", ".join(info["return_values"]))

            with st.expander("Implementation (steps)"):
                st.code(info["implementation"] or "", language="robot")

            # Usage examples
            if info["usage_examples"]:
                st.markdown("**Usage Examples:**")
                for ex in info["usage_examples"][:10]:
                    st.markdown(f"- {ex['location_type'].title()} `{ex['location_name']}` "
                                f"({ex['file_path']}:{ex['line_number']})")
                    st.code(ex["context_step"], language="robot")

            # Dependencies
            deps = analyzer.get_keyword_dependencies(info["name"])
            if deps:
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**Calls Keywords:**")
                    for d in deps.get("direct_dependencies", [])[:20]:
                        st.write(f"- {d}")
                with c2:
                    st.markdown("**Called By:**")
                    for d in deps.get("reverse_dependencies", [])[:20]:
                        st.write(f"- {d}")
        else:
            st.warning("Could not load keyword info.")


st.divider()
st.caption("Tip: Use 'Directory path' to analyze a whole test suite so the resource files get picked up automatically.")