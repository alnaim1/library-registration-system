from django.contrib import admin

from .models import Beneficiary


@admin.register(Beneficiary)
class BeneficiaryAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone_number", "nationality", "created_at")
    search_fields = ("full_name", "phone_number", "national_id")
    list_filter = ("nationality", "created_at")
    ordering = ("-created_at",)
