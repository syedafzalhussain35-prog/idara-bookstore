# UnaniKart catalog sync

The `sync_unanikart_books` Django command reads the UnaniKart Firestore `products` collection. It does not write to UnaniKart and does not import OpeningStock or SoldQuantity.

## Fields

The sync imports title, author, ISBN, category, subject, dimension, unit, NCISM syllabus flag, publisher, edition, language, rate, and cover image URLs. A Firestore document ID is saved as the source ID. Existing Django books are matched by that ID, or by ISBN during the first import.

Django remains responsible for website stock, website price, visibility, and merchandising flags. On first import, the UnaniKart rate initializes the Django price. Later syncs update the catalog rate while leaving the Django price and stock unchanged. Catalog categories and subjects are reconciled from the source; categories and subjects absent from a successful non-empty sync are hidden from storefront filters, but records are retained.

## Configure access

1. In the UnaniKart Firebase/Google Cloud project, create a dedicated service account and grant it the Firestore read-only `Cloud Datastore Viewer` role (`roles/datastore.viewer`). Do not use an employee login or an Owner/Editor key.
2. Create a JSON key for that service account and store it securely.
3. In the Django host's secret/environment settings, set `UNANIKART_FIREBASE_SERVICE_ACCOUNT` to the complete JSON value. Optionally set `UNANIKART_FIREBASE_PROJECT_ID`; otherwise the project ID is read from the key.
4. Deploy the Django change so the dependency and migration are applied.
5. Run `python manage.py sync_unanikart_books --dry-run`, then `python manage.py sync_unanikart_books` to import. After first import, enter the website stock in Django admin before customers can order.

Never commit the key or send it in chat. Rotate or revoke the key if it is exposed.

## Refreshing the catalog

The command currently runs on demand. Run it again after UnaniKart catalog edits to refresh Django. It is safe to repeat and does not overwrite Django stock or website prices. Automatic scheduled refresh requires a scheduled job or a Firestore change trigger to be configured for the hosting/Firebase projects.
