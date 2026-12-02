"""Assessment Center view for TalentSphere platform.

Provides the mandatory Initial Performance Assessment gate for newly registered employees,
featuring a futuristic neon-glow interface with cyan, blue, purple, and pink gradients,
15 short, general workplace MCQs displayed one at a time with Previous/Next navigation,
and automated level classification, skill gap analysis, and goal generation.
All HTML is rendered via render_html (st.html) to eliminate raw code parsing.
"""

from __future__ import annotations
import json
import streamlit as st
import services.core
from components.cards import (
    render_html,
    render_section_header,
    render_badge,
    render_progress_bar,
    render_demo_banner,
)


def _get_assessment_neon_css() -> str:
    """Returns the futuristic neon styling with gradients and glowing borders."""
    return """
    <style>
    /* Futuristic Neon Theme Root Container */
    .ts-neon-assessment-wrapper {
        background: #070A13;
        background-image: 
            radial-gradient(rgba(0, 210, 255, 0.12) 1px, transparent 1px),
            radial-gradient(rgba(168, 85, 247, 0.08) 1px, transparent 1px);
        background-size: 24px 24px;
        background-position: 0 0, 12px 12px;
        border-radius: 20px;
        padding: 1.75rem;
        box-sizing: border-box;
        margin-bottom: 1.5rem;
        border: 1px solid rgba(0, 210, 255, 0.2);
        box-shadow: 0 0 35px rgba(0, 0, 0, 0.7), inset 0 0 30px rgba(0, 210, 255, 0.03);
    }

    /* Welcome Card with Gradient Glowing Border */
    .ts-neon-welcome-card {
        position: relative;
        border-radius: 18px;
        padding: 2px;
        background: linear-gradient(135deg, #00D2FF 0%, #3B82F6 35%, #A855F7 70%, #EC4899 100%);
        box-shadow: 
            0 0 25px rgba(0, 210, 255, 0.35),
            0 0 50px rgba(168, 85, 247, 0.22),
            0 0 80px rgba(236, 72, 153, 0.12);
        margin: 1rem auto 1.5rem auto;
        max-width: 720px;
    }

    .ts-neon-welcome-inner {
        background: radial-gradient(circle at 85% 15%, rgba(0, 210, 255, 0.08), transparent 45%),
                    radial-gradient(circle at 15% 85%, rgba(236, 72, 153, 0.08), transparent 45%),
                    #090D18;
        border-radius: 16px;
        padding: 2.2rem 2.5rem;
        text-align: center;
        box-sizing: border-box;
    }

    .ts-neon-welcome-title {
        margin: 0 0 0.6rem 0;
        font-size: 2.4rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        background: linear-gradient(135deg, #FFFFFF 0%, #00D2FF 50%, #EC4899 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .ts-neon-welcome-greeting {
        margin: 0 0 0.75rem 0;
        font-size: 1.35rem;
        font-weight: 600;
        color: #FFFFFF;
        letter-spacing: -0.01em;
    }

    .ts-neon-welcome-instruction {
        margin: 0 auto;
        font-size: 1.05rem;
        color: #94A3B8;
        font-weight: 400;
        line-height: 1.5;
    }

    /* Question Container with Prominent Neon Glowing Border */
    .ts-neon-question-card {
        position: relative;
        border-radius: 18px;
        padding: 2px;
        background: linear-gradient(135deg, #00D2FF 0%, #3B82F6 30%, #A855F7 70%, #EC4899 100%);
        box-shadow: 
            0 0 25px rgba(0, 210, 255, 0.4),
            0 0 50px rgba(168, 85, 247, 0.25),
            0 0 75px rgba(236, 72, 153, 0.15);
        margin-bottom: 1.5rem;
    }

    .ts-neon-question-inner {
        background: radial-gradient(circle at 50% 0%, rgba(0, 210, 255, 0.08), transparent 60%),
                    #090D18;
        border-radius: 16px;
        padding: 2rem 2.2rem;
        box-sizing: border-box;
    }

    .ts-neon-question-text {
        font-size: 1.35rem;
        font-weight: 700;
        color: #FFFFFF;
        line-height: 1.55;
        letter-spacing: -0.01em;
        margin: 0;
    }

    /* Progress & Badges */
    .ts-neon-progress-bar {
        width: 100%;
        height: 8px;
        background: rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        overflow: hidden;
        margin: 0.75rem 0 1.25rem 0;
        border: 1px solid rgba(255, 255, 255, 0.05);
    }

    .ts-neon-progress-bar-fill {
        height: 100%;
        background: linear-gradient(90deg, #00D2FF 0%, #3B82F6 40%, #A855F7 80%, #EC4899 100%);
        border-radius: 10px;
        box-shadow: 0 0 12px rgba(0, 210, 255, 0.8), 0 0 20px rgba(236, 72, 153, 0.5);
        transition: width 0.35s cubic-bezier(0.4, 0, 0.2, 1);
    }

    .ts-neon-badge-pill {
        display: inline-flex;
        align-items: center;
        background: rgba(0, 210, 255, 0.12);
        border: 1.5px solid rgba(0, 210, 255, 0.45);
        color: #00D2FF;
        border-radius: 20px;
        padding: 0.3rem 0.85rem;
        font-size: 0.78rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        box-shadow: 0 0 12px rgba(0, 210, 255, 0.3);
    }

    .ts-neon-cat-pill {
        display: inline-flex;
        align-items: center;
        background: rgba(168, 85, 247, 0.12);
        border: 1.5px solid rgba(168, 85, 247, 0.45);
        color: #C084FC;
        border-radius: 20px;
        padding: 0.3rem 0.85rem;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        box-shadow: 0 0 12px rgba(168, 85, 247, 0.3);
    }

    .ts-neon-final-pill {
        display: inline-flex;
        align-items: center;
        background: rgba(168, 85, 247, 0.16);
        border: 1.5px solid rgba(168, 85, 247, 0.55);
        color: #C084FC;
        border-radius: 20px;
        padding: 0.3rem 0.85rem;
        font-size: 0.76rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        box-shadow: 0 0 14px rgba(168, 85, 247, 0.35);
    }

    /* Outer Streamlit Radio Container - Force 100% Full Width across All Questions */
    div[class*="st-key-init_q_radio_"],
    div[class*="st-key-final_q_radio_"],
    section[data-testid="stMain"] div[data-testid="stRadio"],
    div[data-testid="stMainBlockContainer"] div[data-testid="stRadio"],
    div.main div[data-testid="stRadio"],
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) {
        width: 100% !important;
        max-width: 100% !important;
        background: transparent !important;
        border: none !important;
        padding: 0 !important;
        margin: 0 0 1.25rem 0 !important;
        box-shadow: none !important;
    }

    div[class*="st-key-init_q_radio_"] > div,
    div[class*="st-key-final_q_radio_"] > div,
    section[data-testid="stMain"] div[data-testid="stRadio"] > div,
    div[data-testid="stMainBlockContainer"] div[data-testid="stRadio"] > div,
    div.main div[data-testid="stRadio"] > div,
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) > div {
        background: transparent !important;
        border: none !important;
        border-radius: 0 !important;
        padding: 0 !important;
        width: 100% !important;
        max-width: 100% !important;
        box-shadow: none !important;
    }

    /* 2 x 2 Balanced Spacious Grid Layout for Desktop Across All Questions */
    div[class*="st-key-init_q_radio_"] div[role="radiogroup"],
    div[class*="st-key-final_q_radio_"] div[role="radiogroup"],
    div[class*="st-key-init_q_radio_"] [data-testid="stRadioGroup"],
    div[class*="st-key-final_q_radio_"] [data-testid="stRadioGroup"],
    section[data-testid="stMain"] div[class*="st-key-init_q_radio_"] div[role="radiogroup"],
    section[data-testid="stMain"] div[class*="st-key-final_q_radio_"] div[role="radiogroup"],
    div[data-testid="stMainBlockContainer"] div[class*="st-key-init_q_radio_"] div[role="radiogroup"],
    div[data-testid="stMainBlockContainer"] div[class*="st-key-final_q_radio_"] div[role="radiogroup"],
    div[data-testid="stAppViewContainer"] div[class*="st-key-init_q_radio_"] div[role="radiogroup"],
    div[data-testid="stAppViewContainer"] div[class*="st-key-final_q_radio_"] div[role="radiogroup"],
    section[data-testid="stMain"] div[data-testid="stRadio"] div[role="radiogroup"],
    div.main div[data-testid="stRadio"] div[role="radiogroup"],
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"],
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) [data-testid="stRadioGroup"] {
        display: grid !important;
        grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
        grid-auto-rows: 1fr !important;
        gap: 1.35rem 1.6rem !important;
        width: 100% !important;
        max-width: 100% !important;
        margin-top: 1.25rem !important;
        margin-bottom: 2rem !important;
        background: transparent !important;
        border: none !important;
        padding: 0 !important;
    }

    @media (max-width: 768px) {
        div[class*="st-key-init_q_radio_"] div[role="radiogroup"],
        div[class*="st-key-final_q_radio_"] div[role="radiogroup"],
        div[class*="st-key-init_q_radio_"] [data-testid="stRadioGroup"],
        div[class*="st-key-final_q_radio_"] [data-testid="stRadioGroup"],
        section[data-testid="stMain"] div[class*="st-key-init_q_radio_"] div[role="radiogroup"],
        section[data-testid="stMain"] div[class*="st-key-final_q_radio_"] div[role="radiogroup"],
        div[data-testid="stMainBlockContainer"] div[class*="st-key-init_q_radio_"] div[role="radiogroup"],
        div[data-testid="stMainBlockContainer"] div[class*="st-key-final_q_radio_"] div[role="radiogroup"],
        div[data-testid="stAppViewContainer"] div[class*="st-key-init_q_radio_"] div[role="radiogroup"],
        div[data-testid="stAppViewContainer"] div[class*="st-key-final_q_radio_"] div[role="radiogroup"],
        section[data-testid="stMain"] div[data-testid="stRadio"] div[role="radiogroup"],
        div.main div[data-testid="stRadio"] div[role="radiogroup"],
        div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"],
        div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) [data-testid="stRadioGroup"] {
            grid-template-columns: 1fr !important;
            gap: 1rem !important;
        }
    }

    /* Hide Default Radio Bullet Indicators */
    div[class*="st-key-init_q_radio_"] div[role="radiogroup"] label div:first-child,
    div[class*="st-key-final_q_radio_"] div[role="radiogroup"] label div:first-child,
    div[class*="st-key-init_q_radio_"] div[role="radiogroup"] label > div:first-child:not([data-testid="stMarkdownContainer"]):not(:has([data-testid="stMarkdownContainer"])),
    div[class*="st-key-final_q_radio_"] div[role="radiogroup"] label > div:first-child:not([data-testid="stMarkdownContainer"]):not(:has([data-testid="stMarkdownContainer"])),
    div[class*="st-key-init_q_radio_"] div[role="radiogroup"] label input[type="radio"],
    div[class*="st-key-final_q_radio_"] div[role="radiogroup"] label input[type="radio"],
    div[class*="st-key-init_q_radio_"] [data-testid="stRadioGroup"] label > div:first-child:not([data-testid="stMarkdownContainer"]):not(:has([data-testid="stMarkdownContainer"])),
    div[class*="st-key-final_q_radio_"] [data-testid="stRadioGroup"] label > div:first-child:not([data-testid="stMarkdownContainer"]):not(:has([data-testid="stMarkdownContainer"])),
    section[data-testid="stMain"] div[data-testid="stRadio"] div[role="radiogroup"] label > div:first-child:not([data-testid="stMarkdownContainer"]):not(:has([data-testid="stMarkdownContainer"])),
    div.main div[data-testid="stRadio"] div[role="radiogroup"] label > div:first-child:not([data-testid="stMarkdownContainer"]):not(:has([data-testid="stMarkdownContainer"])),
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"] label > div:first-child:not([data-testid="stMarkdownContainer"]):not(:has([data-testid="stMarkdownContainer"])),
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"] label input[type="radio"] {
        display: none !important;
        width: 0 !important;
        height: 0 !important;
        opacity: 0 !important;
        visibility: hidden !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    /* Option Boxes: Generously Sized, High Visibility, Equal Dimensions, Vertically & Horizontally Centered */
    div[class*="st-key-init_q_radio_"] div[role="radiogroup"] label,
    div[class*="st-key-final_q_radio_"] div[role="radiogroup"] label,
    div[class*="st-key-init_q_radio_"] [data-testid="stRadioGroup"] label,
    div[class*="st-key-final_q_radio_"] [data-testid="stRadioGroup"] label,
    section[data-testid="stMain"] div[data-testid="stRadio"] div[role="radiogroup"] label,
    div.main div[data-testid="stRadio"] div[role="radiogroup"] label,
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"] label {
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        min-height: 110px !important;
        height: 100% !important;
        width: 100% !important;
        box-sizing: border-box !important;
        padding: 1.5rem 2rem !important;
        margin: 0 !important;
        background: rgba(11, 15, 26, 0.94) !important;
        border: 2px solid rgba(0, 210, 255, 0.35) !important;
        border-radius: 16px !important;
        cursor: pointer !important;
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.45), inset 0 0 10px rgba(0, 210, 255, 0.04) !important;
        text-align: center !important;
    }

    div[class*="st-key-init_q_radio_"] div[role="radiogroup"] label div[data-testid="stMarkdownContainer"],
    div[class*="st-key-final_q_radio_"] div[role="radiogroup"] label div[data-testid="stMarkdownContainer"],
    div[class*="st-key-init_q_radio_"] [data-testid="stRadioGroup"] label div[data-testid="stMarkdownContainer"],
    div[class*="st-key-final_q_radio_"] [data-testid="stRadioGroup"] label div[data-testid="stMarkdownContainer"],
    section[data-testid="stMain"] div[data-testid="stRadio"] div[role="radiogroup"] label div[data-testid="stMarkdownContainer"],
    div.main div[data-testid="stRadio"] div[role="radiogroup"] label div[data-testid="stMarkdownContainer"],
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"] label div[data-testid="stMarkdownContainer"] {
        width: 100% !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
    }

    div[class*="st-key-init_q_radio_"] div[role="radiogroup"] label div[data-testid="stMarkdownContainer"] p,
    div[class*="st-key-final_q_radio_"] div[role="radiogroup"] label div[data-testid="stMarkdownContainer"] p,
    div[class*="st-key-init_q_radio_"] [data-testid="stRadioGroup"] label div[data-testid="stMarkdownContainer"] p,
    div[class*="st-key-final_q_radio_"] [data-testid="stRadioGroup"] label div[data-testid="stMarkdownContainer"] p,
    section[data-testid="stMain"] div[data-testid="stRadio"] div[role="radiogroup"] label div[data-testid="stMarkdownContainer"] p,
    div.main div[data-testid="stRadio"] div[role="radiogroup"] label div[data-testid="stMarkdownContainer"] p,
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"] label div[data-testid="stMarkdownContainer"] p {
        font-size: 1.15rem !important;
        font-weight: 600 !important;
        color: #E2E8F0 !important;
        margin: 0 !important;
        line-height: 1.6 !important;
        word-break: break-word !important;
        text-align: center !important;
    }

    /* Option Hover State */
    div[class*="st-key-init_q_radio_"] div[role="radiogroup"] label:hover,
    div[class*="st-key-final_q_radio_"] div[role="radiogroup"] label:hover,
    div[class*="st-key-init_q_radio_"] [data-testid="stRadioGroup"] label:hover,
    div[class*="st-key-final_q_radio_"] [data-testid="stRadioGroup"] label:hover,
    section[data-testid="stMain"] div[data-testid="stRadio"] div[role="radiogroup"] label:hover,
    div.main div[data-testid="stRadio"] div[role="radiogroup"] label:hover,
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"] label:hover {
        border-color: #00D2FF !important;
        background: rgba(16, 26, 48, 0.98) !important;
        box-shadow: 0 0 25px rgba(0, 210, 255, 0.6), inset 0 0 12px rgba(0, 210, 255, 0.18) !important;
        transform: translateY(-2px) !important;
    }

    div[class*="st-key-init_q_radio_"] div[role="radiogroup"] label:hover div[data-testid="stMarkdownContainer"] p,
    div[class*="st-key-final_q_radio_"] div[role="radiogroup"] label:hover div[data-testid="stMarkdownContainer"] p,
    div[class*="st-key-init_q_radio_"] [data-testid="stRadioGroup"] label:hover div[data-testid="stMarkdownContainer"] p,
    div[class*="st-key-final_q_radio_"] [data-testid="stRadioGroup"] label:hover div[data-testid="stMarkdownContainer"] p,
    section[data-testid="stMain"] div[data-testid="stRadio"] div[role="radiogroup"] label:hover div[data-testid="stMarkdownContainer"] p,
    div.main div[data-testid="stRadio"] div[role="radiogroup"] label:hover div[data-testid="stMarkdownContainer"] p,
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"] label:hover div[data-testid="stMarkdownContainer"] p {
        color: #FFFFFF !important;
    }

    /* Selected Option - Distinct Vibrant Neon Glow */
    div[class*="st-key-init_q_radio_"] div[role="radiogroup"] label:has(input:checked),
    div[class*="st-key-init_q_radio_"] div[role="radiogroup"] label[data-checked="true"],
    div[class*="st-key-final_q_radio_"] div[role="radiogroup"] label:has(input:checked),
    div[class*="st-key-final_q_radio_"] div[role="radiogroup"] label[data-checked="true"],
    div[class*="st-key-init_q_radio_"] [data-testid="stRadioGroup"] label:has(input:checked),
    div[class*="st-key-init_q_radio_"] [data-testid="stRadioGroup"] label[data-checked="true"],
    div[class*="st-key-final_q_radio_"] [data-testid="stRadioGroup"] label:has(input:checked),
    div[class*="st-key-final_q_radio_"] [data-testid="stRadioGroup"] label[data-checked="true"],
    section[data-testid="stMain"] div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked),
    div.main div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked),
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"] label:has(input:checked),
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"] label[data-checked="true"] {
        border: 2px solid #00D2FF !important;
        background: linear-gradient(135deg, rgba(0, 210, 255, 0.25) 0%, rgba(168, 85, 247, 0.3) 50%, rgba(236, 72, 153, 0.25) 100%) !important;
        box-shadow: 
            0 0 30px rgba(0, 210, 255, 0.8),
            0 0 50px rgba(168, 85, 247, 0.5),
            inset 0 0 18px rgba(0, 210, 255, 0.3) !important;
        transform: translateY(-2px) !important;
    }

    div[class*="st-key-init_q_radio_"] div[role="radiogroup"] label:has(input:checked) div[data-testid="stMarkdownContainer"] p,
    div[class*="st-key-init_q_radio_"] div[role="radiogroup"] label[data-checked="true"] div[data-testid="stMarkdownContainer"] p,
    div[class*="st-key-final_q_radio_"] div[role="radiogroup"] label:has(input:checked) div[data-testid="stMarkdownContainer"] p,
    div[class*="st-key-final_q_radio_"] div[role="radiogroup"] label[data-checked="true"] div[data-testid="stMarkdownContainer"] p,
    div[class*="st-key-init_q_radio_"] [data-testid="stRadioGroup"] label:has(input:checked) div[data-testid="stMarkdownContainer"] p,
    div[class*="st-key-init_q_radio_"] [data-testid="stRadioGroup"] label[data-checked="true"] div[data-testid="stMarkdownContainer"] p,
    div[class*="st-key-final_q_radio_"] [data-testid="stRadioGroup"] label:has(input:checked) div[data-testid="stMarkdownContainer"] p,
    div[class*="st-key-final_q_radio_"] [data-testid="stRadioGroup"] label[data-checked="true"] div[data-testid="stMarkdownContainer"] p,
    section[data-testid="stMain"] div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) div[data-testid="stMarkdownContainer"] p,
    div.main div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) div[data-testid="stMarkdownContainer"] p,
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"] label:has(input:checked) div[data-testid="stMarkdownContainer"] p,
    div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"] label[data-checked="true"] div[data-testid="stMarkdownContainer"] p {
        color: #FFFFFF !important;
        font-weight: 700 !important;
        text-shadow: 0 0 12px rgba(0, 210, 255, 0.6) !important;
    }

    @media (max-width: 768px) {
        .ts-neon-assessment-wrapper {
            padding: 1.15rem !important;
            border-radius: 14px !important;
        }
        .ts-neon-question-inner {
            padding: 1.35rem 1.25rem !important;
        }
        .ts-neon-question-text {
            font-size: 1.15rem !important;
        }
        div[class*="st-key-init_q_radio_"] div[role="radiogroup"] label,
        div[class*="st-key-final_q_radio_"] div[role="radiogroup"] label,
        div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"] label {
            min-height: 80px !important;
            padding: 1.1rem 1.4rem !important;
        }
        div[class*="st-key-init_q_radio_"] div[role="radiogroup"] label div[data-testid="stMarkdownContainer"] p,
        div[class*="st-key-final_q_radio_"] div[role="radiogroup"] label div[data-testid="stMarkdownContainer"] p,
        div[data-testid="stRadio"]:not(section[data-testid="stSidebar"] *) div[role="radiogroup"] label div[data-testid="stMarkdownContainer"] p {
            font-size: 1rem !important;
        }
    }

    /* Completion Popup Overlay & Card with Cyan, Blue, Purple Glowing Borders */
    .ts-neon-popup-overlay {
        display: flex;
        justify-content: center;
        align-items: center;
        padding: 1.5rem 0.5rem;
        margin: 1.5rem auto;
        max-width: 680px;
    }

    .ts-neon-popup-card {
        position: relative;
        border-radius: 20px;
        padding: 2.5px;
        background: linear-gradient(135deg, #00D2FF 0%, #3B82F6 35%, #A855F7 70%, #EC4899 100%);
        box-shadow: 
            0 0 35px rgba(0, 210, 255, 0.45),
            0 0 65px rgba(168, 85, 247, 0.3),
            0 0 95px rgba(236, 72, 153, 0.18),
            0 20px 45px rgba(0, 0, 0, 0.7);
        width: 100%;
        box-sizing: border-box;
    }

    .ts-neon-popup-inner {
        background: radial-gradient(circle at 85% 15%, rgba(0, 210, 255, 0.12), transparent 50%),
                    radial-gradient(circle at 15% 85%, rgba(168, 85, 247, 0.12), transparent 50%),
                    #090D18;
        border-radius: 18px;
        padding: 2.75rem 2.25rem 2.25rem 2.25rem;
        text-align: center;
        box-sizing: border-box;
    }

    .ts-neon-popup-icon-wrapper {
        width: 80px;
        height: 80px;
        margin: 0 auto 1.35rem auto;
        border-radius: 50%;
        background: radial-gradient(circle, rgba(0, 210, 255, 0.22) 0%, rgba(168, 85, 247, 0.15) 70%, transparent 100%);
        border: 2px solid rgba(0, 210, 255, 0.75);
        box-shadow: 0 0 25px rgba(0, 210, 255, 0.5), inset 0 0 20px rgba(168, 85, 247, 0.3);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 2.6rem;
    }

    .ts-neon-popup-heading {
        margin: 0 0 0.85rem 0;
        font-size: 2.3rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        background: linear-gradient(135deg, #FFFFFF 0%, #00D2FF 45%, #A855F7 80%, #EC4899 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        line-height: 1.2;
    }

    .ts-neon-popup-welcome {
        margin: 0 0 0.85rem 0;
        font-size: 1.3rem;
        font-weight: 600;
        color: #FFFFFF;
        letter-spacing: -0.01em;
        line-height: 1.35;
    }

    .ts-neon-popup-supporting {
        margin: 0 auto 1.5rem auto;
        font-size: 1.05rem;
        color: #CBD5E1;
        font-weight: 400;
        line-height: 1.55;
        max-width: 500px;
    }

    /* Assessment Center Result Card */
    .ts-neon-result-card {
        position: relative;
        border-radius: 20px;
        box-sizing: border-box;
        transition: transform 0.25s ease, box-shadow 0.25s ease;
    }

    .ts-neon-result-card:hover {
        transform: translateY(-2px);
    }
    </style>
    """


