import streamlit as st
import pandas as pd
import plotly.express as px
import sys
import os
import json

# Add the current directory to sys.path so we can import engine.py
sys.path.append(os.path.dirname(os.path.abspath(__file__)) )

from engine import AdvancedRetirementEngine, PROVINCES
from column_reorder import BRIDGE_JS, apply_drag_order
from withdrawal_priorities import (
    WITHDRAWAL_PRIORITY_LABELS,
    _withdrawal_code_for_label,
    _withdrawal_label_for_code,
)

# --- Drag-and-drop column reordering bridge ---
# The ITables table renders the DataTable; this separate Streamlit v2
# component subscribes to DataTables' `columns-reordered` event and reports
# the new column order back to Python. See column_reorder.py for the
# details (and for the two non-obvious traps: the drag listeners live on
# the scroll-head clone's header cells, and the bridge must poll because it
# can mount before the table exists).
import streamlit.components.v2 as _components_v2

_col_reorder_bridge = _components_v2.component(
    "hermes_col_reorder_bridge",
    js=BRIDGE_JS,
    isolate_styles=False,
)

# --- Theme detection: Streamlit 1.61 exposes the live UI theme to Python ---
# st.context.theme.type is 'dark' or 'light' following the OS/browser setting.
_IS_DARK = st.context.theme.get('type') == 'dark'
_PLOTLY_TEMPLATE = "plotly_dark" if _IS_DARK else "plotly_white"
# Palette-aware colors for inline styling
_MUTED_TEXT = "#9aa0a6" if _IS_DARK else "#888888"
# Colour for the "Stagnant Growth" line in the scenario trajectory chart.
_STAGNANT_COLOR = "#e6b800" if _IS_DARK else "#a67c00"

# Height (px) of the scrollable column-visibility list in Table Controls.
# The full list is ~13 rows (~520px); this shows about 8 of them and the
# rest are reached by scrolling inside the list.
_COL_VIS_LIST_HEIGHT = 320

# Seed for every simulation the dashboard runs. A FIXED seed makes the
# projection reproducible and - crucially - makes the table and the estate
# describe the SAME random market path. With seed=None each simulate() call
# reseeds from entropy, so the estate tab (which summarises the run again)
# used to describe a completely different future than the table above it.
_SIM_SEED = 42

# --- ITables globals ---
# Globally disable the DataTables search box and silence
# the warning about 'searching' not being in the documented ITableOptions.
import itables.options as _itopts
_itopts.warn_on_undocumented_option = False
_itopts.searching = False

# Page Configuration

# Single map from ANY historical header name (engine-internal keys, legacy
# display labels) to the CURRENT display header name. Used to normalize
# saved scenario JSONs when loading. Keep in sync with the rename done in
# the year-by-year tab (tab5) of app.py.
COLUMN_ALIASES_AT_LOAD = {
    'Req_Nominal': 'Income', 'Req': 'Income (Inf-Adj)',
    'CPP': 'CPP', 'CPP_P1': 'CPP (P1)', 'CPP_P2': 'CPP (P2)',
    'OAS': 'OAS', 'OAS_P1': 'OAS (P1)', 'OAS_P2': 'OAS (P2)',
    'OAS_Clawback': 'OAS Clawback',
    'OAS_Clawback_P1': 'OAS Clawback (P1)', 'OAS_Clawback_P2': 'OAS Clawback (P2)',
    'RRSP_Draw': 'RRSP Withdrawal', 'TFSA_Draw': 'TFSA Withdrawal',
    'NonReg_Draw': 'Non-Reg Withdrawal',
    'RRSP_Draw_P1': 'RRSP Withdrawal (P1)', 'RRSP_Draw_P2': 'RRSP Withdrawal (P2)',
    'TFSA_Draw_P1': 'TFSA Withdrawal (P1)', 'TFSA_Draw_P2': 'TFSA Withdrawal (P2)',
    'NonReg_Draw_P1': 'Non-Reg Withdrawal (P1)', 'NonReg_Draw_P2': 'Non-Reg Withdrawal (P2)',
    'RRSP_Bal_P1': 'RRSP Balance (P1)', 'RRSP_Bal_P2': 'RRSP Balance (P2)',
    'TFSA_Bal_P1': 'TFSA Balance (P1)', 'TFSA_Bal_P2': 'TFSA Balance (P2)',
    'NonReg_Bal_P1': 'Non-Reg Balance (P1)', 'NonReg_Bal_P2': 'Non-Reg Balance (P2)',
    'RRSP (Spouse 1)': 'RRSP Withdrawal (P1)', 'RRSP (Spouse 2)': 'RRSP Withdrawal (P2)',
    'TFSA (Spouse 1)': 'TFSA Withdrawal (P1)', 'TFSA (Spouse 2)': 'TFSA Withdrawal (P2)',
    'Non-Reg (Spouse 1)': 'Non-Reg Withdrawal (P1)', 'Non-Reg (Spouse 2)': 'Non-Reg Withdrawal (P2)',
    # The pre-rename display names, so a scenario saved before the rename
    # still resolves to the current headers.
    'Non-Registered (P1)': 'Non-Reg Withdrawal (P1)',
    'Non-Registered (P2)': 'Non-Reg Withdrawal (P2)',
    'CPP (Spouse 1)': 'CPP (P1)', 'CPP (Spouse 2)': 'CPP (P2)',
    'OAS (Spouse 1)': 'OAS (P1)', 'OAS (Spouse 2)': 'OAS (P2)',
    'OAS Clawback (Spouse 1)': 'OAS Clawback (P1)', 'OAS Clawback (Spouse 2)': 'OAS Clawback (P2)',
    'Net_Draw': 'Total Withdrawal', 'Total': 'Balance',
    'Tax_%': 'Tax %',
    'Pension_Split': 'Pension Split (T1032)',
}

# Inject CSS to center button text/arrows in sidebar
st.markdown('''
<style>
div[data-testid="stSidebar"] div.stButton > button p {
    font-size: 14px !important;
    line-height: 1 !important;
    text-align: center !important;
    display: inline-block !important;
    margin: 0 auto !important;
    padding: 0 !important;
}
div[data-testid="stSidebar"] div.stButton > button {
    height: 32px !important;
    min-height: 32px !important;
    width: 100% !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    box-sizing: border-box !important;
    padding: 0px !important;
    margin: 0 auto !important;
    overflow: hidden !important;
}
/* Ultra-compact vertical spacing in sidebar */
div[data-testid="stSidebar"] .block-container {
    padding-top: 0.5rem !important;
    padding-bottom: 0.5rem !important;
}
div[data-testid="stSidebar"] div[data-baseweb="input"],
div[data-testid="stSidebar"] div[data-baseweb="select"],
div[data-testid="stSidebar"] .stNumberInput,
div[data-testid="stSidebar"] .stSelectbox,
div[data-testid="stSidebar"] .stSlider,
div[data-testid="stSidebar"] div[data-testid="stElementContainer"] {
    margin-bottom: -14px !important;
}
div[data-testid="stSidebar"] div[data-testid="stExpander"] details {
    margin-bottom: 0px !important;
}
div[data-testid="stSidebar"] div[data-testid="stExpander"] details summary {
    padding-top: 2px !important;
    padding-bottom: 2px !important;
    min-height: 28px !important;
}
div[data-testid="stSidebar"] div[data-testid="stExpander"] div[data-testid="stVerticalBlock"] {
    gap: 0.2rem !important;
}
div[data-testid="stSidebar"] hr {
    margin-top: 4px !important;
    margin-bottom: 4px !important;
}
/* ITables header wrap on column resize: keep DataTables' overflow mechanics
   intact but let the title span wrap instead of clipping. */
table.dataTable thead th .dt-column-title {
    white-space: normal !important;
    overflow-wrap: break-word !important;
    word-break: normal !important;
    min-width: 0 !important;
    text-overflow: unset !important;
}
/* Hide the "Deploy" button in the top toolbar */
a[data-testid="stAppDeployButton"],
button[data-testid="stBaseButton-header"] {
    display: none !important;
}
/* Belt-and-suspenders: hide the ITables/DT search toolbar inputs even if the
   layout config is ignored by an older itables version */
div.dt-container div.dt-layout-row:not(.dt-layout-table) div.dt-search,
div.dt-container .dt-search {
    display: none !important;
}

</style>
''', unsafe_allow_html=True)

st.set_page_config(
    page_title="Retirement Simulator",
    page_icon="💰",
    layout="wide"
)

