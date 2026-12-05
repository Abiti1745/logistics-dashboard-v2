import os
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit.logger import get_logger

st.set_page_config(page_title="Logistics Dashboard v2", layout="wide")

APP_DIR = Path(__file__).resolve().parent
MD_DIR = APP_DIR / "mdm"
INPUTS_DIR = APP_DIR / "inputs"

CHART_NAVY = "#0B3040"
CHART_AMBER = "#D97D0D"
CHART_FONT = "Calibri, Carlito, 'Segoe UI', Arial, Helvetica, sans-serif"

# ═══════════════════════════════════════════════════════════════
# 1. MDM LOADERS (from mdm/ folder)
# ═══════════════════════════════════════════════════════════════

def _read_mdm(name, sheet_name=0):
    p = MD_DIR / name
    if not p.is_file():
        return None
    try:
        return pd.read_excel(p, sheet_name=sheet_name, engine="calamine")
    except Exception:
        try:
            return pd.read_excel(p, sheet_name=sheet_name, engine="openpyxl")
        except Exception:
            return None

def _read_all(inputs_subdir):
    folder = INPUTS_DIR / inputs_subdir
    if not folder.is_dir():
        return pd.DataFrame()
    frames = []
    for f in sorted(folder.glob("*.xlsx")) + sorted(folder.glob("*.xls")):
        try:
            df = pd.read_excel(f, engine="calamine")
            frames.append(df)
        except Exception:
            try:
                df = pd.read_excel(f, engine="openpyxl")
                frames.append(df)
            except Exception:
                pass
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)

def load_area_mdm():
    area = _read_mdm("area_mdm.xlsx")
    if area is None:
        return {}, {}, {}, None
    area = area.copy()
    if "Plant" in area.columns:
        area["Plant"] = pd.to_numeric(area["Plant"], errors="coerce")
        area = area[area["Plant"] == 1601].copy() if (area["Plant"] == 1601).any() else area
    area["key"] = area["Sales District"].astype(str).str.strip().str.upper() if "Sales District" in area.columns else ""
    round_km = {}
    lkm = {}
    if "Sales District" in area.columns:
        if "Round Km" in area.columns:
            round_km = dict(zip(area["key"], pd.to_numeric(area["Round Km"], errors="coerce")))
        if "L/KM" in area.columns:
            lkm = dict(zip(area["key"], pd.to_numeric(area["L/KM"], errors="coerce")))
    sales_dist = {}
    if "SO ID" in area.columns:
        for _, row in area.iterrows():
            so_id = str(row.get("SO ID", "")).strip().upper()
            sd_id = str(row.get("Sales District ID", "")).strip().upper() if "Sales District ID" in area.columns else ""
            div = str(row.get("Division", "")).strip().upper() if "Division" in area.columns else ""
            if so_id and so_id not in ("NAN", "NONE", ""):
                sales_dist[so_id] = {"sales_district_id": sd_id, "division": div}
    return round_km, lkm, sales_dist, area

def load_truck_mdm():
    tm = _read_mdm("truck_mdm.xlsx")
    if tm is None:
        return {}
    truck = {}
    pn_col = "Plate No." if "Plate No." in tm.columns else ("Plate No" if "Plate No" in tm.columns else None)
    name_col = "Truck" if "Truck" in tm.columns else None
    if pn_col and name_col:
        for _, row in tm.iterrows():
            pn = str(row[pn_col]).strip()
            tn = str(row[name_col]).strip()
            if pn and tn and pn.lower() not in ("nan", "none", ""):
                truck[pn] = tn
    return truck

def load_division_mdm():
    dm = _read_mdm("division_mdm.xlsx")
    if dm is None:
        return {}
    div = {}
    plant_col = "Plant" if "Plant" in dm.columns else None
    name_col = "Division Name" if "Division Name" in dm.columns else ("Division" if "Division" in dm.columns else None)
    if plant_col and name_col:
        for _, row in dm.iterrows():
            try:
                plant = int(row[plant_col])
            except Exception:
                continue
            div[plant] = str(row[name_col]).strip()
    return div

def load_customer_mdm():
    cm = _read_mdm("customer_mdm.xlsx")
    if cm is None:
        return {}
    cust = {}
    c_col = "Customer" if "Customer" in cm.columns else None
    d_col = "Delivery Mode" if "Delivery Mode" in cm.columns else ("DeliveryMode" if "DeliveryMode" in cm.columns else None)
    if c_col and d_col:
        for _, row in cm.iterrows():
            customer = str(row[c_col]).strip()
            dm = str(row[d_col]).strip()
            if customer and dm and customer.lower() not in ("nan", "none", ""):
                cust[customer] = dm
    return cust