def render_assessment_page() -> None:
    """Renders the TalentSphere Assessment Center."""
    uid = st.session_state.get("user_id")
    if not uid:
        st.warning("Please sign in to access the Assessment Center.")
        return

    # Check if completion popup should be displayed immediately after submission
    if st.session_state.get("show_assessment_completion_popup", False):
        _render_completion_popup(uid)
        return

    status = services.core.get_user_assessment_status(uid)
    is_initial_pending = (status == "pending")

    # If initial assessment is pending, force the mandatory baseline assessment flow
    if is_initial_pending:
        _render_initial_assessment_flow(uid)
    else:
        _render_completed_assessment_center(uid)


def _render_initial_assessment_flow(uid: int) -> None:
    """Renders the mandatory Initial Assessment with futuristic neon design."""
    render_html(_get_assessment_neon_css())

    user = services.core.get_user_by_id(uid)
    user_name = user.get("name", "").strip() if user else ""

    # Check if user has started the assessment or has saved answers from previous session
    is_started = st.session_state.get("initial_assessment_started", False)
    if not is_started:
        saved_answers, saved_idx = services.core.get_assessment_progress(uid)
        if saved_answers:
            is_started = True
            st.session_state["initial_assessment_started"] = True
            st.session_state["initial_assessment_answers"] = saved_answers
            st.session_state["initial_assessment_idx"] = saved_idx

    if not is_started:
        _render_welcome_screen(uid, user_name)
    else:
        _render_question_runner(uid)


