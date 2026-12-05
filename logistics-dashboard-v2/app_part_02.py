import html
h2.caption(f"Showing **{period_label}**. Changing the month updates every tab below.")
SHOW_MONTH_TRENDS = sel_month == "All periods"
sales_m = apply_month(sales, sel_month)
transfer_m = apply_month(transfer, sel_month)
combined_m = apply_month(combined, sel_month)
_TAB_LABELS = [
    "Summary",
    "Cost per Crate Analysis",
    "Sales",
    "Transfers",
    "Total",
]
if IS_ADMIN:
    _TAB_LABELS.append("Validation")
_tabs = st.tabs(_TAB_LABELS)
tab_summary, tab_cpc, tab_sales, tab_transfer, tab_total = _tabs[:5]
tab_validation = _tabs[5] if IS_ADMIN and len(_tabs) > 5 else None
with tab_sales:
    f_sales = tab_filters(sales_m, "ds", "Sales Division")
    kpi_row(f_sales)
    st.divider()

    left, right = st.columns(2)
    with left:
        st.subheader("Total Cost by Sales Division")
        cost_by_div = f_sales.groupby("Division", as_index=False)["Total Cost"].sum().sort_values("Total Cost", ascending=False)
        fig_cost_div = px.bar(cost_by_div, x="Division", y="Total Cost", color_discrete_sequence=[CHART_NAVY])
        st.plotly_chart(tidy_chart(fig_cost_div, value_title="Total Cost (ETB)"), use_container_width=True)

    with right:
        st.subheader("Own Truck vs Third Party Cost")
        cost_split = pd.DataFrame({
            "Cost Type": ["Own Truck", "Third Party"],
            "Amount": [f_sales["Own Cost"].sum(), f_sales["Third Party Cost"].sum()]
        })
        st.plotly_chart(
            tidy_pie(px.pie(cost_split, names="Cost Type", values="Amount", hole=0.45)),
            use_container_width=True,
        )

    def _sales_volume_by_month():
        st.subheader("Volume (Crt) by Month")
        vol_by_month = f_sales.groupby("Month", as_index=False)["Vol in Crt"].sum().sort_values("Month")
        vol_by_month["Month Label"] = vol_by_month["Month"].dt.strftime(MONTH_FMT)
        fig_vol = px.line(vol_by_month, x="Month Label", y="Vol in Crt", markers=True,
                          color_discrete_sequence=[CHART_NAVY])
        st.plotly_chart(tidy_chart(fig_vol, value_title="Crates"), use_container_width=True)

    def _sales_cpc_by_truck():
        st.subheader("Avg Cost per Crate by Truck Type")
        cpc_by_truck = blended_rate(f_sales, "Truck Type")
        fig_cpc_truck = px.bar(cpc_by_truck, x="Truck Type", y="Cost per Crate",
                               color_discrete_sequence=[CHART_NAVY])
        st.plotly_chart(tidy_chart(fig_cpc_truck, value_title="ETB per Crate"), use_container_width=True)

    def _sales_cpc_by_month():
        st.subheader("Cost per Crate by Month")
        cpc_trend = blend_by_month(f_sales)
        fig_cpc_trend = px.line(cpc_trend, x="Month Label", y="Cost per Crate", markers=True,
                                color_discrete_sequence=[CHART_AMBER])
        st.plotly_chart(tidy_chart(fig_cpc_trend, value_title="ETB per Crate"), use_container_width=True)

    def _sales_km_by_division():
        st.subheader("Cost per Km by Division")
        per_km = blended_rate(f_sales, "Division").sort_values("Cost per Km", ascending=False)
        fig_km = px.bar(per_km, x="Division", y="Cost per Km", color_discrete_sequence=[CHART_NAVY])
        st.plotly_chart(tidy_chart(fig_km, value_title="ETB per Km"), use_container_width=True)

    if SHOW_MONTH_TRENDS:
        chart_rows([_sales_volume_by_month, _sales_cpc_by_truck])
        chart_rows([_sales_cpc_by_month, _sales_km_by_division])
    else:
        chart_rows([_sales_cpc_by_truck])
        chart_rows([_sales_km_by_division])

    st.subheader("Top 10 Districts by Total Cost")
    top_districts = (
        f_sales.groupby("District Name", as_index=False)["Total Cost"]
        .sum().sort_values("Total Cost", ascending=False).head(10)
    )
    fig5 = px.bar(top_districts, x="Total Cost", y="District Name", orientation="h",
                  color_discrete_sequence=[CHART_NAVY])
    fig5.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(tidy_chart(fig5, value_title="Total Cost (ETB)", horizontal=True), use_container_width=True)

    st.download_button(
        "Download delivery-level data (CSV)",
        csv_bytes(f_sales[[
            "Delivery Date", "Month", "Period No", "Division", "District Name", "Brand", "Truck Type",
            "Vol in Crt", "Distance Traveled", "Own Cost", "Third Party Cost",
            "Total Cost", "Cost per Crate"
        ]]),
        file_name=f"sales_deliveries_{period_label.replace(' ', '_')}.csv",
        mime="text/csv",
        key="dl_sales_records",
    )
