from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .forms import MeasurementForm
from .models import Device


def device_list(request):
    q = request.GET.get("q", "").strip()
    devices = Device.objects.annotate(
        avg_temperature=Avg("measurements__temperature"),
        measurement_count=Count("measurements"),
    )
    if q:
        devices = devices.filter(Q(name__icontains=q) | Q(serial__icontains=q))
    return render(
        request,
        "monitoring/device_list.html",
        {"devices": devices.order_by("serial"), "q": q},
    )


def device_detail(request, pk):
    device = get_object_or_404(
        Device.objects.annotate(avg_temperature=Avg("measurements__temperature")),
        pk=pk,
    )
    measurements = device.measurements.order_by("measured_at")
    return render(
        request,
        "monitoring/device_detail.html",
        {"device": device, "measurements": measurements},
    )


@login_required
@require_http_methods(["GET", "POST"])
def measurement_create(request):
    data = request.POST if request.method == "POST" else None
    form = MeasurementForm(data, user=request.user)
    if request.method == "POST" and form.is_valid():
        measurement = form.save()
        return redirect("monitoring:detail", pk=measurement.device_id)
    return render(request, "monitoring/measurement_form.html", {"form": form})


@login_required
@require_POST
def device_delete(request, pk):
    device = get_object_or_404(Device, pk=pk, owner=request.user)
    try:
        device.delete()
    except ProtectedError:
        return render(
            request,
            "monitoring/device_detail.html",
            {
                "device": device,
                "measurements": device.measurements.order_by("measured_at"),
                "error": "Пристрій має вимірювання й не може бути видалений.",
            },
            status=409,
        )
    return redirect("monitoring:list")