def _render_welcome_screen(uid: int, user_name: str) -> None:
    """Renders the redesigned compact futuristic Welcome Screen."""
    greeting = f"Welcome, {user_name}!" if user_name else "Welcome to TalentSphere!"

    render_html(f"""
    <div class="ts-neon-assessment-wrapper">
        <div class="ts-neon-welcome-card">
            <div class="ts-neon-welcome-inner">
                <div style="font-size: 0.78rem; font-weight: 800; color: #00D2FF; letter-spacing: 0.1em; text-transform: uppercase; margin-bottom: 0.4rem;">TALENTSPHERE PLATFORM</div>
                <h1 class="ts-neon-welcome-title">Initial Assessment</h1>
                <h3 class="ts-neon-welcome-greeting">{greeting}</h3>
                <p class="ts-neon-welcome-instruction">Complete 15 questions to assess your current performance.</p>
            </div>
        </div>
    </div>
    """)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("Start Assessment ➔", key="btn_start_initial_assessment", type="primary", use_container_width=True):
            st.session_state["initial_assessment_started"] = True
            st.session_state["initial_assessment_idx"] = 0
            if "initial_assessment_answers" not in st.session_state:
                st.session_state["initial_assessment_answers"] = {}
            st.rerun()


def _render_question_runner(uid: int) -> None:
    """Renders the 15-question interactive runner, displaying one question at a time."""
    questions = services.core.get_all_questions()[:15]
    if not questions or len(questions) < 15:
        st.error("The assessment requires 15 questions, but not enough were found. Please contact support.")
        return

    curr_idx = st.session_state.get("initial_assessment_idx", 0)
    curr_idx = max(0, min(curr_idx, len(questions) - 1))
    st.session_state["initial_assessment_idx"] = curr_idx

    q = questions[curr_idx]
    q_id = q["id"]

    answers: dict[int, str] = st.session_state.setdefault("initial_assessment_answers", {})
    pct = int(((curr_idx + 1) / len(questions)) * 100)

    render_html(f"""
    <div class="ts-neon-assessment-wrapper">
        <!-- Progress Header -->
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
            <div style="display: flex; align-items: center; gap: 0.75rem;">
                <span class="ts-neon-badge-pill">QUESTION {curr_idx + 1} OF {len(questions)}</span>
                <span class="ts-neon-cat-pill">{q['category']}</span>
            </div>
            <div style="font-size: 0.85rem; color: #00D2FF; font-weight: 700; letter-spacing: 0.04em;">
                {len(answers)} of {len(questions)} Completed
            </div>
        </div>

        <!-- Glowing Progress Bar -->
        <div class="ts-neon-progress-bar">
            <div class="ts-neon-progress-bar-fill" style="width: {pct}%;"></div>
        </div>

        <!-- Question Box with Prominent Glowing Border -->
        <div class="ts-neon-question-card">
            <div class="ts-neon-question-inner">
                <h3 class="ts-neon-question-text">{q['question_text']}</h3>
            </div>
        </div>
    </div>
    """)

    options = q.get("options", [])
    letters = ["A", "B", "C", "D"]
    curr_selected = answers.get(q_id)
    radio_index = options.index(curr_selected) if curr_selected in options else None

    def _format_option_choice(opt: str) -> str:
        s = str(opt).strip()
        if any(s.startswith(f"{l}.") for l in letters):
            return s
        idx = options.index(opt) if opt in options else 0
        prefix = letters[idx] if idx < len(letters) else "•"
        return f"{prefix}.   {opt}"

    def _on_radio_select() -> None:
        val = st.session_state.get(f"init_q_radio_{q_id}")
        if val:
            answers[q_id] = val
            st.session_state["initial_assessment_answers"] = answers
            services.core.save_assessment_progress(uid, answers, curr_idx)

    selected = st.radio(
        f"initial_assessment_radio_{q_id}",
        options=options,
        index=radio_index,
        key=f"init_q_radio_{q_id}",
        label_visibility="collapsed",
        format_func=_format_option_choice,
        on_change=_on_radio_select,
    )

    if selected:
        answers[q_id] = selected
        st.session_state["initial_assessment_answers"] = answers
        services.core.save_assessment_progress(uid, answers, curr_idx)

    render_html("""<div style="height: 0.4rem;"></div>""")

    # Navigation Controls
    col_prev, col_status, col_next = st.columns([1.2, 2.6, 1.2])

    with col_prev:
        is_first = (curr_idx == 0)
        if st.button("◀ Previous", key="btn_prev_question", disabled=is_first, use_container_width=True):
            st.session_state["initial_assessment_idx"] = curr_idx - 1
            services.core.save_assessment_progress(uid, answers, curr_idx - 1)
            st.rerun()

    with col_status:
        answered_state = "<span style='color: #10B981; font-weight: 700;'>✓ Answered</span>" if q_id in answers else "<span style='color: #F59E0B;'>Pending selection</span>"
        render_html(f"""
        <div style="text-align: center; padding-top: 0.45rem; font-size: 0.86rem; color: #94A3B8;">
            Question <b style="color: #00D2FF;">{curr_idx + 1}</b> of <b style="color: #00D2FF;">{len(questions)}</b> · {answered_state}
        </div>
        """)

    with col_next:
        if curr_idx < len(questions) - 1:
            if st.button("Next ▶", key="btn_next_question", type="primary", use_container_width=True):
                st.session_state["initial_assessment_idx"] = curr_idx + 1
                services.core.save_assessment_progress(uid, answers, curr_idx + 1)
                st.rerun()
        else:
            if st.button("Submit Assessment ➔", key="btn_submit_assessment_final", type="primary", use_container_width=True):
                if len(answers) < len(questions):
                    st.error(f"Please answer all 15 questions before submitting. You have completed {len(answers)} of {len(questions)}.")
                else:
                    try:
                        with st.spinner("Analyzing answers, evaluating skill gaps, and generating development goals..."):
                            result = services.core.submit_assessment(uid, answers, assessment_type="initial")
                            st.session_state["last_assessment_result"] = result
                            st.session_state["show_assessment_completion_popup"] = True
                            st.session_state["just_completed_assessment"] = True
                            st.session_state["initial_assessment_started"] = False
                            st.session_state.pop("initial_assessment_answers", None)
                            st.session_state.pop("initial_assessment_idx", None)
                            st.rerun()
                    except Exception as e:
                        st.error(f"Failed to submit assessment: {e}")

    # Question Review Navigator (15 Buttons with dynamic colors: Pink for Active, Green for Answered, Dark for Unanswered)
    render_html("""
    <div style="margin-top: 1.85rem; margin-bottom: 0.75rem; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem;">
        <div style="font-size: 0.76rem; font-weight: 800; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.1em;">
            QUESTION REVIEW NAVIGATOR
        </div>
        <div style="display: flex; gap: 0.85rem; align-items: center; font-size: 0.76rem; font-weight: 600;">
            <span style="display: inline-flex; align-items: center; gap: 0.35rem; color: #94A3B8;">
                <span style="display: inline-block; width: 10px; height: 10px; border-radius: 3px; background: #111827; border: 1px solid rgba(255,255,255,0.2);"></span> Not Attempted
            </span>
            <span style="display: inline-flex; align-items: center; gap: 0.35rem; color: #34D399;">
                <span style="display: inline-block; width: 10px; height: 10px; border-radius: 3px; background: #059669; box-shadow: 0 0 6px #10B981;"></span> Answered
            </span>
            <span style="display: inline-flex; align-items: center; gap: 0.35rem; color: #F472B6;">
                <span style="display: inline-block; width: 10px; height: 10px; border-radius: 3px; background: #EC4899; box-shadow: 0 0 6px #EC4899;"></span> Current
            </span>
        </div>
    </div>
    """)

    # Inject dynamic CSS rules for the 15 navigator buttons based on question state
    nav_css_rules = ["<style>"]
    for i in range(15):
        q_ref = questions[i]
        ref_id = q_ref["id"]
        # Determine status strictly from actual saved answer state
        is_ans = bool(answers.get(ref_id) or answers.get(str(ref_id)))
        is_active = (i == curr_idx)
        col_idx = i + 1

        if is_active:
            # Priority 1: Current question -> Bright pink background with clearly visible white text
            nav_css_rules.append(f"""
            div.st-key-btn_review_q_{i} button,
            div[class*="st-key-btn_review_q_{i}"] button,
            div[data-testid="stHorizontalBlock"]:has(> div[data-testid="column"]:nth-child(15)) > div[data-testid="column"]:nth-child({col_idx}) button {{
                background: #EC4899 !important;
                background-color: #EC4899 !important;
                border: 2px solid #F472B6 !important;
                box-shadow: 0 0 16px rgba(236, 72, 153, 0.8), inset 0 0 8px rgba(255, 255, 255, 0.25) !important;
                border-radius: 10px !important;
                height: 44px !important;
                min-height: 44px !important;
                width: 100% !important;
                padding: 0 !important;
                transform: scale(1.06) !important;
                transition: all 0.2s ease !important;
            }}
            div.st-key-btn_review_q_{i} button p,
            div.st-key-btn_review_q_{i} button span,
            div.st-key-btn_review_q_{i} button div,
            div[class*="st-key-btn_review_q_{i}"] button p,
            div[class*="st-key-btn_review_q_{i}"] button span,
            div[data-testid="stHorizontalBlock"]:has(> div[data-testid="column"]:nth-child(15)) > div[data-testid="column"]:nth-child({col_idx}) button p {{
                color: #FFFFFF !important;
                font-weight: 800 !important;
                font-size: 1.05rem !important;
                text-shadow: 0 1px 3px rgba(0, 0, 0, 0.4) !important;
            }}
            div.st-key-btn_review_q_{i} button:hover,
            div[class*="st-key-btn_review_q_{i}"] button:hover {{
                background: #DB2777 !important;
                background-color: #DB2777 !important;
                border-color: #F472B6 !important;
            }}
            div.st-key-btn_review_q_{i} button:hover p,
            div[class*="st-key-btn_review_q_{i}"] button:hover p {{
                color: #FFFFFF !important;
            }}
            """)
        elif is_ans:
            # Priority 2: Answered / Completed -> Green background with clearly visible white text
            nav_css_rules.append(f"""
            div.st-key-btn_review_q_{i} button,
            div[class*="st-key-btn_review_q_{i}"] button,
            div[data-testid="stHorizontalBlock"]:has(> div[data-testid="column"]:nth-child(15)) > div[data-testid="column"]:nth-child({col_idx}) button {{
                background: #059669 !important;
                background-color: #059669 !important;
                border: 1.5px solid #10B981 !important;
                box-shadow: 0 0 12px rgba(16, 185, 129, 0.6) !important;
                border-radius: 10px !important;
                height: 44px !important;
                min-height: 44px !important;
                width: 100% !important;
                padding: 0 !important;
                transition: all 0.2s ease !important;
            }}
            div.st-key-btn_review_q_{i} button p,
            div.st-key-btn_review_q_{i} button span,
            div.st-key-btn_review_q_{i} button div,
            div[class*="st-key-btn_review_q_{i}"] button p,
            div[class*="st-key-btn_review_q_{i}"] button span,
            div[data-testid="stHorizontalBlock"]:has(> div[data-testid="column"]:nth-child(15)) > div[data-testid="column"]:nth-child({col_idx}) button p {{
                color: #FFFFFF !important;
                font-weight: 700 !important;
                font-size: 1rem !important;
                text-shadow: 0 1px 3px rgba(0, 0, 0, 0.4) !important;
            }}
            div.st-key-btn_review_q_{i} button:hover,
            div[class*="st-key-btn_review_q_{i}"] button:hover {{
                background: #047857 !important;
                background-color: #047857 !important;
                border-color: #34D399 !important;
            }}
            div.st-key-btn_review_q_{i} button:hover p,
            div[class*="st-key-btn_review_q_{i}"] button:hover p {{
                color: #FFFFFF !important;
            }}
            """)
        else:
            # Priority 3: Not attempted -> Default dark background
            nav_css_rules.append(f"""
            div.st-key-btn_review_q_{i} button,
            div[class*="st-key-btn_review_q_{i}"] button,
            div[data-testid="stHorizontalBlock"]:has(> div[data-testid="column"]:nth-child(15)) > div[data-testid="column"]:nth-child({col_idx}) button {{
                background: #111827 !important;
                background-color: #111827 !important;
                border: 1.2px solid rgba(255, 255, 255, 0.18) !important;
                box-shadow: none !important;
                border-radius: 10px !important;
                height: 44px !important;
                min-height: 44px !important;
                width: 100% !important;
                padding: 0 !important;
                transition: all 0.2s ease !important;
            }}
            div.st-key-btn_review_q_{i} button p,
            div.st-key-btn_review_q_{i} button span,
            div.st-key-btn_review_q_{i} button div,
            div[class*="st-key-btn_review_q_{i}"] button p,
            div[class*="st-key-btn_review_q_{i}"] button span,
            div[data-testid="stHorizontalBlock"]:has(> div[data-testid="column"]:nth-child(15)) > div[data-testid="column"]:nth-child({col_idx}) button p {{
                color: #94A3B8 !important;
                font-weight: 600 !important;
                font-size: 1rem !important;
            }}
            div.st-key-btn_review_q_{i} button:hover,
            div[class*="st-key-btn_review_q_{i}"] button:hover {{
                background: #1F2937 !important;
                background-color: #1F2937 !important;
                border-color: rgba(255, 255, 255, 0.3) !important;
            }}
            div.st-key-btn_review_q_{i} button:hover p,
            div[class*="st-key-btn_review_q_{i}"] button:hover p {{
                color: #E2E8F0 !important;
            }}
            """)
    nav_css_rules.append("</style>")
    render_html("".join(nav_css_rules))

    strip_cols = st.columns(15)
    for i in range(15):
        with strip_cols[i]:
            # strictly question numbers without tick marks
            if st.button(f"{i+1}", key=f"btn_review_q_{i}", use_container_width=True):
                st.session_state["initial_assessment_idx"] = i
                services.core.save_assessment_progress(uid, answers, i)
                st.rerun()

    # If all 15 questions are answered, show ready-to-submit banner and button
    if len(answers) == len(questions) and curr_idx < len(questions) - 1:
        render_html("""
        <div style="margin-top: 1.25rem; padding: 0.85rem 1.25rem; background: rgba(16, 185, 129, 0.12); border: 1.5px solid rgba(16, 185, 129, 0.4); border-radius: 12px; display: flex; justify-content: space-between; align-items: center;">
            <div style="color: #10B981; font-weight: 700; font-size: 0.92rem;">
                ✓ All 15 questions completed! You can review any question above or submit now.
            </div>
        </div>
        """)
        if st.button("Submit Assessment Now ➔", key="btn_shortcut_submit_assessment", type="primary", use_container_width=True):
            try:
                with st.spinner("Analyzing answers, evaluating skill gaps, and generating development goals..."):
                    result = services.core.submit_assessment(uid, answers, assessment_type="initial")
                    st.session_state["last_assessment_result"] = result
                    st.session_state["show_assessment_completion_popup"] = True
                    st.session_state["just_completed_assessment"] = True
                    st.session_state["initial_assessment_started"] = False
                    st.session_state.pop("initial_assessment_answers", None)
                    st.session_state.pop("initial_assessment_idx", None)
                    st.rerun()
            except Exception as e:
                st.error(f"Failed to submit assessment: {e}")


