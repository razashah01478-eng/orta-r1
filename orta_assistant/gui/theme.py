"""
ORTA GUI - Theme system
Dark / Light QSS stylesheets shared across the whole app. Keeping the
color palette in one place means every page/widget stays visually
consistent, and switching theme at runtime is just re-applying a string.
"""

DARK = {
    "bg": "#0e1116",
    "bg_elevated": "rgba(255, 255, 255, 18)",
    "panel": "rgba(255, 255, 255, 10)",
    "panel_border": "rgba(255, 255, 255, 28)",
    "sidebar": "rgba(18, 21, 28, 235)",
    "text": "#e9edf5",
    "text_dim": "#9aa4b2",
    "accent": "#6c8cff",
    "accent_2": "#8f6cff",
    "accent_text": "#ffffff",
    "bubble_user": "#6c8cff",
    "bubble_assistant": "rgba(255, 255, 255, 22)",
    "input_bg": "rgba(255, 255, 255, 16)",
    "danger": "#ff6c6c",
    "success": "#57d38c",
}

LIGHT = {
    "bg": "#f4f6fb",
    "bg_elevated": "rgba(20, 24, 34, 8)",
    "panel": "rgba(20, 24, 34, 6)",
    "panel_border": "rgba(20, 24, 34, 14)",
    "sidebar": "rgba(255, 255, 255, 235)",
    "text": "#181c25",
    "text_dim": "#5b6472",
    "accent": "#4763e0",
    "accent_2": "#7a4ce0",
    "accent_text": "#ffffff",
    "bubble_user": "#4763e0",
    "bubble_assistant": "rgba(20, 24, 34, 8)",
    "input_bg": "rgba(20, 24, 34, 6)",
    "danger": "#e04747",
    "success": "#1fa261",
}


def build_stylesheet(palette: dict) -> str:
    """Builds the global QSS for the given palette dict."""
    p = palette
    return f"""
    QWidget {{
        background-color: transparent;
        color: {p['text']};
        font-family: 'Segoe UI', 'Inter', sans-serif;
        font-size: 13px;
    }}

    #AppRoot {{
        background-color: {p['bg']};
    }}

    #Sidebar {{
        background-color: {p['sidebar']};
        border-right: 1px solid {p['panel_border']};
    }}

    #SidebarTitle {{
        font-size: 16px;
        font-weight: 700;
        color: {p['text']};
        padding: 4px 0 2px 0;
    }}

    #SidebarSubtitle {{
        font-size: 11px;
        color: {p['text_dim']};
        padding-bottom: 10px;
    }}

    QPushButton#NavButton {{
        text-align: left;
        padding: 10px 14px;
        border-radius: 10px;
        border: none;
        color: {p['text_dim']};
        font-size: 13px;
        font-weight: 500;
    }}
    QPushButton#NavButton:hover {{
        background-color: {p['panel']};
        color: {p['text']};
    }}
    QPushButton#NavButton:checked {{
        background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {p['accent']}, stop:1 {p['accent_2']});
        color: {p['accent_text']};
        font-weight: 600;
    }}

    #TopBar {{
        background-color: transparent;
        border-bottom: 1px solid {p['panel_border']};
    }}

    #PageTitle {{
        font-size: 18px;
        font-weight: 700;
    }}

    QPushButton#IconButton {{
        border-radius: 16px;
        background-color: {p['panel']};
        border: 1px solid {p['panel_border']};
        padding: 6px;
    }}
    QPushButton#IconButton:hover {{
        background-color: {p['bg_elevated']};
    }}

    #GlassPanel {{
        background-color: {p['panel']};
        border: 1px solid {p['panel_border']};
        border-radius: 16px;
    }}

    #ChatScroll {{
        border: none;
        background-color: transparent;
    }}

    QFrame#BubbleUser {{
        background-color: {p['bubble_user']};
        border-radius: 14px;
    }}
    QFrame#BubbleUser QLabel {{
        color: {p['accent_text']};
    }}

    QFrame#BubbleAssistant {{
        background-color: {p['bubble_assistant']};
        border: 1px solid {p['panel_border']};
        border-radius: 14px;
    }}

    #MetaLabel {{
        color: {p['text_dim']};
        font-size: 10px;
    }}

    QTextEdit#ChatInput {{
        background-color: {p['input_bg']};
        border: 1px solid {p['panel_border']};
        border-radius: 14px;
        padding: 10px 12px;
        font-size: 13px;
    }}
    QTextEdit#ChatInput:focus {{
        border: 1px solid {p['accent']};
    }}

    QPushButton#SendButton {{
        background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {p['accent']}, stop:1 {p['accent_2']});
        color: {p['accent_text']};
        border: none;
        border-radius: 14px;
        font-weight: 600;
        padding: 10px 18px;
    }}
    QPushButton#SendButton:disabled {{
        background-color: {p['panel']};
        color: {p['text_dim']};
    }}
    QPushButton#SendButton:hover:!disabled {{
        background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {p['accent_2']}, stop:1 {p['accent']});
    }}

    QLabel#StatusPill {{
        border-radius: 9px;
        padding: 3px 10px;
        font-size: 11px;
        font-weight: 600;
        background-color: {p['panel']};
        border: 1px solid {p['panel_border']};
        color: {p['text_dim']};
    }}

    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background: {p['panel_border']};
        border-radius: 4px;
        min-height: 24px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}

    #StubCard {{
        background-color: {p['panel']};
        border: 1px dashed {p['panel_border']};
        border-radius: 16px;
    }}
    #StubTitle {{
        font-size: 16px;
        font-weight: 700;
    }}
    #StubBody {{
        color: {p['text_dim']};
    }}
    """


def get(theme_name: str):
    """Returns (palette_dict, stylesheet_str) for 'dark' or 'light'."""
    palette = DARK if theme_name == "dark" else LIGHT
    return palette, build_stylesheet(palette)