import datetime
build_time = datetime.datetime.now().strftime("%Y%m%d%H%M")
st.markdown(f"### Retirement Simulator &nbsp; <span style='font-size: 16px; font-weight: normal; color: {_MUTED_TEXT};'>v1.0-{build_time}</span>", unsafe_allow_html=True)
st.markdown("---")

# --- Live theme sync for ITables ---
# ITables decides dark-vs-light by checking, IN ORDER, each document it can
# see: body[data-jp-theme-light], body[data-vscode-theme-kind],
# <html data-theme>, quarto body classes — and only falls back to
# matchMedia if none exist. In the desktop-app environment one of those
# attributes exists with a stale value, so ITables keeps re-adding 'dark'.
# Fix: set <html data-theme> OURSELVES from the live media query. ITables'
# own MutationObserver watches data-theme and obeys it, so this single
# writer keeps both the class and the dataset correct.
#
# The script lives in static/theme_sync.html and is loaded via
# st.iframe(pathlib.Path(...)) because:
#   - st.components.v1.html is deprecated (removal date already passed) and
#     Streamlit 1.61 logs a warning on every render.
#   - st.html() silently strips <script> tags, so it cannot be used here.
#   - st.iframe() needs a pathlib.Path (not a string) to load a local file,
#     and the frame must be SAME-ORIGIN for window.parent.document to be
#     reachable. Passing the Path makes Streamlit embed the file itself, so
#     no --server.enableStaticServing flag is required.
import pathlib as _pathlib
st.iframe(_pathlib.Path(__file__).parent / "static" / "theme_sync.html", height=1)

# Initialize session state for simulation data
if 'calculated' not in st.session_state:
    st.session_state.calculated = False
if 'hidden_columns' not in st.session_state:
    st.session_state.hidden_columns = []
if 'column_order' not in st.session_state:
    st.session_state.column_order = []
if 'results_df' not in st.session_state:
    st.session_state.results_df = None
if 'run_snapshot' not in st.session_state:
    st.session_state.run_snapshot = None
if 'stress_scenarios' not in st.session_state:
    st.session_state.stress_scenarios = {}
if 'lump_sum_events' not in st.session_state:
    st.session_state.lump_sum_events = []
if 'income_schedule' not in st.session_state:
    st.session_state.income_schedule = []
if 'loaded_config' not in st.session_state:
    st.session_state.loaded_config = {}

# --- SIDEBAR: INPUT PARAMETERS ---
st.sidebar.header("📊 Simulation Parameters")

# --- Scenario value clamping -------------------------------------------------
# A scenario file is user-supplied data. If any value falls outside a
# widget's min/max, Streamlit raises StreamlitValueAboveMaxError (or
# BelowMinError) and the ENTIRE app fails to render - the user loses the
# whole dashboard, not just the offending field.
#
# The bounds mirror the widget definitions below. Keep them in sync.
SCENARIO_BOUNDS = {
    # scenario key: (min, max)
    "rrsp_1": (0, None), "tfsa_1": (0, None),
    "non_reg_1": (0, None), "non_reg_acb_1": (0, None),
    "rrsp_2": (0, None), "tfsa_2": (0, None),
    "non_reg_2": (0, None), "non_reg_acb_2": (0, None),
    "retirement_age": (30, 80), "retirement_age_2": (30, 80),
    "current_age": (18, 75), "current_age_2": (18, 75),
    "cpp_start": (60, 75), "cpp_start_2": (60, 75),
    "oas_start": (60, 75), "oas_start_2": (60, 75),
    "oas_threshold": (0, None), "oas_clawback_rate": (0.0, 1.0),
    "cpp_amount": (0, None), "oas_amount": (0, None),
    "annual_savings": (0, None), "savings_growth": (0.0, 0.10),
    "home_value": (0, None), "downsize_age": (50, 95),
    "downsize_release_amount": (0, None),
    "enable_rrsp_meltdown": (None, None),
    "meltdown_target_age": (50, 71),
    "meltdown_tax_bracket_ceiling": (30000, None),
    "inflation_rate": (0.0, 0.10), "avg_growth_rate": (0.0, 0.15),
    "volatility": (0.0, 0.30), "tfsa_annual_limit": (1000, 30000),
    "target_income": (0, None),
}


def _clamp_scenario_data(data):
    """Clamp a loaded scenario's values to the widget bounds.

    Returns a NEW dict (the original is not mutated) and records what was
    adjusted in st.session_state['clamped_fields'] so the dashboard can
    tell the user.
    """
    out = dict(data)
    clamped = []
    for key, (lo, hi) in SCENARIO_BOUNDS.items():
        if key not in out or out[key] is None:
            continue
        val = out[key]
        if isinstance(val, bool):
            continue
        try:
            v = float(val)
        except (TypeError, ValueError):
            continue
        original = v
        if lo is not None and v < lo:
            v = lo
        if hi is not None and v > hi:
            v = hi
        if v != original:
            clamped.append(f"{key}: {original:g} -> {v:g}")
            if isinstance(val, int) and float(v).is_integer():
                v = int(v)
            out[key] = v
    if clamped:
        st.session_state["clamped_fields"] = clamped
    return out


# Apply pending widget updates safely on page start if a scenario was loaded
if 'pending_widget_updates' in st.session_state:
    pdata = st.session_state.pop('pending_widget_updates')

    # The scenario was already clamped when it was loaded, but a scenario can
    # also arrive from elsewhere, so clamp again. The values are already
    # within bounds, so this is a no-op for the normal path.
    pdata = _clamp_scenario_data(pdata)

    # Widget key -> scenario key. The widget bounds live in
    # SCENARIO_BOUNDS; a widget whose key has no scenario counterpart is
    # derived from one that does (e.g. the single-person widgets reuse
    # spouse 1's values).
    _WIDGET_FROM_SCENARIO = {
        "r1": "rrsp_1", "t1": "tfsa_1", "n1": "non_reg_1", "acb_1": "non_reg_acb_1",
        "r2": "rrsp_2", "t2": "tfsa_2", "n2": "non_reg_2", "acb_2": "non_reg_acb_2",
        "r_s": "rrsp_1", "t_s": "tfsa_1", "n_s": "non_reg_1", "acb_s": "non_reg_acb_1",
        "ret_age_1": "retirement_age", "ret_age_2": "retirement_age_2",
        "ret_age_single": "retirement_age",
        "cpp_s1": "cpp_start", "oas_s1": "oas_start",
        "cpp_s2": "cpp_start_2", "oas_s2": "oas_start_2",
        "oas_t_val": "oas_threshold",
        "curr_age_1": "current_age", "curr_age_2": "current_age_2",
        "curr_age_input": "current_age",
        "ann_sav_input": "annual_savings",
        "sav_grw_slider": "savings_growth",
        "home_val_input": "home_value",
        "down_age_input": "downsize_age",
        "down_amt_input": "downsize_release_amount",
        "melt_age_input": "meltdown_target_age",
        "melt_ceil_input": "meltdown_tax_bracket_ceiling",
        "inf_slider": "inflation_rate",
        "grw_slider": "avg_growth_rate",
        "vol_slider": "volatility",
        "tfsa_limit_input": "tfsa_annual_limit",
        "cpp_amt_input": "cpp_amount",
        "oas_amt_input": "oas_amount",
    }
    # Widgets whose stored value is a percentage (0-100) or a rate (0-1).
    _WIDGET_SCALE = {
        "oas_r_val": ("oas_clawback_rate", 100.0),
        "sav_grw_slider": ("savings_growth", 100.0),
        "inf_slider": ("inflation_rate", 100.0),
        "grw_slider": ("avg_growth_rate", 100.0),
        "vol_slider": ("volatility", 100.0),
    }

    # Widget defaults, used when the scenario does not supply the key.
    # A widget value of None is NOT a safe "unset" marker - Streamlit tries
    # to coerce it to the widget's type and raises TypeError - so an absent
    # key must fall back to the default rather than being set at all.
    _DEFAULTS = {
        "r1": 400_000, "t1": 150_000, "n1": 150_000, "acb_1": 150_000,
        "r2": 400_000, "t2": 150_000, "n2": 150_000, "acb_2": 150_000,
        "r_s": 400_000, "t_s": 300_000, "n_s": 300_000, "acb_s": 300_000,
        "ret_age_1": 60, "ret_age_2": 60, "ret_age_single": 60,
        "cpp_s1": 65, "oas_s1": 65, "cpp_s2": 65, "oas_s2": 65,
        "oas_t_val": 95323, "oas_r_val": 15.0,
        "curr_age_1": 40, "curr_age_2": 40, "curr_age_input": 40,
        "ann_sav_input": 20_000, "sav_grw_slider": 2.0,
        "home_val_input": 0, "down_age_input": 70, "down_amt_input": 0,
        "melt_age_input": 71, "melt_ceil_input": 111733,
        "inf_slider": 2.5, "grw_slider": 5.0, "vol_slider": 10.0,
        "tfsa_limit_input": 7000,
        "cpp_amt_input": 18092, "oas_amt_input": 9999,
    }

    st.session_state["toggle_couple"] = pdata.get("is_couple", True)
    for _wkey, _skey in _WIDGET_FROM_SCENARIO.items():
        if _skey in pdata and pdata[_skey] is not None:
            st.session_state[_wkey] = pdata[_skey]
        else:
            st.session_state[_wkey] = _DEFAULTS.get(_wkey)
    for _wkey, (_skey, _scale) in _WIDGET_SCALE.items():
        if _skey in pdata and pdata[_skey] is not None:
            st.session_state[_wkey] = pdata[_skey] * _scale
        else:
            st.session_state[_wkey] = _DEFAULTS.get(_wkey)
    st.session_state["pension_split_toggle"] = pdata.get("enable_pension_splitting", True)
    st.session_state["prov_1"] = pdata.get("province", "Ontario")
    st.session_state["prov_2"] = pdata.get("province_2", pdata.get("province", "Ontario"))
    st.session_state["melt_toggle"] = pdata.get("enable_rrsp_meltdown", False)
    # Restore the withdrawal waterfall into its widget so the loaded scenario
    # round-trips (the strategy code maps back to the dropdown's label).
    st.session_state["priority_mode"] = _withdrawal_label_for_code(
        pdata.get("withdrawal_strategy", "rrsp_first"))
    if "income_schedule" in pdata:
        st.session_state.income_schedule = pdata["income_schedule"]

