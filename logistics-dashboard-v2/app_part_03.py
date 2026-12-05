import html
def ordered_brands(values):
    present = {str(v) for v in pd.Series(values).dropna().unique()}
    ordered = [b for b in BRAND_ORDER if b in present]
    ordered += sorted(present - set(ordered))
    return ordered
def fmt_num(value, decimals=0):
    if value is None or pd.isna(value):
        return "-"
    return f"{value:,.{decimals}f}"
def summary_table_html(df, bars=False, first_col="Sales Division", total_label="Total",
                       scale_max=None, bold_rows=()):
    columns = df.columns
    parts = ['<table class="sum-table">']
    if columns.nlevels == 2:
        parts.append("<thead><tr>")
        parts.append(f'<th rowspan="2">{html.escape(str(first_col))}</th>')
        for group in columns.get_level_values(0).unique():
            span = int((columns.get_level_values(0) == group).sum())
            parts.append(f'<th colspan="{span}">{html.escape(str(group))}</th>')
        parts.append("</tr><tr>")
        for _, sub in columns:
            parts.append(f"<th>{html.escape(str(sub))}</th>")
        parts.append("</tr></thead>")
    else:
        parts.append("<thead><tr>")
        parts.append(f"<th>{html.escape(str(first_col))}</th>")
        parts.extend(f"<th>{html.escape(str(c))}</th>" for c in columns)
        parts.append("</tr></thead>")

    maxima = {}
    if bars:
        if scale_max is not None:
            # One shared scale, so the same ETB value always gets the same
            # colour and bar length in every table.
            maxima = {col: scale_max for col in columns}
        else:
            body = df.drop(index=total_label, errors="ignore")
            for col in columns:
                maxima[col] = pd.to_numeric(body[col], errors="coerce").max()

    parts.append("<tbody>")
    for idx, row in df.iterrows():
        cls = ' class="total"' if idx == total_label else (' class="bold"' if idx in bold_rows else "")
        parts.append(f"<tr{cls}><td>{html.escape(str(idx))}</td>")
        for col in columns:
            value = row[col]
            if bars:
                top = maxima.get(col)
                pct = 0.0
                if top and not pd.isna(value):
                    pct = max(0.0, min(100.0, float(value) / float(top) * 100))
                fill, edge = bar_fill(pct)
                outline = f"border:1px solid {edge};" if pct > 0 else ""
                parts.append(
                    f'<td class="bar-cell"><div class="bar" style="width:{pct:.1f}%;'
                    f'background:{fill};{outline}"></div>'
                    f"<span>{fmt_num(value)}</span></td>"
                )
            else:
                parts.append(f"<td>{fmt_num(value)}</td>")
        parts.append("</tr>")
    parts.append("</tbody></table>")
    return '<div class="sum-scroll">' + "".join(parts) + "</div>"
def cost_volume_tables(df):
    """Cost and crate tables laid out as Total Moved | Sales | Transfer."""
    divisions = ordered_divisions(df["Division"])
    cost_parts, vol_parts = {}, {}
    for label in SUMMARY_GROUPS:
        frame = df if label == "Total Moved" else df[df["Source"] == label]
        cost = frame.groupby("Division").agg(**{
            "Total Cost": ("Total Cost", "sum"),
            "Own Truck Cost": ("Own Truck Cost", "sum"),
            "Third Party Cost": ("Third Party Cost", "sum"),
        }).reindex(divisions)
        own = frame[frame["Truck Type"] == "Own Truck"].groupby("Division")["Vol in Crt"].sum().reindex(divisions)
        third = frame[frame["Truck Type"] == "Third Party"].groupby("Division")["Vol in Crt"].sum().reindex(divisions)
        vol = pd.DataFrame({
            "Total Crates": own.fillna(0) + third.fillna(0),
            "Own Truck": own.fillna(0),
            "Third Party": third.fillna(0),
        })
        cost_parts[label] = cost.fillna(0)
        vol_parts[label] = vol

    cost_tbl = pd.concat(cost_parts, axis=1)
    vol_tbl = pd.concat(vol_parts, axis=1)
    cost_tbl.loc["Total"] = cost_tbl.sum()
    vol_tbl.loc["Total"] = vol_tbl.sum()

    cpc_parts = {}
    for label in SUMMARY_GROUPS:
        cpc_parts[label] = pd.DataFrame({
            "Total Cost": cost_parts[label]["Total Cost"] / vol_parts[label]["Total Crates"].replace(0, np.nan),
            "Own Truck Cost": cost_parts[label]["Own Truck Cost"] / vol_parts[label]["Own Truck"].replace(0, np.nan),
            "Third Party Cost": cost_parts[label]["Third Party Cost"] / vol_parts[label]["Third Party"].replace(0, np.nan),
        })
    cpc_tbl = pd.concat(cpc_parts, axis=1)
    for label, total_col, vol_col in [
        ("Total Moved", "Total Cost", "Total Crates"),
        ("Sales", "Total Cost", "Total Crates"),
        ("Transfer", "Total Cost", "Total Crates"),
    ]:
        cpc_tbl.loc["Total", (label, "Total Cost")] = (
            cost_tbl.loc["Total", (label, total_col)] / vol_tbl.loc["Total", (label, vol_col)]
        )
        cpc_tbl.loc["Total", (label, "Own Truck Cost")] = (
            cost_tbl.loc["Total", (label, "Own Truck Cost")] / vol_tbl.loc["Total", (label, "Own Truck")]
        )
        cpc_tbl.loc["Total", (label, "Third Party Cost")] = (
            cost_tbl.loc["Total", (label, "Third Party Cost")] / vol_tbl.loc["Total", (label, "Third Party")]
        )
    return cost_tbl, vol_tbl, cpc_tbl
