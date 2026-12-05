import html
with tab_summary:
    cost_tbl, vol_tbl, cpc_tbl = cost_volume_tables(combined_m)

    st.markdown(SUMMARY_STYLE, unsafe_allow_html=True)

    # Fleet snapshot: one line per truck type, counted from the plates that
    # actually carried a load this month.
    _trucks_used_html = table_block(
        "Trucks Used",
        summary_table_html(
            truck_usage_table(combined_m),
            first_col="Truck Types",
            bold_rows=("Own Trucks",),
        ),
    )
    _cost_html = table_block("Total Cost by Sales Division (ETB)", summary_table_html(cost_tbl))
    _vol_html = table_block("Total Moved Crates by Sales Division", summary_table_html(vol_tbl))

    # Cost per crate split into the three reads the report needs: everything
    # moved, the own-truck fleet, and third party -- each by Sales and Transfer.
    cpc_scale = np.nanmax(pd.to_numeric(cpc_tbl.to_numpy().ravel(), errors="coerce"))
    _cpc_blocks = ""
    for cpc_title, cpc_key in [
        ("Cost per Crate — Total (ETB)", "Total Cost"),
        ("Cost per Crate — Own Truck (ETB)", "Own Truck Cost"),
        ("Cost per Crate — Third Party (ETB)", "Third Party Cost"),
    ]:
        _cpc_blocks += table_block(
            cpc_title,
            summary_table_html(
                cpc_tbl.xs(cpc_key, axis=1, level=1), bars=True, scale_max=cpc_scale
            ),
        )

    # Grouped into one card, the way "Month at a Glance" is, so the section
    # reads as a single block instead of loose gold bars.
    st.markdown(
        '<div class="sum-card">'
        f'<div class="sum-card-title">Logistics Summary — {html.escape(str(period_label))}</div>'
        f'<div class="sum-glance"><div>{_trucks_used_html}{_cost_html}</div><div>{_vol_html}</div></div>'
        f'{_cpc_blocks}'
        "</div>",
        unsafe_allow_html=True,
    )

    st.divider()

    # -----------------------------------------------------
    # Division x Brand
    # -----------------------------------------------------
    brand_cost, brand_vol, brand_cpc = brand_tables(combined_m)

    _brand_cost_html = table_block(
        "Total Cost (ETB)",
        summary_table_html(brand_cost, first_col="Division / Brand", total_label="Grand Total"),
    )
    _brand_vol_html = table_block(
        "Total Moved Crates",
        summary_table_html(brand_vol, first_col="Division / Brand", total_label="Grand Total"),
    )
    _brand_cpc_html = table_block(
        "Cost per Crate (ETB)",
        summary_table_html(brand_cpc, first_col="Division / Brand", total_label="Grand Total"),
    )

    # Same card treatment as "Month at a Glance" so the section reads as one block.
    st.markdown(
        '<div class="sum-card">'
        '<div class="sum-card-title">Division and Brand</div>'
        f'<div class="sum-glance"><div>{_brand_cost_html}</div><div>{_brand_vol_html}</div></div>'
        f'{_brand_cpc_html}'
        "</div>",
        unsafe_allow_html=True,
    )

    st.divider()

    # -----------------------------------------------------
    # Month on month: volume, cost, distance, trips
    # -----------------------------------------------------
    if isinstance(sel_month, pd.Timestamp):
        cur_month = sel_month
        earlier = [m for m in MONTHS if m < sel_month]
        prev_month = earlier[-1] if earlier else None
    else:
        cur_month = MONTHS[-1] if MONTHS else None
        prev_month = MONTHS[-2] if len(MONTHS) > 1 else None

    if prev_month is None:
        st.markdown(summary_title("Volume and Truck Efficiency"), unsafe_allow_html=True)
        st.info("Only one month of data in the workbook, so there is nothing to compare against yet.")
    else:
        prev_label = month_label(prev_month)
        cur_label = month_label(cur_month)
        cur_df = combined[combined["Month"] == cur_month]
        prev_df = combined[combined["Month"] == prev_month]

        def total(df, source=None, cost=None, truck=None, ddsc=None, category=None, col="Total Cost"):
            view = df
            if source:
                view = view[view["Source"] == source]
            if truck:
                view = view[view["Truck Type"] == truck]
            if ddsc:
                view = view[view["DD/SC"] == ddsc]
            if category:
                view = view[view["Truck Category"] == category]
            return float(view[col].sum())

        volume_rows = [
            ("Sales", total(prev_df, source="Sales", col="Vol in Crt"), total(cur_df, source="Sales", col="Vol in Crt")),
            ("Transfer", total(prev_df, source="Transfer", col="Vol in Crt"), total(cur_df, source="Transfer", col="Vol in Crt")),
        ]
        cost_rows = [
            ("Logistics Cost", total(prev_df), total(cur_df)),
            ("Own Truck Cost", total(prev_df, truck="Own Truck"), total(cur_df, truck="Own Truck")),
            ("Third Party Cost", total(prev_df, truck="Third Party"), total(cur_df, truck="Third Party")),
        ]
        own_km = (total(prev_df, truck="Own Truck", col="Distance Traveled"),
                  total(cur_df, truck="Own Truck", col="Distance Traveled"))
        third_km = (total(prev_df, truck="Third Party", col="Distance Traveled"),
                    total(cur_df, truck="Third Party", col="Distance Traveled"))

        def km_share(own, third):
            whole = own + third
            return own / whole if whole else np.nan

        km_rows = [
            ("KMs", [fmt_num(own_km[0]), fmt_num(own_km[1]), fmt_num(third_km[0]), fmt_num(third_km[1])]),
            ("% of total", [
                f"{km_share(own_km[0], third_km[0]):.0%}", f"{km_share(own_km[1], third_km[1]):.0%}",
                f"{1 - km_share(own_km[0], third_km[0]):.0%}", f"{1 - km_share(own_km[1], third_km[1]):.0%}",
            ]),
        ]
        # Trips split by who carried the load, so own-truck and third-party
        # work are visible for Sales and Transfer separately and in total.
        def trips(source, truck):
            return (total(prev_df, source=source, truck=truck, col="Trips"),
                    total(cur_df, source=source, truck=truck, col="Trips"))

        trip_rows = []
        for source in ["Sales", "Transfer"]:
            own_t = trips(source, "Own Truck")
            third_t = trips(source, "Third Party")
            trip_rows.append((source, [fmt_num(own_t[0]), fmt_num(own_t[1]),
                                       fmt_num(third_t[0]), fmt_num(third_t[1])]))
        own_total = trips(None, "Own Truck")
        third_total = trips(None, "Third Party")
        trip_rows.append(("Total", [fmt_num(own_total[0]), fmt_num(own_total[1]),
                                    fmt_num(third_total[0]), fmt_num(third_total[1])], "total"))

        # Own trucks are one group; third-party work is split into the DD
        # (double-decker) and SC (single-cab) bodies the workbook records.
        eff_cols = [("Own Truck", "Own Truck", None),
                    ("DD", "Third Party", "DD"),
                    ("SC", "Third Party", "SC")]
        eff_stats = []
        for label, truck, ddsc in eff_cols:
            eff_stats.append((
                label,
                (total(prev_df, truck=truck, ddsc=ddsc, col="Trips"),
                 total(cur_df, truck=truck, ddsc=ddsc, col="Trips")),
                (total(prev_df, truck=truck, ddsc=ddsc, col="Vol in Crt"),
                 total(cur_df, truck=truck, ddsc=ddsc, col="Vol in Crt")),
                (total(prev_df, truck=truck, ddsc=ddsc, col="Distance Traveled"),
                 total(cur_df, truck=truck, ddsc=ddsc, col="Distance Traveled")),
            ))

        def fleet(df):
            """Distinct plates that actually carried a load, by truck type."""
            plates = (df["Plate"].astype(str).str.strip()
                      .replace({"NAN": np.nan, "NONE": np.nan, "<NA>": np.nan, "": np.nan}))
            view = df.assign(Plate=plates).dropna(subset=["Plate"])
            third = view[view["Truck Type"] == "Third Party"]
            return {
                "Own Truck": view.loc[view["Truck Type"] == "Own Truck", "Plate"].nunique(),
                "DD": third.loc[third["DD/SC"] == "DD", "Plate"].nunique(),
                "SC": third.loc[third["DD/SC"] == "SC", "Plate"].nunique(),
            }

        prev_fleet, cur_fleet = fleet(prev_df), fleet(cur_df)
        base_stats = eff_stats
        eff_stats = [(label, trips, vol, km, (prev_fleet[label], cur_fleet[label]))
                     for label, trips, vol, km in base_stats]

        def per_trip(pairs, trips_pair, decimals=1):
            return [fmt_num(value / trip if trip else np.nan, decimals)
                    for value, trip in zip(pairs, trips_pair)]

        eff_rows = [
            ("Trips / truck", sum([per_trip(s[1], s[4], decimals=2) for s in eff_stats], [])),
            ("Crates / trip", sum([per_trip(s[2], s[1]) for s in eff_stats], [])),
            ("KMs / trip", sum([per_trip(s[3], s[1]) for s in eff_stats], [])),
            ("Trips", sum([[fmt_num(t) for t in s[1]] for s in eff_stats], [])),
        ]

        # Two cards, each spanning the page: the month's numbers with the
        # written insights beside them, then the truck tables. On a phone the
        # grids fold to a single column, and the plain-text email copy stays
        # one table after another, so all three reads stay tidy.


        # -------------------------------------------------
        # Written insights, generated from the same numbers
        # -------------------------------------------------
        cur_cost = total(cur_df)
        prev_cost = total(prev_df)
        cur_vol = total(cur_df, col="Vol in Crt")
        prev_vol = total(prev_df, col="Vol in Crt")
        cur_cpc = cur_cost / cur_vol if cur_vol else np.nan
        prev_cpc = prev_cost / prev_vol if prev_vol else np.nan
        own_share = total(cur_df, truck="Own Truck") / cur_cost if cur_cost else np.nan
        prev_own_share = total(prev_df, truck="Own Truck") / prev_cost if prev_cost else np.nan
        cost_delta = change_cell(prev_cost, cur_cost)
        vol_delta = change_cell(prev_vol, cur_vol)

        def cost_of(df, col):
            """One cost line summed for the month, read from the record columns."""
            if col not in df.columns:
                return 0.0
            return float(pd.to_numeric(df[col], errors="coerce").fillna(0).sum())

        def cost_line(label, col):
            """A month-on-month bullet for one cost line, e.g. Labor or Fuel."""
            now, before = cost_of(cur_df, col), cost_of(prev_df, col)
            delta = change_cell(before, now)
            if pd.isna(delta):
                return f"<li><strong>{label}:</strong> {fmt_num(now)} ETB this month.</li>"
            return (f"<li><strong>{label}:</strong> {fmt_num(now)} ETB, {direction(delta)} "
                    f"{abs(delta):.0%} from {html.escape(str(prev_label))} ({fmt_num(before)} ETB).</li>")

        insight_items = [
            f"<li><strong>Total logistics cost:</strong> {format_currency(cur_cost)}, "
            f"{direction(cost_delta)} {abs(cost_delta or 0):.0%} from {html.escape(str(prev_label))}.</li>",
            f"<li><strong>Cost per crate:</strong> {fmt_num(cur_cpc)} ETB, "
            f"{direction(cur_cpc - prev_cpc)} {abs(cur_cpc - prev_cpc):,.0f} ETB from "
            f"{html.escape(str(prev_label))} ({fmt_num(prev_cpc)} ETB).</li>",
            f"<li><strong>Volume:</strong> {cur_vol:,.0f} crates, {direction(vol_delta)} "
            f"{abs(vol_delta or 0):.0%} from {html.escape(str(prev_label))}.</li>",
            cost_line("Municipality cost", "Municipality Cost"),
            cost_line("Labor cost", "Labor Cost"),
            cost_line("Fuel cost", "Fuel Cost"),
            f"<li><strong>Own truck share:</strong> {own_share:.0%} of cost this month, "
            f"versus {prev_own_share:.0%} last month.</li>",
        ]

        left_html = (
            table_block("Volume (Crates)", compare_html(volume_rows, prev_label, cur_label))
            + table_block("Cost (ETB)", compare_html(cost_rows, prev_label, cur_label))
        )
        right_html = (
            f'<div class="sum-fill">{summary_title("Cost and Volume — Insights")}'
            f'<ul class="insight-list">{"".join(insight_items)}</ul></div>'
        )
        st.markdown(
            '<div class="sum-card">'
            '<div class="sum-card-title">Month at a Glance</div>'
            f'<div class="sum-glance"><div>{left_html}</div><div>{right_html}</div></div>'
            "</div>",
            unsafe_allow_html=True,
        )

        bands = [("Own Truck", [prev_label, cur_label]),
                 ("Third Party", [prev_label, cur_label])]
        st.markdown(
            '<div class="sum-card">'
            '<div class="sum-card-title">Truck Performance</div>'
            '<div class="sum-perf">'
            + table_block("Total KMs Traveled", band_table_html(bands, km_rows))
            + table_block("Trips", band_table_html(bands, trip_rows))
            + "</div>"
            + table_block(
                "Trip / Truck Efficiency",
                band_table_html(
                    [(label, [prev_label, cur_label]) for label, *_ in eff_stats],
                    eff_rows,
                ),
                extra="sum-span",
            )
            + "</div>",
            unsafe_allow_html=True,
        )


    # -----------------------------------------------------
    # EV Truck Efficiency -- same shape as the Summary sheet's own
    # EV table: one row per EV plate, with electricity priced on
    # the distance that plate travelled. Its own section, as it was
    # before, so it is not folded into the volume block above.
    # -----------------------------------------------------
    st.divider()

    ev_month = combined_m[combined_m["Truck Category"] == "EV"]
    if ev_month.empty:
        st.markdown(summary_title("EV Truck Efficiency"), unsafe_allow_html=True)
        st.info("No EV trips in this month.")
    else:
        ev_tbl = (
            ev_month.groupby("Plate")
            .agg(**{
                "Trips": ("Trips", "sum"),
                "Moved Volume": ("Vol in Crt", "sum"),
                "Labor Cost": ("Labor Cost", "sum"),
                "Total Traveled KMs": ("Distance Traveled", "sum"),
            })
            .sort_values(["Moved Volume", "Trips"], ascending=False)
        )
        ev_tbl["Total Electricity Cost"] = ev_tbl["Total Traveled KMs"] * EV_ETB_PER_KM
        ev_tbl.loc["Total"] = ev_tbl.sum()
        # The EV table is the only table in its section, so it fills the whole
        # width of its title instead of hugging its longest plate number.
        st.markdown(
            '<div class="sum-wide">'
            + summary_title("EV Truck Efficiency")
            + summary_table_html(ev_tbl, first_col="ID")
            + "</div>",
            unsafe_allow_html=True,
        )

    st.divider()

    # -----------------------------------------------------
    # Own truck detail (the workbook has no electricity or
    # per-truck EV table, so this uses labour + distance)
    # -----------------------------------------------------
    st.markdown(summary_title("Own Truck Detail"), unsafe_allow_html=True)
    own_rows = sales_m[sales_m["Truck Type"] == "Own Truck"]
    if own_rows.empty:
        st.info("No own-truck deliveries in this month.")
    else:
        truck_tbl = (
            own_rows.groupby(PLATE_COL, as_index=False)
            .agg(**{
                "Trips": ("Trips", "sum"),
                "Moved Volume": ("Vol in Crt", "sum"),
                "Labor Cost": ("Labor Cost", "sum"),
                "Total Traveled KM": ("Distance Traveled", "sum"),
            })
            .sort_values("Moved Volume", ascending=False)
        )
        truck_tbl = truck_tbl.rename(columns={PLATE_COL: "Plate No."})
        totals_row = pd.DataFrame([{
            "Plate No.": "Total",
            "Trips": truck_tbl["Trips"].sum(),
            "Moved Volume": truck_tbl["Moved Volume"].sum(),
            "Labor Cost": truck_tbl["Labor Cost"].sum(),
            "Total Traveled KM": truck_tbl["Total Traveled KM"].sum(),
        }])
        display_tbl = pd.concat([truck_tbl, totals_row], ignore_index=True)
        st.dataframe(
            display_tbl,
            column_config={
                "Trips": st.column_config.NumberColumn("Trips", format="%,.0f"),
                "Moved Volume": st.column_config.NumberColumn("Moved Volume", format="%,.0f"),
                "Labor Cost": st.column_config.NumberColumn("Labor Cost (ETB)", format="%,.0f"),
                "Total Traveled KM": st.column_config.NumberColumn("Total Traveled KM", format="%,.0f"),
            },
            hide_index=True,
            use_container_width=True,
            height=320,
        )
        download_csv(
            truck_tbl,
            f"own_truck_detail_{period_label.replace(' ', '_')}.csv",
            "Download own truck detail (CSV)",
            "dl_own_trucks",
        )

    st.divider()

    # -----------------------------------------------------
    # Email text + downloads
    # -----------------------------------------------------
    st.markdown(summary_title("Copy for Email"), unsafe_allow_html=True)

    email_lines = [f"Logistics Summary - {period_label}", ""]
    email_lines += fixed_block(
        "Cost by Sales Division (ETB)",
        cost_tbl,
        [("Total Moved", "Total Cost"), ("Total Moved", "Own Truck Cost"),
         ("Total Moved", "Third Party Cost"), ("Sales", "Total Cost"), ("Transfer", "Total Cost")],
        ["Total Moved", "Own Truck", "Third Party", "Sales", "Transfer"],
        [14, 12, 12, 14, 14],
        [0, 0, 0, 0, 0],
    )
    email_lines += fixed_block(
        "Crates by Sales Division",
        vol_tbl,
        [("Total Moved", "Total Crates"), ("Total Moved", "Own Truck"), ("Total Moved", "Third Party")],
        ["Total Crates", "Own Truck", "Third Party"],
        [14, 12, 12],
        [0, 0, 0],
    )
    email_lines += fixed_block(
        "Cost per Crate by Sales Division (ETB)",
        cpc_tbl,
        [("Total Moved", "Total Cost"), ("Total Moved", "Own Truck Cost"), ("Total Moved", "Third Party Cost")],
        ["Total", "Own Truck", "Third Party"],
        [10, 12, 12],
        [0, 0, 0],
    )
    if prev_month is not None:
        email_lines.append("Month on month")
        email_lines.append(
            f"  Cost {format_currency(prev_cost)} -> {format_currency(cur_cost)}"
            f" ({direction(cost_delta)} {abs(cost_delta or 0):.0%})"
        )
        email_lines.append(
            f"  Volume {prev_vol:,.0f} -> {cur_vol:,.0f} crates"
            f" ({direction(vol_delta)} {abs(vol_delta or 0):.0%})"
        )
        email_lines.append(f"  Cost per crate {fmt_num(prev_cpc)} -> {fmt_num(cur_cpc)} ETB")
        email_lines.append("")

    email_text = "\n".join(email_lines)
    st.code(email_text, language=None)

    d1, d2 = st.columns(2)
    d1.download_button(
        "Download summary as .txt",
        email_text.encode("utf-8"),
        file_name=f"logistics_summary_{period_label.replace(' ', '_')}.txt",
        mime="text/plain",
        key="dl_summary_txt",
    )
    summary_csv = pd.concat(
        {"Cost (ETB)": cost_tbl, "Crates": vol_tbl, "Cost per Crate (ETB)": cpc_tbl},
        names=["Section"],
    )
    d2.download_button(
        "Download summary tables (CSV)",
        csv_bytes(summary_csv.reset_index().rename(columns={"index": "Sales Division"})),
        file_name=f"logistics_summary_{period_label.replace(' ', '_')}.csv",
        mime="text/csv",
        key="dl_summary_csv",
    )