# Couple Toggle
if 'expand_all_state' not in st.session_state:
    st.session_state.expand_all_state = False

c_toggle, c_btn = st.sidebar.columns([3.5, 0.8])
with c_toggle:
    is_couple = st.toggle("Simulate as a Couple", key="toggle_couple")
with c_btn:
    # When expanded, show up arrow (collapse). When collapsed, show down arrow (expand).
    btn_label = "▴" if st.session_state.expand_all_state else "▾"
    btn_icon = ":material/expand_less:" if st.session_state.expand_all_state else ":material/expand_more:"
    if st.button("", icon=btn_icon, key="expand_collapse_btn", width="stretch", help="Collapse / Expand All Sections"):
        st.session_state.expand_all_state = not st.session_state.expand_all_state
        st.rerun()
if is_couple:
    st.sidebar.caption(
        "Two separate tax returns. Each partner's RRSP/TFSA/Non-Reg is modelled "
        "under their own bracket stack, with their own CPP & OAS. The household "
        "income target is split 50/50 across the two filers."
    )

# 1. PERSON / COUPLE SPECIFIC PARAMETERS (FIRST IN UI)
with st.sidebar.expander("💰 Asset Configuration (Granular)", expanded=st.session_state.expand_all_state):
    st.subheader("Balances & Province")
    if is_couple:
        st.write("Spouse 1")
        province = st.selectbox("Province (Spouse 1)", PROVINCES, key="prov_1")
        rrsp_1 = st.number_input("RRSP ($)", min_value=0, step=10000, key="r1")
        tfsa_1 = st.number_input("TFSA ($)", min_value=0, step=10000, key="t1")
        non_reg_1 = st.number_input("Non-Reg ($)", min_value=0, step=10000, key="n1")
        non_reg_acb_1 = st.number_input("Non-Reg ACB ($)", min_value=0, step=10000, key="acb_1", help="Adjusted Cost Base for Spouse 1's non-registered account. Used to calculate taxable capital gains upon withdrawal.")
               
        st.write("Spouse 2")
        province_2 = st.selectbox("Province (Spouse 2)", PROVINCES, key="prov_2")
        rrsp_2 = st.number_input("RRSP ($)", min_value=0, step=10000, key="r2")
        tfsa_2 = st.number_input("TFSA ($)", min_value=0, step=10000, key="t2")
        non_reg_2 = st.number_input("Non-Reg ($)", min_value=0, step=10000, key="n2")
        non_reg_acb_2 = st.number_input("Non-Reg ACB ($)", min_value=0, step=10000, key="acb_2", help="Adjusted Cost Base for Spouse 2's non-registered account.")
        
        total_assets = rrsp_1 + tfsa_1 + non_reg_1 + rrsp_2 + tfsa_2 + non_reg_2
        total_rrsp = rrsp_1 + rrsp_2
        total_tfsa = tfsa_1 + tfsa_2
        total_non_reg = non_reg_1 + non_reg_2
    else:
        province = st.selectbox("Province", PROVINCES, key="prov_1")
        province_2 = province
        rrsp_1 = st.number_input("RRSP ($)", min_value=0, step=10000, key="r_s")
        tfsa_1 = st.number_input("TFSA ($)", min_value=0, step=10000, key="t_s")
        non_reg_1 = st.number_input("Non-Reg ($)", min_value=0, step=10000, key="n_s")
        non_reg_acb_1 = st.number_input("Non-Reg ACB ($)", min_value=0, step=10000, key="acb_s", help="Adjusted Cost Base for your non-registered account.")
        rrsp_2, tfsa_2, non_reg_2, non_reg_acb_2 = 0, 0, 0, 0
        total_assets = rrsp_1 + tfsa_1 + non_reg_1
        total_rrsp, total_tfsa, total_non_reg = rrsp_1, tfsa_1, non_reg_1
    
    st.subheader("Total Portfolio")
    st.write(f"Combined Assets: **${total_assets:,.0f}**")
    
    if total_assets > 0:
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            st.progress(total_rrsp / total_assets)
            st.caption(f"RRSP: {total_rrsp/total_assets:.0%}")
        with col_b:
            st.progress(total_tfsa / total_assets)
            st.caption(f"TFSA: {total_tfsa/total_assets:.0%}")
        with col_c:
            st.progress(total_non_reg / total_assets)
            st.caption(f"Non-Reg: {total_non_reg/total_assets:.0%}")
    else:
        st.caption("Enter assets to see allocation")

with st.sidebar.expander("📅 Timeline & Income", expanded=st.session_state.expand_all_state):
    st.markdown("##### 💵 Target Annual Income Schedule")
    st.caption("Define milestone ages and target income levels. Incomes apply from that start age onward.")
    
    col_hdr_l, col_hdr_m, col_hdr_r = st.columns([2, 3, 1])
    with col_hdr_l:
        st.markdown("**Age**")
    with col_hdr_m:
        st.markdown("**Income ($)**")
    with col_hdr_r:
        if st.button("", icon=":material/add:", key="add_income_row", width="stretch", help="Add income row"):
            st.session_state.income_schedule.append({"age": 65, "income": 60000})
            st.rerun()

    # Render table rows with Age, Income, and Delete (-) button
    to_delete = None
    for idx, item in enumerate(st.session_state.income_schedule):
        c_age, c_inc, c_del = st.columns([2, 3, 1])
        with c_age:
            new_age = st.number_input("Age", min_value=30, max_value=95, value=int(item["age"]), key=f"inc_age_{idx}", label_visibility="collapsed")
            st.session_state.income_schedule[idx]["age"] = new_age
        with c_inc:
            new_inc = st.number_input("Income", min_value=0, value=int(item["income"]), step=5000, key=f"inc_val_{idx}", label_visibility="collapsed")
            st.session_state.income_schedule[idx]["income"] = new_inc
        with c_del:
            if st.button("", icon=":material/delete:", key=f"del_inc_{idx}", width="stretch", help="Delete row"):
                to_delete = idx

    if to_delete is not None:
        st.session_state.income_schedule.pop(to_delete)
        st.rerun()

    if not st.session_state.income_schedule:
        st.caption("No schedule defined. Using fallback base target income below.")
        default_target = st.session_state.loaded_config.get('target_income', 100_000)
        target_income = st.number_input("Target Annual Income ($)", min_value=0, value=default_target, step=5000)
    else:
        target_income = st.session_state.income_schedule[0]["income"]

    st.markdown("---")
    st.markdown("##### ⏳ Pre-Retirement Accumulation")
    if is_couple:
        current_age = st.number_input("Current Age (Spouse 1)", min_value=18, max_value=75, step=1, key="curr_age_1")
        current_age_2 = st.number_input("Current Age (Spouse 2)", min_value=18, max_value=75, step=1, key="curr_age_2")
    else:
        current_age = st.number_input("Current Age", min_value=18, max_value=75, step=1, key="curr_age_input")
        current_age_2 = current_age
    annual_savings = st.number_input("Annual Savings ($)", min_value=0, step=2500, key="ann_sav_input")
    savings_growth = st.slider("Savings Growth Rate (%)", 0.0, 10.0, step=0.5, key="sav_grw_slider") / 100

    #WK !!! st.sidebar.divider()
    if is_couple:
        retirement_age = st.slider("Retirement Age (Spouse 1)", min_value=30, max_value=80, key="ret_age_1")
        retirement_age_2 = st.slider("Retirement Age (Spouse 2)", min_value=30, max_value=80, key="ret_age_2")
    else:
        retirement_age = st.slider("Retirement Age", min_value=30, max_value=80, key="ret_age_single")
        retirement_age_2 = 60

