import html
import numpy as np

# Cost-per-crate analysis tab (tab_cpc is created in app_part_02.py).
if 'tab_cpc' in globals():
    with tab_cpc:
        cpc_filters = st.columns(2)
        basis = cpc_filters[0].selectbox(
            "Truck basis",
            ["Total moved", "Own Truck", "Third Party"],
            key="cpc_basis",
            help="Same three blocks the Summary sheet keeps below the fold.",
        )
        division_choice = cpc_filters[1].selectbox(
            "Division",
            ["All divisions"] + ordered_divisions(combined_m["Division"]) if "Division" in combined_m.columns else ["All divisions"],
            key="cpc_division",
            help="Pick one division to see only its sales offices, or keep all of them listed.",
        )

        basis_view = combined_m if basis == "Total moved" else combined_m[combined_m["Truck Type"] == basis]
        if division_choice != "All divisions":
            basis_view = basis_view[basis_view["Division"] == division_choice]

        if basis_view.empty:
            st.info("Nothing moved on that basis and division in this month.")
        else:
            cost_off, vol_off, cpc_off, dist_off, office_order = office_tables(basis_view)
            brand_cols = list(cost_off.columns) if not cost_off.empty else []
            headers = ["Sales Division", "Sales Office"] + brand_cols
            headers_km = ["Sales Division", "Sales Office", "Distance"] + brand_cols

            def office_rows(frame, decimals=0, extra=None):
                out = []
                for key in office_order:
                    values = [fmt_num(frame.loc[key, b], decimals) for b in brand_cols]
                    if extra is not None:
                        values = [fmt_num(extra.loc[key])] + values
                    out.append([key[0], key[1]] + values)
                return out

            total_cost = cost_off.sum() if not cost_off.empty else pd.Series(dtype=float)
            total_vol = vol_off.sum() if not vol_off.empty else pd.Series(dtype=float)
            total_cpc = total_cost / total_vol.replace(0, np.nan) if (not total_cost.empty) else pd.Series(dtype=float)

            _cost_html = table_block(
                "Total Cost (ETB)",
                grid_html(
                    headers,
                    office_rows(cost_off),
                    ["Total", ""] + [fmt_num(v) for v in total_cost],
                ),
            ) if not cost_off.empty else ""
            _vol_html = table_block(
                "Total Moved Crates",
                grid_html(
                    headers,
                    office_rows(vol_off),
                    ["Total", ""] + [fmt_num(v) for v in total_vol],
                ),
            ) if not vol_off.empty else ""
            _cpc_html = table_block(
                "Cost per Crate (ETB)",
                grid_html(
                    headers_km,
                    office_rows(cpc_off, decimals=1, extra=dist_off),
                    ["Total", "", ""] + [fmt_num(v, 1) for v in total_cpc],
                ),
            ) if not cpc_off.empty else ""

            st.markdown(
                '<div class="sum-card">'
                f'<div class="sum-card-title">Cost per Crate Analysis — {html.escape(str(period_label))}</div>'
                f'<div class="sum-glance"><div>{_cost_html}</div><div>{_vol_html}</div></div>'
                f'{_cpc_html}'
                "</div>",
                unsafe_allow_html=True,
            )