def _render_completion_popup(uid: int) -> None:
    """Renders a welcoming, congratulatory completion popup immediately after submitting the initial assessment."""
    render_html(_get_assessment_neon_css())

    user = services.core.get_user_by_id(uid)
    user_name = user.get("name", "").strip() if user else ""
    if not user_name:
        user_name = "Employee"

    if not st.session_state.get("_balloons_triggered_for_assessment"):
        st.balloons()
        st.session_state["_balloons_triggered_for_assessment"] = True

    render_html(f"""
    <div class="ts-neon-assessment-wrapper" style="margin-top: 1.5rem; margin-bottom: 1.5rem;">
        <div class="ts-neon-popup-card">
            <div class="ts-neon-popup-inner">
                <div class="ts-neon-popup-icon-wrapper">
                    <span>🎉</span>
                </div>
                <h1 class="ts-neon-popup-heading">🎉 Assessment Completed!</h1>
                <h3 class="ts-neon-popup-welcome">Thank you for attending the assessment, {user_name}!</h3>
                <p class="ts-neon-popup-supporting">
                    Your assessment has been successfully submitted. Your performance results are ready.
                </p>
            </div>
        </div>
    </div>
    """)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("Continue to Dashboard ➔", key="btn_continue_to_assessment_center", type="primary", use_container_width=True):
            st.session_state["show_assessment_completion_popup"] = False
            st.session_state["just_completed_assessment"] = False
            st.session_state["_balloons_triggered_for_assessment"] = False
            st.session_state["current_page"] = "Dashboard"
            st.rerun()


