# Tables: freeze the header row and the first (label) column when a summary
# table scrolls. The stylesheet is injected once, on the last-loaded part, so
# it applies to every .sum-table the dashboard renders. Locking happens
# entirely in CSS -- there is no Python-side scrolling or extra layout work.
SUMMARY_LOCK_STYLE = """
<style>
/* A table wider or taller than the screen scrolls inside its own box instead
   of being squeezed or pushing the page, so its labels stay in view. */
.sum-scroll {width: 100%; max-height: 70vh; overflow: auto;
             -webkit-overflow-scrolling: touch;}
.sum-scroll .sum-table {margin: 0;}

/* Locked rows: the header row, both levels of a grouped header, stays at the
   top of the table when it is scrolled down. */
.sum-table thead {position: sticky; top: 0; z-index: 3;}

/* Locked column: the first column (Division, Sales Division or Metric) stays
   at the left when the table is scrolled sideways. */
.sum-table td:first-child, .sum-table th:first-child {position: sticky; left: 0;
                                                    z-index: 2;}
.sum-table thead th:first-child {z-index: 4;}

/* Hairline so the pinned label reads on top of a scrolled body. */
.sum-table td:first-child {box-shadow: 1px 0 0 #c9d6dc;}
</style>
"""
st.markdown(SUMMARY_LOCK_STYLE, unsafe_allow_html=True)

# Hide Streamlit's own chrome (top bar with Share/Deploy/Manage app and the
# GitHub source link, the developer toolbar, and the "Made with Streamlit"
# footer) for everyone except an authenticated admin. Admins keep them so they
# can manage and share the app; viewers see only the dashboard itself.
if not IS_ADMIN:
    st.markdown(
        """<style>
        header[data-testid="stHeader"] {display: none !important;}
        [data-testid="stToolbar"] {display: none !important;}
        #MainMenu {display: none !important;}
        footer {display: none !important;}
        [data-testid="stDeployButton"] {display: none !important;}
        [data-testid="stShareButton"] {display: none !important;}
        [data-testid="stStatusWidget"] {display: none !important;}
        [data-testid="stDecoration"] {display: none !important;}
        </style>""",
        unsafe_allow_html=True,
    )

# The lower-right "Manage app" button is drawn by the Streamlit Community
# Cloud hosting page (outside the app's own DOM), so in-app CSS cannot
# reach it. Run for everyone: non-admin viewers hide it (and keep hiding it
# as Streamlit re-renders), admins undo any hiding applied during an earlier
# viewer session and keep the interval cleared so they can manage the app.
import streamlit.components.v1 as _components
_is_admin_js = "true" if IS_ADMIN else "false"
_components.html(
    """<script>
    (function () {
        var top = window.top;
        if (top.__manageAppInterval) {
            clearInterval(top.__manageAppInterval);
            top.__manageAppInterval = null;
        }
        var isAdmin = """ + _is_admin_js + """;
        function isManageApp(e) {
            return !!(e.textContent && e.textContent.trim().toLowerCase() === 'manage app');
        }
        function apply() {
            try {
                top.document.querySelectorAll('button').forEach(function (e) {
                    if (isManageApp(e)) {
                        e.style.display = isAdmin ? '' : 'none';
                    }
                });
            } catch (err) {}
        }
        apply();
        if (!isAdmin) {
            top.__manageAppInterval = setInterval(apply, 1000);
        }
    })();
    </script>""",
    height=0,
)
