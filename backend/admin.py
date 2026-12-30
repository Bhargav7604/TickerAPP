from decimal import Decimal

from django import forms
from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.http import HttpResponseRedirect
from django.urls import path, reverse
from django.utils import timezone
import secrets
from urllib.parse import urlencode

from kiteconnect import KiteConnect

from . import models


class TickerUserAdminForm(forms.ModelForm):
    password = forms.CharField(
        help_text="Set a login password. Leave blank when editing to keep the existing password.",
        max_length=128,
        required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    valid_until = forms.DateField(
        help_text="Optional. Leave blank for no expiry.",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    class Meta:
        model = models.User
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._stored_password = self.instance.password
        self.initial["password"] = ""
        self.fields["password"].required = not self.instance.pk

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        else:
            user.password = self._stored_password
        if commit:
            user.save()
            self.save_m2m()
        return user


class SMTPSettingsAdminForm(forms.ModelForm):
    password = forms.CharField(
        help_text="For Gmail, use a Google App Password. Do not use your normal Gmail password.",
        required=False,
        widget=forms.PasswordInput(render_value=True),
    )

    class Meta:
        model = models.SMTPSettings
        fields = "__all__"
        help_texts = {
            "enabled": "Turn on to send sign-up and password codes, price alerts and website emails. Use Send a test email below to check it.",
            "host": "Gmail SMTP host is prefilled.",
            "port": "Gmail TLS port is 587.",
            "username": "Your Gmail address, for example name@gmail.com.",
            "from_email": "Optional. Leave blank to send from the Gmail username.",
            "use_tls": "Keep enabled for Gmail port 587.",
            "use_ssl": "Keep disabled for Gmail port 587.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.fields["host"].initial = models.GMAIL_SMTP_HOST
            self.fields["port"].initial = models.GMAIL_SMTP_PORT
            self.fields["use_tls"].initial = True
            self.fields["use_ssl"].initial = False

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("use_tls") and cleaned_data.get("use_ssl"):
            raise forms.ValidationError("Use either TLS or SSL for SMTP, not both.")

        if not cleaned_data.get("from_email") and cleaned_data.get("username"):
            cleaned_data["from_email"] = cleaned_data["username"]
        if "gmail" in (cleaned_data.get("host") or "") and cleaned_data.get("password"):
            # Google shows App Passwords as four groups of four letters; the spaces must not be sent.
            cleaned_data["password"] = cleaned_data["password"].replace(" ", "")
        if self.instance.pk and not cleaned_data.get("password"):
            cleaned_data["password"] = self.instance.password   # an empty box keeps the saved password

        return cleaned_data


class KiteSettingsAdminForm(forms.ModelForm):
    api_secret = forms.CharField(
        help_text="Kite Connect API secret shared by all frontend app users.",
        required=False,
        widget=forms.PasswordInput(render_value=True),
    )

    access_token = forms.CharField(
        help_text="Optional. If set, all frontend app users share this Kite session until it expires.",
        required=False,
        widget=forms.TextInput(attrs={"autocomplete": "off"}),
    )

    class Meta:
        model = models.KiteSettings
        fields = "__all__"
        help_texts = {
            "api_key": "Kite Connect API key shared by all frontend app users.",
        }


@admin.register(models.User)
class TickerUserAdmin(admin.ModelAdmin):
    form = TickerUserAdminForm
    save_on_top = True
    list_display = (
        "username",
        "full_name",
        "email",
        "email_verified",
        "valid_until",
        "is_valid",
        "contract_month",
        "alerts_enabled",
        "alert_email",
    )
    search_fields = ("username", "email", "full_name", "mobile")
    list_filter = ("contract_month", "alerts_enabled", "valid_until", "email_verified")
    ordering = ("username",)
    add_fieldsets = (
        ("Create App User", {
            "fields": ("username", "password", "valid_until"),
            "description": "Create a frontend app user with a fixed password.",
        }),
    )
    fieldsets = (
        ("App User Login", {
            "fields": ("username", "password", "valid_until"),
        }),
        ("Sign-up details (C1)", {
            "fields": ("full_name", "email", "mobile", "trades_in", "email_verified", "joined_at", "community_joined_at"),
        }),
        ("Contract Selection", {
            "fields": (
                "contract_month",
            ),
        }),
    )

    def get_fieldsets(self, request, obj=None):
        if obj is None:
            return self.add_fieldsets

        return self.fieldsets

    def _is_superuser(self, request):
        return request.user.is_active and request.user.is_superuser

    def has_module_permission(self, request):
        return self._is_superuser(request)

    def has_view_permission(self, request, obj=None):
        return self._is_superuser(request)

    def has_add_permission(self, request):
        return self._is_superuser(request)

    def has_change_permission(self, request, obj=None):
        return self._is_superuser(request)

    def has_delete_permission(self, request, obj=None):
        return self._is_superuser(request)

    @admin.display(boolean=True, description="Valid")
    def is_valid(self, obj):
        return obj.valid_until is None or obj.valid_until >= timezone.now().date()


def smtp_hint(exc):
    name = type(exc).__name__
    if name == "SMTPAuthenticationError":
        return ("The email account refused the sign-in. For Gmail: turn on 2-Step Verification, create an App Password "
                "(Google Account, Security, App passwords) and paste the 16 letters as the password.")
    if name in ("SMTPServerDisconnected", "SSLError", "SMTPNotSupportedError"):
        return "Check the security settings: Gmail needs port 587 with TLS on and SSL off (or port 465 with SSL on)."
    if name in ("TimeoutError", "socket.timeout", "ConnectionRefusedError", "gaierror", "OSError"):
        return "The mail server could not be reached. Check the host and port, and that the server allows outgoing mail."
    if name == "SMTPSenderRefused":
        return "The From address is not allowed for this account. Leave From email blank or use the same address as Username."
    return ""


@admin.register(models.SMTPSettings)
class SMTPSettingsAdmin(admin.ModelAdmin):
    form = SMTPSettingsAdminForm
    list_display = ("host", "port", "enabled", "from_email", "use_tls", "use_ssl", "updated_at")
    ordering = ("-updated_at",)
    fieldsets = (
        ("SMTP Server", {
            "fields": ("enabled", "host", "port", "username", "password", "from_email"),
        }),
        ("Security", {
            "fields": ("use_tls", "use_ssl"),
        }),
    )

    actions = ("send_test_email",)

    def has_add_permission(self, request):
        if models.SMTPSettings.objects.exists():
            return False

        return super().has_add_permission(request)

    @admin.action(description="Send a test email to me")
    def send_test_email(self, request, queryset):
        """Sends one email with the chosen settings to the signed-in admin's address and says exactly what went wrong."""
        from django.contrib import messages
        from .price_alerts import deliver_email
        to = request.user.email
        smtp = queryset.first()
        if not to:
            self.message_user(request, "Add an email address to your admin user first (Users, your name, Email address).", messages.ERROR)
            return
        try:
            deliver_email(smtp, to, "Samatryx Terminal test email",
                          "This test email shows that sign-up codes, password codes and alerts can be sent.")
        except Exception as exc:
            self.message_user(request, f"Not sent: {type(exc).__name__}: {str(exc)[:200]}. {smtp_hint(exc)}", messages.ERROR)
            return
        note = "" if smtp.enabled else " The setting is still off: tick Enabled and save, or codes will not be sent."
        self.message_user(request, f"Test email sent to {to}. Check the inbox and the spam folder.{note}", messages.SUCCESS)

    def get_changeform_initial_data(self, request):
        return {
            "host": models.GMAIL_SMTP_HOST,
            "port": models.GMAIL_SMTP_PORT,
            "use_tls": True,
            "use_ssl": False,
            **super().get_changeform_initial_data(request),
        }


@admin.register(models.KiteSettings)
class KiteSettingsAdmin(admin.ModelAdmin):
    form = KiteSettingsAdminForm
    change_list_template = "admin/backend/kitesettings/change_list.html"
    list_display = ("has_api_key", "has_api_secret", "has_access_token", "updated_at")
    ordering = ("-updated_at",)
    fieldsets = (
        ("Kite Connect", {
            "fields": ("api_key", "api_secret", "access_token"),
            "description": "These credentials are shared by all frontend app users.",
        }),
    )

    def has_add_permission(self, request):
        if models.KiteSettings.objects.exists():
            return False

        return super().has_add_permission(request)

    def get_urls(self):
        urls = super().get_urls()
        extra = [
            path(
                "refresh-token/",
                self.admin_site.admin_view(self.refresh_token_view),
                name="backend_kitesettings_refresh_token",
            ),
        ]
        return extra + urls

    def refresh_token_view(self, request):
        if not self.has_change_permission(request):
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        kite_settings = models.KiteSettings.objects.order_by("-updated_at", "-id").first()

        if not kite_settings or not kite_settings.api_key or not kite_settings.api_secret:
            self.message_user(
                request,
                "Set the Kite API key and API secret before refreshing the token.",
                level=messages.ERROR,
            )
            return HttpResponseRedirect(reverse("admin:backend_kitesettings_changelist"))

        kite = KiteConnect(api_key=kite_settings.api_key)
        state = secrets.token_urlsafe(32)
        request.session["kite_oauth_state"] = state
        request.session["kite_oauth_started"] = timezone.now().timestamp()
        params = urlencode({"redirect_params": urlencode({"state": state})})
        return HttpResponseRedirect(f"{kite.login_url()}&{params}")

    @admin.display(boolean=True, description="API key")
    def has_api_key(self, obj):
        return bool(obj.api_key)

    @admin.display(boolean=True, description="API secret")
    def has_api_secret(self, obj):
        return bool(obj.api_secret)

    @admin.display(boolean=True, description="Access token")
    def has_access_token(self, obj):
        return bool(obj.access_token)


@admin.register(models.MarketSnapshot)
class MarketSnapshotAdmin(admin.ModelAdmin):
    list_display = (
        "bucket_time",
        "index_key",
        "contract_month",
        "symbol",
        "instrument_type",
        "strike",
        "index_level",
        "net_lots",
        "demand_supply_ratio",
        "interval_volume",
        "source",
    )
    list_filter = ("index_key", "contract_month", "source", "bucket_time")
    search_fields = ("symbol",)
    ordering = ("-bucket_time", "index_key")
    date_hierarchy = "bucket_time"
    readonly_fields = (
        "index_key",
        "contract_month",
        "symbol",
        "instrument_type",
        "strike",
        "bucket_time",
        "index_level",
        "net_lots",
        "demand_supply_ratio",
        "volume_traded",
        "interval_volume",
        "vwap",
        "source",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


admin.site.empty_value_display = "-"
admin.site.site_header = "Samatryx Terminal Admin"
admin.site.site_title = "Samatryx Terminal Admin"
admin.site.index_title = "Operations Console"


@admin.register(models.MarketNote)
class MarketNoteAdmin(admin.ModelAdmin):
    list_display = ("date", "level", "message")
    list_filter = ("level", "date")
    search_fields = ("message",)


@admin.register(models.DataBadgeSettings)
class DataBadgeSettingsAdmin(admin.ModelAdmin):
    """D3: when cards show Live, Late, Stopped or Delayed."""
    list_display = ("__str__", "live_seconds", "stopped_seconds", "delayed_minutes", "updated_at")

    def has_add_permission(self, request):
        return not models.DataBadgeSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.FeatureSwitches)
class FeatureSwitchesAdmin(admin.ModelAdmin):
    """One row of on/off switches. Turning a data segment off removes its numbers from every screen and API."""
    list_display = ("__str__", "nse_shares", "nse_fno", "bse", "mcx", "global_prices", "practice_mode", "swing_alerts", "index_desk", "updated_at")
    fieldsets = (("Market data", {"fields": ("nse_shares", "nse_fno", "bse", "mcx", "global_prices")}),
                 ("Features", {"fields": ("practice_mode", "swing_alerts", "index_desk")}),
                 ("Launch", {"fields": ("signup", "payments")}))

    def has_add_permission(self, request):
        return not models.FeatureSwitches.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.InternalAccess)
class InternalAccessAdmin(admin.ModelAdmin):
    """The accounts that may open the internal page. The authenticator key never shows here: the person sees it once, on
    their own first visit."""
    list_display = ("user", "active", "confirmed_at", "note", "created_at")
    fields = ("user", "active", "note", "confirmed_at")
    readonly_fields = ("confirmed_at",)
    actions = ["give_new_key"]

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "user":
            kwargs["queryset"] = get_user_model().objects.filter(is_staff=True, is_active=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    @admin.action(description="New authenticator key (lost or changed phone)", permissions=["change"])
    def give_new_key(self, request, queryset):
        for access in queryset:
            access.new_key()
        self.message_user(request, "Done. The page shows a new setup key at the next visit, and the old codes have stopped working.")


@admin.register(models.InternalPageLog)
class InternalPageLogAdmin(admin.ModelAdmin):
    """Read-only."""
    list_display = ("created_at", "username", "event", "address")
    list_filter = ("event", "username")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.TelegramSettings)
class TelegramSettingsAdmin(admin.ModelAdmin):
    list_display = ("enabled", "updated_at")


@admin.register(models.Alert)
class AlertAdmin(admin.ModelAdmin):
    """Read-only: alerts are locked once sent."""

    list_display = ("created_at", "index_key", "kind", "strength", "status", "message", "outcome")
    list_filter = ("index_key", "strength", "status", "outcome")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.IndexWeights)
class IndexWeightsAdmin(admin.ModelAdmin):
    """Refitted automatically each trading morning; shown here only to check when and how well."""

    list_display = ("index_key", "computed_on", "sessions", "fit_error", "updated_at")
    readonly_fields = ("index_key", "computed_on", "sessions", "fit_error", "coefficients", "updated_at")

    def has_add_permission(self, request):
        return False


@admin.register(models.IndexConstituent)
class IndexConstituentAdmin(admin.ModelAdmin):
    """NIFTY 50 and BANK NIFTY refresh from NSE each morning. Keep SENSEX in step with BSE's list here."""

    list_display = ("index_key", "symbol", "company", "sector", "updated_at")
    list_filter = ("index_key",)
    search_fields = ("symbol", "company")


@admin.register(models.DailyLevel)
class DailyLevelAdmin(admin.ModelAdmin):
    list_display = ("instrument", "date", "high", "low", "close", "source", "saved_at")
    list_filter = ("instrument",)
    date_hierarchy = "date"


@admin.register(models.AdminNotice)
class AdminNoticeAdmin(admin.ModelAdmin):
    list_display = ("date", "kind", "message", "resolved", "created_at")
    list_filter = ("resolved", "kind")
    list_editable = ("resolved",)


@admin.register(models.PriceAlertRule)
class PriceAlertRuleAdmin(admin.ModelAdmin):
    list_display = ("user", "kind", "index_key", "level", "on", "created_at")
    list_filter = ("kind", "index_key", "on")


@admin.register(models.PriceAlertEvent)
class PriceAlertEventAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "message", "telegram_sent", "email_sent")
    list_filter = ("day",)
    readonly_fields = ("user", "key", "day", "message", "price", "created_at", "telegram_sent", "email_sent")