def load_rate_table():
    rt = _read_mdm("rate.xlsx")
    if rt is None:
        return {}
    rate = {}
    origin_col = "Origin" if "Origin" in rt.columns else None
    plant_col = "Plant" if "Plant" in rt.columns else None
    crt_col = "Full Truck - Crt" if "Full Truck - Crt" in rt.columns else None
    keg_col = "Full Truck - Keg" if "Full Truck - Keg" in rt.columns else None
    fr_col = "Final Rate/Round Trip" if "Final Rate/Round Trip" in rt.columns else None
    if origin_col and plant_col:
        for _, row in rt.iterrows():
            origin = str(row[origin_col]).strip()
            try:
                plant = int(row[plant_col])
            except Exception:
                continue
            key = (origin, plant)
            rate[key] = {
                "Full Truck Crt": int(row[crt_col]) if crt_col and pd.notna(row[crt_col]) else 2000,
                "Full Truck Keg": int(row[keg_col]) if keg_col and pd.notna(row[keg_col]) else 800,
                "Final Rate RT": float(row[fr_col]) if fr_col and pd.notna(row[fr_col]) else np.nan,
            }
    return rate

ROUND_KM_PLANT = 1601
def load_round_km():
    area = _read_mdm("area_mdm.xlsx")
    if area is None:
        return {}
    area = area.copy()
    if "Plant" in area.columns:
        area["Plant"] = pd.to_numeric(area["Plant"], errors="coerce")
        if (area["Plant"] == ROUND_KM_PLANT).any():
            area = area[area["Plant"] == ROUND_KM_PLANT].copy()
    if "Sales District" not in area.columns:
        return {}
    area["key"] = area["Sales District"].astype(str).str.strip().str.upper()
    if "Round Km" not in area.columns:
        return {}
    area = area.dropna(subset=["Round Km"]).drop_duplicates("key")
    return dict(zip(area["key"], pd.to_numeric(area["Round Km"], errors="coerce")))

# ═══════════════════════════════════════════════════════════════
# 2. LOAD RAW INPUTS FROM FOLDERS
# ═══════════════════════════════════════════════════════════════

def load_sales():
    return _read_all("sales")

def load_transfer():
    return _read_all("transfer")

def load_maintenance():
    return _read_all("maintenance")

def load_fuel():
    return _read_all("fuel")

def load_labor():
    return _read_all("labor")

def load_municipality():
    return _read_all("municipality")

def load_rate_inputs():
    return _read_all("rate")

# ═══════════════════════════════════════════════════════════════
# 3. LOAD DATA (mirror original app_part_01 load_data)
# ═══════════════════════════════════════════════════════════════

MONTH_FMT = "%b %Y"
NEW_RULES_FROM = pd.Timestamp(2026, 11, 1)

def month_label(value):
    if isinstance(value, pd.Timestamp):
        return value.strftime(MONTH_FMT)
    return str(value)

def period_numbers(df):
    if "Period" in df.columns:
        return pd.to_numeric(df["Period"], errors="coerce")
    return pd.Series(np.nan, index=df.index)

def period_month(df, date_col):
    numbers = period_numbers(df)
    numbers = numbers.where(numbers.between(1, 12))
    dates = pd.to_datetime(df[date_col], errors="coerce")
    year = dates.dt.year
    year = year.fillna(year.mode().iloc[0] if year.notna().any() else pd.Timestamp.today().year)
    return pd.to_datetime({
        "year": year.astype(int),
        "month": numbers.fillna(dates.dt.month).fillna(1).astype(int),
        "day": 1,
    })

def month_column(df, date_col):
    dates = pd.to_datetime(df[date_col], errors="coerce")
    numbers = period_numbers(df)
    month = dates.dt.month.fillna(numbers.where(numbers.between(1, 12)))
    year = dates.dt.year.astype("float64")
    if year.notna().any():
        year = year.fillna(year.mode().iloc[0])
    else:
        year = year.fillna(pd.Timestamp.today().year)
    return pd.to_datetime({
        "year": year.astype(int),
        "month": month.fillna(1).astype(int),
        "day": 1,
    })

