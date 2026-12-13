import json
import os
from decimal import Decimal, InvalidOperation

from django.core.management.base import BaseCommand, CommandError
from django.core.cache import cache
from django.db import transaction
from django.utils.text import slugify

from store.models import Book, Category, Subject


def _text(value):
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return ", ".join(str(part).strip() for part in value if str(part).strip())
    if isinstance(value, dict):
        return str(value.get("name") or value.get("value") or "").strip()
    return str(value).strip()


def _first(data, *keys):
    for key in keys:
        value = data.get(key)
        if value is not None and value != "":
            return value
    return ""


def _bool(value):
    return value is True or str(value).strip().lower() in {"true", "1", "yes"}


def _sync_to_website(data):
    value = data.get("SyncToWebsite", data.get("syncToWebsite", data.get("sync_to_website", True)))
    return not (value is False or str(value).strip().lower() in {"false", "0", "no", "off"})


def _cover_urls(value):
    if not value:
        return []
    values = value if isinstance(value, (list, tuple)) else [value]
    result = []
    for item in values:
        url = _text(item.get("url") or item.get("downloadURL") if isinstance(item, dict) else item)
        if url.startswith(("https://", "http://")) and url not in result:
            result.append(url)
    return result


def _find_or_create(model, name):
    name = name.strip()
    if not name:
        return None
    existing = next((obj for obj in model.objects.all() if obj.name.casefold() == name.casefold()), None)
    if existing:
        return existing
    slug = slugify(name)[:50] or "item"
    base, suffix = slug, 1
    while model.objects.filter(slug=slug).exists():
        slug = f"{base[:44]}-{suffix}"
        suffix += 1
    return model.objects.create(name=name, slug=slug)


