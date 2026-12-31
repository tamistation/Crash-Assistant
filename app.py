import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

from explain_crash import MODELS, build_prompt
from find_cause import find_exception
from find_similar import find_similar

EXAMPLE = """FATAL EXCEPTION: main
Process: com.ichi2.anki.debug, PID: 21699
java.lang.IllegalStateException: Cannot call this method while RecyclerView is computing a layout or scrolling
    at androidx.recyclerview.widget.RecyclerView.assertNotInLayoutOrScroll(RecyclerView.java:3587)
    at androidx.recyclerview.widget.RecyclerView$Adapter.notifyItemRangeChanged(RecyclerView.java:8259)
    at com.ichi2.anki.browser.BrowserColumnSelectionAdapter.refreshDataset(BrowserColumnSelectionAdapter.kt:117)
    at com.ichi2.anki.browser.BrowserColumnSelectionFragment$setupRecyclerView$callback$1.clearView(BrowserColumnSelectionFragment.kt:190)
    at androidx.recyclerview.widget.ItemTouchHelper$3.onAnimationEnd(ItemTouchHelper.java:652)"""


@st.cache_data  # read the file once, not on every click
def get_reports():
    return pd.read_csv("reports.csv.gz", keep_default_na=False)


def ask_ai(prompt):
    """Ask each model in turn. Return None if they are all busy."""
    load_dotenv()
    client = genai.Client(http_options=types.HttpOptions(timeout=90_000))
    for model in MODELS:
        try:
            response = client.models.generate_content(model=model, contents=prompt)
            if response.text:
                return response.text
        except Exception as error:
            print(f"{model} didn't answer: {error}")  # only you see this
    return None


def use_example():
    st.session_state.crash = EXAMPLE


st.set_page_config(page_title="Crash Assistant", page_icon="🔎")
st.title("Crash Assistant")
st.write(
    "Paste an Android crash log. It finds similar past crashes in "
    f"{len(get_reports()):,} real bug reports, then explains the likely cause."
)

crash = st.text_area("Crash log", key="crash", height=260, max_chars=10_000)
left, right = st.columns(2)
clicked = left.button("Explain this crash", type="primary", width="stretch")
right.button("Try an example", on_click=use_example, width="stretch")
st.caption("Don't paste private logs. They are sent to Google's Gemini AI.")

if clicked and not crash.strip():
    st.warning("Paste a crash log first, or try the example.")
elif clicked and "Exception" not in crash and "Error" not in crash:
    st.warning("This doesn't look like a crash log. Paste one, or try the example.")
elif clicked:
    matches = find_similar(crash, get_reports())
    matches = matches[matches["Score"] > 0]

    with st.spinner("Reading the crash. This can take a minute..."):
        answer = ask_ai(build_prompt(crash, matches))
        
    if answer and "NOT A CRASH" in answer[:40]:
        st.info(answer)
        st.stop()  # no crash, so don't show similar ones

    st.subheader(find_exception(crash) or "No exception found in this log")
    if answer:
        st.markdown(answer)
    else:
        st.error("The AI is busy right now. Try again in a few minutes.")

    st.subheader("Similar past crashes")
    if matches.empty:
        st.write("None found.")
    for _, row in matches.iterrows():
        st.markdown(f"**[{row['App']} #{row['IssueNumber']}]({row['Url']})** · match {row['Score']:.0%}")
        st.text(row["Title"])