def _render_completed_assessment_center(uid: int) -> None:
    """Renders the simplified Assessment Center presenting the employee's assessment results."""
    render_html(_get_assessment_neon_css())

    # 1. Retrieve actual submitted assessment score from database
    att = services.core.get_user_latest_assessment(uid)

    if att:
        total_score = att.get("total_score", 0)
        max_score = att.get("max_score", 15)
        raw_pct = att.get("percentage")
        if raw_pct is not None:
            pct = float(raw_pct)
        else:
            pct = round((total_score / max(1, max_score)) * 100, 1)
        level = att.get("performance_level") or services.core.get_user_current_level(uid) or "Beginner"
    else:
        # Fallback to user profile level if no attempt row
        level = services.core.get_user_current_level(uid) or "Beginner"
        total_score = 0
        max_score = 15
        pct = 0.0

    # Ensure level is strictly Beginner, Intermediate, or Expert
    if level not in ("Beginner", "Intermediate", "Expert"):
        if pct >= 85.0:
            level = "Expert"
        elif pct >= 60.0:
            level = "Intermediate"
        else:
            level = "Beginner"

    # Percentage string display (e.g. 80% or 73.3%)
    pct_str = f"{int(pct)}%" if pct == int(pct) else f"{pct:.1f}%"
    score_display = f"{total_score}/{max_score} – {pct_str}"

    # Performance messages per user requirements
    performance_messages = {
        "Beginner": "You have a foundation to build on. Keep improving your skills!",
        "Intermediate": "Good progress! Continue developing your competencies.",
        "Expert": "Excellent performance! You have demonstrated strong competency.",
    }
    perf_msg = performance_messages.get(level, "Good progress! Continue developing your competencies.")

    # Level specific styling tokens
    level_theme = {
        "Beginner": {
            "color": "#F59E0B",
            "bg": "rgba(245, 158, 11, 0.12)",
            "border": "#F59E0B",
            "glow": "rgba(245, 158, 11, 0.45)",
            "icon": "🌱",
        },
        "Intermediate": {
            "color": "#00D2FF",
            "bg": "rgba(0, 210, 255, 0.12)",
            "border": "#00D2FF",
            "glow": "rgba(0, 210, 255, 0.45)",
            "icon": "⚡",
        },
        "Expert": {
            "color": "#10B981",
            "bg": "rgba(16, 185, 129, 0.12)",
            "border": "#10B981",
            "glow": "rgba(16, 185, 129, 0.45)",
            "icon": "🏆",
        },
    }
    lvl_cfg = level_theme[level]

    # Clean minimal header: NO tagline, NO "TalentSphere – Assessment...", NO lengthy explanations
    render_html("""
    <div style="margin-bottom: 1.5rem;">
        <h2 style="font-size: 1.85rem; font-weight: 800; color: #FFFFFF; margin: 0 0 0.25rem 0; letter-spacing: -0.02em;">Assessment Center</h2>
    </div>
    """)

    # Clean, prominent result container matching dark/neon design
    render_html(f"""
    <div class="ts-neon-assessment-wrapper" style="max-width: 780px; margin: 0 auto 1.5rem auto;">
        <div class="ts-neon-result-card" style="border: 2px solid {lvl_cfg['border']}; box-shadow: 0 0 32px {lvl_cfg['glow']}, 0 10px 30px rgba(0, 0, 0, 0.6); border-radius: 18px;">
            <div style="background: radial-gradient(circle at 85% 15%, {lvl_cfg['bg']}, transparent 55%), #090D18; border-radius: 16px; padding: 2.75rem 2rem; box-sizing: border-box; text-align: center;">
                
                <!-- 1. Assessment Score -->
                <div style="font-size: 0.8rem; font-weight: 800; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 0.5rem;">
                    ASSESSMENT SCORE
                </div>
                <div style="font-size: 3.5rem; font-weight: 900; color: #FFFFFF; line-height: 1.1; margin-bottom: 0.5rem; letter-spacing: -0.02em;">
                    {total_score} <span style="font-size: 1.8rem; color: #64748B; font-weight: 700;">/ {max_score}</span>
                </div>
                <div style="display: inline-block; background: rgba(0, 210, 255, 0.1); border: 1.5px solid rgba(0, 210, 255, 0.35); border-radius: 20px; padding: 0.4rem 1.35rem; font-size: 1.15rem; font-weight: 800; color: #00D2FF; margin-bottom: 1.85rem; box-shadow: 0 0 16px rgba(0, 210, 255, 0.25);">
                    {score_display}
                </div>

                <!-- 2. Performance Classification -->
                <div style="margin-bottom: 1.75rem;">
                    <div style="font-size: 0.8rem; font-weight: 800; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 0.65rem;">
                        PERFORMANCE CLASSIFICATION
                    </div>
                    <div style="display: inline-flex; align-items: center; gap: 0.6rem; background: {lvl_cfg['bg']}; border: 2px solid {lvl_cfg['border']}; border-radius: 9999px; padding: 0.65rem 2rem; font-size: 1.35rem; font-weight: 800; color: {lvl_cfg['color']}; box-shadow: 0 0 25px {lvl_cfg['glow']};">
                        <span>{lvl_cfg['icon']}</span>
                        <span>{level}</span>
                    </div>
                </div>

                <!-- 3. Simple Performance Message -->
                <div style="max-width: 580px; margin: 0 auto; background: rgba(255, 255, 255, 0.03); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 12px; padding: 1.15rem 1.5rem;">
                    <p style="font-size: 1.05rem; color: #E2E8F0; font-weight: 500; margin: 0; line-height: 1.55;">
                        "{perf_msg}"
                    </p>
                </div>

            </div>
        </div>
    </div>
    """)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Proceed to Target Role Selection ➔", key="btn_goto_target_role_from_assessment_center", type="primary", use_container_width=True):
            st.session_state["current_page"] = "Target Role Selection"
            st.rerun()
    with col2:
        if st.button("Go to Development Dashboard ➔", key="btn_goto_dashboard_from_assessment_center", type="secondary", use_container_width=True):
            st.session_state["current_page"] = "Dashboard"
            st.rerun()

    # Optional: past assessment history collapsible for employees with multiple attempts
    history = services.core.get_user_assessment_history(uid)
    if len(history) > 1:
        with st.expander("Past Assessment Attempts History", expanded=False):
            for att_item in reversed(history):
                att_type = att_item.get("assessment_type", "initial").capitalize()
                att_score = att_item.get("total_score", 0)
                att_max = att_item.get("max_score", 15)
                att_pct = att_item.get("percentage", 0.0)
                att_lvl = att_item.get("performance_level", "Beginner")
                att_date = att_item.get("completed_at", "")[:10]
                render_html(f"""
                <div style="padding: 0.6rem 0.8rem; margin-bottom: 0.4rem; background: #161A29; border-radius: 8px; display: flex; justify-content: space-between; align-items: center; font-size: 0.85rem; color: #CBD5E1;">
                    <div><b>{att_type} Assessment</b> · {att_score}/{att_max} ({att_pct}%)</div>
                    <div><span style="color: #00D2FF; font-weight: 700;">{att_lvl}</span> · <span style="color: #64748B;">{att_date}</span></div>
                </div>
                """)


# =============================================================================
# FINAL ASSESSMENT — Role-Specific Competency Evaluation
# =============================================================================

def render_final_assessment_page() -> None:
    """Entry point for the Final Assessment Center.

    Shows final assessment results if the user has already completed it,
    or runs the final assessment flow if they haven't.
    """
    uid = st.session_state.get("user_id")
    if not uid:
        st.warning("Please sign in to access the Final Assessment.")
        return

    # Check for final assessment completion popup
    if st.session_state.get("show_final_assessment_popup", False):
        _render_final_completion_popup(uid)
        return

    if services.core.has_completed_final_assessment(uid):
        _render_final_assessment_results(uid)
    else:
        _render_final_assessment_flow(uid)


