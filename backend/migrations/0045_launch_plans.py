from decimal import ROUND_HALF_UP, Decimal

from django.db import migrations

# 21 Dec 2026, prices from the owner: ₹1,999 a month, or ₹1,500 a month for 12 months (both excluding GST).
# Added only when no plan exists yet, so plans already entered in admin are never touched. Admin can edit them.
GST = Decimal("0.18")
PLANS = [
    {"name": "Monthly", "monthly_price": Decimal("1999"), "months": 1, "ribbon": "", "sort_order": 1,
     "features": "Dashboard, indices and market lights\nOption chain, open interest and straddles\nScanner, money flow and index stocks\n"
                 "Live charts with indicators and drawing tools\nPrice alerts in the app, on Telegram and by email\nOn the web and on your phone"},
    {"name": "12 months", "monthly_price": Decimal("1500"), "months": 12, "ribbon": "Best value", "sort_order": 2,
     "features": "Everything in Monthly\nOne payment for 12 months\nNo monthly renewals to remember"},
]


def add_launch_plans(apps, schema_editor):
    Plan = apps.get_model("backend", "Plan")
    if Plan.objects.exists():
        return
    for plan in PLANS:
        # Historical models have no custom save(), so the total and the days are worked out here as Plan.save() does.
        price = (plan["monthly_price"] * plan["months"] * (1 + GST)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        Plan.objects.create(price=price, period_days=round(plan["months"] * 365 / 12), active=True, description="", **plan)


class Migration(migrations.Migration):
    dependencies = [("backend", "0044_plan_cards_coupons_signup_trades")]
    operations = [migrations.RunPython(add_launch_plans, migrations.RunPython.noop)]