def load_data():
    sales = load_sales()
    transfer = load_transfer()
    raw_counts = {"sales_raw": len(sales), "transfer_raw": len(transfer)}

    if sales.empty and transfer.empty:
        return None, None, None, raw_counts

    # Drop blank template rows
    if "Billing Date" in sales.columns:
        sales = sales[pd.to_datetime(sales["Billing Date"], errors="coerce").notna()].copy()
    if "Posting Date (GI)" in transfer.columns:
        mask = pd.to_datetime(transfer["Posting Date (GI)"], errors="coerce").notna()
        if "Purchase Order" in transfer.columns:
            mask = mask | transfer["Purchase Order"].notna()
        transfer = transfer[mask].copy()

    # Sales numeric conversions
    for col in ["Own Cost", "Third Party Cost", "Vol in Crt", "Trips", "Distance Traveled",
                "Labor Cost", "Municipality Cost", "Fuel Cost", "Maintainance Cost",
                "Trailer Maintainance", "Depreciation", "Financing and Insurance",
                "Total Delivery Quantity", "Full Loaded Crates", "Full Loaded Kegs",
                "Invoiced Quantity"]:
        if col not in sales.columns:
            sales[col] = 0
        sales[col] = pd.to_numeric(sales[col], errors="coerce").fillna(0)
    sales["Total Cost"] = sales["Own Cost"] + sales["Third Party Cost"]
    sales["Cost per Crate"] = sales["Total Cost"] / sales["Vol in Crt"].replace(0, np.nan)
    sales["Period No"] = period_numbers(sales)
    if "Billing Date" in sales.columns:
        sales["Month"] = month_column(sales, "Billing Date")
    else:
        sales["Month"] = period_month(sales, sales.columns[0] if len(sales.columns) else "Period")

    if "DD/SC" not in sales.columns:
        sales["DD/SC"] = ""
    sales["DD/SC"] = sales["DD/SC"].astype(str).str.strip().str.upper().replace({"NAN": "", "NONE": "", "<NA>": ""})
    if "Truck Category" not in sales.columns:
        sales["Truck Category"] = ""
    sales["Truck Category"] = sales["Truck Category"].astype(str).str.strip().str.upper().replace({"NAN": "", "NONE": "", "<NA>": ""})

    # Plate handling
    plate_src = "Plate No. Correction" if "Plate No. Correction" in sales.columns else ("Plate No." if "Plate No." in sales.columns else None)
    if plate_src:
        sales["Plate"] = sales[plate_src].astype(str).str.strip()
    else:
        if "Plate" not in sales.columns:
            sales["Plate"] = ""
        sales["Plate"] = sales["Plate"].astype(str).str.strip()

    # District name -> District
    if "District" not in sales.columns and "District Name" in sales.columns:
        sales["District"] = sales["District Name"]
    if "District Name" not in sales.columns and "District" in sales.columns:
        sales["District Name"] = sales["District"]

    # Transfer numeric conversions
    for col in ["Own Truck Cost", "Third Party Cost", "Vol in Crt", "Trips", "Distance Traveled",
                "Labor Cost", "Municipality Cost", "Fuel Cost", "Maintainance",
                "Depreciation", "Financing and Insurance", "Total Delivery Quantity",
                "Full Loaded Crates", "Full Loaded Kegs"]:
        if col not in transfer.columns:
            transfer[col] = 0
        transfer[col] = pd.to_numeric(transfer[col], errors="coerce").fillna(0)
    transfer["Total Cost"] = transfer["Own Truck Cost"] + transfer["Third Party Cost"]
    transfer["Cost per Crate"] = transfer["Total Cost"] / transfer["Vol in Crt"].replace(0, np.nan)
    transfer["Period No"] = period_numbers(transfer)
    if "Posting Date (GI)" in transfer.columns:
        gi_month = month_column(transfer, "Posting Date (GI)")
        transfer["Month"] = gi_month.where(gi_month >= NEW_RULES_FROM, period_month(transfer, "Posting Date (GI)"))
    else:
        transfer["Month"] = period_month(transfer, transfer.columns[0])

    if "DD/SC" not in transfer.columns:
        transfer["DD/SC"] = ""
    transfer["DD/SC"] = transfer["DD/SC"].astype(str).str.strip().str.upper().replace({"NAN": "", "NONE": "", "<NA>": ""})
    if "Truck Category" not in transfer.columns:
        transfer["Truck Category"] = ""
    transfer["Truck Category"] = transfer["Truck Category"].astype(str).str.strip().str.upper().replace({"NAN": "", "NONE": "", "<NA>": ""})

    plate_src_t = "Plate No. Correction" if "Plate No. Correction" in transfer.columns else ("Plate No." if "Plate No." in transfer.columns else None)
    if plate_src_t:
        transfer["Plate"] = transfer[plate_src_t].astype(str).str.strip()
    else:
        if "Plate" not in transfer.columns:
            transfer["Plate"] = ""
        transfer["Plate"] = transfer["Plate"].astype(str).str.strip()

    if "District" not in transfer.columns:
        transfer["District"] = ""

    # Division from sales_dist for sales (if Division missing)
    round_km, lkm, sales_dist, area = load_area_mdm()
    if "Division" not in sales.columns or sales["Division"].astype(str).str.strip().eq("").all():
        if "Sales Distr. Order" in sales.columns:
            sales["Division"] = sales["Sales Distr. Order"].apply(
                lambda x: sales_dist.get(str(x).strip().upper(), {}).get("division", "") if not pd.isna(x) else ""
            )
        elif "SO ID" in sales.columns:
            sales["Division"] = sales["SO ID"].apply(
                lambda x: sales_dist.get(str(x).strip().upper(), {}).get("division", "") if not pd.isna(x) else ""
            )

    # Combined
    common_cols = ["Month", "Period No", "Division", "District", "Brand", "Truck Type", "Truck Category", "DD/SC",
                   "Plate", "Labor Cost", "Municipality Cost", "Fuel Cost",
                   "Vol in Crt", "Trips", "Distance Traveled", "Own Truck Cost", "Third Party Cost", "Total Cost", "Cost per Crate"]
    # sales uses Own Cost -> Own Truck Cost
    sales_common = sales.copy()
    if "Own Cost" in sales_common.columns and "Own Truck Cost" not in sales_common.columns:
        sales_common = sales_common.rename(columns={"Own Cost": "Own Truck Cost"})
    if "District Name" in sales_common.columns and "District" not in sales_common.columns:
        sales_common = sales_common.rename(columns={"District Name": "District"})
    for c in common_cols:
        if c not in sales_common.columns:
            sales_common[c] = 0 if c not in ("Month", "Division", "District", "Brand", "Truck Type", "Truck Category", "DD/SC", "Plate") else ""
    sales_common = sales_common[common_cols].copy()
    sales_common["Source"] = "Sales"

    transfer_common = transfer.copy()
    for c in common_cols:
        if c not in transfer_common.columns:
            transfer_common[c] = 0 if c not in ("Month", "Division", "District", "Brand", "Truck Type", "Truck Category", "DD/SC", "Plate") else ""
    transfer_common = transfer_common[common_cols].copy()
    transfer_common["Source"] = "Transfer"

    combined = pd.concat([sales_common, transfer_common], ignore_index=True)

    raw_counts["sales_used"] = len(sales)
    raw_counts["transfer_used"] = len(transfer)
    return sales, transfer, combined, raw_counts

