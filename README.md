# Switchgear SLD-to-BOM Prototype

Compare breaker detections, check specifications and export draft quantities for engineering review.

Local Streamlit prototype for an electrical estimator. Set up Python 3.10+ and install the requirements once.

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m streamlit run app.py --server.address=127.0.0.1
```

Run the app locally with private Cloudflare R2 and Turso access. Keep credentials, source drawings and snapshots outside Git.

### Offline demo fallback

While connected, refresh the local snapshot from Turso and R2. Run this again after changing the published results or approvals.

```powershell
.venv/Scripts/python.exe -m scripts.snapshot_sld_demo
```

To demonstrate without Turso or R2, start a separate local Streamlit process from the repository root:

```powershell
$env:SWITCHGEAR_OFFLINE_SNAPSHOT = (Resolve-Path .offline/switchgear-demo.zip).Path
.venv/Scripts/python.exe -m streamlit run app.py --server.address=127.0.0.1
```

The Git-ignored archive contains the three verified anonymized PDFs, published runtime records and any saved approvals. Charts and tables are rebuilt from those inputs. The offline display and BOM export are read-only. To return to online mode, stop Streamlit, clear the variable with `Remove-Item Env:SWITCHGEAR_OFFLINE_SNAPSHOT`, and restart. Leave the variable unset on Streamlit Cloud.