@admin.register(models.ChargeRate)
class ChargeRateAdmin(admin.ModelAdmin):
    """Instructions v1.0, B10: the one table of charge rates. Add a new row with its start date when a rate changes;
    keep the old row so earlier dates stay correct. Tools uses the rows in force today."""

    list_display = ("exchange", "segment", "charge", "rate", "basis", "start_date", "source_url")
    list_filter = ("exchange", "segment", "charge")
    ordering = ("exchange", "segment", "charge", "-start_date")


class PlanAdminForm(forms.ModelForm):
    """Fill in the monthly price (excluding GST) and the charged price and days are worked out; or fill those in directly."""

    class Meta:
        model = models.Plan
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["price"].required = False
        self.fields["period_days"].required = False

    def clean(self):
        data = super().clean()
        if data.get("monthly_price") is None and data.get("price") is None:
            self.add_error("monthly_price", "Fill in the price per month (excluding GST).")
        if data.get("price") is None:
            data["price"] = Decimal("0")   # worked out from the monthly price on save
        if not data.get("period_days"):
            data["period_days"] = 30
        return data


@admin.register(models.Plan)
class PlanAdmin(admin.ModelAdmin):
    """C2: plan names and prices are kept here, never in code. The pricing cards show the monthly price excluding GST."""
    form = PlanAdminForm
    list_display = ("name", "monthly_price", "months", "price", "period_days", "ribbon", "active", "sort_order")
    list_editable = ("active", "sort_order")
    fields = ("name", "monthly_price", "months", "price", "period_days", "features", "ribbon", "description", "active", "sort_order")


