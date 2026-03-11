import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Talking Rabbitt – Conversational Analytics",
    page_icon="🐇",
    layout="wide",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    .main-title  { font-size:2.4rem; font-weight:800; color:#5a189a; }
    .sub-title   { font-size:1.05rem; color:#6c757d; margin-top:-12px; }
    .insight-box {
        background: linear-gradient(135deg,#7b2ff7 0%,#f107a3 100%);
        border-radius:12px; padding:18px 22px; color:#fff;
        font-size:1.05rem; font-weight:600; margin-bottom:18px;
    }
    .answer-box  {
        background:#f0f4ff; border-left:5px solid #5a189a;
        border-radius:8px; padding:14px 18px;
        font-size:1.05rem; margin-bottom:10px;
    }
    .section-header { font-size:1.25rem; font-weight:700; color:#5a189a; margin-top:28px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown('<p class="main-title">🐇 Talking Rabbitt</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="sub-title">Conversational Analytics — ask questions, get answers, skip the dashboard.</p>',
    unsafe_allow_html=True,
)
st.divider()


# ── Helper: keyword detection ─────────────────────────────────────────────────
def detect_intent(question: str):
    """Return (intent, column_hint) tuple based on keywords."""
    q = question.lower()

    # Trend / time-series signals
    if any(w in q for w in ["month", "trend", "over time", "monthly", "time"]):
        if "occupancy" in q:
            return "trend", "Occupancy"
        return "trend", "Revenue"

    # Occupancy signals
    if "occupancy" in q:
        if any(w in q for w in ["city", "cities"]):
            return "bar_city", "Occupancy"
        if any(w in q for w in ["hotel", "property", "properties"]):
            return "bar_hotel", "Occupancy"
        return "bar_hotel", "Occupancy"

    # Revenue / highest / best city or hotel
    if any(w in q for w in ["city", "cities"]):
        return "bar_city", "Revenue"
    if any(w in q for w in ["hotel", "property", "properties", "highest", "best"]):
        return "bar_hotel", "Revenue"

    # Revenue as fallback
    if "revenue" in q:
        return "bar_city", "Revenue"

    return None, None


# ── Helper: generate answer + chart ──────────────────────────────────────────
def analyze(df: pd.DataFrame, question: str):
    intent, metric = detect_intent(question)

    if intent is None:
        return (
            "I couldn't understand that question. Try one of the suggested questions below.",
            None,
        )

    fig, ax = plt.subplots(figsize=(8, 4))
    answer = ""

    if intent == "bar_city":
        grouped = df.groupby("City")[metric].sum().sort_values(ascending=False)
        top = grouped.idxmax()
        val = grouped.max()
        answer = (
            f"**{top}** leads with the highest total {metric.lower()} of "
            f"**{'₹{:,.0f}'.format(val) if metric == 'Revenue' else '{:.1f}%'.format(val)}**."
        )
        colors = ["#7b2ff7" if c == top else "#c77dff" for c in grouped.index]
        bars = ax.bar(grouped.index, grouped.values, color=colors, edgecolor="white", linewidth=0.8)
        ax.bar_label(
            bars,
            labels=[
                "₹{:,.0f}".format(v) if metric == "Revenue" else "{:.0f}%".format(v)
                for v in grouped.values
            ],
            padding=4, fontsize=8, color="#333",
        )
        ax.set_title(f"{metric} by City", fontsize=13, fontweight="bold", color="#5a189a")
        ax.set_xlabel("City")
        ax.set_ylabel(metric)

    elif intent == "bar_hotel":
        grouped = df.groupby("Hotel")[metric].sum().sort_values(ascending=False)
        top = grouped.idxmax()
        val = grouped.max()
        answer = (
            f"**{top}** has the highest total {metric.lower()} of "
            f"**{'₹{:,.0f}'.format(val) if metric == 'Revenue' else '{:.1f}%'.format(val)}**."
        )
        colors = ["#f107a3" if h == top else "#ff85c2" for h in grouped.index]
        bars = ax.bar(grouped.index, grouped.values, color=colors, edgecolor="white", linewidth=0.8)
        ax.bar_label(
            bars,
            labels=[
                "₹{:,.0f}".format(v) if metric == "Revenue" else "{:.0f}%".format(v)
                for v in grouped.values
            ],
            padding=4, fontsize=8, color="#333",
        )
        ax.set_title(f"{metric} by Hotel", fontsize=13, fontweight="bold", color="#5a189a")
        ax.set_xlabel("Hotel")
        ax.set_ylabel(metric)
        plt.xticks(rotation=20, ha="right")

    elif intent == "trend":
        month_order = [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December",
        ]
        existing_months = [m for m in month_order if m in df["Month"].unique()]
        grouped = (
            df.groupby("Month")[metric]
            .sum()
            .reindex(existing_months)
        )
        peak_month = grouped.idxmax()
        peak_val = grouped.max()
        answer = (
            f"The monthly {metric.lower()} trend peaks in **{peak_month}** with "
            f"**{'₹{:,.0f}'.format(peak_val) if metric == 'Revenue' else '{:.1f}%'.format(peak_val)}**."
        )
        ax.plot(
            grouped.index, grouped.values,
            color="#7b2ff7", linewidth=2.5, marker="o", markersize=7,
        )
        ax.fill_between(grouped.index, grouped.values, alpha=0.12, color="#7b2ff7")
        ax.set_title(f"Monthly {metric} Trend", fontsize=13, fontweight="bold", color="#5a189a")
        ax.set_xlabel("Month")
        ax.set_ylabel(metric)
        plt.xticks(rotation=30, ha="right")

    # Formatting
    if metric == "Revenue":
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x/1e6:.1f}M"))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    return answer, fig


# ── Insight box builder ───────────────────────────────────────────────────────
def build_insight(df: pd.DataFrame) -> str:
    rev_city = df.groupby("City")["Revenue"].sum()
    top_city = rev_city.idxmax()
    top_rev = rev_city.max()

    occ_hotel = df.groupby("Hotel")["Occupancy"].mean()
    top_hotel = occ_hotel.idxmax()
    top_occ = occ_hotel.max()

    return (
        f"📊 **{top_city}** generated the highest total revenue (₹{top_rev/1e6:.1f}M) "
        f"across all properties. &nbsp;|&nbsp; "
        f"🏨 **{top_hotel}** achieved the highest average occupancy at {top_occ:.1f}%."
    )


# ── Suggested questions ────────────────────────────────────────────────────────
SUGGESTED = [
    "Which city generated the highest revenue?",
    "Show revenue by city",
    "Which hotel has the highest occupancy?",
    "Show revenue by hotel",
    "Show monthly revenue trend",
    "Show monthly occupancy trend",
    "Which city has the best occupancy?",
]

# ── Layout: sidebar + main ────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/rabbit.png", width=72)
    st.markdown("### Upload your data")
    uploaded = st.file_uploader("Upload a CSV file", type=["csv"])
    st.divider()
    st.markdown("**Tip:** Use the suggested questions on the main page to get started quickly.")

# ── Main content ───────────────────────────────────────────────────────────────
if uploaded is None:
    st.info("👈  Upload a CSV file from the sidebar to get started. A **sample_data.csv** is included in the project folder.")
    st.stop()

# Load data
df = pd.read_csv(uploaded)

# ── Data preview ───────────────────────────────────────────────────────────────
st.markdown('<p class="section-header">📋 Data Preview</p>', unsafe_allow_html=True)
with st.expander("Show / hide dataset", expanded=True):
    st.dataframe(df, use_container_width=True, height=220)
st.caption(f"{len(df):,} rows · {len(df.columns)} columns")

# ── Insight box ────────────────────────────────────────────────────────────────
required_cols = {"City", "Hotel", "Month", "Revenue", "Occupancy"}
if required_cols.issubset(df.columns):
    st.markdown(
        f'<div class="insight-box">💡 {build_insight(df)}</div>',
        unsafe_allow_html=True,
    )

# ── Question input ─────────────────────────────────────────────────────────────
st.markdown('<p class="section-header">💬 Ask a Question</p>', unsafe_allow_html=True)
question = st.text_input(
    label="Type your question",
    placeholder="e.g. Which city generated the highest revenue?",
    label_visibility="collapsed",
)

ask_clicked = st.button("Ask Rabbitt 🐇", type="primary")

# ── Suggested questions (clickable) ───────────────────────────────────────────
st.markdown('<p class="section-header">✨ Suggested Questions</p>', unsafe_allow_html=True)
cols = st.columns(3)
chosen_suggestion = None
for i, sq in enumerate(SUGGESTED):
    if cols[i % 3].button(sq, key=f"sq_{i}"):
        chosen_suggestion = sq

# Resolve which question to answer
active_question = chosen_suggestion or (question if ask_clicked else None)

# ── Answer + Chart ─────────────────────────────────────────────────────────────
if active_question:
    if not required_cols.issubset(df.columns):
        st.warning(
            "Your CSV is missing one or more expected columns: "
            + ", ".join(required_cols - set(df.columns))
            + ". Please upload a compatible file."
        )
    else:
        with st.spinner("Analysing…"):
            answer, fig = analyze(df, active_question)

        st.markdown('<p class="section-header">🎯 Answer</p>', unsafe_allow_html=True)
        st.markdown(f'<div class="answer-box">{answer}</div>', unsafe_allow_html=True)

        if fig:
            st.markdown('<p class="section-header">📈 Visualization</p>', unsafe_allow_html=True)
            st.pyplot(fig, use_container_width=True)
