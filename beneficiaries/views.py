import json

import openpyxl
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import HttpResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone

from .forms import BeneficiaryForm
from .models import Beneficiary, nationality_label_ar


def register_view(request, lang="ar"):
    success_count = None
    new_id = None

    if request.method == "POST":
        form = BeneficiaryForm(request.POST, lang=lang)
        if form.is_valid():
            beneficiary = form.save(commit=False)
            if request.user.is_authenticated:
                beneficiary.registered_by = request.user
            beneficiary.save()
            url_name = "register_en" if lang == "en" else "register"
            return redirect(
                f"{reverse_lazy(url_name)}?ok=1&visits={beneficiary.visit_count()}&id={beneficiary.pk}"
            )
    else:
        form = BeneficiaryForm(lang=lang)

    if request.GET.get("ok") == "1":
        success_count = request.GET.get("visits")
        new_id = request.GET.get("id")

    template = "beneficiaries/register_en.html" if lang == "en" else "beneficiaries/register.html"
    return render(
        request,
        template,
        {"form": form, "success_count": success_count, "new_id": new_id, "lang": lang},
    )


class StaffLoginView(LoginView):
    template_name = "beneficiaries/login.html"

    def get_success_url(self):
        return reverse_lazy("dashboard")


def logout_view(request):
    auth_logout(request)
    return redirect("login")


def _apply_filters(records, query, date_from, date_to):
    if query:
        records = (
            records.filter(full_name__icontains=query)
            | records.filter(phone_number__icontains=query)
            | records.filter(national_id__icontains=query)
        )
    if date_from:
        records = records.filter(created_at__date__gte=date_from)
    if date_to:
        records = records.filter(created_at__date__lte=date_to)
    return records


@login_required(login_url="login")
def dashboard_view(request):
    query = request.GET.get("q", "").strip()
    date_from = request.GET.get("from", "").strip()
    date_to = request.GET.get("to", "").strip()

    records = _apply_filters(Beneficiary.objects.all(), query, date_from, date_to)

    total_count = Beneficiary.objects.count()
    today_count = Beneficiary.objects.filter(
        created_at__date=timezone.localdate()
    ).count()
    unique_people = Beneficiary.objects.values("phone_normalized").distinct().count()
    repeat_people = (
        Beneficiary.objects.values("phone_normalized")
        .annotate(c=Count("id"))
        .filter(c__gt=1)
        .count()
    )

    # بيانات الرسم البياني للجنسيات (على نطاق الفلترة الحالية)
    nationality_qs = (
        records.exclude(nationality__isnull=True)
        .exclude(nationality="")
        .values("nationality")
        .annotate(c=Count("id"))
        .order_by("-c")
    )
    nationality_chart_data = {
        "labels": [nationality_label_ar(n["nationality"]) for n in nationality_qs],
        "counts": [n["c"] for n in nationality_qs],
    }

    paginator = Paginator(records.order_by("-created_at"), 25)
    page_obj = paginator.get_page(request.GET.get("page"))

    phones_in_page = [b.phone_normalized for b in page_obj]
    counts_map = dict(
        Beneficiary.objects.filter(phone_normalized__in=phones_in_page)
        .values("phone_normalized")
        .annotate(c=Count("id"))
        .values_list("phone_normalized", "c")
    )
    for b in page_obj:
        b.visits = counts_map.get(b.phone_normalized, 1)

    context = {
        "page_obj": page_obj,
        "query": query,
        "date_from": date_from,
        "date_to": date_to,
        "total_count": total_count,
        "today_count": today_count,
        "unique_people": unique_people,
        "repeat_people": repeat_people,
        "nationality_chart_data": nationality_chart_data,
    }
    return render(request, "beneficiaries/dashboard.html", context)


@login_required(login_url="login")
def repeat_beneficiaries_view(request):
    """قائمة الأشخاص المتكررين مجمّعة برقم الجوال مع عدد مرات الأخذ."""
    query = request.GET.get("q", "").strip()
    records = Beneficiary.objects.all()
    if query:
        records = records.filter(full_name__icontains=query) | records.filter(
            phone_number__icontains=query
        )

    grouped = (
        records.values("phone_normalized")
        .annotate(visits=Count("id"))
        .order_by("-visits")
    )

    rows = []
    for g in grouped:
        latest = (
            Beneficiary.objects.filter(phone_normalized=g["phone_normalized"])
            .order_by("-created_at")
            .first()
        )
        if latest:
            rows.append(
                {
                    "id": latest.pk,
                    "full_name": latest.full_name,
                    "phone_number": latest.phone_number,
                    "nationality": latest.nationality,
                    "visits": g["visits"],
                    "last_visit": latest.created_at,
                    "phone_normalized": latest.phone_normalized,
                }
            )

    rows.sort(key=lambda r: r["visits"], reverse=True)

    paginator = Paginator(rows, 25)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "beneficiaries/repeat_beneficiaries.html",
        {"page_obj": page_obj, "query": query},
    )


@login_required(login_url="login")
def export_excel_view(request):
    query = request.GET.get("q", "").strip()
    date_from = request.GET.get("from", "").strip()
    date_to = request.GET.get("to", "").strip()

    records = _apply_filters(
        Beneficiary.objects.all().order_by("-created_at"), query, date_from, date_to
    )

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "المستفيدون"
    ws.sheet_view.rightToLeft = True

    headers = ["#", "الاسم الكامل", "رقم الجوال", "رقم الهوية", "الجنسية", "عدد المرات", "تاريخ التسجيل"]
    ws.append(headers)

    for idx, b in enumerate(records, start=1):
        ws.append(
            [
                idx,
                b.full_name,
                b.phone_number,
                b.national_id or "",
                b.nationality_display(),
                b.visit_count(),
                b.created_at.strftime("%Y-%m-%d %H:%M"),
            ]
        )

    for col in ws.columns:
        max_len = max(len(str(cell.value)) for cell in col if cell.value is not None)
        ws.column_dimensions[col[0].column_letter].width = max(12, max_len + 4)

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"مستفيدو_المكتبة_{timezone.localdate()}.xlsx"
    response["Content-Disposition"] = f"attachment; filename*=UTF-8''{filename}"
    wb.save(response)
    return response


def receipt_view(request, pk):
    """
    إيصال تسجيل قابل للطباعة (يحفظ كـ PDF عبر خاصية الطباعة بالمتصفح).
    متاح بدون تسجيل دخول حتى يقدر الموظف بنفس لحظة التسجيل يطبعه للمستفيد مباشرة،
    ولا يعرض رقم الهوية تقليلاً لأي حساسية بخصوص الرابط.
    """
    beneficiary = get_object_or_404(Beneficiary, pk=pk)
    return render(
        request,
        "beneficiaries/receipt.html",
        {
            "b": beneficiary,
            "visits": beneficiary.visit_count(),
            "nationality": beneficiary.nationality_display(),
        },
    )
