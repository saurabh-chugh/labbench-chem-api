# LabBench Chem API

Chemical structure lookup & registration service for the LabBench research ELN — an AWS-hosted integration layer built with FastAPI.

> **Demonstration repository.** This is a stand-in service built for agentic IT-operations demonstrations. All compound IDs, batches, barcodes and records are synthetic. It contains no real research data, is not a production system, and is not affiliated with any commercial ELN product.

## What it does

Serves compound records to the LabBench ELN front-end and sibling consumers (QMS sync, barcode stations). Ships with an in-memory synthetic dataset; nginx fronts the service on the application host.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Liveness probe (used by consumers every 10 s) |
| GET | `/compounds` | List registered compounds |
| POST | `/compounds` | Register a compound |
| GET | `/compounds/{compound_id}` | Chemical lookup — full record |
| GET | `/lookup/barcode/{barcode}` | Resolve a barcode to its compound record |

### Record shape

```json
{
  "compound_id": "VRT-0042",
  "name": "4-(aminomethyl)benzamide analog",
  "formula": "C15H18N2O3",
  "mw": "274.32 g/mol",
  "purity": "99.2 %",
  "batch": "B-2611-A",
  "reg": "2026-02-14",
  "mod": "2026-06-21",
  "proj": "Lead optimization — Series 7",
  "rec": "CMP-000042",
  "audit": [["2026-02-14 09:12", "Registered", "Initial registration from synthesis request SR-1180"]]
}
```

Every response carries an `x-request-id` header for traceability and `Cache-Control: no-store` so health and lookup results are never cached. CORS is restricted to the configured UI origin (`UI_ORIGIN`).

## Seed data (synthetic)

| Compound | Name | Barcode |
| --- | --- | --- |
| VRT-0042 | 4-(aminomethyl)benzamide analog | 884512 |
| VRT-0117 | pyrazine carboxamide intermediate | 884517 |
| VRT-0338 | fluorinated indazole scaffold | 884533 |

Compound IDs are invented identifiers for demonstration only.

## Running locally

```bash
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn main:app --port 8000
curl localhost:8000/health
pytest
```

## Deployment

`ec2-setup.sh` provisions a fresh Amazon Linux host: Python venv, a `chem-api` systemd service on `127.0.0.1:8000`, and nginx serving the [LabBench UI](https://github.com/YOUR_USERNAME/labbench-ui) as static files while proxying `/compounds`, `/lookup` and `/health` to the service. Pushes to `main` deploy via the GitHub Actions SSH workflow. No secrets live in this repository — credentials come from repository secrets and the host's `.env`.

## License

MIT. Synthetic demonstration data — reuse freely.