def _render_final_assessment_flow(uid: int) -> None:
    """Runs the multi-step Final Assessment: welcome → questions → submit."""
    render_html(_get_assessment_neon_css())

    target_info = services.core.get_target_role(uid) or {}
    target_role = target_info.get("target_role", "")
    if not target_role:
        render_html("""
        <div style="background: #161A29; border: 1.5px solid rgba(245, 158, 11, 0.4); border-radius: 14px; padding: 1.5rem 1.75rem; margin: 2rem auto; max-width: 680px; text-align: center;">
            <div style="font-size: 1.5rem; font-weight: 800; color: #F59E0B; margin-bottom: 0.5rem;">⚠️ Target Role Required</div>
            <div style="font-size: 0.95rem; color: #CBD5E1;">Please select your target role before taking the Final Assessment. The assessment is generated specifically for your chosen career path.</div>
        </div>
        """)
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("Set Target Role ➔", key="btn_fa_set_target_role", type="primary", use_container_width=True):
                st.session_state["current_page"] = "Target Role Selection"
                st.rerun()
        return

    required_skills = services.core.get_role_required_skills(target_role, target_info.get("target_department", "IT"))
    saved_goals_str = target_info.get("improvement_goals", "") or ""
    improvement_goals = [g.strip() for g in saved_goals_str.split(",") if g.strip()]

    # Try to restore saved progress
    is_started = st.session_state.get("final_assessment_started", False)
    if not is_started:
        saved_answers, saved_idx, saved_questions = services.core.get_final_assessment_progress(uid)
        if saved_answers and saved_questions:
            is_started = True
            st.session_state["final_assessment_started"] = True
            st.session_state["final_assessment_answers"] = saved_answers
            st.session_state["final_assessment_idx"] = saved_idx
            st.session_state["final_assessment_questions"] = saved_questions

    if not is_started:
        _render_final_welcome_screen(uid, target_role, required_skills, improvement_goals)
    else:
        _render_final_question_runner(uid, target_role, required_skills, improvement_goals)


def _render_final_welcome_screen(uid: int, target_role: str, required_skills: list, improvement_goals: list) -> None:
    """Shows the welcome card for the Final Assessment."""
    user = services.core.get_user_by_id(uid) or {}
    user_name = user.get("name", "").strip() or "Employee"
    curr_level = services.core.get_user_current_level(uid) or "Intermediate"

    skill_badges = "".join([
        f"<span style='background: rgba(0,210,255,0.12); color: #00D2FF; border: 1px solid rgba(0,210,255,0.3); border-radius: 6px; padding: 0.2rem 0.6rem; font-size: 0.8rem; font-weight: 700; margin: 0.15rem;'>⚡ {s}</span>"
        for s in required_skills[:8]
    ])
    goal_badges = "".join([
        f"<span style='background: rgba(168,85,247,0.12); color: #C084FC; border: 1px solid rgba(168,85,247,0.3); border-radius: 6px; padding: 0.2rem 0.6rem; font-size: 0.8rem; font-weight: 700; margin: 0.15rem;'>🎯 {g}</span>"
        for g in improvement_goals[:5]
    ])

    render_html(f"""
    <div class="ts-neon-assessment-wrapper">
        <div class="ts-neon-welcome-card">
            <div class="ts-neon-welcome-inner">
                <div style="font-size: 0.78rem; font-weight: 800; color: #A855F7; letter-spacing: 0.1em; text-transform: uppercase; margin-bottom: 0.4rem;">FINAL ROLE COMPETENCY EVALUATION</div>
                <h1 class="ts-neon-welcome-title">Final Assessment</h1>
                <h3 class="ts-neon-welcome-greeting">Welcome, {user_name}!</h3>
                <p class="ts-neon-welcome-instruction">
                    This assessment is tailored to your target role: <strong style="color:#00D2FF;">{target_role}</strong><br>
                    Complete 15 questions to evaluate your role-specific competencies.<br>
                    Your Initial Baseline: <strong style="color:#10B981;">{curr_level}</strong>
                </p>
            </div>
        </div>
    </div>
    """)

    render_html(f"""
    <div style="background: #161A29; border: 1px solid rgba(0,210,255,0.2); border-radius: 12px; padding: 1.15rem 1.35rem; margin-bottom: 1rem; max-width: 780px; margin-left: auto; margin-right: auto;">
        <div style="font-size: 0.85rem; font-weight: 700; color: #00D2FF; text-transform: uppercase; margin-bottom: 0.5rem;">Skills Covered in This Assessment</div>
        <div style="display: flex; flex-wrap: wrap; gap: 0.3rem;">{skill_badges}</div>
    </div>
    """)

    if goal_badges:
        render_html(f"""
        <div style="background: #161A29; border: 1px solid rgba(168,85,247,0.2); border-radius: 12px; padding: 1.15rem 1.35rem; margin-bottom: 1.25rem; max-width: 780px; margin-left: auto; margin-right: auto;">
            <div style="font-size: 0.85rem; font-weight: 700; color: #A855F7; text-transform: uppercase; margin-bottom: 0.5rem;">Your Improvement Goals</div>
            <div style="display: flex; flex-wrap: wrap; gap: 0.3rem;">{goal_badges}</div>
        </div>
        """)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("Start Final Assessment ➔", key="btn_start_final_assessment", type="primary", use_container_width=True):
            # Generate questions from role skills and goals
            questions = services.core.get_role_required_skills(
                target_role,
                services.core.get_target_role(uid).get("target_department", "IT") if services.core.get_target_role(uid) else "IT"
            )
            # Build question bank
            q_bank = services.core._get_final_assessment_questions_for_role(
                target_role, required_skills, improvement_goals, num_questions=15
            )
            st.session_state["final_assessment_started"] = True
            st.session_state["final_assessment_idx"] = 0
            st.session_state["final_assessment_answers"] = {}
            st.session_state["final_assessment_questions"] = q_bank
            # Persist to DB so page refreshes don't lose context
            services.core.save_final_assessment_progress(uid, {}, 0, __import__("json").dumps(q_bank))
            st.rerun()