# Execute load
_loaded = load_data()
if _loaded[0] is not None:
    sales, transfer, combined, RAW_COUNTS = _loaded
else:
    sales = pd.DataFrame()
    transfer = pd.DataFrame()
    combined = pd.DataFrame()
    RAW_COUNTS = {"sales_raw": 0, "transfer_raw": 0, "sales_used": 0, "transfer_used": 0}

# MDM handles
round_km, lkm, sales_dist, area_mdm = load_area_mdm()
truck_mdm = load_truck_mdm()
division_mdm = load_division_mdm()
customer_mdm = load_customer_mdm()
rate_table = load_rate_table()

PLATE_COL = "Plate No. Correction" if "Plate No. Correction" in getattr(sales, "columns", []) else ("Plate No." if "Plate No." in getattr(sales, "columns", []) else "Plate")

# ═══════════════════════════════════════════════════════════════
# 4. HELPERS
# ═══════════════════════════════════════════════════════════════

def apply_filter(df, col, choice):
    if choice == "All":
        return df
    return df[df[col] == choice]

def apply_month(df, choice):
    if isinstance(choice, pd.Timestamp):
        return df[df["Month"] == choice]
    return df

def month_options(*frames):
    months = set()
    for frame in frames:
        if frame is not None and "Month" in frame.columns:
            months |= set(frame["Month"].dropna().unique())
    return sorted(months)

def tab_filters(df, prefix, division_label="Division"):
    divisions = sorted(df["Division"].dropna().unique()) if "Division" in df.columns else []
    brands = sorted(df["Brand"].dropna().unique()) if "Brand" in df.columns else []
    truck_types = sorted(df["Truck Type"].dropna().unique()) if "Truck Type" in df.columns else []

    c1, c2, c3 = st.columns(3)
    sel_division = c1.selectbox(division_label, ["All"] + list(divisions), key=f"{prefix}_division")
    sel_brand = c2.selectbox("Brand", ["All"] + list(brands), key=f"{prefix}_brand")
    sel_truck = c3.selectbox("Truck Type", ["All"] + list(truck_types), key=f"{prefix}_truck")

    out = df.copy()
    out = apply_filter(out, "Division", sel_division)
    out = apply_filter(out, "Brand", sel_brand)
    out = apply_filter(out, "Truck Type", sel_truck)
    return out

