from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_safe

from .models import Device


@require_safe
def index(request):
    """Перелік пристроїв (ЛР16) + кількість і середня температура вимірювань (ЛР17).

    Один агрегований запит: annotate(Count, Avg) через LEFT JOIN. Без вимірювань
    Avg дає None (не 0), шаблон показує «немає даних».
    Пошук GET q (name__icontains) лише читає дані.
    """
    q = request.GET.get("q", "").strip()
    devices = Device.objects.annotate(
        measurement_count=Count("measurements"),
        avg_temperature=Avg("measurements__temperature"),
    ).order_by("serial")
    if q:
        devices = devices.filter(name__icontains=q)
    return render(request, "monitoring/index.html", {"devices": devices, "q": q})


@require_safe
def device_detail(request, pk):
    queryset = Device.objects.select_related("passport").prefetch_related("tags")
    device = get_object_or_404(queryset, pk=pk)
    measurements = device.measurements.order_by("-measured_at", "-pk")  # від найновішого
    return render(
        request,
        "monitoring/detail.html",
        {"device": device, "measurements": measurements},
    )