with tab_transfer:
    f_transfer = tab_filters(transfer_m, "tr")
    kpi_row(f_transfer)
    st.divider()

    left, right = st.columns(2)
    with left:
        st.subheader("Total Cost by Division")
        t_cost_by_div = f_transfer.groupby("Division", as_index=False)["Total Cost"].sum().sort_values("Total Cost", ascending=False)
        fig_t_cost_div = px.bar(t_cost_by_div, x="Division", y="Total Cost", color_discrete_sequence=[CHART_NAVY])
        st.plotly_chart(tidy_chart(fig_t_cost_div, value_title="Total Cost (ETB)"), use_container_width=True)

    with right:
        st.subheader("Own Truck vs Third Party Cost")
        t_cost_split = pd.DataFrame({
            "Cost Type": ["Own Truck", "Third Party"],
            "Amount": [f_transfer["Own Truck Cost"].sum(), f_transfer["Third Party Cost"].sum()]
        })
        st.plotly_chart(
            tidy_pie(px.pie(t_cost_split, names="Cost Type", values="Amount", hole=0.45)),
            use_container_width=True,
        )

    def _transfer_volume_by_month():
        st.subheader("Volume (Crt) by Month")
        t_vol_by_month = f_transfer.groupby("Month", as_index=False)["Vol in Crt"].sum().sort_values("Month")
        t_vol_by_month["Month Label"] = t_vol_by_month["Month"].dt.strftime(MONTH_FMT)
        fig_t_vol = px.line(t_vol_by_month, x="Month Label", y="Vol in Crt", markers=True,
                            color_discrete_sequence=[CHART_NAVY])
        st.plotly_chart(tidy_chart(fig_t_vol, value_title="Crates"), use_container_width=True)

    def _transfer_cpc_by_truck():
        st.subheader("Avg Cost per Crate by Truck Type")
        t_cpc_by_truck = blended_rate(f_transfer, "Truck Type")
        fig_t_cpc_truck = px.bar(t_cpc_by_truck, x="Truck Type", y="Cost per Crate",
                                 color_discrete_sequence=[CHART_NAVY])
        st.plotly_chart(tidy_chart(fig_t_cpc_truck, value_title="ETB per Crate"), use_container_width=True)

    def _transfer_cpc_by_month():
        st.subheader("Cost per Crate by Month")
        t_cpc_trend = blend_by_month(f_transfer)
        fig_t_cpc_trend = px.line(t_cpc_trend, x="Month Label", y="Cost per Crate", markers=True,
                                  color_discrete_sequence=[CHART_AMBER])
        st.plotly_chart(tidy_chart(fig_t_cpc_trend, value_title="ETB per Crate"), use_container_width=True)

    def _transfer_km_by_division():
        st.subheader("Cost per Km by Division")
        t_per_km = blended_rate(f_transfer, "Division").sort_values("Cost per Km", ascending=False)
        fig_t_km = px.bar(t_per_km, x="Division", y="Cost per Km", color_discrete_sequence=[CHART_NAVY])
        st.plotly_chart(tidy_chart(fig_t_km, value_title="ETB per Km"), use_container_width=True)

    if SHOW_MONTH_TRENDS:
        chart_rows([_transfer_volume_by_month, _transfer_cpc_by_truck])
        chart_rows([_transfer_cpc_by_month, _transfer_km_by_division])
    else:
        chart_rows([_transfer_cpc_by_truck])
        chart_rows([_transfer_km_by_division])

    st.subheader("Cost by Issuing -> Receiving Plant")
    plant_flow = (
        f_transfer.groupby(["Issuing Plant", "Receiving Plant"], as_index=False)["Total Cost"]
        .sum().sort_values("Total Cost", ascending=False).head(10)
    )
    plant_flow["Route"] = plant_flow["Issuing Plant"] + " -> " + plant_flow["Receiving Plant"]
    fig_route = px.bar(plant_flow, x="Total Cost", y="Route", orientation="h",
                       color_discrete_sequence=[CHART_NAVY])
    fig_route.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(tidy_chart(fig_route, value_title="Total Cost (ETB)", horizontal=True), use_container_width=True)

    st.download_button(
        "Download transfer-level data (CSV)",
        csv_bytes(f_transfer[[
            "Posting Date (GI)", "Month", "Period No", "Division", "District", "Brand", "Truck Type",
            "Vol in Crt", "Distance Traveled", "Own Truck Cost", "Third Party Cost",
            "Total Cost", "Cost per Crate"
        ]]),
        file_name=f"plant_transfers_{period_label.replace(' ', '_')}.csv",
        mime="text/csv",
        key="dl_transfer_records",
    )