with st.sidebar.expander("🏛️ Couple / Individual Government Benefit Start Ages", expanded=st.session_state.expand_all_state):
    if is_couple:
        st.write("Spouse 1 Benefit Ages")
        cpp_start_1 = st.slider("CPP Starts At ", 60, 75, key="cpp_s1")
        oas_start_1 = st.slider("OAS Starts At ", 60, 75, key="oas_s1")
        #WK !!! st.sidebar.divider()
        st.write("Spouse 2 Benefit Ages")
        cpp_start_2 = st.slider("CPP Starts At ", 60, 75, key="cpp_s2")
        oas_start_2 = st.slider("OAS Starts At ", 60, 75, key="oas_s2")
        cpp_start = cpp_start_1
        oas_start = oas_start_1
    else:
        cpp_start = st.slider("CPP Starts At", 60, 75, 65)
        oas_start = st.slider("OAS Starts At", 60, 75, 65)
        cpp_start_2 = 65
        oas_start_2 = 65

# 2. GENERAL / GLOBAL SIMULATION PARAMETERS
with st.sidebar.expander("📈 Market Assumptions", expanded=st.session_state.expand_all_state):
    inflation_rate = st.slider("Expected Inflation (%)", min_value=0.0, max_value=10.0, step=0.1, key="inf_slider") / 100
    avg_growth_rate = st.slider("Expected Annual Growth (%)", min_value=0.0, max_value=15.0, step=0.1, key="grw_slider") / 100
    volatility = st.slider("Market Volatility (Std Dev %)", min_value=0.0, max_value=30.0, step=0.5, key="vol_slider") / 100
    tfsa_annual_limit = st.number_input("TFSA Annual Contribution Limit ($)", min_value=1000, max_value=30000, step=500, key="tfsa_limit_input", help="Annual CRA contribution limit for TFSA accounts (default $7,000).")

with st.sidebar.expander("🔥 RRSP Meltdown & Withdrawal Strategy", expanded=st.session_state.expand_all_state):
    st.markdown("Configure drawdown order:")
    priority_mode = st.selectbox(
        "Withdrawal Priority Waterfall",
        WITHDRAWAL_PRIORITY_LABELS,
        key="priority_mode"
    )

    strategy_code = _withdrawal_code_for_label(priority_mode)

    st.divider()
    st.write("Proactive Pre-71 RRSP Drawdown")
    enable_rrsp_meltdown = st.checkbox("Enable RRSP Meltdown", key="melt_toggle", help="Accelerate RRSP/RRIF drawdowns up to the tax bracket ceiling before age 71, shifting surplus proceeds into TFSAs.")
    meltdown_target_age = st.number_input("Meltdown Target Age", min_value=50, max_value=71, step=1, key="melt_age_input", disabled=not enable_rrsp_meltdown)
    meltdown_ceiling = st.number_input("Tax Bracket Ceiling ($)", min_value=30000, step=5000, key="melt_ceil_input", disabled=not enable_rrsp_meltdown, help="Maximum taxable income target to fill each year during meltdown.")

    
    st.divider()
    st.write("Couple Tax & Pension Splitting")
    enable_pension_splitting = st.checkbox("Enable Pension Splitting", key="pension_split_toggle", help="Automatically split eligible pension/RRIF income between spouses to optimize combined household tax brackets.")
    oas_threshold = st.number_input("OAS Clawback Threshold ($)", min_value=0, step=1000, key="oas_t_val")
    oas_clawback_rate = st.slider("Clawback Rate (%)", 0.0, 100.0, step=0.5, key="oas_r_val") / 100
    
    st.divider()
    st.write("Standard Benefit Amounts")
    cpp_amount = st.number_input("Annual CPP Amount ($)", step=500, key="cpp_amt_input")
    oas_amount = st.number_input("Annual OAS Amount ($)", step=500, key="oas_amt_input")

with st.sidebar.expander("🏠 Real Estate / Downsizing", expanded=st.session_state.expand_all_state):
    st.write("Primary Residence Equity Release")
    home_val = st.number_input("Home Value / Equity ($)", min_value=0, step=25000, key="home_val_input")
    down_age = st.number_input("Downsize Age", min_value=50, max_value=95, step=1, key="down_age_input")
    down_amt = st.number_input("Equity Released ($)", min_value=0, step=25000, key="down_amt_input", help="Cash released upon downsizing and added into Non-Registered accounts.")
    st.write("Add a major expense (e.g., 'New Car in 2030')")
    event_age = st.number_input("Year (Age)", min_value=60, max_value=95, value=65)
    event_amount = st.number_input("Amount ($)", min_value=0, value=50000, step=500)
    if st.button("Add Event"):
        if 'lump_sum_events' not in st.session_state:
            st.session_state.lump_sum_events = []
        st.session_state.lump_sum_events.append({'age': event_age, 'amount': event_amount})
    
    if st.session_state.lump_sum_events:
        st.write("Upcoming Events:")
        for i, ev in enumerate(st.session_state.lump_sum_events):
            st.write(f"• Age {ev['age']}: ${ev['amount']:,.0f}")
        if st.button("Clear Events"):
            st.session_state.lump_sum_events = []
            st.rerun()


with st.sidebar.expander("💀 Survivor & Death Events", expanded=st.session_state.expand_all_state):
    if 'death_events' not in st.session_state:
        st.session_state.death_events = []
        
    death_age = st.number_input("Death Age", min_value=50, max_value=110, value=80, key="new_death_age")
    death_person = st.selectbox("Person", options=[0, 1], format_func=lambda x: f"Person {x+1}", key="new_death_person")
    
    if st.button("Add Death Event"):
        st.session_state.death_events.append({'age': death_age, 'person_idx': death_person})
        st.success(f"Added Death Event: Age {death_age} for Person {death_person+1}")
        
    if st.session_state.death_events:
        st.write("Scheduled Death Events:")
        for i, ev in enumerate(st.session_state.death_events):
            st.write(f"• Age {ev['age']} (Person {ev['person_idx']+1})")
        if st.button("Clear Death Events"):
            st.session_state.death_events = []
            st.rerun()

