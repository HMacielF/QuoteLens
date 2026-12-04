# QuoteLens PDF ingestion

The React/Vite frontend uses demo data by default and can target the Python Azure Functions API.
The API stores original PDFs in the private `quote-files` container and stores user-scoped
comparison and quote records in Cosmos DB. It saves an editable draft as `details_ready` and
only includes confirmed quotes in comparison results. The HTTP upload flow uses Azure when
Content Understanding mode is enabled. The default auto mode uses the existing Azure OpenAI settings when present and otherwise uses mock data. The files `process_quote.py` and `data_ingestion_demo.py` are absent
from this checkout. The Azure topology is documented in [the team handoff](HANDOFF.md).
The root Bicep file describes older infrastructure.

## Which Azure service to use

The studio's **Extract** and **Generate** field methods identify Azure Content Understanding.
The team inventory lists `quotelens-rg-resource-4538` as the likely Azure AI Services account
and `quotelens-docintel` as a separate Document Intelligence resource. The ingestion client
uses the Content Understanding REST API version `2025-11-01` and sends PDF bytes directly.
One live run verified the saved analyzer on the team account with this API version and
resource-key authentication. Use the discovery steps below to locate the active analyzer. See Microsoft's [field methods](https://learn.microsoft.com/en-us/rest/api/contentunderstanding/content-analyzers/get?view=rest-contentunderstanding-2025-11-01)
and [PDF upload sample](https://github.com/Azure-Samples/azure-ai-content-understanding-python/blob/main/python/content_understanding_client.py).

## Setup and offline demo

Run from the repository root in the VS Code terminal on macOS. Python 3.12 matches the
Functions runtime. Dependencies are pinned to supported ranges in `api/requirements*.txt`.

```bash
cd api
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
mkdir -p ingestion-output
python -m quotelens normalize tests/fixtures/synthetic-cu-response.json \
  --output ingestion-output/quote_data.json
python -m json.tool ingestion-output/quote_data.json
pytest -q
```

The fixture is a synthetic Azure response based on known values from the Architecture Stones
example. It demonstrates the expected review flags and makes no Azure calls.

## Azure discovery and sign-in

If Azure CLI is missing and Homebrew is installed, run `brew install azure-cli`.
Sign in with the team Azure account, choose the correct subscription from the CLI list,
and look up the existing resource endpoint. These queries only read metadata.

```bash
az login
az account list --query '[].{Name:name,Default:isDefault}' -o table
# If needed, select the verified subscription with az account set --subscription.
az cognitiveservices account list -g quotelens-rg \
  --query '[].{Name:name,Kind:kind,Endpoint:properties.endpoint}' -o table
cu_endpoint=$(az cognitiveservices account show -g quotelens-rg \
  -n quotelens-rg-resource-4538 --query properties.endpoint -o tsv)
az rest --method get --resource https://cognitiveservices.azure.com/ \
  --url "${cu_endpoint%/}/contentunderstanding/analyzers?api-version=2025-11-01"
```

Get the exact saved custom analyzer ID from the returned list, following `nextLink` if
present. If the expected analyzer is missing, check which resource the studio project uses
and whether the analyzer has been saved and is visible to your identity. A schema tested
in the portal may still need to be saved as a callable analyzer. Review any required Azure
change with the team before applying it. Compare the analyzer's `fieldSchema` with the
field mapping below before running a paid analysis.

Copy `.env.example` to `.env` from `api/` and fill in `QUOTELENS_CU_ENDPOINT` and
`QUOTELENS_CU_ANALYZER_ID`. The credential chain can use your Azure CLI sign-in locally or
a managed identity in Azure. The caller needs data-plane access on the AI resource, such
as Cognitive Services User. An existing subscription key can be supplied through
`QUOTELENS_CU_KEY` when Entra authentication is unavailable. Keep it in the environment
or local ignored `.env` file.

## Live demo after approval

The following command submits one PDF and may incur Azure charges. From `api/` with the
virtual environment active and the verified Azure configuration in `.env`, run:

```bash
python -m quotelens analyze ../samples/vanity-2025/architecture-stones-30781-leon.pdf \
  --output ingestion-output/quote_data.json
python -m json.tool ingestion-output/quote_data.json
```

The command writes `quote_data.raw.json` beside the normalized output by default. It saves
the terminal operation response before normalization, including Azure-reported failure or
cancellation. A transport failure or timeout may prevent retrieval of that response.
Both outputs can contain quote data. Keep them in the ignored output directory.

For HTTP 401 or 403, verify sign-in and data-plane permissions. For 404, verify the endpoint,
analyzer ID and API version. For a timeout, check analyzer health and adjust `--timeout`
as needed. Retrying submission can start a new billable analysis. Reprocess saved results
with `normalize` to adjust `--confidence-threshold` (default 0.8) without submitting again.

## Draft JSON contract

| Key | Value |
|---|---|
| `quote_id`, `quote_date`, `quote_validity`, `estimated_lead_time` | Strings or null. Dates follow the analyzer's ISO date format when supplied as a date field |
| `vendor` | `name`, `address` |
| `material` | `name`, `type`, `square_feet`, `edge_type`, `sink_cutout_count`, `sink_cutout_description`, `backsplash_description` |
| `pricing` | `subtotal`, `tax`, `total`, `currency`, `effective_cost_per_sqft`. Effective cost uses quoted total divided by countertop area |
| `services` | `installation`, `removal`, `sink_cutout`, `backsplash`, `plumbing`, `delivery`, `edge_finishing`, `sink_included`. Each is `included`, `extra` (billed on top), `excluded`, or `not_specified` |
| `line_items` | List of rows with `description`, `quantity`, `unit`, `unit_price`, `total`, and the corresponding currency codes when supplied |
| `field_metadata` | By Azure field name or indexed line item field. Includes original value, confidence, source, spans, and available evidence text |
| `needs_review`, `review_flags` | Boolean and a list of objects containing `field` and `reason` |

Unknown scalar values are null. The mapper expects the field names specified in the brief.
`LineItems` expects an array of objects with `Description`, `Quantity`, `Unit`,
`UnitPrice`, and `Amount`. The saved analyzer uses `QuantityUnit` and `TotalAmount`
for line items, and may return price fields as objects with `Amount` and `CurrencyCode`.
`SquareFootage` must be a countertop-only quantity in square feet.
The mapper preserves line-item totals and units independently. A service inclusion or exclusion
requires an explicit, recognizable statement in its grounded evidence. Other wording and
evidence-free statuses go to manual review as `not_specified`. Confirm that the saved
analyzer supplies code-point spans if contextual status evidence is expected.

## Enable app uploads

The Functions upload route uses the same ingestion client and normalizer as the CLI. It
saves each PDF first and submits its bytes to the analyzer, then updates the quote to
`details_ready`. The review page shows the fields to check before confirming. If analysis
fails or times out, the PDF remains available for manual entry. Only homeowner-confirmed
values can enter the comparison.

Set these entries under `Values` in `api/local.settings.json` for local Functions, or
as application settings on the existing Function App when deploying:

| Setting | Value |
|---|---|
| `QUOTELENS_EXTRACTION_MODE` | `content_understanding` to enable live extraction; defaults to `auto` |
| `QUOTELENS_CU_ENDPOINT` | Existing AI Services resource endpoint verified during discovery |
| `QUOTELENS_CU_ANALYZER_ID` | Existing saved QuoteLens analyzer ID |
| `QUOTELENS_CU_KEY` | Optional local credential. Prefer the Function App's existing managed identity for Azure |

The Functions host reads its application settings. The CLI's `.env` is independent. For a
local browser demo, use Python 3.12, Azure Functions Core Tools 4, and the existing
[API setup](../api/README.md). Run `func start` from `api/` and, in another terminal, run
`VITE_API_BASE=http://localhost:7071/api VITE_DEV_USER=dev1 npm run dev` from `frontend/`.
In Content Understanding mode, each upload can incur analysis charges. Use mock mode for
a no-charge browser demo.

The quote record retains the draft fields supported by the existing form and up to 100 review
flags. The CLI retains the full normalized output and source evidence. The app's comparison
form uses USD, so it leaves the draft total blank when the analyzer didn't establish USD.
Existing confirmed records and comparison rules keep their current shape. Analysis waits in
the existing upload request, with a two-minute polling deadline. Background processing
would require a durable job and a separate deployment decision.

Deploying live requires deploying the API and rebuilt frontend, enabling the three app
settings, checking the Function App identity's data-plane access, and configuring the
existing Entra sign-in and CORS for the frontend's real API URL. Obtain approval before
changing Azure or running a paid upload smoke test.

### Optional Document Intelligence second pass

Set `QUOTELENS_DI_ENDPOINT` on the Functions host to the existing Document Intelligence
resource endpoint to enable the second pass. Use the host's managed identity with access
to that resource, or set `QUOTELENS_DI_KEY` locally. The app sends a second analysis
request only when the Content Understanding draft has a missing or low-confidence vendor,
quote number, or total, or the total has no currency. Document Intelligence uses the
`prebuilt-invoice` model. Reliable results can fill gaps, while conflicting values are
shown together for manual review. If the second pass fails, the original draft is still
available. The additional analysis uses the same upload deadline and may incur charges.