def blended_rate(df, group_cols):
    out = df.groupby(group_cols, as_index=False).agg(
        **{
            "Total Cost": ("Total Cost", "sum"),
            "Vol in Crt": ("Vol in Crt", "sum"),
            "Distance Traveled": ("Distance Traveled", "sum"),
        }
    )
    out["Cost per Crate"] = out["Total Cost"] / out["Vol in Crt"].replace(0, np.nan)
    out["Cost per Km"] = out["Total Cost"] / out["Distance Traveled"].replace(0, np.nan)
    return out

def blend_by_month(df):
    out = blended_rate(df, "Month").sort_values("Month")
    out["Month Label"] = out["Month"].dt.strftime(MONTH_FMT)
    return out

def format_currency(value):
    abs_value = abs(value)
    if abs_value >= 1_000_000_000:
        return f"{value / 1_000_000_000:,.2f}B ETB"
    elif abs_value >= 1_000_000:
        return f"{value / 1_000_000:,.2f}M ETB"
    elif abs_value >= 1_000:
        return f"{value / 1_000:,.1f}K ETB"
    return f"{value:,.0f} ETB"

def kpi_row(df):
    trips_own = df[df["Truck Type"] == "Own Truck"]["Trips"].sum() if "Truck Type" in df.columns else 0
    trips_third = df[df["Truck Type"] == "Third Party"]["Trips"].sum() if "Truck Type" in df.columns else 0
    volume = df["Vol in Crt"].sum() if "Vol in Crt" in df.columns else 0
    total_cost = df["Total Cost"].sum() if "Total Cost" in df.columns else 0
    avg_cpc = total_cost / volume if volume > 0 else 0

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Trips (Own Truck)", f"{trips_own:,.0f}")
    col2.metric("Trips (Third Party)", f"{trips_third:,.0f}")
    col3.metric("Total Volume (Crt)", f"{volume:,.0f}")
    col4.metric("Total Cost", format_currency(total_cost))
    col5.metric("Avg Cost / Crate", f"{avg_cpc:,.2f} ETB")

def csv_bytes(df):
    out = df.copy()
    if "Month" in out.columns:
        try:
            out["Month"] = out["Month"].dt.strftime(MONTH_FMT)
        except Exception:
            pass
    return out.to_csv(index=False).encode("utf-8")

def download_csv(df, file_name, label, key):
    st.download_button(label, csv_bytes(df), file_name=file_name, mime="text/csv", key=key)

def cost_per_crate_split(df, group_col):
    overall = blended_rate(df, group_col).rename(columns={"Cost per Crate": "Total Cost/Crate"})
    by_truck = blended_rate(df, [group_col, "Truck Type"]).rename(columns={"Cost per Crate": "CPC"})
    pivot = by_truck.pivot(index=group_col, columns="Truck Type", values="CPC")
    for col in ["Own Truck", "Third Party"]:
        if col not in pivot.columns:
            pivot[col] = np.nan
    pivot = pivot.rename(columns={"Own Truck": "Own Truck Cost/Crate",
                                  "Third Party": "Third Party Cost/Crate"}).reset_index()
    result = overall.merge(
        pivot[[group_col, "Own Truck Cost/Crate", "Third Party Cost/Crate"]],
        on=group_col, how="left",
    )
    return result[[group_col, "Total Cost", "Vol in Crt",
                   "Own Truck Cost/Crate", "Third Party Cost/Crate", "Total Cost/Crate"]]

# ═══════════════════════════════════════════════════════════════
# 5. LOAD INPUTS (from folders) for validation
# ═══════════════════════════════════════════════════════════════

def load_inputs():
    labor = load_labor()
    maint = load_maintenance()
    fuel = load_fuel()
    muni = load_municipality()
    dep = _read_all("depreciation") if (INPUTS_DIR / "depreciation").is_dir() else (_read_all("depreciation_and_financing") if (INPUTS_DIR / "depreciation_and_financing").is_dir() else None)
    trucks = _read_all("owntrucks") if (INPUTS_DIR / "owntrucks").is_dir() else (_read_all("own_trucks") if (INPUTS_DIR / "own_trucks").is_dir() else None)
    # normalize
    if not labor.empty:
        if "Amount" in labor.columns:
            labor["Amount"] = pd.to_numeric(labor["Amount"], errors="coerce")
        if "Period" in labor.columns:
            labor["Period"] = pd.to_numeric(labor["Period"], errors="coerce")
    if not maint.empty:
        if "Amount" in maint.columns:
            maint["Amount"] = pd.to_numeric(maint["Amount"], errors="coerce")
        if "Period" in maint.columns:
            maint["Period"] = pd.to_numeric(maint["Period"], errors="coerce")
    if not fuel.empty:
        for c in ["Cost", "Qty (Lt)", "Avg. Price", "Fuel Price", "Plant Price", "Plant Qty", "Market Price", "Market Qty", "Period", "Period.1"]:
            if c in fuel.columns:
                fuel[c] = pd.to_numeric(fuel[c], errors="coerce")
    if not muni.empty:
        if "Amount" in muni.columns:
            muni["Amount"] = pd.to_numeric(muni["Amount"], errors="coerce")
        if "Period" in muni.columns:
            muni["Period"] = pd.to_numeric(muni["Period"], errors="coerce")
    if dep is not None and not dep.empty:
        for c in ["Monthly Depreciation", "Monthly Financing (Distributed)", "Monthly Insurance"]:
            if c in dep.columns:
                dep[c] = pd.to_numeric(dep[c], errors="coerce")
    if trucks is not None and not trucks.empty:
        for c in ["Period", "Period.1", "Total Distance Traveled", "Total Distance Traveled.1"]:
            if c in trucks.columns:
                trucks[c] = pd.to_numeric(trucks[c], errors="coerce")
    return labor, maint, fuel, dep, muni, trucks