def _render_final_question_runner(uid: int, target_role: str, required_skills: list, improvement_goals: list) -> None:
    """Renders the Final Assessment question runner with Previous/Next/Submit navigation."""
    import json as _json
    questions = st.session_state.get("final_assessment_questions", [])
    if not questions:
        saved_answers, saved_idx, saved_questions = services.core.get_final_assessment_progress(uid)
        questions = saved_questions
        if not questions:
            st.error("Assessment questions could not be loaded. Please restart the Final Assessment.")
            if st.button("Restart Final Assessment", key="btn_fa_restart"):
                st.session_state.pop("final_assessment_started", None)
                st.rerun()
            return
        st.session_state["final_assessment_questions"] = questions

    num_q = len(questions)
    curr_idx = st.session_state.get("final_assessment_idx", 0)
    curr_idx = max(0, min(curr_idx, num_q - 1))
    st.session_state["final_assessment_idx"] = curr_idx

    q = questions[curr_idx]
    q_id = q["id"]
    answers: dict[int, str] = st.session_state.setdefault("final_assessment_answers", {})
    pct = int(((curr_idx + 1) / num_q) * 100)

    render_html(f"""
    <div class="ts-neon-assessment-wrapper">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem; flex-wrap: wrap; gap: 0.6rem;">
            <div style="display: flex; align-items: center; gap: 0.75rem; flex-wrap: wrap;">
                <span class="ts-neon-badge-pill">QUESTION {curr_idx + 1} OF {num_q}</span>
                <span class="ts-neon-cat-pill">{q.get('skill', q.get('category', 'Role Skill'))}</span>
                <span class="ts-neon-final-pill">FINAL ASSESSMENT</span>
            </div>
            <div style="font-size: 0.88rem; color: #C084FC; font-weight: 700; letter-spacing: 0.04em;">
                {len(answers)} of {num_q} Completed
            </div>
        </div>
        <div class="ts-neon-progress-bar">
            <div class="ts-neon-progress-bar-fill" style="width: {pct}%;"></div>
        </div>
        <div class="ts-neon-question-card">
            <div class="ts-neon-question-inner">
                <h3 class="ts-neon-question-text">{q['question_text']}</h3>
            </div>
        </div>
    </div>
    """)

    options = q.get("options", [])
    if not options:
        try:
            options = _json.loads(q.get("options_json", "[]"))
        except Exception:
            options = []

    letters = ["A", "B", "C", "D"]
    curr_selected = answers.get(q_id)
    radio_index = options.index(curr_selected) if curr_selected in options else None

    def _fmt(opt: str) -> str:
        idx = options.index(opt) if opt in options else 0
        prefix = letters[idx] if idx < len(letters) else "•"
        return f"{prefix}.   {opt}"

    def _on_final_radio() -> None:
        val = st.session_state.get(f"final_q_radio_{q_id}")
        if val:
            answers[q_id] = val
            st.session_state["final_assessment_answers"] = answers
            services.core.save_final_assessment_progress(
                uid, answers, curr_idx, _json.dumps(questions)
            )

    st.radio(
        f"final_assessment_radio_{q_id}",
        options=options,
        index=radio_index,
        key=f"final_q_radio_{q_id}",
        label_visibility="collapsed",
        format_func=_fmt,
        on_change=_on_final_radio,
    )

    if curr_selected:
        answers[q_id] = curr_selected
        st.session_state["final_assessment_answers"] = answers
        services.core.save_final_assessment_progress(uid, answers, curr_idx, _json.dumps(questions))

    render_html("""<div style="height: 0.4rem;"></div>""")

    col_prev, col_status, col_next = st.columns([1.2, 2.6, 1.2])
    with col_prev:
        if st.button("◀ Previous", key="btn_fa_prev", disabled=(curr_idx == 0), use_container_width=True):
            st.session_state["final_assessment_idx"] = curr_idx - 1
            services.core.save_final_assessment_progress(uid, answers, curr_idx - 1, _json.dumps(questions))
            st.rerun()

    with col_status:
        answered_state = "<span style='color: #10B981; font-weight: 700;'>✓ Answered</span>" if q_id in answers else "<span style='color: #F59E0B;'>Pending</span>"
        render_html(f"""
        <div style="text-align: center; padding-top: 0.45rem; font-size: 0.86rem; color: #94A3B8;">
            Question <b style="color: #A855F7;">{curr_idx + 1}</b> of <b style="color: #A855F7;">{num_q}</b> · {answered_state}
        </div>
        """)

    with col_next:
        if curr_idx < num_q - 1:
            if st.button("Next ▶", key="btn_fa_next", type="primary", use_container_width=True):
                st.session_state["final_assessment_idx"] = curr_idx + 1
                services.core.save_final_assessment_progress(uid, answers, curr_idx + 1, _json.dumps(questions))
                st.rerun()
        else:
            if st.button("Submit Final Assessment ➔", key="btn_fa_submit", type="primary", use_container_width=True):
                if len(answers) < num_q:
                    st.error(f"Please answer all {num_q} questions before submitting. Answered: {len(answers)} of {num_q}.")
                else:
                    try:
                        with st.spinner("Grading answers, analysing role-specific competency gaps, generating personalised goals..."):
                            result = services.core.submit_final_assessment(
                                uid, answers, questions, target_role, required_skills, improvement_goals
                            )
                            st.session_state["last_final_assessment_result"] = result
                            st.session_state["show_final_assessment_popup"] = True
                            st.session_state["final_assessment_started"] = False
                            st.session_state.pop("final_assessment_answers", None)
                            st.session_state.pop("final_assessment_idx", None)
                            st.session_state.pop("final_assessment_questions", None)
                            st.rerun()
                    except Exception as e:
                        st.error(f"Failed to submit Final Assessment: {e}")

    # Question Review Navigator (15 Buttons with dynamic colors: Pink for Active, Green for Answered, Dark for Unanswered)
    render_html("""
    <div style="margin-top: 1.85rem; margin-bottom: 0.75rem; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem;">
        <div style="font-size: 0.76rem; font-weight: 800; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.1em;">
            FINAL QUESTION REVIEW NAVIGATOR
        </div>
        <div style="display: flex; gap: 0.85rem; align-items: center; font-size: 0.76rem; font-weight: 600;">
            <span style="display: inline-flex; align-items: center; gap: 0.35rem; color: #94A3B8;">
                <span style="display: inline-block; width: 10px; height: 10px; border-radius: 3px; background: #111827; border: 1px solid rgba(255,255,255,0.2);"></span> Not Attempted
            </span>
            <span style="display: inline-flex; align-items: center; gap: 0.35rem; color: #34D399;">
                <span style="display: inline-block; width: 10px; height: 10px; border-radius: 3px; background: #059669; box-shadow: 0 0 6px #10B981;"></span> Answered
            </span>
            <span style="display: inline-flex; align-items: center; gap: 0.35rem; color: #F472B6;">
                <span style="display: inline-block; width: 10px; height: 10px; border-radius: 3px; background: #EC4899; box-shadow: 0 0 6px #EC4899;"></span> Current
            </span>
        </div>
    </div>
    """)

    # Inject dynamic CSS rules for the Final Assessment navigator buttons based on question state
    fa_nav_css = ["<style>"]
    for i in range(num_q):
        nq_ref = questions[i]
        ref_id = nq_ref["id"]
        is_ans = bool(answers.get(ref_id) or answers.get(str(ref_id)))
        is_active = (i == curr_idx)
        col_idx = i + 1

        if is_active:
            fa_nav_css.append(f"""
            div.st-key-btn_fa_nav_{i} button,
            div[class*="st-key-btn_fa_nav_{i}"] button,
            div[data-testid="stHorizontalBlock"]:has(> div[data-testid="column"]:nth-child({num_q})) > div[data-testid="column"]:nth-child({col_idx}) button {{
                background: #EC4899 !important;
                background-color: #EC4899 !important;
                border: 2px solid #F472B6 !important;
                box-shadow: 0 0 16px rgba(236, 72, 153, 0.8), inset 0 0 8px rgba(255, 255, 255, 0.25) !important;
                border-radius: 10px !important;
                height: 44px !important;
                min-height: 44px !important;
                width: 100% !important;
                padding: 0 !important;
                transform: scale(1.06) !important;
                transition: all 0.2s ease !important;
            }}
            div.st-key-btn_fa_nav_{i} button p,
            div.st-key-btn_fa_nav_{i} button span,
            div[class*="st-key-btn_fa_nav_{i}"] button p,
            div[data-testid="stHorizontalBlock"]:has(> div[data-testid="column"]:nth-child({num_q})) > div[data-testid="column"]:nth-child({col_idx}) button p {{
                color: #FFFFFF !important;
                font-weight: 800 !important;
                font-size: 0.95rem !important;
            }}
            """)
        elif is_ans:
            fa_nav_css.append(f"""
            div.st-key-btn_fa_nav_{i} button,
            div[class*="st-key-btn_fa_nav_{i}"] button,
            div[data-testid="stHorizontalBlock"]:has(> div[data-testid="column"]:nth-child({num_q})) > div[data-testid="column"]:nth-child({col_idx}) button {{
                background: #059669 !important;
                background-color: #059669 !important;
                border: 1.5px solid #10B981 !important;
                box-shadow: 0 0 10px rgba(16, 185, 129, 0.5) !important;
                border-radius: 10px !important;
                height: 44px !important;
                min-height: 44px !important;
                width: 100% !important;
                padding: 0 !important;
                transition: all 0.2s ease !important;
            }}
            div.st-key-btn_fa_nav_{i} button p,
            div.st-key-btn_fa_nav_{i} button span,
            div[class*="st-key-btn_fa_nav_{i}"] button p,
            div[data-testid="stHorizontalBlock"]:has(> div[data-testid="column"]:nth-child({num_q})) > div[data-testid="column"]:nth-child({col_idx}) button p {{
                color: #FFFFFF !important;
                font-weight: 700 !important;
                font-size: 0.95rem !important;
            }}
            div.st-key-btn_fa_nav_{i} button:hover,
            div[class*="st-key-btn_fa_nav_{i}"] button:hover {{
                border-color: #34D399 !important;
                box-shadow: 0 0 16px rgba(16, 185, 129, 0.8) !important;
                transform: translateY(-1px) !important;
            }}
            """)
        else:
            fa_nav_css.append(f"""
            div.st-key-btn_fa_nav_{i} button,
            div[class*="st-key-btn_fa_nav_{i}"] button,
            div[data-testid="stHorizontalBlock"]:has(> div[data-testid="column"]:nth-child({num_q})) > div[data-testid="column"]:nth-child({col_idx}) button {{
                background: #111827 !important;
                background-color: #111827 !important;
                border: 1px solid rgba(255, 255, 255, 0.12) !important;
                border-radius: 10px !important;
                height: 44px !important;
                min-height: 44px !important;
                width: 100% !important;
                padding: 0 !important;
                transition: all 0.2s ease !important;
            }}
            div.st-key-btn_fa_nav_{i} button p,
            div.st-key-btn_fa_nav_{i} button span,
            div[class*="st-key-btn_fa_nav_{i}"] button p,
            div[data-testid="stHorizontalBlock"]:has(> div[data-testid="column"]:nth-child({num_q})) > div[data-testid="column"]:nth-child({col_idx}) button p {{
                color: #94A3B8 !important;
                font-weight: 600 !important;
                font-size: 0.95rem !important;
            }}
            div.st-key-btn_fa_nav_{i} button:hover,
            div[class*="st-key-btn_fa_nav_{i}"] button:hover {{
                background: #1F2937 !important;
                border-color: #00D2FF !important;
                box-shadow: 0 0 10px rgba(0, 210, 255, 0.4) !important;
                transform: translateY(-1px) !important;
            }}
            div.st-key-btn_fa_nav_{i} button:hover p,
            div[class*="st-key-btn_fa_nav_{i}"] button:hover p {{
                color: #FFFFFF !important;
            }}
            """)
    fa_nav_css.append("</style>")
    render_html("\n".join(fa_nav_css))

    nav_cols = st.columns(num_q)
    for i, nq in enumerate(questions):
        lbl = f"{i+1}"
        with nav_cols[i]:
            if st.button(lbl, key=f"btn_fa_nav_{i}", use_container_width=True):
                st.session_state["final_assessment_idx"] = i
                services.core.save_final_assessment_progress(uid, answers, i, _json.dumps(questions))
                st.rerun()

    # All-answered shortcut banner
    if len(answers) == num_q and curr_idx < num_q - 1:
        render_html("""
        <div style="margin-top: 1rem; padding: 0.85rem 1.25rem; background: rgba(168,85,247,0.1); border: 1.5px solid rgba(168,85,247,0.4); border-radius: 12px; display: flex; justify-content: space-between; align-items: center;">
            <div style="color: #C084FC; font-weight: 700; font-size: 0.92rem;">✓ All questions answered! You can review any question or submit now.</div>
        </div>
        """)
        if st.button("Submit Final Assessment Now ➔", key="btn_fa_shortcut_submit", type="primary", use_container_width=True):
            try:
                with st.spinner("Analysing role-specific competency gaps..."):
                    result = services.core.submit_final_assessment(
                        uid, answers, questions, target_role, required_skills, improvement_goals
                    )
                    st.session_state["last_final_assessment_result"] = result
                    st.session_state["show_final_assessment_popup"] = True
                    st.session_state["final_assessment_started"] = False
                    st.session_state.pop("final_assessment_answers", None)
                    st.session_state.pop("final_assessment_idx", None)
                    st.session_state.pop("final_assessment_questions", None)
                    st.rerun()
            except Exception as e:
                st.error(f"Failed to submit: {e}")