def brand_tables(df):
    """Division rows x brand columns, as in the workbook's brand summary."""
    divisions = ordered_divisions(df["Division"])
    brands = ordered_brands(df["Brand"])
    cost = df.pivot_table(index="Division", columns="Brand", values="Total Cost", aggfunc="sum")
    vol = df.pivot_table(index="Division", columns="Brand", values="Vol in Crt", aggfunc="sum")
    cost = cost.reindex(index=divisions, columns=brands).fillna(0)
    vol = vol.reindex(index=divisions, columns=brands).fillna(0)
    cpc = cost.div(vol.replace(0, np.nan))

    cost.loc["Grand Total"] = cost.sum()
    vol.loc["Grand Total"] = vol.sum()
    cpc.loc["Grand Total"] = cost.sum() / vol.sum().replace(0, np.nan)

    return cost.replace(0, np.nan), vol.replace(0, np.nan), cpc
def office_tables(df):
    """Cost, crates, distance and cost per crate per sales office, by brand.

    The Summary sheet's lower blocks, rebuilt from the chosen month: one row per
    sales office, grouped under its sales division, one column per brand.
    """
    d = df.copy()
    d["Office"] = d["District"].astype(str).str.strip()
    d = d[~d["Office"].isin(["", "nan", "None", "<NA>", "NaT"])]
    if d.empty:
        empty = pd.DataFrame()
        return empty, empty, empty, empty, []

    brands = ordered_brands(d["Brand"])
    index = ["Division", "Office"]
    cost = (
        d.pivot_table(index=index, columns="Brand", values="Total Cost", aggfunc="sum")
        .reindex(columns=brands).fillna(0)
    )
    vol = (
        d.pivot_table(index=index, columns="Brand", values="Vol in Crt", aggfunc="sum")
        .reindex(columns=brands).fillna(0)
    )
    km = load_round_km()
    dist = pd.Series(
        [float(km.get(str(office).strip().upper(), 0) or 0) for _, office in cost.index],
        index=cost.index,
    )
    cpc = cost.div(vol.replace(0, np.nan))

    rank = {name: i for i, name in enumerate(DIVISION_ORDER)}
    keys = pd.DataFrame(
        {"division": [k[0] for k in cost.index], "office": [k[1] for k in cost.index]},
        index=cost.index,
    )
    keys["rank"] = keys["division"].map(rank).fillna(len(rank))
    order = list(keys.sort_values(["rank", "division", "office"]).index)
    return cost.loc[order], vol.loc[order], cpc.loc[order], dist.loc[order], order
