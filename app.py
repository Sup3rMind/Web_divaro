import streamlit as st


def inject_dark_hud_css() -> None:
    st.markdown(
        """
        <style>
        /* 1. Top Share toolbar overlap fix */
        header[data-testid="stHeader"] {
            background: rgba(11, 16, 28, 0.85) !important;
            backdrop-filter: blur(6px);
        }
        .block-container {
            padding-top: 3.4rem !important;
        }

        /* 2. Box 1 Fix: Selectbox (Dropdown) dark background + clear white font */
        div[data-baseweb="select"] > div {
            background-color: #0F172A !important;
            border: 1px solid #334155 !important;
            border-radius: 10px !important;
            color: #F8FAFC !important;
        }
        div[data-baseweb="select"] span,
        div[data-baseweb="select"] div,
        div[data-baseweb="select"] input {
            color: #F8FAFC !important;
            -webkit-text-fill-color: #F8FAFC !important;
            font-weight: 600 !important;
        }
        div[data-baseweb="select"] svg {
            fill: #94A3B8 !important;
        }

        /* Dropdown open hone par option list (BaseWeb Popover Portal) */
        div[data-baseweb="popover"],
        ul[role="listbox"] {
            background-color: #0F172A !important;
            border: 1px solid #334155 !important;
        }
        li[role="option"] {
            background-color: #0F172A !important;
            color: #E2E8F0 !important;
            font-weight: 500 !important;
        }
        li[role="option"]:hover,
        li[role="option"][aria-selected="true"] {
            background-color: #1E293B !important;
            color: #38BDF8 !important;
        }

        /* 3. Box 2 Fix: Top-right white widget / button / input override */
        div.stButton > button,
        button[data-testid="stBaseButton-secondary"],
        button[data-testid="stBaseButton-primary"],
        div[data-testid="stTextInput"] input,
        div[data-testid="stNumberInput"] input {
            background-color: #111C33 !important;
            color: #F8FAFC !important;
            -webkit-text-fill-color: #F8FAFC !important;
            border: 1px solid #334155 !important;
            border-radius: 10px !important;
        }
        div.stButton > button:hover {
            background-color: #1E293B !important;
            border-color: #38BDF8 !important;
            color: #FFFFFF !important;
        }

        /* 4. Box 3 & 4 Fix: Inactive tabs (MATRIX, LOGS & NEWS, MACRO & NEWS) */
        button[data-baseweb="tab"] {
            color: #94A3B8 !important;
            font-weight: 600 !important;
            opacity: 1 !important;
        }
        button[data-baseweb="tab"]:hover {
            color: #E2E8F0 !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #FF4B4B !important;
            border-bottom-color: #FF4B4B !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
