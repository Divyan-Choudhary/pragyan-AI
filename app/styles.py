"""
Production-grade CSS for Pragyan AI.

Design principles:
- Sleek IDE Dark Mode (Vercel/Cursor aesthetic)
- Backgrounds: Dark Gray (#0a0a0a), Cards: Slightly Lighter (#161616)
- Distraction-free minimalist design
- GPU-accelerated animations (transform/opacity only)
- No layout shifts
- Mobile-first responsive
"""


def get_css() -> str:
    return """
    <style>
    /* ── Fonts ─────────────────────────────────────────────────────────────── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;700&display=swap');

    /* ── Global ─────────────────────────────────────────────────────────────── */
    html, body, [class*="css"] {
        font-family: 'Inter', system-ui, sans-serif !important;
        font-size: clamp(0.9rem, 0.4vw + 0.8rem, 1.1rem);
    }

    .stApp {
        background-color: #0a0a0a !important; /* Soft dark gray background */
        color: #ededed !important; /* Soft white text */
    }

    /* ── Headings ───────────────────────────────────────────────────────────── */
    h1, h2, h3 {
        color: #ffffff !important;
        font-weight: 600 !important;
        letter-spacing: -0.02em;
        border: none !important;
    }

    /* ── Sidebar ────────────────────────────────────────────────────────────── */
    [data-testid="stSidebar"] {
        background-color: #0a0a0a !important;
        border-right: 1px solid #2a2a2a !important; /* Subtle boundary */
    }
    
    /* Sidebar text elements */
    [data-testid="stSidebar"] label, [data-testid="stSidebar"] p, [data-testid="stSidebar"] span {
        color: #ededed !important;
    }

    /* ── Buttons ────────────────────────────────────────────────────────────── */
    .stButton > button {
        background-color: #1a1a1a !important;
        color: #ededed !important;
        border: 1px solid #333333 !important; /* Subtle border */
        border-radius: 6px !important; /* Slight rounded corners */
        padding: 8px 16px !important;
        font-size: 0.9rem !important;
        font-weight: 500 !important;
        box-shadow: 0 2px 4px rgba(0,0,0,0.2) !important;
        transition: all 0.2s ease !important;
        will-change: background, border-color;
    }

    .stButton > button:hover {
        background-color: #2a2a2a !important; /* Lighter on hover */
        border-color: #555555 !important;
        color: #ffffff !important;
        transform: none !important;
    }

    .stButton > button:active {
        background-color: #333333 !important;
        color: #ffffff !important;
        transform: scale(0.98) !important; /* Subtle click effect without layout shift */
    }

    /* ── Inputs ─────────────────────────────────────────────────────────────── */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea,
    .stChatInput > div > div > input {
        background-color: #111111 !important;
        color: #ededed !important;
        border: 1px solid #333333 !important;
        border-radius: 6px !important;
        font-family: 'Inter', system-ui, sans-serif !important;
        box-shadow: inset 0 2px 4px rgba(0,0,0,0.1) !important;
        transition: border-color 0.2s ease !important;
    }

    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: #666666 !important; /* Gentle focus border */
        box-shadow: none !important;
        transform: none !important;
    }
    
    /* Placeholder styling */
    input::placeholder, textarea::placeholder {
        color: #666666 !important;
    }

    /* ── Chat messages ──────────────────────────────────────────────────────── */
    [data-testid="stChatMessage"] {
        background-color: #161616 !important; /* Card background */
        border: 1px solid #2a2a2a !important; /* Subtle structure */
        border-radius: 8px !important;
        padding: 16px !important;
        margin-bottom: 12px !important;
        color: #ededed !important;
    }
    
    [data-testid="stChatMessage"] p {
        color: #ededed !important;
    }

    /* ── Code blocks ────────────────────────────────────────────────────────── */
    .stCodeBlock, pre {
        background-color: #111111 !important;
        border: 1px solid #2a2a2a !important;
        border-radius: 6px !important;
        box-shadow: none !important;
        font-family: 'JetBrains Mono', monospace !important;
    }

    /* ── Toggle ─────────────────────────────────────────────────────────────── */
    .stToggle {
        accent-color: #888888;
    }

    /* ── Tabs ───────────────────────────────────────────────────────────────── */
    .stTabs [data-baseweb="tab"] {
        color: #888888 !important;
        font-weight: 500 !important;
    }
    .stTabs [aria-selected="true"] {
        color: #ffffff !important;
        border-bottom-color: #ffffff !important;
    }

    /* ── Spinner ────────────────────────────────────────────────────────────── */
    .stSpinner {
        color: #888888 !important;
    }

    /* ── Divider ────────────────────────────────────────────────────────────── */
    hr {
        border-color: #2a2a2a !important;
        border-width: 1px !important;
        margin: 1.5rem 0 !important;
        opacity: 0.8;
    }

    /* ── Remove extra padding Streamlit adds ───────────────────────────────── */
    .main .block-container {
        padding-top: 2rem !important;
        padding-bottom: 3rem !important;
        max-width: 950px;
    }

    /* ── Scrollbar Styling ──────────────────────────────────────────────────── */
    ::-webkit-scrollbar {
        width: 8px;
        background: #0a0a0a;
    }
    ::-webkit-scrollbar-thumb {
        background: #333333;
        border-radius: 4px;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: #555555;
    }
    </style>
    """