from django import template

register = template.Library()

NAV_GROUPS = (
    ("Books", {"Book", "Category", "Subject", "Bundle", "SyllabusPDF"}),
    ("Orders", {"Order", "OrderItem", "Cart", "CartItem", "CartBundleItem"}),
    ("Storefront", {"Banner", "GalleryItem", "SiteSettings", "Coupon", "PublishWithUsSubmission"}),
    ("Customers", {"User", "Group", "UserProfile", "UserAddress", "Wishlist", "Review", "IKSCoinsSettings", "IKSWallet", "IKSWalletTransaction"}),
    ("Learning", {
        "ClassicalWeightUnit", "UnaniTerm", "UnaniReferenceSource",
        "MockTestSubject", "MockTestTopic", "MockTestQuestion", "MockTestExam",
        "MockTestAttempt", "MockTestAttemptAnswer", "MockTestMistakeNotebook",
        "MockTestRevisionQueue", "MockTestQuestionAuditLog",
    }),
    ("Reports & Tools", {"AuditLog", "SearchQueryLog", "DictionaryQueryLog", "DictionaryTermOpenLog"}),
)


@register.simple_tag
def admin_navigation(available_apps):
    """Group permission-filtered admin models into compact top menus."""
    models = [model for app in available_apps for model in app.get("models", [])]
    groups = []
    grouped_names = set()
    for title, names in NAV_GROUPS:
        entries = [model for model in models if model.get("object_name") in names]
        if entries:
            groups.append({"title": title, "models": entries})
            grouped_names.update(model.get("object_name") for model in entries)
    others = [model for model in models if model.get("object_name") not in grouped_names]
    if others:
        groups.append({"title": "More", "models": others})
    return groups