class CouponUseInline(admin.TabularInline):
    model = models.CouponUse
    extra = 0
    can_delete = False
    fields = ("user", "used_at", "free_until")
    readonly_fields = ("user", "used_at", "free_until")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(models.Coupon)
class CouponAdmin(admin.ModelAdmin):
    """Codes typed on the plan step after sign-up. Case and spaces do not matter (TIDI ACADEMY = tidiacademy)."""
    list_display = ("code", "free_days", "active", "valid_until", "max_uses", "used", "community_link")
    list_editable = ("active",)
    fields = ("code", "free_days", "community_link", "active", "valid_until", "max_uses", "note")
    inlines = [CouponUseInline]

    @admin.display(description="Used")
    def used(self, obj):
        return obj.uses.count()


@admin.register(models.Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "status", "paid_until", "auto_renew", "cancelled_at")
    list_filter = ("status", "auto_renew", "plan")
    search_fields = ("user__username", "user__email")
    raw_id_fields = ("user",)


@admin.register(models.Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("number", "billed_name", "billed_email", "plan_name", "amount", "status", "issued_at")
    list_filter = ("status",)
    search_fields = ("number", "billed_email", "billed_name")
    readonly_fields = [field.name for field in models.Invoice._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.DeveloperAlertSettings)
class DeveloperAlertSettingsAdmin(admin.ModelAdmin):
    """C10: where server errors are sent."""
    list_display = ("__str__", "email", "telegram_chat_id", "updated_at")

    def has_add_permission(self, request):
        return not models.DeveloperAlertSettings.objects.exists()


# ---- Website marketing (21 Dec 2026) ----------------------------------------------------------------------------------

@admin.register(models.MarketingSettings)
class MarketingSettingsAdmin(admin.ModelAdmin):
    """Tracking IDs (loaded only after a visitor accepts cookies), official profiles and contact details."""
    fieldsets = (("Tracking (loads only after cookie consent)", {"fields": ("ga4_id", "gtm_id", "meta_pixel_id", "search_console_token")}),
                 ("Brand details (keep identical on every profile and directory)", {"fields": ("same_as", "whatsapp_number", "phone", "email")}),
                 ("Leads", {"fields": ("lead_notify_email",)}))

    def has_add_permission(self, request):
        return not models.MarketingSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        from .marketing import clear_settings_cache
        clear_settings_cache()


@admin.register(models.Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("created_at", "name", "phone", "email", "kind", "trades_in", "preferred_time", "page", "contacted")
    list_filter = ("kind", "contacted", "trades_in")
    list_editable = ("contacted",)
    search_fields = ("name", "phone", "email")
    readonly_fields = ("consent_at", "created_at", "utm", "page")


@admin.register(models.Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ("created_at", "email", "name", "step", "next_send_at", "unsubscribed_at", "source")
    list_filter = ("step",)
    search_fields = ("email", "name")
    readonly_fields = ("consent_at", "created_at", "token")


@admin.register(models.Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    """Real reviews only, published with the customer's written permission."""
    list_display = ("name", "detail", "rating", "approved", "sort", "created_at")
    list_editable = ("approved", "sort")
