# Fraud Sentinel
## HOD Project Briefing and Demonstration Guide

**Project area:** Synthetic transaction-fraud detection and MLOps demonstration  
**Audience:** Head of Department, project evaluator, and technical reviewers  
**Status:** As-built explanation. It distinguishes working code from simulated or currently unverified integrations.

> **Important:** The transaction data is synthetic. This is an academic prototype, not a banking product or a validated production fraud-prevention system. The browser dashboard, DVC training job, and Python inference service are separate paths; do not present them as one end-to-end deployed model.

## 1. Short project explanation

Fraud Sentinel demonstrates how transaction risk signals can be used to classify activity as potentially fraudulent, how a model can be trained and evaluated, and how an MLOps workflow can record datasets, parameters, artifacts, and run metrics. The repository also contains a dashboard for reviewing transactions and a separate Python API and Kafka prototype.

The project is useful for demonstrating the workflow and its components. Its synthetic data, process-local dashboard state, separate model pipelines, and environment setup mean that it should not be described as a production-ready fraud service.

### Suggested 30-second introduction

> “Fraud Sentinel is a synthetic transaction-fraud detection and MLOps prototype. It contains a transaction dashboard, a reproducible DVC Random Forest training stage with MLflow experiment logging, and a separate FastAPI/Kafka inference prototype. The training workflow records model parameters and evaluation metrics, while companion scripts demonstrate data-drift checks and candidate validation. The datasets are synthetic, and these components are not yet integrated into a single production deployment.”

## 2. What is in the repository

| Component | Main files | What the code does | Current integration status |
|---|---|---|---|
| Web dashboard | `client/src/`, `server/` | Displays synthetic transactions, scores user-entered transactions, and exposes pipeline, monitoring, model, and alert screens. | React/Vite and Express/tRPC run together. The Python services are not called by this dashboard. |
| Dashboard transaction scorer | `server/dataset-model.ts` | Loads the workbook splits and builds class-conditional feature statistics for its in-memory scoring function. | This is not the Random Forest artifact created by the DVC stage. |
| Dashboard MLOps controls | `server/mlops.ts` | Simulates training runs, release gates, promotion, and rollback using process-local state. | It does not fit a model, save a model artifact, or log to MLflow. |
| DVC training pipeline | `dvc.yaml`, `params.yaml`, `mlops/train.py` | Fits a scikit-learn Random Forest using a selected Excel dataset split, evaluates it, and writes model and metrics files. | This is the repository's real model-fitting stage. Its output is not wired to the dashboard or Python API. |
| MLflow tracking | `docker-compose.yml`, `mlops/train.py` | Records training parameters, metrics, and the fitted model as an experiment run. | A local MLflow run store exists. The Docker MLflow service requires Docker Desktop to be running. |
| Python training and API path | `src/training/`, `src/common/`, `src/api/main.py` | Prepares CSV data, trains an XGBoost pipeline, saves a Joblib model, and serves `/predict`. | Separate from the DVC Random Forest stage. The API reads `models/model.joblib`. |
| Kafka and service monitoring | `src/producer/`, `src/consumer/`, `monitoring/`, `docker-compose.yml` | Publishes transactions to Kafka, scores consumed events, and exposes Prometheus counters/histograms. | Separate prototype requiring Docker services and a compatible model artifact. |
| Drift and candidate checks | `src/monitoring/drift.py`, `src/monitoring/validate.py` | Compares feature distributions and evaluates candidate model quality. | Standalone scripts; not automatically connected to the dashboard or DVC training stage. |

## 3. Architecture and data flow

```text
Browser dashboard
  React/Vite client
    └── tRPC requests
        └── Express server
            ├── synthetic transaction feed (server/fraud-data.ts)
            ├── workbook-based statistical scorer (server/dataset-model.ts)
            └── simulated dashboard MLOps lifecycle (server/mlops.ts)

Separate DVC / MLflow training path
  datasets/<dataset>/train_80.xlsx + test_20.xlsx
    └── dvc.yaml → mlops/train.py
        ├── scikit-learn preprocessing + RandomForestClassifier
        ├── outputs/<dataset>/model.joblib
        ├── outputs/<dataset>/metrics.json
        └── MLflow run (parameters, metrics, model artifact)

Separate Python inference prototype
  data/raw/transactions.csv
    └── src/training/prepare.py → src/training/train.py
        └── XGBoost pipeline → models/model.joblib
            ├── FastAPI /predict
            └── Kafka consumer
                └── Prometheus metrics → Grafana
```