with tab_total:
    f_combined = tab_filters(combined_m, "tot")
    kpi_row(f_combined)
    st.divider()

    left, right = st.columns(2)
    with left:
        st.subheader("Total Cost by Division (Sales + Transfer)")
        c_cost_by_div = f_combined.groupby("Division", as_index=False)["Total Cost"].sum().sort_values("Total Cost", ascending=False)
        fig_c_cost_div = px.bar(c_cost_by_div, x="Division", y="Total Cost", color_discrete_sequence=[CHART_NAVY])
        st.plotly_chart(tidy_chart(fig_c_cost_div, value_title="Total Cost (ETB)"), use_container_width=True)

    with right:
        st.subheader("Own Truck vs Third Party Cost")
        c_cost_split = pd.DataFrame({
            "Cost Type": ["Own Truck", "Third Party"],
            "Amount": [f_combined["Own Truck Cost"].sum(), f_combined["Third Party Cost"].sum()]
        })
        st.plotly_chart(
            tidy_pie(px.pie(c_cost_split, names="Cost Type", values="Amount", hole=0.45)),
            use_container_width=True,
        )

    def _total_cpc_by_month():
        st.subheader("Cost per Crate by Month")
        c_cpc_trend = blend_by_month(f_combined)
        fig_c_cpc_trend = px.line(c_cpc_trend, x="Month Label", y="Cost per Crate", markers=True,
                                  color_discrete_sequence=[CHART_AMBER])
        st.plotly_chart(tidy_chart(fig_c_cpc_trend, value_title="ETB per Crate"), use_container_width=True)

    def _total_km_by_division():
        st.subheader("Cost per Km by Division")
        c_per_km = blended_rate(f_combined, "Division").sort_values("Cost per Km", ascending=False)
        fig_c_km = px.bar(c_per_km, x="Division", y="Cost per Km", color_discrete_sequence=[CHART_NAVY])
        st.plotly_chart(tidy_chart(fig_c_km, value_title="ETB per Km"), use_container_width=True)

    if SHOW_MONTH_TRENDS:
        chart_rows([_total_cpc_by_month, _total_km_by_division])
    else:
        chart_rows([_total_km_by_division])

    c_cost_by_brand = (
        f_combined.groupby("Brand", as_index=False)
        .agg(**{"Total Cost": ("Total Cost", "sum"), "Volume Sold": ("Vol in Crt", "sum")})
        .sort_values("Total Cost", ascending=False)
    )
    st.subheader("Total Cost by Brand")
    st.plotly_chart(
        tidy_chart(cost_bar_with_volume(c_cost_by_brand, "Brand"), value_title="Total Cost (ETB)", horizontal=True),
        use_container_width=True,
    )

    st.divider()

    district_divisions = sorted(f_combined["Division"].dropna().unique())
    if district_divisions:
        sel_district_division = st.selectbox("Select Division", district_divisions, key="tot_district_division")
        district_costs = (
            f_combined[f_combined["Division"] == sel_district_division]
            .groupby("District", as_index=False)
            .agg(**{"Total Cost": ("Total Cost", "sum"), "Volume Sold": ("Vol in Crt", "sum")})
            .sort_values("Total Cost", ascending=False)
        )
        st.subheader("Districts by Total Cost")
        st.plotly_chart(
            tidy_chart(cost_bar_with_volume(district_costs, "District"), value_title="Total Cost (ETB)", horizontal=True),
            use_container_width=True,
        )
    else:
        st.info("No data available for the current filter selection.")

    st.download_button(
        "Download combined data (CSV)",
        csv_bytes(f_combined[f_combined["Total Cost"] > 0][[
            "Source", "Month", "Period No", "Division", "District", "Brand", "Truck Type",
            "Vol in Crt", "Distance Traveled", "Own Truck Cost", "Third Party Cost",
            "Total Cost", "Cost per Crate"
        ]]),
        file_name=f"combined_logistics_{period_label.replace(' ', '_')}.csv",
        mime="text/csv",
        key="dl_combined_records",
    )
