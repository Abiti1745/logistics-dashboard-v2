# Logistics Operations Dashboard v2

Runs from raw input Excels in folders; `app.py` computes the derived columns
itself (no pre-formulated "done" workbook needed).

## Folder layout

```
Logistics Dashboard v2/
├── app.py                  # entry point
├── app_part_*.py           # pipeline + UI parts
├── requirements.txt
├── README.md
├── inputs/
│   ├── sales/              # raw Sales rows (no formula columns needed)
│   ├── transfer/           # raw Transfer rows
│   ├── maintenance/
│   ├── fuel/
│   ├── labor/
│   ├── municipality/
│   └── rate/
└── mdm/                    # constants — edit any time
    ├── area_mdm.xlsx
    ├── truck_mdm.xlsx
    ├── division_mdm.xlsx
    ├── customer_mdm.xlsx
    └── rate.xlsx
```

Every `.xlsx` in an `inputs/<sheet>/` folder is read and concatenated, so a new
month can be dropped in as its own file.

## Run in VS Code (Windows / PowerShell)

Open this folder in VS Code, then paste these lines one at a time. You must see
`requirements.txt` in the folder first (`dir requirements.txt`).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Calling `.\.venv\Scripts\python.exe` directly means you do not need to "activate"
anything, so PowerShell execution policy cannot block you. If you prefer
activation, use `.\.venv\Scripts\Activate.ps1` and then `python` instead.

macOS/Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

## Admin access (Validation tab)

Set the password as an environment variable or in `.streamlit/secrets.toml`:

```toml
ADMIN_PASSWORD = "replace-with-a-strong-password"
```

Without it, the Validation tab stays locked and admin-only chrome stays hidden.