def grid_html(headers, rows, total_row=None):
    """A simple grid: two label columns on the left, then the numbers.

    Consecutive rows in the same division share one merged cell, as they do in
    the moment-end sheet, instead of leaving the division blank underneath.
    """
    parts = ['<div class="sum-scroll"><table class="sum-table"><thead><tr>']
    parts.extend(f"<th>{html.escape(str(h))}</th>" for h in headers)
    parts.append("</tr></thead><tbody>")
    i = 0
    while i < len(rows):
        row = rows[i]
        span = 1
        while i + span < len(rows) and rows[i + span][0] == row[0]:
            span += 1
        group = f' rowspan="{span}"' if span > 1 else ""
        cells = lambda r: f'<td class="left">{html.escape(str(r[1]))}</td>' + "".join(
            f"<td>{html.escape(str(cell))}</td>" for cell in r[2:]
        )
        parts.append(f'<tr><td{group} class="group">{html.escape(str(row[0]))}</td>' + cells(row) + "</tr>")
        for extra in rows[i + 1:i + span]:
            parts.append("<tr>" + cells(extra) + "</tr>")
        i += span
    if total_row is not None:
        parts.append(
            f'<tr class="total"><td>{html.escape(str(total_row[0]))}</td><td class="left"></td>'
            + "".join(f"<td>{html.escape(str(cell))}</td>" for cell in total_row[2:])
            + "</tr>"
        )
    parts.append("</tbody></table></div>")
    return "".join(parts)
def change_cell(prev, cur):
    change = (cur - prev) / prev if prev not in (0, None) and not pd.isna(prev) else np.nan
    return change
def compare_html(rows, prev_label, cur_label, decimals=0):
    parts = [
        '<table class="sum-table"><thead><tr><th>Metric</th>',
        f"<th>{html.escape(str(prev_label))}</th><th>{html.escape(str(cur_label))}</th><th>% Change</th></tr></thead><tbody>",
    ]
    for row in rows:
        # A row may carry its own decimals as a fourth item, so one table can
        # mix whole-number counts with one- and two-decimal rates.
        label, prev, cur = row[0], row[1], row[2]
        row_decimals = row[3] if len(row) > 3 else decimals
        change = change_cell(prev, cur)
        css = ""
        if not pd.isna(change):
            css = ' class="down"' if change < 0 else ' class="up"'
        change_text = "-" if pd.isna(change) else f"{change:+.1%}"
        parts.append(
            f"<tr><td>{html.escape(str(label))}</td><td>{fmt_num(prev, row_decimals)}</td>"
            f"<td>{fmt_num(cur, row_decimals)}</td><td{css}>{change_text}</td></tr>"
        )
    parts.append('</tbody></table>')
    return '<div class="sum-scroll">' + "".join(parts) + "</div>"
def band_table_html(groups, rows, label_header=""):
    """A compact grid with grouped column headers, as in the emailed Summary.

    `groups` is a list of (header, sub_headers): a group that carries
    sub-headers (one per month) spans them on the first header row, a group
    with none takes a single column. `rows` is a list of (label, cells), and a
    row ending in "total" is painted in the gold total band.
    """
    top = [f'<th rowspan="2">{html.escape(str(label_header))}</th>']
    sub = []
    for label, subs in groups:
        if subs:
            top.append(f'<th colspan="{len(subs)}">{html.escape(str(label))}</th>')
            sub.extend(f"<th>{html.escape(str(s))}</th>" for s in subs)
        else:
            top.append(f'<th rowspan="2">{html.escape(str(label))}</th>')
    parts = ['<div class="sum-scroll"><table class="sum-table"><thead><tr>']
    parts.extend(top)
    parts.append("</tr>")
    if sub:
        parts.append("<tr>")
        parts.extend(sub)
        parts.append("</tr>")
    parts.append("</thead><tbody>")
    for row in rows:
        label, cells = row[0], row[1]
        cls = ' class="total"' if len(row) > 2 and row[2] == "total" else ""
        parts.append(f"<tr{cls}><td>{html.escape(str(label))}</td>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in cells) + "</tr>")
    parts.append("</tbody></table></div>")
    return "".join(parts)
def direction(delta):
    if pd.isna(delta) or abs(delta) < 0.0005:
        return "flat"
    return "up" if delta > 0 else "down"
def fixed_block(title, df, columns, headers, widths, decimals):
    lines = [title]
    lines.append("  " + f"{'':<24}" + "".join(f"{h:>{w}}" for h, w in zip(headers, widths)))
    for idx, row in df.iterrows():
        cells = []
        for col, width, dec in zip(columns, widths, decimals):
            value = row[col]
            cells.append(f"{'' if pd.isna(value) else f'{value:,.{dec}f}':>{width}}")
        lines.append("  " + f"{str(idx):<24}" + "".join(cells))
    return lines
