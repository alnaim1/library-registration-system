import re

from django import template

from beneficiaries.models import nationality_label_ar

register = template.Library()


@register.filter
def whatsapp_link(phone):
    """يحوّل رقم الجوال إلى رابط محادثة واتساب جاهز (بافتراض رقم سعودي)."""
    digits = re.sub(r"\D", "", phone or "")
    if digits.startswith("00"):
        digits = digits[2:]
    if digits.startswith("0"):
        digits = "966" + digits[1:]
    elif not digits.startswith("966"):
        digits = "966" + digits
    return f"https://wa.me/{digits}"


@register.filter
def nat_label(code):
    """يحوّل رمز الجنسية المخزّن (SA, EG...) إلى التسمية العربية."""
    return nationality_label_ar(code) if code else ""