labor_in, maint_in, fuel_in, dep_in, muni_in, trucks_in = load_inputs()

def recon_rows(period):
    sales_p = sales[sales["Period No"] == period] if "Period No" in sales.columns else sales
    transfer_p = transfer[transfer["Period No"] == period] if "Period No" in transfer.columns else transfer

    def alloc(df, col):
        if col not in df.columns:
            return 0.0
        return float(pd.to_numeric(df[col], errors="coerce").fillna(0).sum())

    labor_pool = float(labor_in.loc[labor_in["Period"] == period, "Amount"].sum()) if (labor_in is not None and not labor_in.empty and "Period" in labor_in.columns) else 0.0
    maint_pool = float(maint_in.loc[maint_in["Period"] == period, "Amount"].sum()) if (maint_in is not None and not maint_in.empty and "Period" in maint_in.columns) else 0.0
    fuel_cost = float(fuel_in.loc[fuel_in["Period.1"] == period, "Cost"].sum()) if (fuel_in is not None and not fuel_in.empty and "Period.1" in fuel_in.columns) else (float(fuel_in.loc[fuel_in["Period"] == period, "Cost"].sum()) if (fuel_in is not None and not fuel_in.empty and "Period" in fuel_in.columns and "Cost" in fuel_in.columns) else 0.0)
    dep_pool = 0.0
    fin_pool = 0.0
    if dep_in is not None and not dep_in.empty:
        for c in ["Monthly Depreciation"]:
            if c in dep_in.columns:
                dep_pool += float(pd.to_numeric(dep_in[c], errors="coerce").fillna(0).sum())
        for c in ["Monthly Financing (Distributed)", "Monthly Insurance"]:
            if c in dep_in.columns:
                fin_pool += float(pd.to_numeric(dep_in[c], errors="coerce").fillna(0).sum())
    muni_pool = float(muni_in.loc[muni_in["Period"] == period, "Amount"].sum()) if (muni_in is not None and not muni_in.empty and "Period" in muni_in.columns) else 0.0

    return [
        ("Labor", labor_pool,
         alloc(sales_p, "Labor Cost") + alloc(transfer_p, "Labor Cost"),
         "Idle trucks' labor to be prorated over own-truck distance"),
        ("Maintenance (truck + trailer)", maint_pool,
         alloc(sales_p, "Maintainance Cost") + alloc(sales_p, "Trailer Maintainance")
         + alloc(transfer_p, "Maintainance"),
         "Idle trucks' maintenance to be prorated over own-truck distance"),
        ("Depreciation", dep_pool,
         alloc(sales_p, "Depreciation") + alloc(transfer_p, "Depreciation"),
         "Charge to the plate every month, moving or not"),
        ("Financing + insurance", fin_pool,
         alloc(sales_p, "Financing and Insurance") + alloc(transfer_p, "Financing and Insurance"),
         "Charge to the plate every month, moving or not"),
        ("Municipality", muni_pool,
         alloc(sales_p, "Municipality Cost") + alloc(transfer_p, "Municipality Cost"),
         "Pool built from the detail rows, allocated by distance"),
    ]

def truck_km_block(frame, period, period_col, plate_col, km_col):
    if frame is None or frame.empty or period_col not in frame.columns:
        return pd.Series(dtype=float)
    block = frame.loc[frame[period_col] == period, [plate_col, km_col]].dropna(subset=[plate_col])
    return block.groupby(plate_col)[km_col].sum()

def truck_km(period):
    if trucks_in is None or trucks_in.empty:
        return pd.Series(dtype=float)
    km = truck_km_block(trucks_in, period, "Period", "Plates", "Total Distance Traveled")
    if "Plates.1" in trucks_in.columns:
        ev = truck_km_block(trucks_in, period, "Period.1", "Plates.1", "Total Distance Traveled.1")
        km = km.add(ev, fill_value=0)
    return km