class Command(BaseCommand):
    help = "Pull book catalog fields from UnaniKart Firestore products into Django."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Read and report without writing changes.")

    def handle(self, *args, **options):
        raw_credentials = os.getenv("UNANIKART_FIREBASE_SERVICE_ACCOUNT")
        if not raw_credentials:
            raise CommandError("Set UNANIKART_FIREBASE_SERVICE_ACCOUNT to the service-account JSON in the server environment.")
        try:
            credential_info = json.loads(raw_credentials)
        except json.JSONDecodeError as exc:
            raise CommandError("UNANIKART_FIREBASE_SERVICE_ACCOUNT must contain valid JSON.") from exc

        try:
            from google.cloud import firestore
            from google.oauth2 import service_account
        except ImportError as exc:
            raise CommandError("Install google-cloud-firestore before running this sync.") from exc

        try:
            credentials = service_account.Credentials.from_service_account_info(credential_info)
            client = firestore.Client(project=os.getenv("UNANIKART_FIREBASE_PROJECT_ID") or credential_info.get("project_id"), credentials=credentials)
            documents = list(client.collection("products").stream())
        except Exception as exc:
            raise CommandError(f"Could not read UnaniKart Firestore products: {exc}") from exc

        if not documents:
            raise CommandError("UnaniKart returned no products; refusing to alter the website catalog or taxonomy.")
        if options["dry_run"]:
            self.stdout.write(f"Dry run: read {len(documents)} product documents from UnaniKart; no Django records were changed.")
            return

        created = updated = excluded = 0
        active_category_ids, active_subject_ids = set(), set()
        with transaction.atomic():
            for document in documents:
                data = document.to_dict() or {}
                title = _text(_first(data, "BookTitle", "bookTitle", "title", "Title", "description", "Description"))
                if not title:
                    self.stderr.write(f"Skipping product {document.id}: missing title")
                    continue
                author = _text(_first(data, "Author", "author")) or "Unknown"
                category_name = _text(_first(data, "Category", "category"))
                subject_names = _first(data, "Subject", "subject")
                if not isinstance(subject_names, (list, tuple)):
                    subject_names = [_text(subject_names)] if _text(subject_names) else []
                elif isinstance(subject_names, dict):
                    subject_names = [_text(subject_names)]
                dimension = _text(_first(data, "Dimension", "dimension"))
                unit = _text(_first(data, "Unit", "unit", "QuantityUnit", "quantityUnit")) or "pc"
                publisher = _text(_first(data, "Publisher", "publisher"))
                edition = _text(_first(data, "Edition", "edition"))
                language = _text(_first(data, "Language", "language"))
                isbn = _text(_first(data, "ISBN", "isbn", "Isbn"))
                syllabus = _bool(_first(data, "NCIMSSyllabusBook", "ncimsSyllabusBook", "ncims_syllabus_book"))
                cover_urls = _cover_urls(_first(data, "CoverImages", "coverImages"))
                primary_cover = _text(_first(data, "CoverImage", "coverImage"))
                if primary_cover.startswith(("https://", "http://")):
                    cover_urls = [primary_cover] + [url for url in cover_urls if url != primary_cover]
                rate_raw = _first(data, "Rate", "rate", "Price", "price")
                try:
                    rate = Decimal(str(rate_raw or "0").replace(",", "")).quantize(Decimal("0.01"))
                    if rate < 0:
                        raise InvalidOperation
                except (InvalidOperation, ValueError):
                    self.stderr.write(f"Skipping product {document.id}: invalid rate")
                    continue
                category = _find_or_create(Category, category_name) if category_name else None
                if category:
                    active_category_ids.add(category.pk)
                    category.is_active = True
                    category.unanikart_managed = True
                    category.save(update_fields=["is_active", "unanikart_managed"])
                subjects = []
                for subject_name in subject_names:
                    subject = _find_or_create(Subject, _text(subject_name))
                    if subject:
                        active_subject_ids.add(subject.pk)
                        subject.is_active = True
                        subject.unanikart_managed = True
                        subject.save(update_fields=["is_active", "unanikart_managed"])
                        subjects.append(subject)

                if not _sync_to_website(data):
                    existing_book = Book.objects.filter(unanikart_id=document.id).first()
                    if existing_book is None and isbn:
                        existing_book = Book.objects.filter(isbn=isbn).first()
                    if existing_book and existing_book.is_active:
                        existing_book.is_active = False
                        existing_book.save(update_fields=["is_active"])
                    excluded += 1
                    continue

                defaults = {
                    "title": title[:200], "author": author[:200], "category": category,
                    "isbn": isbn[:20], "dimension": dimension[:120], "quantity_unit": unit[:30],
                    "publisher": publisher[:200], "edition": edition[:120], "language": language[:80],
                    "ncims_syllabus_book": syllabus, "unanikart_rate": rate,
                    "unanikart_cover_url": cover_urls[0] if cover_urls else "",
                    "unanikart_cover_urls": cover_urls, "is_active": True,
                }
                book = Book.objects.filter(unanikart_id=document.id).first()
                if book is None and isbn:
                    book = Book.objects.filter(isbn=isbn).first()
                    if book is not None:
                        book.unanikart_id = document.id
                if book:
                    for field, value in defaults.items():
                        if field not in {"is_active"}:
                            setattr(book, field, value)
                    # Website stock, website price, and merchandising flags stay Django-managed.
                    book.save()
                    updated += 1
                else:
                    book = Book.objects.create(unanikart_id=document.id, price=rate, stock=0, **defaults)
                    created += 1
                book.subjects.set(subjects)

            # Product absence never deletes books or stock. Only taxonomy choices are replaced.
            Category.objects.exclude(pk__in=active_category_ids).update(is_active=False)
            Subject.objects.exclude(pk__in=active_subject_ids).update(is_active=False)
        cache.delete("cp:nav_categories:v2")

        self.stdout.write(self.style.SUCCESS(f"UnaniKart sync complete: {created} new, {updated} updated, {excluded} excluded, {len(documents)} source products read."))
