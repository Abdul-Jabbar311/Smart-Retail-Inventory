# Day 7 deployment guide

The live pilot uses one automatic mode and asks a reviewer to approve all reported counts. Local development runs the frozen `retail-yolo11s-iima-dinov2-v1` hybrid. Streamlit uses the separately evaluated `retail-yolo11n-release-v1` detector. [Open the live pilot](https://smart-retail-inventory-pilot.streamlit.app/) [Cloud model comparison](cloud-pilot.md)

## Hosting decision

| Service | Decision | Reason |
| --- | --- | --- |
| Streamlit Community Cloud | Active for the supervised pilot | Runs the existing Streamlit entry point directly from GitHub. Its published limits range up to roughly 2.7 GB RAM and two CPU cores. The actual allocation varies. [Streamlit limits](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app#app-resources-and-limits) |
| Render Free | Unsuitable for the frozen runtime | The free web service has 512 MB RAM. [Render plans](https://render.com/pricing) |
| Hugging Face Docker Spaces | Conditional fallback | CPU Basic lists 16 GB RAM. Current documentation requires a paid plan to create a compute Space. Use it only if an eligible no-cost arrangement is confirmed. [Spaces limits](https://huggingface.co/docs/hub/spaces-overview) |
| Neon Free | Active persistent demo database | PostgreSQL stores approved counts independently of the app process. The Free plan has monthly and storage quotas. [Neon plans](https://neon.com/docs/introduction/plans) |
| Public GitHub Release asset | Verified runtime artifact store | Serves the release-cleared checkpoint and license outside Git history. The app uses the approved release tag and verifies the exact size and hash. [Day 7 cloud model v1](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/releases/tag/day7-cloud-model-v1) |

The Windows CPU rehearsal used one 640 × 350 real shelf photo. Loading the model and running the first prediction took 9.23 seconds. Three warm runs had a median of 1.29 seconds. The sampled process memory peaked at 618.8 MiB. This measures the inference process on the local computer. Hosted startup, resource use and responsiveness still need a live check.

## Licensing and release approval

The owner approved the AGPL v3 source license. The final training snapshot contains SKU-110K views under recipient-only academic terms and a noncommercial Flickr crop. Both frozen checkpoints stay local while their public distribution rights are unresolved. The permission review, applicable notices, exact hashes, and retained training sources are in the [model licensing report](model-licensing.md).

Before resuming hosting, confirm the permitted corresponding-source and artifact distribution arrangement. Keep runtime access credentials in the host's secret manager. Keep evaluation photos, uploads and local databases outside the release. [Ultralytics license guidance](https://www.ultralytics.com/license) [Data provenance](data-card.md) [Frozen model](presentation-model-selection.md)

## Prepare the artifact store

The verified public GitHub Release contains the release-cleared detector, model card, and license. Configure only that release tag for the hosted app. The old hybrid and its backups are local. [Published artifact](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/releases/tag/day7-cloud-model-v1)

The app streams the approved file into a temporary file and enforces its size and SHA-256 before installing the verified copy. The detector checks the file again before loading. A missing download or wrong digest keeps scans unavailable. A verified cached file can be reused across restarts.

## Prepare PostgreSQL

1. Use a new Neon Free project and a dedicated demo database. Keep the owner's connection string in a secure local provisioning session as `SMART_RETAIL_SCHEMA_URL`. Use the direct connection for provisioning. Run `python -m app.initialize_database` from the approved checkout. It creates schema v1 and seeds the demo shelf idempotently.
2. Use a dedicated restricted login role named `smart_retail_runtime` for the example below. In Neon use SQL to provision this role and set its final password via the provider's secure password reset. Its final credential belongs in the hosting secret manager. Review its grants against the dedicated database. [Neon role guidance](https://neon.com/docs/security/security-overview)

```sql
CREATE ROLE smart_retail_runtime LOGIN;
GRANT USAGE ON SCHEMA public TO smart_retail_runtime;
GRANT SELECT ON public.products, public.shelves, public.shelf_products,
    public.scans, public.scan_counts TO smart_retail_runtime;
GRANT INSERT ON public.scans, public.scan_counts TO smart_retail_runtime;
GRANT USAGE ON SEQUENCE public.scans_sequence_seq TO smart_retail_runtime;
```

3. Keep the provisioning and runtime connections separate. The app uses certificate and hostname verification and a small connection pool. The runtime role creates no tables and has no inventory update or delete privilege. Approved scans are appended and the dashboard reads the latest snapshot for the selected shelf.

## Configure the hosted app

1. Sign in to Streamlit Community Cloud with the repository administrator account. Grant access to the Smart Retail repository. Select `Abdul-Jabbar311/Smart-Retail-Inventory`, reviewed `main`, `frontend/streamlit_app.py` and Python 3.11. Choose the intended app URL so the OAuth callback address matches it. [Streamlit deploy guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
2. Set up a Google OAuth web client with the exact HTTPS URL ending in `/oauth2callback`. Add the pilot accounts as OAuth test users when applicable. Use the same approved email addresses for the pilot allowlist. For private sharing, use the host's Sharing settings as an additional access control. [Google sign-in setup](https://docs.streamlit.io/develop/tutorials/authentication/google)
3. Enter the values only in **Advanced settings → Secrets**. Use a long random per-app cookie secret. Keep these values out of chats, commits, screenshots and logs. [Streamlit secrets guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)

```toml
SMART_RETAIL_HOSTED = "1"
SMART_RETAIL_DATABASE_URL = "<restricted PostgreSQL connection URL>"
SMART_RETAIL_REVIEWERS = "<comma-separated authorized Google emails>"
SMART_RETAIL_ARTIFACT_PROVIDER = "github"
SMART_RETAIL_ARTIFACT_REPOSITORY = "Abdul-Jabbar311/Smart-Retail-Inventory"
SMART_RETAIL_ARTIFACT_REVISION = "day7-cloud-model-v1"
SSL_CERT_FILE = "/etc/ssl/certs/ca-certificates.crt"

[auth]
redirect_uri = "https://<app-subdomain>.streamlit.app/oauth2callback"
cookie_secret = "<long random cookie secret>"
client_id = "<Google OAuth client ID>"
client_secret = "<Google OAuth client secret>"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

The hosted app checks the verified Google identity, expiry and allowlist before it opens inventory or accepts uploads. All approved reviewers share the dedicated demo shelf. Local development uses the existing SQLite path or `SMART_RETAIL_DB`.

`SSL_CERT_FILE` points OpenSSL to the CA bundle on Streamlit's Linux host. PostgreSQL keeps `sslmode=verify-full` and uses that bundle to validate the server certificate and hostname. The default certificate lookup failed before the bundle was set. [PostgreSQL TLS options](https://www.postgresql.org/docs/current/libpq-connect.html)

## Verified live pilot

The live Streamlit app uses `main`, Python 3.11, a checksum-verified model from `day7-cloud-model-v1`, and Neon schema v1. The first working application commit was `a12d1bb61cedab27515ef7a196044600947518fa`. Streamlit serves the sign-in page publicly. The inventory pages require an approved Google reviewer. [Live app](https://smart-retail-inventory-pilot.streamlit.app/) [Startup fix](https://github.com/Abdul-Jabbar311/Smart-Retail-Inventory/pull/15)

| Check | Observed result |
| --- | --- |
| Hosted browser | The signed-out page required Google sign-in. The approved reviewer opened the live dashboard, uploaded a real image, and received an annotated preview showing `retail-yolo11n-release-v1`. |
| Real PostgreSQL workflow | A controlled backend test rejected an invalid image and unconfirmed counts. Its licensed refrigerator-shelf photo had three Sprite and two Fanta units. Those approved counts saved to Neon. Repeating approval kept one scan. |
| Stock and report | Fanta was low stock and the absent brands were out of stock. The CSV serializer returned five rows matching the approved Neon snapshot. An independent database connection read the same scan. |
| Reconnection | After the owner-approved reboot request, the hosted browser reconnected. Scan History showed the same five-unit scan and the report showed the matching corrected counts and alerts. |
| Narrow browser | The reports controls were available in a 516-pixel browser window. A full hosted phone-width scan and the browser CSV download remain acceptance checks. |

The smoke test verified the deployment and the review workflow. This is a supervised university pilot with a small detector. The model's counts on the test shelf needed correction. [Model limitations](cloud-pilot.md#measured-comparison)

## Hosted acceptance and recovery

Use a licensed demo photo and a dedicated test shelf. After publication, record the actual URL, deployed Git SHA, artifact revision, model ID, schema version and result of each check.

- Open a signed-out browser and an account outside the allowlist. Confirm both are blocked from every inventory page.
- In a reviewer session, test an invalid upload and a valid photo. Verify the annotated preview and frozen model ID. Correct one quantity, confirm, and check that an all-zero correction still requires the existing empty shelf confirmation.
- Compare Dashboard, Inventory, Scan History and the CSV to the approved quantities. Refresh and verify there is still one record per approval.
- Open a second reviewer session at phone width. Verify the uploaded photo and pending review do not cross sessions.
- Reboot the app. Sign in again and compare history, counts and export with the earlier snapshot. Record cold model loading and a dense shelf scan on the host.
- For an approved rollback, redeploy a known-good commit with its matching artifact revision and verify it can read schema v1. Keep the PostgreSQL data and backup checkpoints in place.
