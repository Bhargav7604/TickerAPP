from django.db import migrations

COMMUNITY = "https://chat.whatsapp.com/Bwmyk1jddPi7ol6tDvRueY"
CODES = ("VAYUV", "BNIOPTIMUS")


def add_coupons(apps, schema_editor):
    """24 Dec 2026: two more coupons on the same terms as TIDI ACADEMY: 30 days free, then the WhatsApp community."""
    Coupon = apps.get_model("backend", "Coupon")
    tidi = Coupon.objects.filter(key="TIDIACADEMY").first()
    link = tidi.community_link if tidi else COMMUNITY
    for code in CODES:
        Coupon.objects.get_or_create(key=code, defaults={"code": code, "free_days": 30, "community_link": link, "active": True,
                                                         "note": f"{code} members: 30 days free."})


def remove_coupons(apps, schema_editor):
    apps.get_model("backend", "Coupon").objects.filter(key__in=CODES, uses__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [("backend", "0049_footprint_minutes")]

    operations = [migrations.RunPython(add_coupons, remove_coupons)]
