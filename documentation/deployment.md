# Day 7 deployment guide

The approved university pilot uses one automatic mode. It runs the frozen `retail-yolo11s-iima-dinov2-v1` hybrid on CPU and asks a reviewer to approve all reported counts. This guide covers preparation. The live URL and hosted test results are pending the release and account approvals below.

## Hosting decision

| Service | Decision | Reason |
| --- | --- | --- |
| Streamlit Community Cloud | First choice for the hosted rehearsal | Runs the existing Streamlit entry point directly from GitHub. Its published limits range up to roughly 2.7 GB RAM and two CPU cores. The actual allocation varies, so an authenticated cold start and dense shelf scan must pass on the host. [Streamlit limits](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app#app-resources-and-limits) |
| Render Free | Unsuitable for the frozen runtime | The free web service has 512 MB RAM. [Render plans](https://render.com/pricing) |
| Hugging Face Docker Spaces | Conditional fallback | CPU Basic lists 16 GB RAM. Current documentation requires a paid plan to create a compute Space. Use it only if an eligible no-cost arrangement is confirmed. [Spaces limits](https://huggingface.co/docs/hub/spaces-overview) |
| Neon Free | Proposed persistent demo database | PostgreSQL keeps approved counts when the app restarts. The Free plan has monthly and storage quotas. [Neon plans](https://neon.com/docs/introduction/plans) |
| Private Hugging Face model repository | Proposed runtime artifact store | A read-only credential retrieves the exact files from an immutable revision. Access to corresponding source material is a separate licensing decision. [Storage limits](https://huggingface.co/docs/hub/storage-limits) [Scoped tokens](https://huggingface.co/docs/hub/security-tokens) |

The Windows CPU rehearsal used one 640 × 350 real shelf photo. Loading the model and running the first prediction took 9.23 seconds. Three warm runs had a median of 1.29 seconds. The sampled process memory peaked at 618.8 MiB. This measures the inference process on the local computer. Hosted startup, resource use and responsiveness still need a live check.

## Licensing and release approval

Ultralytics documents the free AGPL-3.0 route for open-source projects and coursework. Its hosted-use guidance calls for corresponding source access, including modified weights where applicable. A public GitHub repository by itself does not establish those permissions. Before publishing, the owner must approve the license for the project's code and the permitted way for users to obtain the required material. Keep the runtime download credential private separately. [Ultralytics license guidance](https://www.ultralytics.com/license?trk=article-ssr-frontend-pulse_little-text-block) [AGPL-3.0 text](https://spdx.org/licenses/AGPL-3.0-only.html)

IIMA v2 lists CC BY 4.0 and should be credited. The DINOv2 encoder lists Apache-2.0. The localizer also uses the earlier merged training snapshot. Review its source inventory, plus the classifier training sources, before any transfer. Retain the source attribution and notices that apply to the checkpoints. Keep evaluation photos, uploads, local databases and credentials outside the release. [IIMA v2](https://universe.roboflow.com/iimacapstone/inventory-display-tracking-in-retail-stores-using-computer-vision/dataset/2) [DINOv2 encoder](https://huggingface.co/facebook/dinov2-small) [Data provenance](data-card.md) [Frozen model](presentation-model-selection.md)

## Prepare the artifact store

Once publication rights are confirmed, create a private model repository with an approved distribution or corresponding-source arrangement. Upload these two files at the repository root with the same names. Keep local backups. Record the exact 40-character artifact revision for the host.

| File under the local weights directory | Size in bytes | Checksum source |
| --- | ---: | --- |
| `day6/retail-yolo11s-iima-v2.pt` | 19,161,818 | [Localizer manifest](../model/enhanced-manifest.json) |
| `day6/retail-dinov2-brand-v1.pt` | 88,317,494 | [Hybrid manifest](../model/presentation-manifest.json) |

Use the artifact provider's browser sign-in or official CLI to upload. Create a fine-grained read token scoped to the runtime repository. The app streams each file into a temporary file, enforces its recorded size and SHA-256, then installs the verified copy. Both existing loaders check the files again before loading. A wrong digest or a missing download keeps the scan unavailable. A correctly cached file is reused on restart if the host kept it. [Hugging Face repository guide](https://huggingface.co/docs/huggingface_hub/main/guides/repository)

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
SMART_RETAIL_ARTIFACT_REPOSITORY = "<owner>/<model-repository>"
SMART_RETAIL_ARTIFACT_REVISION = "<40-character Hub commit SHA>"
SMART_RETAIL_ARTIFACT_TOKEN = "<scoped read-only token>"

[auth]
redirect_uri = "https://<app-subdomain>.streamlit.app/oauth2callback"
cookie_secret = "<long random cookie secret>"
client_id = "<Google OAuth client ID>"
client_secret = "<Google OAuth client secret>"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

The hosted app checks the verified Google identity, expiry and allowlist before it opens inventory or accepts uploads. All approved reviewers share the dedicated demo shelf. Local development uses the existing SQLite path or `SMART_RETAIL_DB`.

## Hosted acceptance and recovery

Use a licensed demo photo and a dedicated test shelf. After publication, record the actual URL, deployed Git SHA, artifact revision, model ID, schema version and result of each check.

- Open a signed-out browser and an account outside the allowlist. Confirm both are blocked from every inventory page.
- In a reviewer session, test an invalid upload and a valid photo. Verify the annotated preview and frozen model ID. Correct one quantity, confirm, and check that an all-zero correction still requires the existing empty shelf confirmation.
- Compare Dashboard, Inventory, Scan History and the CSV to the approved quantities. Refresh and verify there is still one record per approval.
- Open a second reviewer session at phone width. Verify the uploaded photo and pending review do not cross sessions.
- Reboot the app. Sign in again and compare history, counts and export with the earlier snapshot. Record cold model loading and a dense shelf scan on the host.
- For an approved rollback, redeploy a known-good commit with its matching artifact revision and verify it can read schema v1. Keep the PostgreSQL data and backup checkpoints in place.
