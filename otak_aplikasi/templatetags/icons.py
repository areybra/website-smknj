from django import template

register = template.Library()

# Pemetaan kelas Font Awesome lama (Layanan.icon) ke nama Material Symbols.
ICON_MAP = {
    "fas fa-laptop": "laptop",
    "fas fa-school": "school",
    "fas fa-store-alt": "storefront",
    "fas fa-chalkboard-teacher": "co_present",
    "fas fa-graduation-cap": "school",
    "fas fa-book": "menu_book",
    "fas fa-building": "apartment",
    "fas fa-users": "groups",
    "fas fa-user": "person",
    "fas fa-phone": "call",
    "fas fa-envelope": "mail",
    "fas fa-location-dot": "location_on",
    "fas fa-globe": "lan",
    "fas fa-wifi": "wifi",
    "fas fa-desktop": "computer",
    "fas fa-code": "code",
    "fas fa-flask": "science",
    "fas fa-tools": "engineering",
    "fas fa-briefcase": "work",
    "fas fa-star": "star",
    "fas fa-check": "check",
    "fas fa-info-circle": "info",
}

DEFAULT_ICON = "miscellaneous_services"


@register.filter(name="material_icon")
def material_icon(value):
    """Kembalikan nama ikon Material Symbols dari kelas FA atau nama ikon."""
    if not value:
        return DEFAULT_ICON
    key = " ".join(str(value).split())
    if key in ICON_MAP:
        return ICON_MAP[key]
    # Nilai sudah berupa nama ikon Material Symbols (satu token).
    if len(key.split()) == 1 and "-" not in key.replace("fa-", ""):
        return key
    return DEFAULT_ICON
