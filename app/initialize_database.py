"""Initialize the dedicated hosted demo schema using the provisioning role."""

import os

from sqlalchemy.exc import SQLAlchemyError

from app.hosting import HostedConfigurationError, hosted_database
from app.storage import InventoryStorageError, InventoryStore


def main() -> None:
    try:
        url = hosted_database(os.environ.get("SMART_RETAIL_SCHEMA_URL", ""))
        store = InventoryStore(url, initialize=True)
    except (HostedConfigurationError, InventoryStorageError, ImportError, SQLAlchemyError):
        raise SystemExit("The demo schema could not initialize. Check the provisioning connection.") from None
    store.close()
    print("Initialized inventory schema v1 and seeded the five-brand demo shelf.")


if __name__ == "__main__":
    main()