These are three different model-related paths. In particular:

1. The dashboard's “Run training” and “Retrain model” actions update simulated TypeScript state; they do not start `mlops/train.py`.
2. The DVC stage trains a Random Forest from Excel workbooks and writes under `outputs/`.
3. The FastAPI path loads a separately trained XGBoost artifact from `models/model.joblib`.
4. No current code copies or promotes the DVC artifact into the FastAPI model path or connects either Python model to the browser dashboard.

This separation should be stated clearly during the presentation. A single integrated train → register → deploy → monitor workflow would require additional implementation.

## 4. Dataset and DVC Random Forest training

### Dataset

The default DVC dataset is `01_paysim_style`, described in `datasets/01_paysim_style/metadata.json`:

- 2,000 synthetic mobile-money-style transactions.
- 15 columns, including the `is_fraud` target and transaction identifier.
- 1,600 rows in the checked-in training split and 400 in the checked-in test split.
- 240 fraud-labelled examples (12%).
- The split is already present in `train_80.xlsx` and `test_20.xlsx`; `mlops/train.py` does not create a new split.

Other synthetic bundles are `02_credit_card_style` and `03_ieee_cis_style`. The selected dataset is stored in `params.yaml`.

### Training steps in `mlops/train.py`

1. Read the selected training and test workbooks.
2. Exclude `transaction_id` and `is_fraud` from the features.
3. Impute numeric missing values with the median.
4. Impute categorical missing values with the most frequent value and one-hot encode categories, ignoring unseen categories at inference.
5. Fit `RandomForestClassifier` with parameters from `params.yaml`: 240 trees, maximum depth 12, balanced class weights, and the configured random seed.
6. Evaluate predictions on the held-out workbook split using a 0.5 probability threshold.
7. Save a Joblib model and JSON metrics in `outputs/<dataset>/`.
8. Log parameters, numeric metrics, the metrics file, and the scikit-learn model to MLflow.

The reported measures are precision, recall, F1, PR-AUC, and ROC-AUC, plus train/test row and feature counts. The DVC pipeline is described by `dvc.yaml`; `dvc.lock` records the dependency/parameter/output state after a successful DVC run. The workbook files are currently Git-tracked inputs; the DVC stage tracks its declared outputs.

### Windows PowerShell runbook

Run from the project directory. A separate Python 3.12 environment is recommended so the existing workspace environment is not overwritten:

```powershell
Set-Location 'E:\3 rd year\mlops finalrev\2400080134MLOPS_prj'
$venv = Join-Path $env:LOCALAPPDATA 'venvs\fraud-sentinel-mlops-312'
py -3.12 -m venv $venv
& "$venv\Scripts\python.exe" -m pip install --upgrade pip
& "$venv\Scripts\python.exe" -m pip install -r requirements-mlops.txt 'dvc==3.59.2' 'pathspec==0.12.1'
$env:Path = "$venv\Scripts;$env:Path"
python --version
dvc --version
```

Start Docker Desktop before using the containerized MLflow server. In one PowerShell terminal:

```powershell
Set-Location 'E:\3 rd year\mlops finalrev\2400080134MLOPS_prj'
docker compose up -d mlflow
docker compose ps
```

