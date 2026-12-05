def render_validation():
    st.markdown(summary_title("Validation — input pools vs allocated cost"), unsafe_allow_html=True)
    st.caption(
        "Each input sheet's monthly total, next to the amount that reached Logistics - Sales and "
        "Logistics - Transfer. A zero difference means nothing was dropped on the way through."
    )

    val_periods = sorted(int(p) for p in pd.Series(sales_m["Period No"].dropna().unique()))
    if not val_periods:
        st.info("No periods in the current month selection.")
    else:
        recon = []
        for period in val_periods:
            for name, pool, allocated, treatment in recon_rows(period):
                diff = allocated - pool
                recon.append({
                    "Period": month_label(
                        sales.loc[sales["Period No"] == period, "Month"].dropna().iloc[0]
                    ),
                    "Cost line": name,
                    "Input pool (ETB)": pool,
                    "Allocated (ETB)": allocated,
                    "Difference (ETB)": diff,
                    "Allocated %": (allocated / pool * 100) if pool else np.nan,
                    "Treatment": treatment,
                })
        recon_df = pd.DataFrame(recon)

        st.dataframe(
            recon_df,
            column_config={
                "Input pool (ETB)": st.column_config.NumberColumn(format="%,.0f"),
                "Allocated (ETB)": st.column_config.NumberColumn(format="%,.0f"),
                "Difference (ETB)": st.column_config.NumberColumn(format="%,.0f"),
                "Allocated %": st.column_config.NumberColumn(format="%.1f%%"),
            },
            hide_index=True,
            use_container_width=True,
        )

        # Fuel is a stock flow (bought vs burned), so it is reported but not
        # counted as a reconciliation failure.
        tiable = recon_df[recon_df["Cost line"] != "Fuel (purchase ledger)"]
        gaps = tiable[tiable["Difference (ETB)"].abs() >= 1]
        total_gap = float(tiable["Difference (ETB)"].sum())
        c1, c2, c3 = st.columns(3)
        c1.metric("Cost lines checked", f"{len(tiable):,}")
        c2.metric("Lines that do not tie", f"{len(gaps):,}")
        c3.metric("Net unallocated", format_currency(total_gap))

        download_csv(
            recon_df,
            f"validation_{period_label.replace(' ', '_')}.csv",
            "Download validation table (CSV)",
            "dl_validation",
        )

        st.divider()
        st.markdown(summary_title("Own trucks carrying cost without moving"), unsafe_allow_html=True)
        st.caption(
            "Under the agreed rule these keep their depreciation and financing, and their labor and "
            "maintenance are prorated over the trucks that did move."
        )
        idle = idle_plates(val_periods)
        if not idle.empty:
            idle["Period"] = idle["Period"].astype(str)
        if idle.empty:
            st.success("Every own truck that carries cost also ran distance this month.")
        else:
            idle_totals = pd.DataFrame([{
                "Period": "",
                "Plate No.": "Total",
                "Labor": idle["Labor"].sum(),
                "Maintenance": idle["Maintenance"].sum(),
                "Depreciation": idle["Depreciation"].sum(),
                "Financing + insurance": idle["Financing + insurance"].sum(),
                "KM Traveled": 0.0,
            }])
            st.dataframe(
                pd.concat([idle, idle_totals], ignore_index=True),
                column_config={
                    "Labor": st.column_config.NumberColumn(format="%,.0f"),
                    "Maintenance": st.column_config.NumberColumn(format="%,.0f"),
                    "Depreciation": st.column_config.NumberColumn(format="%,.0f"),
                    "Financing + insurance": st.column_config.NumberColumn(format="%,.0f"),
                    "KM Traveled": st.column_config.NumberColumn(format="%,.0f"),
                },
                hide_index=True,
                use_container_width=True,
                height=300,
            )
            download_csv(
                idle,
                f"idle_trucks_{period_label.replace(' ', '_')}.csv",
                "Download idle truck list (CSV)",
                "dl_idle_trucks",
            )

        st.divider()
        st.markdown(summary_title("Workbook shape"), unsafe_allow_html=True)
        st.caption(
            "Both delivery sheets are templates: the formulas run down past the last real row. "
            "Those blank rows carry Period 1 and Division 0 and are dropped when the app reads the file."
        )
        hygiene = pd.DataFrame([
            ("Logistics - Sales", RAW_COUNTS["sales_raw"], RAW_COUNTS["sales_used"],
             RAW_COUNTS["sales_raw"] - RAW_COUNTS["sales_used"]),
            ("Logistics - Transfer", RAW_COUNTS["transfer_raw"], RAW_COUNTS["transfer_used"],
             RAW_COUNTS["transfer_raw"] - RAW_COUNTS["transfer_used"]),
        ], columns=["Sheet", "Rows on the sheet", "Rows used", "Blank rows dropped"])
        st.dataframe(hygiene, hide_index=True, use_container_width=True)

        st.divider()
        st.markdown(summary_title("Rule checks"), unsafe_allow_html=True)
        st.caption("Each line should read Pass. A count above zero is a row that breaks the rule.")

        sales_period = sales[sales["Period No"].isin(val_periods)]
        transfer_period = transfer[transfer["Period No"].isin(val_periods)]
        plates = pd.concat(
            [sales_period[["Plate No.", "Truck Type"]], transfer_period[["Plate No.", "Truck Type"]]],
            ignore_index=True,
        )
        no_plate = plates["Plate No."].isna() | plates["Plate No."].astype(str).str.strip().isin(
            ["", "0", "0.0"]
        )
        second = sales_period[
            sales_period["Delivery Type"].astype(str).str.contains("Secondary", case=False, na=False)
        ]
        second_cost = (
            pd.to_numeric(second["Own Cost"], errors="coerce").fillna(0)
            + pd.to_numeric(second["Third Party Cost"], errors="coerce").fillna(0)
        )
        keg_capacity = pd.to_numeric(sales_period["Full Loaded Kegs"], errors="coerce").fillna(0)
        keg = sales_period[
            (sales_period["UOM"].astype(str).str.strip().str.lower() == "keg")
            & (keg_capacity > 0)
            & (pd.to_numeric(sales_period["Invoiced Quantity"], errors="coerce").fillna(0) > keg_capacity)
        ]
        reused = int(
            muni_in.duplicated(subset=["Delivery Number", "Plate No.", "Amount"]).sum()
        )

        checks = []
        checks.append((
            "Rows with no plate not classed Third Party",
            int((no_plate & (plates["Truck Type"] != "Third Party")).sum()),
            "A blank, 0 or unknown plate must fall to Third Party",
        ))
        checks.append((
            "Secondary (2nd) delivery rows carrying cost",
            int((second_cost.abs() >= 1).sum()),
            "Second deliveries hold no cost and stay as they are",
        ))
        checks.append((
            "Keg lines where invoiced quantity exceeds one full keg truck",
            int(len(keg)),
            "These are the only rows where the paid rate and the full-rate benchmark can differ",
        ))
        checks.append((
            "Municipality invoices repeated in the detail block",
            reused,
            "The same invoice number and amount appearing twice inflates the pool",
        ))
        zero_plate_transfer = transfer_period["Plate No."].astype(str).str.strip().isin(["0", "0.0", ""])
        checks.append((
            "Transfer rows with no plate (PO missing from FO)",
            int(zero_plate_transfer.sum()),
            "They fall to Third Party as agreed, so their own-truck cost is not charged",
        ))

        capacity = np.where(
            sales_period["UOM"].astype(str).str.strip().str.lower() == "keg",
            pd.to_numeric(sales_period["Full Loaded Kegs"], errors="coerce"),
            pd.to_numeric(sales_period["Full Loaded Crates"], errors="coerce"),
        )
        freight_qty = pd.to_numeric(sales_period["Total Delivery Quantity"], errors="coerce")
        multi_truck = (
            (sales_period["Truck Type"] == "Third Party")
            & (capacity > 0)
            & (freight_qty > capacity)
        )
        checks.append((
            "Third-party freights bigger than one full truck",
            int(multi_truck.sum()),
            "The paid rate divides by the whole freight, so these pay one trip for several trucks",
        ))
        checks.append((
            "Municipality invoices with no division",
            int(muni_in["Division"].astype(str).str.strip().isin(["0", "0.0"]).sum()),
            "No division means the invoice cannot be allocated to anybody",
        ))
        checks.append((
            "Duplicate PO + item rows in Transfer",
            int(transfer_period.duplicated(subset=["Purchase Order", "Purchase Order Item"]).sum()),
            "The same PO line arrives more than once",
        ))
        period_gap = int(
            (pd.to_numeric(sales_period["Period"], errors="coerce") != sales_period["Month"].dt.month).sum()
            + (pd.to_numeric(transfer_period["Period"], errors="coerce") != transfer_period["Month"].dt.month).sum()
        )
        checks.append((
            "Rows whose Period disagrees with their document month",
            period_gap,
            "Billing-date rule: the month of the document decides, not the typed Period",
        ))

        checks_df = pd.DataFrame(checks, columns=["Check", "Rows that break it", "What it means"])
        st.dataframe(checks_df, hide_index=True, use_container_width=True)

        st.divider()
        st.markdown(summary_title("Fuel and municipality basis"), unsafe_allow_html=True)
        basis = []
        for period in val_periods:
            price_row = fuel_in[pd.to_numeric(fuel_in["Period"], errors="coerce") == period]
            avg_price = float(price_row["Avg. Price"].dropna().iloc[0]) if price_row["Avg. Price"].notna().any() else np.nan
            retail = float(price_row["Fuel Price"].dropna().iloc[0]) if price_row["Fuel Price"].notna().any() else np.nan
            plant_price = float(price_row["Plant Price"].dropna().iloc[0]) if price_row["Plant Price"].notna().any() else np.nan
            plant_qty = float(price_row["Plant Qty"].dropna().iloc[0]) if price_row["Plant Qty"].notna().any() else np.nan
            sales_p = sales[sales["Period No"] == period]
            transfer_p = transfer[transfer["Period No"] == period]
            litres = float(pd.to_numeric(sales_p["Fuel in liters"], errors="coerce").fillna(0).sum()
                           + pd.to_numeric(transfer_p["Fuel in liters"], errors="coerce").fillna(0).sum())
            bought = float(fuel_in.loc[fuel_in["Period.1"] == period, "Qty (Lt)"].sum())
            detail = float(muni_in.loc[muni_in["Period"] == period, "Amount"].sum())
            basis.append({
                "Period": month_label(sales_p["Month"].dropna().iloc[0]),
                "Avg. Price used (ETB/L)": avg_price,
                "Plant Price (ETB/L)": plant_price,
                "Plant Qty (L)": plant_qty,
                "Retail reference (ETB/L)": retail,
                "Litres consumed": litres,
                "Litres in purchase ledger": bought,
                "Municipality detail (ETB)": detail,
                "Municipality allocated (ETB)": float(
                    pd.to_numeric(sales_p["Municipality Cost"], errors="coerce").fillna(0).sum()
                    + pd.to_numeric(transfer_p["Municipality Cost"], errors="coerce").fillna(0).sum()
                ),
            })
        st.dataframe(
            pd.DataFrame(basis),
            column_config={
                "Avg. Price used (ETB/L)": st.column_config.NumberColumn(format="%,.2f"),
                "Plant Price (ETB/L)": st.column_config.NumberColumn(format="%,.2f"),
                "Plant Qty (L)": st.column_config.NumberColumn(format="%,.0f"),
                "Retail reference (ETB/L)": st.column_config.NumberColumn(format="%,.2f"),
                "Litres consumed": st.column_config.NumberColumn(format="%,.0f"),
                "Litres in purchase ledger": st.column_config.NumberColumn(format="%,.0f"),
                "Municipality detail (ETB)": st.column_config.NumberColumn(format="%,.0f"),
                "Municipality allocated (ETB)": st.column_config.NumberColumn(format="%,.0f"),
            },
            hide_index=True,
            use_container_width=True,
        )
if tab_validation is not None:
    with tab_validation:
        render_validation()