def idle_plates(periods):
    rows = []
    for period in periods:
        if labor_in is None or labor_in.empty:
            continue
        labor_plate = labor_in.loc[labor_in["Period"] == period].groupby("Plate No.")["Amount"].sum() if "Plate No." in labor_in.columns else pd.Series(dtype=float)
        labor_plate.index = labor_plate.index.astype(str).str.strip()
        maint_plate = maint_in.loc[maint_in["Period"] == period].groupby("Plate No.")["Amount"].sum() if (maint_in is not None and not maint_in.empty and "Plate No." in maint_in.columns) else pd.Series(dtype=float)
        maint_plate.index = maint_plate.index.astype(str).str.strip()
        km_plate = truck_km(period)
        km_plate.index = km_plate.index.astype(str).str.strip()
        dep_plate = pd.Series(dtype=float)
        fin_plate = pd.Series(dtype=float)
        if dep_in is not None and not dep_in.empty and "Plate No." in dep_in.columns:
            dep_plate = dep_in.set_index("Plate No.")["Monthly Depreciation"] if "Monthly Depreciation" in dep_in.columns else pd.Series(dtype=float)
            fin_cols = [c for c in ["Monthly Financing (Distributed)", "Monthly Insurance"] if c in dep_in.columns]
            if fin_cols:
                fin_plate = dep_in.set_index("Plate No.")[fin_cols].sum(axis=1)

        for plate in sorted(set(labor_plate.index) | set(maint_plate.index)):
            km = km_plate.get(plate, 0)
            km = 0.0 if pd.isna(km) else float(km)
            if km > 0:
                continue
            rows.append({
                "Period": int(period),
                "Plate No.": plate,
                "Labor": float(labor_plate.get(plate, 0) or 0),
                "Maintenance": float(maint_plate.get(plate, 0) or 0),
                "Depreciation": float(dep_plate.get(plate, 0) or 0) if hasattr(dep_plate, "get") else 0.0,
                "Financing + insurance": float(fin_plate.get(plate, 0) or 0) if hasattr(fin_plate, "get") else 0.0,
                "KM Traveled": km,
            })
    return pd.DataFrame(rows)

# ═══════════════════════════════════════════════════════════════
# 6. ADMIN / SIDEBAR
# ═══════════════════════════════════════════════════════════════

ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")
if not ADMIN_PASSWORD:
    try:
        ADMIN_PASSWORD = st.secrets.get("ADMIN_PASSWORD")
    except FileNotFoundError:
        ADMIN_PASSWORD = None
    except Exception:
        ADMIN_PASSWORD = None

with st.sidebar:
    st.markdown("#### Admin access")
    if ADMIN_PASSWORD:
        _admin_entry = st.text_input(
            "Admin password", type="password", key="admin_password",
            help="Only the administrator needs this. Everyone else can leave it empty.",
        )
    else:
        _admin_entry = ""
        st.caption("Admin access is disabled until ADMIN_PASSWORD is configured.")

if ADMIN_PASSWORD:
    @st.dialog("Admin access")
    def _admin_dialog():
        _pw = st.text_input("Admin password", type="password", key="admin_pw_dialog")
        if st.button("Unlock", key="admin_unlock_btn"):
            st.session_state["admin_password"] = _pw
            st.rerun()

    if st.button("Admin access", key="admin_access_btn",
                 help="Enter the admin password to unlock admin features."):
        _admin_dialog()

IS_ADMIN = bool(st.session_state.get("admin_password", _admin_entry if ADMIN_PASSWORD else "")) and \
    st.session_state.get("admin_password", _admin_entry if ADMIN_PASSWORD else "") == ADMIN_PASSWORD

st.markdown(
    f"""<style>
    [role=\"tablist\"] {{gap: 4px !important;}}
    [data-testid=\"stTab\"] {{padding-left: 8px !important; padding-right: 8px !important;}}
    [data-testid=\"stTab\"] p {{font-size: 0.92rem; margin: 0;}}
    @media (max-width: 640px) {{
      [role=\"tablist\"] {{gap: 0 !important;}}
      [data-testid=\"stTab\"] {{padding-left: 4px !important; padding-right: 4px !important;}}
      [data-testid=\"stTab\"] p {{font-size: 0.78rem;}}
    }}
    </style>""",
    unsafe_allow_html=True,
)

st.title("Logistics Operations Dashboard v2")
st.caption("Source: raw inputs (inputs/) + MDM lookup tables (mdm/)")