DIVISION_ORDER = [
    "Gojam", "North East", "South", "West", "Gondar",
    "Near Central", "Far Central", "Addis Ababa", "Far East", "Near East",
]
BRAND_ORDER = [
    "Habesha", "Negus", "Feta", "Kidame",
    "Habesha Draught", "Kidame Draught", "Kostara",
]
SUMMARY_GROUPS = ["Total Moved", "Sales", "Transfer"]
HEADER_NAVY = "#0B3040"
TOTAL_GOLD = "#ECD088"
BAR_HIGH = "#FF555A"
BAR_MID = "#FF8B3E"
BAR_LOW = "#FFE699"
EV_ETB_PER_KM = 6 / 1.02122574310763
SUMMARY_STYLE = """
<style>
.sum-title {background: #ECD088; color: #0B3040;
            font-family: Calibri, Carlito, 'Segoe UI', Arial, Helvetica, sans-serif;
            font-weight: 700; font-size: 14px; text-align: center; padding: 4px 8px;
            border: 1px solid #d9bc6a; margin: 16px 0 0 0;}
/* Auto-fit, like Excel: the table is only as wide as its longest text. */
.sum-table {border-collapse: collapse; width: auto;
            font-family: Calibri, Carlito, 'Segoe UI', Arial, Helvetica, sans-serif;
            font-size: 13px; margin: 0 0 6px 0;}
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
.sum-table td:first-child {box-shadow: 1px 0 0 #c9d6dc;}
/* A title and its table are one block, so the gold bar is exactly as wide
   as the table underneath it -- never stretched across the page. */
.sum-block {position: relative; display: inline-block; max-width: 100%;
            vertical-align: top; padding-top: 30px; margin: 0 0 14px 0;}
/* One table that should span the page: it and its title fill the whole width. */
.sum-wide {width: 100%;}
.sum-wide .sum-table {width: 100%;}
/* Two tables that belong together sit next to each other, right after the
   first one, instead of being pushed to opposite halves of the page. */
.sum-row {display: flex; flex-wrap: wrap; gap: 20px; align-items: flex-start;}
.sum-row .sum-block {margin: 0 0 14px 0;}
/* Cards for the month-on-month section. Each card spans the page, and the
   tables and insights inside it share the same column widths, so the panel
   reads as one block instead of two loose columns. */
.sum-card {background: #FCF9F1; border: 1px solid #E3D5A8; border-radius: 6px;
           padding: 10px 14px 2px 14px; margin: 0 0 18px 0;}
.sum-card-title {background: #0B3040; color: #F5E6B8;
                 font-family: Calibri, Carlito, 'Segoe UI', Arial, Helvetica, sans-serif;
                 font-weight: 700; font-size: 14px; text-align: center;
                 padding: 6px 8px; border-radius: 3px; margin: 0 0 14px 0;}
.sum-glance, .sum-perf {display: grid; align-items: start; gap: 24px;
                        grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);}
/* A table inside a card fills its column, so every table in a row matches. */
.sum-fill {width: 100%; margin: 0 0 16px 0;}
.sum-fill .sum-title {margin: 0;}
.sum-fill .sum-table {width: 100%;}
/* A table that earns the whole card (the 7-column efficiency grid). */
.sum-span {grid-column: 1 / -1;}
.insight-list {margin: 2px 0 0 0; padding-left: 22px;
               font-family: Calibri, Carlito, 'Segoe UI', Arial, Helvetica, sans-serif;
               font-size: 13.5px; line-height: 1.6; color: #000000;}
.insight-list li {margin: 0 0 8px 0;}
.sum-block .sum-title {position: absolute; top: 0; left: 0; right: 0; margin: 0;}
.sum-table th {background: #0B3040; color: #F5E6B8; font-weight: 700; font-size: 13px;
               padding: 5px 8px; border: 1px solid #DDE6EA; text-align: center;
               white-space: nowrap;}
.sum-table td {border: 1px solid #d9d9d9; padding: 4px 8px; text-align: right;
               white-space: nowrap; color: #000000; background: #ffffff;}
.sum-table td:first-child, .sum-table th:first-child {text-align: left;}
.sum-table td.left {text-align: left;}
.sum-table td.group {text-align: left; vertical-align: middle; font-weight: 600;
                     background: #F7FAFB; border-right: 1px solid #c9d6dc;}
.sum-table tr.total td {background: #ECD088 !important; font-weight: 700; color: #000000;}
.sum-table tr.bold td {font-weight: 700;}
.sum-table td.down {color: #C00000;}
.sum-table td.up {color: #1E7B3C;}
.bar-cell {position: relative; min-width: 82px;}
.bar-cell .bar {position: absolute; left: 2px; top: 4px; bottom: 4px; border-radius: 1px;}
.bar-cell span {position: relative;}

/* Phones: tighter cells so more of the table fits before it has to scroll. */
/* Tablet and phone: the cards fold to one column, so nothing is squeezed
   side by side, and the insights simply follow the tables. */
@media (max-width: 900px) {
  .sum-glance, .sum-perf {grid-template-columns: minmax(0, 1fr); gap: 12px;}
  .sum-card {padding: 8px 10px 0 10px;}
  .insight-list {font-size: 13px; padding-left: 20px;}
}

@media (max-width: 640px) {
  h1 {font-size: 1.9rem !important;}
  .sum-title {font-size: 13px; padding: 4px 6px; margin: 12px 0 0 0;}
  .sum-table th {font-size: 12px; padding: 4px 6px;}
  .sum-table td {font-size: 12px; padding: 3px 6px;}
  .bar-cell {min-width: 68px;}
}
</style>
"""
BAR_BANDS = [
    (66, ("#F2556A", "#FBD6DA", "#E93B53")),   # highest -- red
    (33, ("#F2A93B", "#FDF0D2", "#E39A1E")),   # middle -- orange
    (0, ("#FFD966", "#FFF8E2", "#EDC24A")),    # lowest -- yellow
]
def summary_title(text):
    return f'<div class="sum-title">{html.escape(str(text))}</div>'