Open [http://localhost:5000](http://localhost:5000) for the MLflow UI. In a second terminal, activate the same Python environment and run the DVC stage against the MLflow service:

```powershell
$venv = Join-Path $env:LOCALAPPDATA 'venvs\fraud-sentinel-mlops-312'
$env:Path = "$venv\Scripts;$env:Path"
$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5000'
Set-Location 'E:\3 rd year\mlops finalrev\2400080134MLOPS_prj'
dvc status
dvc dag
dvc repro train
Get-Content .\outputs\01_paysim_style\metrics.json
dvc status
```

After a successful run, the console output from the training stage is JSON in this shape (the metric values are computed by the run and must be read from its output, not copied from this example):

```json
{
  "dataset": "01_paysim_style",
  "precision": "<measured>",
  "recall": "<measured>",
  "f1": "<measured>",
  "pr_auc": "<measured>",
  "roc_auc": "<measured>",
  "train_rows": 1600,
  "test_rows": 400,
  "feature_count": 14
}
```

The DVC commands answer different questions:

- `dvc status`: whether dependencies, parameters, and stage outputs match the saved state.
- `dvc dag`: the dependency graph for the pipeline.
- `dvc repro train`: run the training stage when inputs/parameters/outputs require it.
- `Get-Content ...metrics.json`: print the exact metrics from the current run.
- `dvc push`: only use after confirming the configured DVC remote and credentials with the project owner. Do not put remote credentials in the repository.

To try a different dataset, change the `dataset` value in `params.yaml` to one of the dataset folder names and run `dvc repro train` again. The selected dataset and changed parameters should cause DVC to rerun the stage.

### Local MLflow UI without Docker

If Docker Desktop is unavailable, the Python MLflow CLI can serve the local file store. Use a separate terminal with the same Python environment:

```powershell
$venv = Join-Path $env:LOCALAPPDATA 'venvs\fraud-sentinel-mlops-312'
$env:Path = "$venv\Scripts;$env:Path"
Set-Location 'E:\3 rd year\mlops finalrev\2400080134MLOPS_prj'
mlflow ui --backend-store-uri .\mlruns --host 127.0.0.1 --port 5000
```

Leave `MLFLOW_TRACKING_URI` unset for this option so `mlops/train.py` logs to its default local tracking store. Open [http://localhost:5000](http://localhost:5000). Use either the local UI or the Docker-backed service on port 5000 at a time.

## 5. Separate CSV/XGBoost API path

The Python API and trainer are distinct from the DVC Random Forest workflow:

- `src/common/schemas.py` defines required transaction fields and the XGBoost feature columns.
- `src/training/prepare.py` checks the CSV schema, drops rows missing required fields, requires both fraud classes, and writes a quality report.
- `src/training/train.py` makes a stratified 80/20 split, accounts for class imbalance, fits the XGBoost preprocessing pipeline, calculates ROC-AUC/precision/recall/F1, logs to MLflow, and writes `models/model.joblib`.
- `src/api/main.py` loads `models/model.joblib`, exposes `/health`, `/predict`, and `/metrics`.
- `src/producer/producer.py` validates and publishes JSON transactions to Kafka.
- `src/consumer/worker.py` scores Kafka events and exports consumer counters.

The API uses `FRAUD_THRESHOLD` (default 0.50). Without a model artifact, health remains available but prediction returns HTTP 503 rather than producing a fake score.

The current `models/model.metrics.json` contains ROC-AUC, precision, recall, and F1 values of approximately 1.0 for this saved artifact. These are results on the repository's synthetic data and do not establish real-world performance. They are also **not** the DVC Random Forest metrics. The DVC output folder currently contains no trained model or metrics file.

## 6. Monitoring and validation

### Drift script

`src/monitoring/drift.py` compares a reference CSV and a current CSV:

- Numeric fields use a two-sample Kolmogorov–Smirnov test.
- Categorical fields use a chi-square test.
- A feature is marked drifted when its test p-value is below 0.05.
- The script computes the fraction of compared features marked as drifted and sets `retrain_required` when that share meets the configured threshold (default 0.20).
- It writes the decision and per-feature statistics to a JSON report.

Example:

```powershell
python -m src.monitoring.drift `
  --reference .\data\processed\transactions.csv `
  --current .\data\processed\current.csv `
  --report .\reports\drift.json `
  --threshold 0.20
Get-Content .\reports\drift.json
```

This is a custom SciPy statistical check, not an Evidently dashboard. It does not itself retrain or deploy a model.

### Candidate validation

`src/monitoring/validate.py` compares a candidate model against the current production artifact on a labeled CSV. Acceptance requires candidate ROC-AUC and recall to meet configured minimums and be no worse than the production artifact. The result is written to a JSON decision file; the script does not perform deployment.

### Service monitoring

The FastAPI application exports prediction request count, fraud-prediction count, and latency histogram metrics. The Kafka consumer exports processed-transaction and fraud-alert counters. Prometheus scrapes those endpoints, and Grafana is included in Compose. These are service/operational metrics, not proof of model quality or of data-drift monitoring.

The dashboard's Monitoring page reads the TypeScript demo state; it is not connected to Prometheus, the Python drift script, or the MLflow run store.

## 7. HOD demonstration sequence

1. **Introduce the problem and data.** State that the examples are synthetic, and show `datasets/01_paysim_style/metadata.json`.
2. **Explain reproducibility.** Show `dvc.yaml`, `params.yaml`, and `dvc.lock`: inputs and parameters determine the training stage and its outputs.
3. **Explain the model.** Walk through `mlops/train.py`: preprocessing, class imbalance, Random Forest, fixed holdout evaluation, and saved artifact.
4. **Show an experiment.** Run `dvc repro train`, open the MLflow UI, and compare the recorded run parameters and metrics.
5. **Show monitoring.** Explain the separate statistical drift script, candidate-validation gate, and Prometheus/Grafana service metrics. Be explicit that they are not connected to automatic retraining/deployment.
6. **Show the dashboard.** Run `pnpm dev` and demonstrate the transaction feed and scoring UI. Explain that this is a separate synthetic TypeScript demo path.
7. **Close with next steps.** A production version needs one model artifact/registry shared by training, inference, and the dashboard; governed real data; a configured DVC remote; durable monitoring and labels; and authenticated deployment controls.

### Suggested closing statement

> “The project demonstrates the core ideas of transaction-risk scoring, reproducible model training, experiment tracking, drift checks, and service metrics. The next engineering milestone is to connect these separate prototypes into a single governed lifecycle and validate it on approved, representative data.”

## 8. Verified local environment status

The following checks were run in the current Windows workspace. They describe the current machine, not permanent project limitations:

- The project requests Python 3.12 (`.python-version`); the default `python` command and existing `.venv` resolve to Python 3.10.11. Python 3.12 is available through the Windows `py` launcher.
- The `dvc` command on the default PATH uses DVC 3.59.2 with `pathspec` 1.1.1 and fails with `cannot import name '_DIR_MARK' from pathspec.patterns.gitwildmatch`. The existing `.venv` has DVC 3.59.2 and the pinned `pathspec` 0.12.1; its `dvc status` command runs, but reports DVC-cache misses for the training outputs and CSV data artifacts.
- The existing `.venv` resolves to Python 3.10.11 and does not have `openpyxl`, which is required to read the DVC Excel datasets. Use a clean Python 3.12 environment as shown above; `requirements-mlops.txt` supplies `openpyxl`.
- Docker Compose could not connect to the Docker Desktop Linux engine during verification. Start Docker Desktop before using `docker compose`.
- `outputs/01_paysim_style/` has no trained model or metrics file at present. The existing `dvc.lock` describes a prior output state, so rerun the stage in the repaired environment before presenting DVC training metrics.
- The existing `mlruns/` folder contains a local `fraud-detection` experiment run named `local-setup`; it is not evidence that the DVC Random Forest stage has run successfully in the current environment.

## 9. Cleanup inventory — approval required

No files have been removed. Potential candidates for later approval:

| Candidate | Why it may be removable | Caution |
|---|---|---|
| `dist/` | Regenerable web build output; about 1 MB. | Do not remove while the production build is being demonstrated. |
| `.pytest_cache/` | Regenerable test cache; negligible size. | Safe to recreate by running tests. |
| `.tsupgrader/` | Small, untracked workflow output. | Confirm no upgrade workflow still needs it. |
| `package-lock.json` | The package declares pnpm and has `pnpm-lock.yaml`, so this may be a redundant npm lock. | It is tracked; confirm no deployment process uses npm before deletion. |

The large `.venv/` and `node_modules/` directories are local environments needed by existing Python and web workflows; they have been preserved. The `mlruns/`, `models/`, `datasets/`, and DVC files are also preserved because they contain model/demo evidence or project inputs. IDE settings and user changes are not cleanup targets.