# Month selection
if combined is not None and not combined.empty and "Month" in combined.columns:
    MONTHS = month_options(sales, transfer)
else:
    MONTHS = []

h1, h2 = st.columns([1, 3])
sel_month = h1.selectbox(
    "Month", ["All periods"] + (MONTHS if MONTHS else []),
    format_func=month_label, key="global_month",
    help="Months come from the input data.",
)
period_label = month_label(sel_month) if not isinstance(sel_month, str) else sel_month
if isinstance(sel_month, str):
    period_label = sel_month

# Filter by month (datasets filtered in app_part_02)
h2.caption(f"Showing **{period_label}**. Changing the month updates every tab below.")

if sales.empty and transfer.empty:
    st.info("No input data found. Place raw Excel files in inputs/sales and inputs/transfer.")
    st.stop()


# Chart helpers (mirroring original)
def tidy_chart(fig, value_title=None, category_title=None, horizontal=False, height=340):
    fig.update_layout(
        template="plotly_white", height=height, showlegend=False,
        margin=dict(l=6, r=20, t=14, b=6),
        font=dict(size=13, family=CHART_FONT, color=CHART_NAVY),
        plot_bgcolor="white", paper_bgcolor="white", bargap=0.35,
        hoverlabel=dict(font=dict(family=CHART_FONT, size=13)),
    )
    axis_font = dict(size=12, color=CHART_NAVY)
    title_font = dict(size=13, color=CHART_NAVY)
    fig.update_xaxes(showgrid=False, zeroline=False, tickformat=", .0f".replace(" ", ""), automargin=True,
                     color=CHART_NAVY, tickfont=axis_font, title_font=title_font,
                     linecolor="#7C97A3", linewidth=1)
    fig.update_yaxes(gridcolor="#C9D8DF", zeroline=False, tickformat=", .0f".replace(" ", ""), automargin=True,
                     color=CHART_NAVY, tickfont=axis_font, title_font=title_font)
    if horizontal:
        if value_title: fig.update_xaxes(title_text=value_title)
        if category_title: fig.update_yaxes(title_text=category_title)
    else:
        if value_title: fig.update_yaxes(title_text=value_title)
        if category_title: fig.update_xaxes(title_text=category_title)
    for trace in fig.data:
        if trace.type == "scatter":
            line_color = (trace.line.color if trace.line else None) or CHART_NAVY
            trace.line.color = line_color; trace.line.width = 3
            trace.marker.size = 10; trace.marker.line = dict(width=2, color="white")
            trace.marker.color = line_color
        elif trace.type == "bar":
            trace.marker.line = dict(width=0.5, color="#08222E")
    return fig

def tidy_pie(fig, height=340):
    fig.update_layout(
        template="plotly_white", height=height, margin=dict(l=6, r=6, t=6, b=40),
        font=dict(size=13, family=CHART_FONT, color=CHART_NAVY),
        legend=dict(orientation="h", yanchor="bottom", y=-0.12, x=0.5, xanchor="center",
                    font=dict(size=13, color=CHART_NAVY)),
        colorway=[CHART_NAVY, CHART_AMBER], paper_bgcolor="white", plot_bgcolor="white",
    )
    try:
        fig.data[0].marker.colors = [CHART_NAVY, CHART_AMBER]
    except Exception:
        pass
    fig.update_traces(textinfo="percent", textfont_size=13, textfont_color="white",
                      marker=dict(line=dict(width=2, color="white")), sort=False, rotation=0, direction="clockwise")
    return fig

def chart_rows(blocks, per_row=2):
    for start in range(0, len(blocks), per_row):
        row = blocks[start:start + per_row]
        columns = st.columns(len(row)) if len(row) > 1 else [st.container()]
        for column, block in zip(columns, row):
            with column:
                block()

def cost_bar_with_volume(frame, label_col, cost_col="Total Cost", vol_col="Volume Sold"):
    labels = list(frame[label_col])
    crates = list(frame[vol_col]) if vol_col in frame.columns else [0]*len(frame)
    fig = px.bar(frame, x=cost_col, y=label_col, orientation="h", color_discrete_sequence=["#0B3040"])
    fig.update_traces(
        text=[f"{v:,.0f} crates" for v in crates], textposition="outside", cliponaxis=False,
        customdata=crates, hovertemplate="%{y}<br>Cost: %{x:,.0f} ETB<br>Volume: %{customdata:,.0f} crates<extra></extra>",
    )
    top = float(frame[cost_col].max() or 0)
    fig.update_layout(xaxis=dict(title="Total Cost (ETB)", range=[0, top * 1.25] if top else None),
                      yaxis=dict(categoryorder="array", categoryarray=labels[::-1]), margin=dict(t=20, r=30))
    return fig
