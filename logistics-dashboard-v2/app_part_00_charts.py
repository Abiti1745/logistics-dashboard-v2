import streamlit as st
# Charts are display-only. A swipe across a plot was being read as a pan/zoom, so
# on a phone the page stopped scrolling and the chart jumped; a stray drag did the
# same on a desktop. st.plotly_chart is wrapped once here, which makes every chart
# in the dashboard fixed: no drag, pan, pinch, wheel or double-click zoom. Readers
# zoom the page itself when they want a closer look.
PLOTLY_CONFIG = {
    "displayModeBar": False,
    "displaylogo": False,
    "scrollZoom": False,
    "doubleClick": False,
    "showTips": False,
}
# streamlit is a module and survives reruns, so the untouched function is kept on
# it: wrapping the wrapper again on the next rerun would call itself forever.
_DRAW_CHART = getattr(st, "_original_plotly_chart", st.plotly_chart)
st._original_plotly_chart = _DRAW_CHART
def _fixed_plotly_chart(fig, **kwargs):
    """Draw a chart that stays put: no drag, pan, touch or scroll zoom."""
    fig.update_layout(dragmode=False)
    kwargs.setdefault("config", PLOTLY_CONFIG)
    return _DRAW_CHART(fig, **kwargs)
st.plotly_chart = _fixed_plotly_chart
