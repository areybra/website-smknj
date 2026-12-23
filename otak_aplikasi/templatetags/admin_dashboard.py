from django import template

from ..dashboard import build_admin_dashboard_data

register = template.Library()


@register.simple_tag
def admin_dashboard_data():
    return build_admin_dashboard_data()