with st.sidebar.expander("💾 Save & Load Scenario", expanded=st.session_state.expand_all_state):
    current_config = {
        "is_couple": is_couple,
        "rrsp_1": rrsp_1,
        "tfsa_1": tfsa_1,
        "non_reg_1": non_reg_1,
        "non_reg_acb_1": non_reg_acb_1,
        "rrsp_2": rrsp_2,
        "tfsa_2": tfsa_2,
        "non_reg_2": non_reg_2,
        "non_reg_acb_2": non_reg_acb_2,
        "retirement_age": retirement_age,
        "retirement_age_2": retirement_age_2,
        "target_income": target_income,
        "current_age": current_age,
        "province": province,
        "province_2": province_2,
        "current_age_2": current_age_2,
        "annual_savings": annual_savings,
        "savings_growth": savings_growth,
        "home_value": home_val,
        "downsize_age": down_age,
        "downsize_release_amount": down_amt,
        "enable_rrsp_meltdown": enable_rrsp_meltdown,
        "meltdown_target_age": meltdown_target_age,
        "meltdown_tax_bracket_ceiling": meltdown_ceiling,
        "inflation_rate": inflation_rate,
        "avg_growth_rate": avg_growth_rate,
        "volatility": volatility,
        "tfsa_annual_limit": tfsa_annual_limit,
        "oas_threshold": oas_threshold,
        "oas_clawback_rate": oas_clawback_rate,
        "cpp_start": cpp_start,
        "cpp_start_2": cpp_start_2,
        "cpp_amount": cpp_amount,
        "oas_start": oas_start,
        "oas_start_2": oas_start_2,
        "oas_amount": oas_amount,
        "enable_pension_splitting": enable_pension_splitting,
        "withdrawal_strategy": strategy_code,
        "lump_sum_events": st.session_state.lump_sum_events,
        "death_events": st.session_state.get('death_events', []),
        "income_schedule": st.session_state.income_schedule,
        "hidden_columns": st.session_state.get('hidden_columns', []),
        "column_order": st.session_state.get('column_order', [])
    }
    json_data = json.dumps(current_config, indent=2)

    uploaded_file = st.file_uploader("📂 Load Scenario (JSON)", type=["json"], key="json_uploader")
    if uploaded_file is not None and st.session_state.get('last_uploaded_file') != uploaded_file.name:
        try:
            loaded_data = json.load(uploaded_file)
            st.session_state.loaded_config = loaded_data
            if "lump_sum_events" in loaded_data:
                st.session_state.lump_sum_events = loaded_data["lump_sum_events"]
            if "death_events" in loaded_data:
                st.session_state.death_events = loaded_data["death_events"]
            if "income_schedule" in loaded_data:
                st.session_state.income_schedule = loaded_data["income_schedule"]
            if "hidden_columns" in loaded_data:
                # Normalize legacy/internal names to current display names on entry
                st.session_state.hidden_columns = [
                    COLUMN_ALIASES_AT_LOAD.get(c, c) for c in (loaded_data["hidden_columns"] or [])
                ]
                # Reset the per-column checkbox state, otherwise the old
                # checkboxes would win over the loaded hidden_columns.
                for _k in [k for k in st.session_state.keys()
                           if str(k).startswith("ui_col_vis_")]:
                    del st.session_state[_k]
                st.session_state['ui_col_vis_state'] = {}
            if "column_order" in loaded_data:
                # Normalize legacy/internal names to current display names on entry
                st.session_state.column_order = [
                    COLUMN_ALIASES_AT_LOAD.get(c, c) for c in (loaded_data["column_order"] or [])
                ]
            st.session_state.last_uploaded_file = uploaded_file.name

            # Clamp out-of-range values ONCE, up front, so that the engine
            # below and the widgets (which are populated from
            # pending_widget_updates on the next run) use the SAME numbers.
            # Otherwise the first simulation would use the raw values while
            # the dashboard shows the clamped ones.
            loaded_data = _clamp_scenario_data(loaded_data)

            # Save loaded values into pending_widget_updates and clear file cache/name check
            st.session_state.pending_widget_updates = loaded_data

            # Automatically run simulation with loaded data
            engine = AdvancedRetirementEngine(
                rrsp_balance=loaded_data.get('rrsp_1', 400_000),
                tfsa_balance=loaded_data.get('tfsa_1', 150_000),
                non_reg_balance=loaded_data.get('non_reg_1', 150_000),
                non_reg_acb=loaded_data.get('non_reg_acb_1', 150_000),
                retirement_age=loaded_data.get('retirement_age', 60),
                target_annual_income=loaded_data.get('target_income', 100_000),
                current_age=loaded_data.get('current_age', 40),
                current_age_2=loaded_data.get('current_age_2', loaded_data.get('current_age', 40)),
                province=loaded_data.get('province', 'Ontario'),
                province_2=loaded_data.get('province_2', loaded_data.get('province', 'Ontario')),
                annual_savings=loaded_data.get('annual_savings', 20_000),
                savings_growth=loaded_data.get('savings_growth', 0.02),
                home_value=loaded_data.get('home_value', 0),
                downsize_age=loaded_data.get('downsize_age', 70),
                downsize_release_amount=loaded_data.get('downsize_release_amount', 0),
                enable_rrsp_meltdown=loaded_data.get('enable_rrsp_meltdown', False),
                meltdown_target_age=loaded_data.get('meltdown_target_age', 71),
                meltdown_tax_bracket_ceiling=loaded_data.get('meltdown_tax_bracket_ceiling', 111733),
                inflation_rate=loaded_data.get('inflation_rate', 0.025),
                avg_growth_rate=loaded_data.get('avg_growth_rate', 0.05),
                volatility=loaded_data.get('volatility', 0.0),
                tfsa_annual_limit=loaded_data.get('tfsa_annual_limit', 7000),
                is_couple=loaded_data.get('is_couple', True),
                lump_sum_events=loaded_data.get('lump_sum_events', []),
                death_events=loaded_data.get('death_events', []),
                cpp_start_age=loaded_data.get('cpp_start', 65),
                cpp_amount=loaded_data.get('cpp_amount', 18092),
                oas_start_age=loaded_data.get('oas_start', 65),
                oas_amount=loaded_data.get('oas_amount', 9999),
                rrsp_balance_2=loaded_data.get('rrsp_2', 400_000),
                tfsa_balance_2=loaded_data.get('tfsa_2', 150_000),
                non_reg_balance_2=loaded_data.get('non_reg_2', 150_000),
                non_reg_acb_2=loaded_data.get('non_reg_acb_2', 150_000),
                retirement_age_2=loaded_data.get('retirement_age_2', 60),
                cpp_start_age_2=loaded_data.get('cpp_start_2', loaded_data.get('cpp_start', 65)),
                oas_start_age_2=loaded_data.get('oas_start_2', loaded_data.get('oas_start', 65)),
                oas_threshold=loaded_data.get('oas_threshold', 95323),
                oas_clawback_rate=loaded_data.get('oas_clawback_rate', 0.15),
                withdrawal_strategy=loaded_data.get('withdrawal_strategy', 'rrsp_first'),
                income_schedule=loaded_data.get('income_schedule', []),
                enable_pension_splitting=loaded_data.get('enable_pension_splitting', True),
                seed=_SIM_SEED,
            )
            results = engine.simulate(max_age=95)
            st.session_state.results_df = pd.DataFrame(results)
            st.session_state.run_snapshot = engine.get_run_snapshot()
            st.session_state.stress_scenarios = engine.run_stress_tests(max_age=95)
            st.session_state.calculated = True
            
            st.success("Scenario JSON loaded and applied successfully!")
            st.rerun()
        except Exception as e:
            st.error(f"Failed to load file: {e}")

    st.download_button(
        label="📥 Save Scenario (JSON)",
        data=json_data,
        file_name="retirement_scenario.json",
        mime="application/json"
    )
    
st.sidebar.markdown("---")

# --- CALCULATION BUTTON ---
if st.sidebar.button("🚀 Run Simulation", width="stretch", type="primary"):
    with st.spinner("Running multi-scenario simulation..."):
        engine = AdvancedRetirementEngine(
            rrsp_balance=rrsp_1,
            tfsa_balance=tfsa_1,
            non_reg_balance=non_reg_1,
            non_reg_acb=non_reg_acb_1,
            retirement_age=retirement_age,
            target_annual_income=target_income,
            current_age=current_age,
            current_age_2=current_age_2 if is_couple else current_age,
            province=province,
            province_2=province_2 if is_couple else province,
            annual_savings=annual_savings,
            savings_growth=savings_growth,
            home_value=home_val,
            downsize_age=down_age,
            downsize_release_amount=down_amt,
            enable_rrsp_meltdown=enable_rrsp_meltdown,
            meltdown_target_age=meltdown_target_age,
            meltdown_tax_bracket_ceiling=meltdown_ceiling,
            inflation_rate=inflation_rate,
            avg_growth_rate=avg_growth_rate,
            volatility=volatility,
            is_couple=is_couple,
            lump_sum_events=st.session_state.lump_sum_events,
            death_events=st.session_state.get('death_events', []),
            cpp_start_age=cpp_start,
            cpp_amount=cpp_amount,
            oas_start_age=oas_start,
            oas_amount=oas_amount,
            # Spouse 2's assets & retirement/benefits start ages
            rrsp_balance_2=rrsp_2,
            tfsa_balance_2=tfsa_2,
            non_reg_balance_2=non_reg_2,
            non_reg_acb_2=non_reg_acb_2,
            retirement_age_2=retirement_age_2,
            cpp_start_age_2=cpp_start_2 if is_couple else 65,
            oas_start_age_2=oas_start_2 if is_couple else 65,
            oas_threshold=oas_threshold,
            oas_clawback_rate=oas_clawback_rate,
            
            tfsa_annual_limit=tfsa_annual_limit,
            withdrawal_strategy=strategy_code,
            income_schedule=st.session_state.income_schedule,
            enable_pension_splitting=enable_pension_splitting,
            seed=_SIM_SEED
        )

        results = engine.simulate(max_age=95)
        st.session_state.results_df = pd.DataFrame(results)
        # Keep the snapshot of this run so the estate tab summarises THIS
        # run instead of re-simulating a different one.
        st.session_state.run_snapshot = engine.get_run_snapshot()
        st.session_state.stress_scenarios = engine.run_stress_tests(max_age=95)
        st.session_state.calculated = True
        st.rerun()

