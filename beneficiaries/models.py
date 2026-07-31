import re

from django.conf import settings
from django.db import models


def normalize_phone(value):
    """
    تحويل رقم الجوال إلى صيغة موحّدة للمقارنة (آخر 9 أرقام)،
    بحيث 0512345678 و +966512345678 و 966512345678 تُعتبر نفس الرقم.
    """
    digits = re.sub(r"\D", "", value or "")
    return digits[-9:] if len(digits) >= 9 else digits


# (الرمز المخزّن بقاعدة البيانات، التسمية بالعربي، التسمية بالإنجليزي)
# تخزين رمز ثابت (بدل النص) يجعل الفرز/التجميع/الرسم البياني دقيق
# بغض النظر عن لغة صفحة التسجيل التي استُخدمت.
NATIONALITY_CODES = [
    ("SA", "السعودية", "Saudi Arabia"),
    ("YE", "اليمن", "Yemen"),
    ("EG", "مصر", "Egypt"),
    ("SY", "سوريا", "Syria"),
    ("IN", "الهند", "India"),
    ("PK", "باكستان", "Pakistan"),
    ("BD", "بنغلاديش", "Bangladesh"),
    ("PH", "الفلبين", "Philippines"),
    ("ET", "إثيوبيا", "Ethiopia"),
    ("ID", "إندونيسيا", "Indonesia"),
    ("NP", "نيبال", "Nepal"),
    ("OTHER", "أخرى", "Other"),
]


def nationality_choices(lang="ar"):
    """قائمة (رمز، تسمية) لاستخدامها بحقل الاختيار حسب اللغة."""
    idx = 1 if lang == "ar" else 2
    empty_label = "اختر الجنسية (اختياري)" if lang == "ar" else "Select nationality (optional)"
    return [("", empty_label)] + [(c[0], c[idx]) for c in NATIONALITY_CODES]


def nationality_label_ar(code):
    """تحويل الرمز المخزّن إلى التسمية العربية (تُستخدم بلوحة التحكم والتصدير)."""
    for c in NATIONALITY_CODES:
        if c[0] == code:
            return c[1]
    return code or ""


class Beneficiary(models.Model):
    full_name = models.CharField("الاسم الكامل", max_length=150)
    phone_number = models.CharField("رقم الجوال", max_length=20)
    phone_normalized = models.CharField(
        max_length=15, db_index=True, editable=False, blank=True
    )
    national_id = models.CharField(
        "رقم الهوية", max_length=20, blank=True, null=True
    )
    nationality = models.CharField(
        "الجنسية", max_length=10, blank=True, null=True
    )
    registered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="registrations",
        verbose_name="سجّله",
    )
    created_at = models.DateTimeField("تاريخ التسجيل", auto_now_add=True)

    class Meta:
        verbose_name = "مستفيد"
        verbose_name_plural = "المستفيدون"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name} - {self.phone_number}"

    def save(self, *args, **kwargs):
        self.phone_normalized = normalize_phone(self.phone_number)
        super().save(*args, **kwargs)

    def visit_count(self):
        """عدد مرات تسجيل هذا الشخص (بحساب رقم الجوال) بما في ذلك هذه الزيارة."""
        return Beneficiary.objects.filter(
            phone_normalized=self.phone_normalized
        ).count()

    def nationality_display(self):
        return nationality_label_ar(self.nationality)
