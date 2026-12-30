from django import template

from backend.index_desk import access_for

register = template.Library()


@register.simple_tag(takes_context=True)
def internal_page_open(context):
    """True when the signed-in admin account may open the internal Research Analyst page."""
    request = context.get("request")
    return bool(request and access_for(request.user))