def summary_block(title, table_html):
    """A title bar tied to one table, so both share the table's width."""
    return f'<div class="sum-block">{summary_title(title)}{table_html}</div>'
def table_block(title, table_html, extra=""):
    """A titled table that fills its column inside a summary card."""
    return f'<div class="sum-fill {extra}">{summary_title(title)}{table_html}</div>'
def bar_color(pct):
    """The solid band colour behind a bar: red for the highest, orange for the
    middle, yellow for the lowest."""
    if pct >= 66:
        return BAR_HIGH
    if pct >= 33:
        return BAR_MID
    return BAR_LOW
def bar_fill(pct):
    """Filled block for one bar: a left-to-right shade plus its outline."""
    for threshold, (start, end, edge) in BAR_BANDS:
        if pct >= threshold:
            return f"linear-gradient(to right, {start}, {end})", edge
    return f"linear-gradient(to right, {BAR_LOW}, #FFF8E2)", "#EDC24A"
def truck_usage_table(df):
    """How many trucks were actually used in the month, by type.

    A truck counts once however many trips it made, so this is the number of
    distinct plates that moved something: third-party DD and SC bodies, plus
    the own fleet.
    """
    plates = (
        df["Plate"].astype(str).str.strip()
        .replace({"NAN": np.nan, "NAN ": np.nan, "nan": np.nan, "NONE": np.nan,
                  "<NA>": np.nan, "": np.nan})
    )
    view = df.assign(Plate=plates).dropna(subset=["Plate"])
    third = view[view["Truck Type"] == "Third Party"]
    return pd.DataFrame({"Used Trucks": {
        "DD": third.loc[third["DD/SC"] == "DD", "Plate"].nunique(),
        "SC": third.loc[third["DD/SC"] == "SC", "Plate"].nunique(),
        "Own Trucks": view.loc[view["Truck Type"] == "Own Truck", "Plate"].nunique(),
    }})
def ordered_divisions(values):
    present = {str(v) for v in pd.Series(values).dropna().unique()}
    ordered = [d for d in DIVISION_ORDER if d in present]
    ordered += sorted(present - set(ordered))
    return ordered