if st.sidebar.button("🗑️ Clear All Data", width="stretch"):
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.session_state.expand_all_state = False
    st.session_state.last_uploaded_file = None
    st.rerun()

# --- MAIN DASHBOARD ---
if st.session_state.calculated:
    df = st.session_state.results_df
    stress_scenarios = st.session_state.stress_scenarios

    # Warn if the loaded scenario had values outside the widget bounds and
    # they had to be adjusted. Better to say so than to silently change the
    # user's numbers.
    if st.session_state.get("clamped_fields"):
        st.warning(
            "Some values in the loaded scenario were outside the allowed "
            "range and were adjusted to the nearest valid value:\n\n"
            + "\n".join(f"- {f}" for f in st.session_state["clamped_fields"])
        )

    # 1. Key Metrics
    col1, col2, col3, col4 = st.columns([1.5, 1.0, 1.0, 1.0])

    # Plan horizon: the LAST death event age (last survivor), or 95 if none.
    # MUST be capped at 95 to match the engine, which does
    # `plan_end_age = min(max_age, last_death_age)`. Without the cap a death
    # event at age 100 renders "lasts to age 100+" while the chart and table
    # stop at 95.
    _death_ages = [ev.get('age', 0) for ev in st.session_state.get('death_events', [])]
    _plan_end_age = min(max(_death_ages), 95) if _death_ages else 95

    # Calculate Depletion Age & Runway
    depletion_row = df[df['Total'] <= 0]
    if not depletion_row.empty:
        depletion_age = int(depletion_row.iloc[0]['Age'])
        runway_years = depletion_age - retirement_age
        col1.metric("Years of Runway", f"{runway_years} yrs (to age {depletion_age})")
    else:
        runway_years = _plan_end_age - retirement_age
        col1.metric("Years of Runway", f"{runway_years}+ yrs (lasts to age {_plan_end_age}+)")

    # Final Assets at plan end
    final_assets = df.iloc[-1]['Total']
    col2.metric(f"Final Assets (Age {int(df.iloc[-1]['Age'])})", f"${final_assets:,.0f}")

    # Inflation-Adjusted Income at plan end
    final_req = df.iloc[-1]['Req']
    col3.metric(f"Req. Income (Age {int(df.iloc[-1]['Age'])})", f"${final_req:,.0f}")

    # Total Tax Paid
    total_tax = df['Tax'].sum()
    col4.metric("Total Tax Paid (Est.)", f"${total_tax:,.0f}")

    st.markdown("---")

    # 2. Charts
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Wealth Projection", "📊 Scenario Comparison", "🏛️ Estate & Probate", "📋 Year-by-Year Breakdown"])

    with tab1:
        fig_assets = px.area(
            df, 
            x='Age', 
            y='Total', 
            title="Baseline Wealth Projection",
            labels={'Total': 'Total Assets ($)', 'Age': 'Age'},
            template=_PLOTLY_TEMPLATE
        )
        fig_assets.update_layout(hovermode="x unified")
        st.plotly_chart(fig_assets, width='stretch')

        # Detailed Account Breakdown Stacked Area Chart (RRSP vs TFSA vs Non-Reg)
        acct_plot_df = df.copy() if df is not None else pd.DataFrame()
        # Compute individual account balances if columns exist
        acct_plot_df['RRSP'] = acct_plot_df.get('RRSP_Draw', 0) # Placeholder or actual balance if tracked; let's check what columns exist
        # Wait, df has RRSP_Draw, TFSA_Draw, NonReg_Draw. Let's compute running balances or plot cumulative withdrawals / net worth breakdown
        # Actually, let's add a stacked area chart showing Net Worth breakdown or annual cash flow sources (RRSP vs TFSA vs Non-Reg withdrawals + Gov Benefits)
        cashflow_cols = []
        for c in ['RRSP_Draw', 'TFSA_Draw', 'NonReg_Draw', 'CPP', 'OAS']:
            if c in acct_plot_df.columns:
                cashflow_cols.append(c)
        if cashflow_cols:
            fig_cf = px.area(
                acct_plot_df,
                x='Age',
                y=cashflow_cols,
                title="Annual Income Sources & Withdrawals Breakdown",
                labels={'value': 'Amount ($)', 'variable': 'Source', 'Age': 'Age'},
                template=_PLOTLY_TEMPLATE
            )
            fig_cf.update_layout(hovermode="x unified")
            st.plotly_chart(fig_cf, width='stretch')
        
        plot_df = df.copy() if df is not None else pd.DataFrame()
        if not plot_df.empty:
            plot_df['Benefits'] = plot_df['CPP'] + plot_df['OAS']
            plot_df = plot_df.rename(columns={'Req': 'Income'})
        fig_inc = px.line(
            plot_df, 
            x='Age', 
            y=['Income', 'Benefits'], 
            title="Required Income vs. Gov Benefits",
            labels={'value': 'Amount ($)', 'variable': 'Category', 'Age': 'Age'},
            template=_PLOTLY_TEMPLATE
        )
        st.plotly_chart(fig_inc, width='stretch')

    with tab2:
        comparison_data = []
        for name, data in stress_scenarios.items():
            df_temp = pd.DataFrame(data)
            # Find the last valid row where Total > 0, otherwise take the final row
            valid_df = df_temp[df_temp['Total'] > 1.0]
            if not valid_df.empty:
                final_row = valid_df.iloc[-1]
            else:
                final_row = df_temp.iloc[-1]
                
            comparison_data.append({
                'Scenario': name, 
                'Age': final_row['Age'], 
                'Ending Wealth': max(0.0, final_row['Total'])
            })
        
        comp_df = pd.DataFrame(comparison_data)
        # Add formatted text column for bar labels
        comp_df['Formatted_Wealth'] = comp_df['Ending Wealth'].apply(lambda val: f"${val:,.0f}")
        
        fig_comp = px.bar(
            comp_df, 
            x='Scenario', 
            y='Ending Wealth', 
            color='Scenario',
            text='Formatted_Wealth',
            title=f"Comparison: Wealth at End of Plan (Age {_plan_end_age} / Final Surviving Year)",
            template=_PLOTLY_TEMPLATE
        )
        fig_comp.update_traces(textposition='outside')
        st.plotly_chart(fig_comp, width='stretch')

        st.subheader("Trajectory Comparison (Wealth over Time)")
        # Align all scenario dataframes by Age before melting for consistent plotting
        stress_df_list = []
        for name, data in stress_scenarios.items():
            temp = pd.DataFrame(data)[['Age', 'Total']].rename(columns={'Total': name})
            stress_df_list.append(temp)
        
        # Merge all dataframes on Age
        stress_df_aligned = stress_df_list[0]
        for df_s in stress_df_list[1:]:
            stress_df_aligned = pd.merge(stress_df_aligned, df_s, on='Age', how='outer')
        
        stress_melted = stress_df_aligned.melt(id_vars='Age', var_name='Scenario', value_name='Wealth')
        
        fig_stress_line = px.line(
            stress_melted,
            x='Age',
            y='Wealth',
            color='Scenario',
            title="Wealth Trajectory Across Scenarios",
            labels={'Wealth': 'Wealth ($)', 'Age': 'Age'},
            template=_PLOTLY_TEMPLATE
        )
        fig_stress_line.update_traces(line=dict(color=_STAGNANT_COLOR), selector=dict(name="Stagnant Growth"))
        st.plotly_chart(fig_stress_line, width='stretch')

    with tab3:
        st.subheader("🏛️ Terminal Estate & Probate Breakdown")
        _deaths = st.session_state.get('death_events', [])
        if _deaths:
            _last_death_age = max(ev.get('age', 0) for ev in _deaths)
            st.caption(f"Estate calculated at the LAST death event (age {_last_death_age}). The spouse dying last holds the estate. Deemed taxes (RRSP terminal tax, non-reg deemed disposition) are charged at each death; RRSP and TFSA roll tax-free to the survivor.")
        else:
            st.caption("No death events specified — estate estimated at age 95, accounting for terminal deemed disposition taxes (RRSP fully taxable, Non-Reg 50% capital gains) and provincial probate fees.")
        
        final_row = df.iloc[-1]
        
        # The estate MUST come from the same run as the table above, or the
        # two numbers describe different market paths and cannot be
        # reconciled. Re-instantiate the engine with the SAME parameters and
        # seed, and hand it the snapshot of the run that produced the table.
        est_engine = AdvancedRetirementEngine(
            rrsp_balance=rrsp_1,
            tfsa_balance=tfsa_1,
            non_reg_balance=non_reg_1,
            non_reg_acb=non_reg_acb_1,
            retirement_age=retirement_age,
            target_annual_income=target_income,
            current_age=current_age,
            current_age_2=current_age_2 if is_couple else current_age,
            province=province,
            province_2=province_2 if is_couple else province,
            annual_savings=annual_savings,
            savings_growth=savings_growth,
            home_value=home_val,
            downsize_age=down_age,
            downsize_release_amount=down_amt,
            enable_rrsp_meltdown=enable_rrsp_meltdown,
            meltdown_target_age=meltdown_target_age,
            meltdown_tax_bracket_ceiling=meltdown_ceiling,
            enable_pension_splitting=enable_pension_splitting,
            inflation_rate=inflation_rate,
            avg_growth_rate=avg_growth_rate,
            volatility=volatility,
            is_couple=is_couple,
            lump_sum_events=st.session_state.lump_sum_events,
            death_events=st.session_state.get('death_events', []),
            cpp_start_age=cpp_start,
            cpp_amount=cpp_amount,
            oas_start_age=oas_start,
            oas_amount=oas_amount,
            rrsp_balance_2=rrsp_2,
            tfsa_balance_2=tfsa_2,
            non_reg_balance_2=non_reg_2,
            non_reg_acb_2=non_reg_acb_2,
            retirement_age_2=retirement_age_2,
            cpp_start_age_2=cpp_start_2 if is_couple else 65,
            oas_start_age_2=oas_start_2 if is_couple else 65,
            oas_threshold=oas_threshold,
            oas_clawback_rate=oas_clawback_rate,
            
            tfsa_annual_limit=tfsa_annual_limit,
            withdrawal_strategy=strategy_code,
            income_schedule=st.session_state.income_schedule,
            seed=_SIM_SEED
        )
        
        # Summarise the SAME run that produced the table: hand the estate
        # engine the snapshot of the baseline simulation so it never has to
        # re-simulate (a re-simulation would draw a different random market
        # path and produce an estate that does not match the projection).
        estate_summary = est_engine.calculate_estate_summary(
            final_row, snapshot=st.session_state.get('run_snapshot'))
        
        e_col1, e_col2, e_col3 = st.columns(3)
        e_col1.metric("Gross Terminal Estate", f"${estate_summary['GrossEstate']:,.0f}")
        e_col2.metric("Estimated Deemed Taxes (CRA)", f"${estate_summary['DeemedTax']:,.0f}")
        e_col3.metric("Net Estate to Heirs", f"${estate_summary['NetEstate']:,.0f}")
        
        st.markdown("---")
        
        estate_df = pd.DataFrame({
            'Category': ['RRSP / RRIF Balance', 'TFSA Balance', 'Non-Registered Balance', 'Deemed Tax Liability', 'Estimated Probate Fees', 'Net Estate Value'],
            'Amount': [
                estate_summary['RRSPValue'],
                estate_summary['TFSAValue'],
                estate_summary['NonRegValue'],
                -estate_summary['DeemedTax'],
                -estate_summary['ProbateFee'],
                estate_summary['NetEstate']
            ]
        })
        
        fig_estate = px.bar(
            estate_df,
            x='Category',
            y='Amount',
            color='Category',
            title=f"Estate Value Breakdown (at Last Death, Age {_plan_end_age})" if _deaths else "Estate Value Breakdown at End of Plan (Age 95)",
            template=_PLOTLY_TEMPLATE,
            labels={'Amount': 'Amount ($)'}
        )
        fig_estate.update_traces(texttemplate='$%{y:,.0f}', textposition='outside')
        st.plotly_chart(fig_estate, width='stretch')

    with tab4:
        display_df = df.copy() if df is not None else pd.DataFrame()
        if not display_df.empty:
            display_df['Tax_%'] = display_df.apply(lambda row: (row['Tax'] / row['Net_Draw'] * 100) if row['Net_Draw'] > 0 else 0.0, axis=1)
            # Single source of truth for every header name ever used (internal,
            # legacy display, current display) -> CURRENT display name.
            COLUMN_ALIASES = {
                'Req_Nominal': 'Income', 'Req': 'Income (Inf-Adj)',
                'CPP': 'CPP', 'CPP_P1': 'CPP (P1)', 'CPP_P2': 'CPP (P2)',
                'OAS': 'OAS', 'OAS_P1': 'OAS (P1)', 'OAS_P2': 'OAS (P2)',
                'OAS_Clawback': 'OAS Clawback',
                'OAS_Clawback_P1': 'OAS Clawback (P1)', 'OAS_Clawback_P2': 'OAS Clawback (P2)',
                'RRSP_Draw': 'RRSP Withdrawal', 'TFSA_Draw': 'TFSA Withdrawal',
                'NonReg_Draw': 'Non-Reg Withdrawal',
                'RRSP_Draw_P1': 'RRSP Withdrawal (P1)', 'RRSP_Draw_P2': 'RRSP Withdrawal (P2)',
                'TFSA_Draw_P1': 'TFSA Withdrawal (P1)', 'TFSA_Draw_P2': 'TFSA Withdrawal (P2)',
                'NonReg_Draw_P1': 'Non-Reg Withdrawal (P1)', 'NonReg_Draw_P2': 'Non-Reg Withdrawal (P2)',
                'RRSP_Bal_P1': 'RRSP Balance (P1)', 'RRSP_Bal_P2': 'RRSP Balance (P2)',
                'TFSA_Bal_P1': 'TFSA Balance (P1)', 'TFSA_Bal_P2': 'TFSA Balance (P2)',
                'NonReg_Bal_P1': 'Non-Reg Balance (P1)', 'NonReg_Bal_P2': 'Non-Reg Balance (P2)',
                # Legacy display names (pre P1/P2 rename)
                'RRSP (Spouse 1)': 'RRSP Withdrawal (P1)', 'RRSP (Spouse 2)': 'RRSP Withdrawal (P2)',
                'TFSA (Spouse 1)': 'TFSA Withdrawal (P1)', 'TFSA (Spouse 2)': 'TFSA Withdrawal (P2)',
                'Non-Reg (Spouse 1)': 'Non-Reg Withdrawal (P1)', 'Non-Reg (Spouse 2)': 'Non-Reg Withdrawal (P2)',
                'CPP (Spouse 1)': 'CPP (P1)', 'CPP (Spouse 2)': 'CPP (P2)',
                'OAS (Spouse 1)': 'OAS (P1)', 'OAS (Spouse 2)': 'OAS (P2)',
                'OAS Clawback (Spouse 1)': 'OAS Clawback (P1)', 'OAS Clawback (Spouse 2)': 'OAS Clawback (P2)',
                'Net_Draw': 'Total Withdrawal', 'Total': 'Balance',
                'Tax_%': 'Tax %',
                'Pension_Split': 'Pension Split (T1032)',
            }
            display_df = display_df.rename(columns=COLUMN_ALIASES)
            cols = list(display_df.columns)
            desired_order = [
                'Age', 'Income', 'Income (Inf-Adj)',
                'RRSP Balance (P1)', 'RRSP Balance (P2)',
                'TFSA Balance (P1)', 'TFSA Balance (P2)',
                'Non-Reg Balance (P1)', 'Non-Reg Balance (P2)',
                'RRSP Withdrawal', 'RRSP Withdrawal (P1)', 'RRSP Withdrawal (P2)',
                'TFSA Withdrawal', 'TFSA Withdrawal (P1)', 'TFSA Withdrawal (P2)',
                'Non-Reg Withdrawal', 'Non-Reg Withdrawal (P1)', 'Non-Reg Withdrawal (P2)',
                'CPP', 'CPP (P1)', 'CPP (P2)',
                'OAS', 'OAS (P1)', 'OAS (P2)',
                'OAS Clawback', 'OAS Clawback (P1)', 'OAS Clawback (P2)',
                'Total Withdrawal', 'Balance', 'Tax', 'Tax %',
                'Pension Split (T1032)'
            ]
            # --- Column order: single source of truth (st.session_state.column_order) ---
            # The order is set by drag-and-drop on the table headers (or by
            # loading a scenario) - there is no order widget any more.
            def normalize_col_names(name_list):
                """Translate any historical header name to the current display name."""
                return [COLUMN_ALIASES.get(c, c) for c in name_list]

            # --- Apply a pending drag-and-drop reorder ---
            # The bridge component reports the new order as a list of column
            # TITLES. The order is applied straight into
            # st.session_state['column_order'], which is the single source of
            # truth for the column order.
            _pending_drag = st.session_state.pop('pending_column_order_drag', None)
            _pending_seq = st.session_state.pop('pending_col_reorder_seq', None)
            if _pending_drag:
                # The base order is the one currently in effect; on the very
                # first run it is empty, so start from the default order.
                _base = st.session_state.get('column_order')
                if not (isinstance(_base, list) and _base):
                    _base = list(desired_order)
                st.session_state['column_order'] = apply_drag_order(
                    _pending_drag, _base, list(_base))
                # Remember which report was applied, so a later stale report
                # (from a DataTable being torn down) is ignored.
                if _pending_seq is not None:
                    st.session_state['applied_col_reorder_seq'] = _pending_seq
                # The sidebar (with the "Save Scenario" button) is rendered
                # BEFORE this dashboard, so it still holds the previous
                # order. Rerun so the sidebar is rebuilt with the new one.
                st.rerun()

            names = st.session_state.get('column_order', [])
            saved_order = normalize_col_names(names) if isinstance(names, list) and names else desired_order
            # De-duplicate (protect against legacy aliases collapsing to one target)
            deduped = []
            for _c in saved_order:
                if _c not in deduped:
                    deduped.append(_c)
            saved_order = deduped
            # Validate against current df columns; append anything unknown at the end
            valid_order = [c for c in saved_order if c in cols]
            final_order = valid_order + [c for c in cols if c not in valid_order]
            # Keep column_order in step with the order actually in effect, so
            # the "Save Scenario" button (in the sidebar, rendered BEFORE
            # this dashboard) always captures the real order even when the
            # user has not dragged anything.
            st.session_state['column_order'] = list(final_order)

            display_df = display_df[final_order]
            all_cols = display_df.columns.tolist()

            st.subheader("📊 Year-by-Year Projection")
            st.caption("Drag a column header to reorder the table. The new order is "
                       "remembered and saved with the scenario.")
            with st.expander("⚙️ Table Controls", expanded=False):
                # --- Which columns to display: a checkmark per column ---
                # A checkbox list, sorted alphabetically, so it is easy to
                # scan for the column you want to toggle. The list is laid
                # out in a grid of columns to keep it compact.
                hidden_norm = normalize_col_names(
                    st.session_state.get('hidden_columns', [])
                ) if isinstance(st.session_state.get('hidden_columns', []), list) else []
                # Default: every column visible except the saved hidden ones.
                vis_state = st.session_state.get('ui_col_vis_state', {})
                if not isinstance(vis_state, dict):
                    vis_state = {}
                # Only keep the state for columns that still exist, and add
                # any new column (visible by default).
                for _c in all_cols:
                    if _c not in vis_state:
                        vis_state[_c] = _c not in hidden_norm
                for _c in list(vis_state.keys()):
                    if _c not in all_cols:
                        del vis_state[_c]
                st.session_state['ui_col_vis_state'] = vis_state

                sorted_cols = sorted(all_cols, key=lambda c: c.lower())
                # A single scrollable column: st.container with a fixed
                # height scrolls its contents when they overflow.
                with st.container(height=_COL_VIS_LIST_HEIGHT, border=False):
                    for _c in sorted_cols:
                        _key = f"ui_col_vis_{_c}"
                        # The checkbox VALUE lives in the widget's own
                        # session state; the dict above is only the
                        # default, applied on the first render.
                        if _key not in st.session_state:
                            st.session_state[_key] = vis_state[_c]
                        st.checkbox(_c, key=_key)

                # Collect the checked columns in the canonical (table) order.
                visible_cols = [c for c in all_cols
                                if st.session_state.get(f"ui_col_vis_{c}", True)]

            # The column ORDER comes from drag-and-drop on the table headers
            # and lives in st.session_state['column_order'] - it is not
            # editable here.
            ordered_cols = st.session_state.get('column_order', [])
            if not (isinstance(ordered_cols, list) and ordered_cols):
                ordered_cols = list(final_order)
            view_cols = [c for c in ordered_cols if c in visible_cols and c in all_cols]
            # If the user unchecks EVERY column, fall back to showing them
            # all rather than rendering an empty table. (Unchecking one
            # column at a time is respected.)
            if not view_cols and visible_cols != all_cols:
                view_cols = all_cols
            # Persist which columns are hidden so "Save Scenario" captures
            # them. Derived from view_cols, not visible_cols, so the saved
            # state always matches what is actually displayed.
            st.session_state.hidden_columns = [c for c in all_cols if c not in view_cols]
            # --- Render via ITables (self-hosted DataTables; see PoC itables_poc.py) ---
            # Pre-format numbers as strings (itables renders what pandas gives it)
            render_df = display_df[view_cols].copy()
            currency_cols = [c for c in render_df.columns if c != 'Age' and c != 'Tax %']
            for col in currency_cols:
                render_df[col] = pd.to_numeric(render_df[col], errors='coerce').map(
                    lambda x: f"${x:,.0f}" if pd.notnull(x) else "")
            if 'Tax %' in render_df.columns:
                render_df['Tax %'] = pd.to_numeric(render_df['Tax %'], errors='coerce').map(
                    lambda x: f"{x:.2f}%" if pd.notnull(x) else "")

            it_args = dict(
                # Key includes the theme so switching light/dark REMOUNTS the
                # component; ITables bakes its dark class in at mount time and
                # otherwise keeps the stale theme until a fresh session.
                key=f"yby_itables_{_PLOTLY_TEMPLATE}",
                classes="display compact cell-border",
                scrollX=True,
                scrollY="560px",
                paging=False,
                order=[],
                # layout merges over the default (topStart=pageLength,
                # topEnd=search); null both to remove all toolbar inputs.
                layout={"topStart": None, "topEnd": None},
                text_in_header_can_be_selected=False,
                # 36 rows x up to 31 currency-formatted columns exceeds the
                # 64KB default; allow headroom so the table never truncates.
                maxBytes=2_000_000,
                # Enable DataTables' bundled ColReorder extension so the
                # user can drag the column headers to reorder the table.
                colReorder={"enable": True},
            )
            try:
                from itables.streamlit import interactive_table as _it
                _it(render_df, **it_args)
            except ImportError:
                # Fallback to the native dataframe if itables isn't installed
                col_config = {c: st.column_config.TextColumn() for c in render_df.columns}
                st.dataframe(render_df, column_config=col_config, use_container_width=True, hide_index=True)
            else:
                # --- Pick up a drag-and-drop reorder reported by the browser ---
                # The bridge component listens for DataTables' `columns-reordered`
                # event and reports the new column order as a list of TITLES,
                # tagged with a sequence number.
                #
                # The sequence number matters: Streamlit recreates the
                # DataTable on every rerun, and a table being torn down can
                # still fire one last 'columns-reordered' carrying the OLD
                # order. Without the sequence number that stale report
                # reverts the user's drag on the next run.
                _bridge_state = _col_reorder_bridge(
                    key="yby_col_reorder_bridge",
                    default={"column_order_drag": None},
                    on_column_order_drag_change=lambda: None,
                )
                _report = _bridge_state.get("column_order_drag")
                if isinstance(_report, dict) and _report.get("titles"):
                    _seq = _report.get("seq", 0)
                    _applied_seq = st.session_state.get('applied_col_reorder_seq', 0)
                    if _seq > _applied_seq:
                        _reported = list(_report["titles"])
                        # The report covers the VISIBLE columns only, so
                        # compare it with the visible part of the canonical
                        # order.
                        _visible_order = [c for c in ordered_cols if c in visible_cols]
                        if list(_reported) != _visible_order:
                            st.session_state['pending_column_order_drag'] = _reported
                            st.session_state['pending_col_reorder_seq'] = _seq
                            st.rerun()
            csv_data = display_df[view_cols].to_csv(index=False).encode('utf-8')
            st.download_button("📥 Download Schedule (CSV)", data=csv_data, file_name="retirement_schedule.csv", mime="text/csv", key="download_csv_final_btn")
        else:
            st.info("👈 Adjust parameters in the sidebar and click **Run Simulation** to begin.")