def _render_final_completion_popup(uid: int) -> None:
    """Congratulatory popup after Final Assessment submission."""
    render_html(_get_assessment_neon_css())

    result = st.session_state.get("last_final_assessment_result", {})
    user = services.core.get_user_by_id(uid) or {}
    user_name = user.get("name", "Employee").strip()

    pct = result.get("percentage", 0.0)
    level = result.get("performance_level", "Intermediate")
    target_role = result.get("target_role", "your target role")
    gaps_found = result.get("gaps_identified", 0)
    goals_gen = result.get("goals_generated", 0)

    if not st.session_state.get("_fa_balloons_done"):
        st.balloons()
        st.session_state["_fa_balloons_done"] = True

    lvl_color = "#10B981" if level == "Expert" else ("#00D2FF" if level == "Intermediate" else "#F59E0B")
    lvl_icon = "🏆" if level == "Expert" else ("⚡" if level == "Intermediate" else "🌱")
    pct_str = f"{int(pct)}%" if pct == int(pct) else f"{pct:.1f}%"

    render_html(f"""
    <div class="ts-neon-assessment-wrapper" style="margin-top: 1.5rem;">
        <div class="ts-neon-popup-card">
            <div class="ts-neon-popup-inner">
                <div class="ts-neon-popup-icon-wrapper"><span>🎉</span></div>
                <h1 class="ts-neon-popup-heading">Final Assessment Complete!</h1>
                <h3 class="ts-neon-popup-welcome">Well done, {user_name}!</h3>
                <p class="ts-neon-popup-supporting">
                    Your role-specific competency evaluation for <strong style="color:#00D2FF;">{target_role}</strong> is complete.
                </p>
                <div style="display: flex; justify-content: center; gap: 1.5rem; flex-wrap: wrap; margin-bottom: 1.25rem;">
                    <div style="text-align: center;">
                        <div style="font-size: 0.75rem; font-weight: 700; color: #94A3B8; text-transform: uppercase;">Score</div>
                        <div style="font-size: 2.2rem; font-weight: 900; color: #FFFFFF;">{pct_str}</div>
                    </div>
                    <div style="text-align: center;">
                        <div style="font-size: 0.75rem; font-weight: 700; color: #94A3B8; text-transform: uppercase;">Level</div>
                        <div style="font-size: 1.3rem; font-weight: 800; color: {lvl_color};">{lvl_icon} {level}</div>
                    </div>
                    <div style="text-align: center;">
                        <div style="font-size: 0.75rem; font-weight: 700; color: #94A3B8; text-transform: uppercase;">Gaps Found</div>
                        <div style="font-size: 2.2rem; font-weight: 900; color: #F59E0B;">{gaps_found}</div>
                    </div>
                    <div style="text-align: center;">
                        <div style="font-size: 0.75rem; font-weight: 700; color: #94A3B8; text-transform: uppercase;">Goals Generated</div>
                        <div style="font-size: 2.2rem; font-weight: 900; color: #10B981;">{goals_gen}</div>
                    </div>
                </div>
                <p class="ts-neon-popup-supporting" style="font-size: 0.9rem;">
                    Your personalised career gap analysis, development goals, and learning recommendations have been updated.
                </p>
            </div>
        </div>
    </div>
    """)

    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("📊 View Career Gap Analysis ➔", key="btn_fa_goto_career", type="primary", use_container_width=True):
            st.session_state["show_final_assessment_popup"] = False
            st.session_state["_fa_balloons_done"] = False
            st.session_state["current_page"] = "Career Development"
            st.rerun()
    with col2:
        if st.button("🎯 View Goals & Learning ➔", key="btn_fa_goto_goals", type="secondary", use_container_width=True):
            st.session_state["show_final_assessment_popup"] = False
            st.session_state["_fa_balloons_done"] = False
            st.session_state["current_page"] = "Skills & Goals"
            st.rerun()
    with col3:
        if st.button("🏠 Return to Dashboard ➔", key="btn_fa_goto_dash", type="secondary", use_container_width=True):
            st.session_state["show_final_assessment_popup"] = False
            st.session_state["_fa_balloons_done"] = False
            st.session_state["current_page"] = "Dashboard"
            st.rerun()


def _render_final_assessment_results(uid: int) -> None:
    """Shows Final Assessment results with skill-by-skill breakdown and gap analysis."""
    render_html(_get_assessment_neon_css())

    att = services.core.get_user_final_assessment(uid) or {}
    target_info = services.core.get_target_role(uid) or {}
    target_role = att.get("target_skill") or target_info.get("target_role") or "Target Role"

    total_score = att.get("total_score", 0)
    max_score = att.get("max_score", 15)
    pct = float(att.get("percentage", 0.0))
    level = att.get("performance_level", "Beginner")
    pct_str = f"{int(pct)}%" if pct == int(pct) else f"{pct:.1f}%"

    if level not in ("Beginner", "Intermediate", "Expert"):
        level = "Expert" if pct >= 85 else ("Intermediate" if pct >= 60 else "Beginner")

    lvl_theme = {
        "Beginner": {"color": "#F59E0B", "bg": "rgba(245,158,11,0.12)", "border": "#F59E0B", "glow": "rgba(245,158,11,0.45)", "icon": "🌱"},
        "Intermediate": {"color": "#00D2FF", "bg": "rgba(0,210,255,0.12)", "border": "#00D2FF", "glow": "rgba(0,210,255,0.45)", "icon": "⚡"},
        "Expert": {"color": "#10B981", "bg": "rgba(16,185,129,0.12)", "border": "#10B981", "glow": "rgba(16,185,129,0.45)", "icon": "🏆"},
    }
    cfg = lvl_theme[level]

    render_html("""
    <div style="margin-bottom: 1.5rem;">
        <div style="font-size: 0.8rem; font-weight: 700; color: #A855F7; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 0.2rem;">ROLE COMPETENCY EVALUATION</div>
        <h2 style="font-size: 1.85rem; font-weight: 800; color: #FFFFFF; margin: 0 0 0.25rem 0;">Final Assessment Results</h2>
    </div>
    """)

    render_html(f"""
    <div class="ts-neon-assessment-wrapper" style="max-width: 780px; margin: 0 auto 1.5rem auto;">
        <div class="ts-neon-result-card" style="border: 2px solid {cfg['border']}; box-shadow: 0 0 32px {cfg['glow']}, 0 10px 30px rgba(0,0,0,0.6); border-radius: 18px;">
            <div style="background: radial-gradient(circle at 85% 15%, {cfg['bg']}, transparent 55%), #090D18; border-radius: 16px; padding: 2.5rem 2rem; text-align: center;">
                <div style="font-size: 0.8rem; font-weight: 800; color: #A855F7; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 0.4rem;">
                    TARGET ROLE: {target_role.upper()}
                </div>
                <div style="font-size: 3.5rem; font-weight: 900; color: #FFFFFF; line-height: 1.1; margin-bottom: 0.5rem;">
                    {total_score} <span style="font-size: 1.8rem; color: #64748B; font-weight: 700;">/ {max_score}</span>
                </div>
                <div style="display: inline-block; background: rgba(168,85,247,0.12); border: 1.5px solid rgba(168,85,247,0.5); border-radius: 20px; padding: 0.4rem 1.35rem; font-size: 1.15rem; font-weight: 800; color: #C084FC; margin-bottom: 1.75rem; box-shadow: 0 0 16px rgba(168,85,247,0.3);">
                    {pct_str}
                </div>
                <div style="margin-bottom: 1.5rem;">
                    <div style="font-size: 0.8rem; font-weight: 800; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 0.65rem;">COMPETENCY LEVEL</div>
                    <div style="display: inline-flex; align-items: center; gap: 0.6rem; background: {cfg['bg']}; border: 2px solid {cfg['border']}; border-radius: 9999px; padding: 0.65rem 2rem; font-size: 1.35rem; font-weight: 800; color: {cfg['color']}; box-shadow: 0 0 25px {cfg['glow']};">
                        <span>{cfg['icon']}</span><span>{level}</span>
                    </div>
                </div>
            </div>
        </div>
    </div>
    """)

    # Skill-by-skill breakdown
    skill_scores = att.get("category_scores", {})
    gaps = services.core.get_user_skill_gaps(uid)
    gap_map = {g["skill_name"]: g for g in gaps}

    if skill_scores:
        render_html("""
        <div style="font-size: 1.1rem; font-weight: 700; color: #FFFFFF; margin-bottom: 0.85rem;">Skill-by-Skill Competency Breakdown</div>
        """)
        for skill, score in skill_scores.items():
            gap_item = gap_map.get(skill, {})
            gap_val = gap_item.get("gap_score", max(0, 80 - score))
            bar_color = "#10B981" if score >= 80 else ("#F59E0B" if score >= 60 else "#FF2A75")
            render_html(f"""
            <div style="background: #161A29; border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 0.9rem 1.1rem; margin-bottom: 0.65rem;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.3rem;">
                    <span style="font-size: 0.95rem; font-weight: 700; color: #FFFFFF;">{skill}</span>
                    <div style="display: flex; align-items: center; gap: 0.75rem;">
                        <span style="font-size: 0.85rem; font-weight: 700; color: {bar_color};">{score}%</span>
                        {"<span style='font-size: 0.78rem; color: #FF2A75; font-weight: 700;'>Gap: -" + str(gap_val) + "%</span>" if gap_val > 0 else "<span style='font-size: 0.78rem; color: #10B981; font-weight: 700;'>✓ Benchmark Met</span>"}
                    </div>
                </div>
                <div style="width: 100%; height: 7px; background: rgba(255,255,255,0.08); border-radius: 4px; overflow: hidden;">
                    <div style="width: {min(100, int(score))}%; height: 100%; background: {bar_color};"></div>
                </div>
            </div>
            """)

    # Action buttons
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("📊 Career Gap Analysis ➔", key="btn_far_career", type="primary", use_container_width=True):
            st.session_state["current_page"] = "Career Development"
            st.rerun()
    with col2:
        if st.button("🎯 Goals & Learning ➔", key="btn_far_goals", type="secondary", use_container_width=True):
            st.session_state["current_page"] = "Skills & Goals"
            st.rerun()
    with col3:
        if st.button("🔄 Retake Final Assessment", key="btn_fa_retake", type="secondary", use_container_width=True):
            # Allow retake: clear completion and progress
            services.core.clear_final_assessment_progress(uid)
            st.session_state.pop("final_assessment_started", None)
            st.session_state.pop("final_assessment_answers", None)
            st.session_state.pop("final_assessment_idx", None)
            st.session_state.pop("final_assessment_questions", None)
            st.rerun()

    # History
    history = services.core.get_user_assessment_history(uid)
    final_history = [h for h in history if h.get("assessment_type") == "final"]
    if len(final_history) > 1:
        with st.expander("Past Final Assessment History", expanded=False):
            for h in reversed(final_history):
                h_role = h.get("target_skill", "Role")
                h_pct = h.get("percentage", 0.0)
                h_lvl = h.get("performance_level", "")
                h_date = h.get("completed_at", "")[:10]
                render_html(f"""
                <div style="padding: 0.6rem 0.8rem; margin-bottom: 0.4rem; background: #161A29; border-radius: 8px; display: flex; justify-content: space-between; align-items: center; font-size: 0.85rem; color: #CBD5E1;">
                    <div><b>Final Assessment</b> · {h_role} · {h_pct}%</div>
                    <div><span style="color: #A855F7; font-weight: 700;">{h_lvl}</span> · <span style="color: #64748B;">{h_date}</span></div>
                </div>
                """)
