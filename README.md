# Food Access Explorer

Food Access Explorer is an interactive dashboard for exploring historical food-access vulnerability across U.S. counties and state jurisdictions. It uses the assignment's bundled CORGIS CSV, derived from USDA Economic Research Service data, with population and housing denominators from the 2010 Census.

The analysis uses the fixed one-mile supermarket-distance measure in the source data. The dashboard does not change or normalize the underlying dataset.

## Analytical tasks

- Compare state-level Economic Vulnerability Rate (EVR) and Transportation Vulnerability Rate (TVR).
- Select a state on the map or ranking to inspect its county-level pattern, indicators, and detail table.
- Explore the relationship between county EVR and TVR, with fixed national 75th-percentile reference lines.
- Filter to counties above both national thresholds, inspect exact county values, and export the table.

EVR is the share of residents who are low-income and have low access to a supermarket within one mile. TVR is the share of housing units without a vehicle and with low supermarket access within one mile. State rates aggregate county numerators and denominators. The high-dual-vulnerability category is a relative screening measure, not an official USDA designation.

## Findings in the bundled data

- 3,142 counties across 51 state and district jurisdictions.
- County EVR 75th percentile: **29.58%**.
- County TVR 75th percentile: **3.88%**.
- Counties above both thresholds: **517**.
- County-level Pearson correlation between EVR and TVR: **0.54917**.

## Technologies and assets

- Python, Pandas, NumPy, Dash, Plotly, and CSS.
- Gunicorn serves the Flask server in production.
- `data/food_access.csv` contains the analysis data.
- `assets/usa_110m.json` contains the bundled state boundaries. The app decodes it locally and embeds the resulting GeoJSON in the map figure; no external map service is required.
- `assets/style.css` contains the dashboard styling.

## Run locally

From the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open the development address printed by Dash in the terminal. The development server runs with debugging disabled.

Run the validation checks with:

```bash
python test_data.py
python test_app.py
```

## Deploy from GitHub to Render

The repository includes `render.yaml`. Render uses it to create a free Python web service, install `requirements.txt`, start `gunicorn app:server` on Render's assigned port, and health-check the app at `/`. The CSV and map geometry are tracked project files and are available at runtime.

### Push this project to GitHub

Create an empty **public** GitHub repository named `food-access-explorer`. Do not initialize it with another README, license, or `.gitignore`. From a terminal in this project directory, run:

```bash
git init -b main
git add .gitignore .python-version README.md app.py preprocessing.py visualizations.py requirements.txt render.yaml test_app.py test_data.py assets data
git commit -m "Prepare Food Access Explorer for deployment"
git remote add origin https://github.com/<YOUR-GITHUB-USERNAME>/food-access-explorer.git
git push -u origin main
```

Replace `<YOUR-GITHUB-USERNAME>` with your GitHub username. If this directory is already a Git repository, skip `git init -b main` and keep its existing remote/branch setup as appropriate.

### Create the Render service

1. Sign in to Render and connect your GitHub account if prompted.
2. Choose **New → Blueprint**.
3. Connect the `food-access-explorer` repository and select the `main` branch.
4. Leave the Blueprint path as `render.yaml` and review the proposed free web service in the Ohio region.
5. Choose **Deploy Blueprint** (or **Apply** if that is the button shown).
6. Wait for the service to become live, then open its generated `onrender.com` URL.

Render automatically deploys later commits pushed to `main`. The free service can spin down after inactivity and may take about a minute to wake when opened again.

## Validation

`test_data.py` checks the expected dataset totals, thresholds, dual-vulnerability count, correlation, map construction, and chart layout. `test_app.py` exercises metric changes, state selection, county details, filtering, and reset behavior through Dash's callback endpoints.
