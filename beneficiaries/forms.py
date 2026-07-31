from django import forms

from .models import Beneficiary, nationality_choices


class BeneficiaryForm(forms.ModelForm):
    """
    نموذج تسجيل المستفيد - يدعم لغتين (ar / en) عبر معامل lang،
    مع الحفاظ على نفس أسماء الحقول وبنية الحفظ بقاعدة البيانات.
    """

    class Meta:
        model = Beneficiary
        fields = ["full_name", "phone_number", "national_id", "nationality"]

    def __init__(self, *args, lang="ar", **kwargs):
        super().__init__(*args, **kwargs)
        self.lang = lang

        self.fields["nationality"] = forms.ChoiceField(
            label="الجنسية" if lang == "ar" else "Nationality",
            choices=nationality_choices(lang),
            required=False,
        )

        if lang == "en":
            self.fields["full_name"].label = "Full Name"
            self.fields["full_name"].widget.attrs.update(
                {"placeholder": "Full name", "autofocus": True}
            )
            self.fields["phone_number"].label = "Phone Number"
            self.fields["phone_number"].widget.attrs.update(
                {"placeholder": "05XXXXXXXX", "inputmode": "tel"}
            )
            self.fields["national_id"].label = "National ID"
            self.fields["national_id"].widget.attrs.update(
                {"placeholder": "National ID (optional)"}
            )
            self.fields["national_id"].required = False
        else:
            self.fields["full_name"].label = "الاسم الكامل"
            self.fields["full_name"].widget.attrs.update(
                {"placeholder": "الاسم الكامل", "autofocus": True}
            )
            self.fields["phone_number"].label = "رقم الجوال"
            self.fields["phone_number"].widget.attrs.update(
                {"placeholder": "05XXXXXXXX", "inputmode": "tel"}
            )
            self.fields["national_id"].label = "رقم الهوية"
            self.fields["national_id"].widget.attrs.update(
                {"placeholder": "رقم الهوية (اختياري)"}
            )
            self.fields["national_id"].required = False

        for field in self.fields.values():
            css_class = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = css_class

    def clean_phone_number(self):
        phone = self.cleaned_data["phone_number"].strip()
        digits = "".join(ch for ch in phone if ch.isdigit() or ch == "+")
        if len(digits) < 9:
            msg = "Invalid phone number" if self.lang == "en" else "رقم الجوال غير صحيح، تحقق منه"
            raise forms.ValidationError(msg)
        return phone
