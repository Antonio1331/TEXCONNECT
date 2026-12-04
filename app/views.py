import json
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .demo_data import GARMENT_SMV, FACTORIES, WORKERS_POOL
from .calculator import calculate_feasibility


def index(request):
    return render(request, "index.html", {
        "page": "index",
        "factories_count": len(FACTORIES),
        "workers_count": len(WORKERS_POOL),
    })


def buyers(request):
    return render(request, "buyers.html", {
        "page": "buyers",
        "garments": GARMENT_SMV,
        "factories": FACTORIES,
    })


def factories(request):
    return render(request, "factories.html", {
        "page": "factories",
        "factories": FACTORIES,
        "garments": GARMENT_SMV,
        "workers": WORKERS_POOL,
    })


def workforce(request):
    return render(request, "workforce.html", {
        "page": "workforce",
        "workers": WORKERS_POOL,
    })


def directory(request):
    return render(request, "directory.html", {
        "page": "directory",
        "factories": FACTORIES,
    })


def analytics(request):
    return render(request, "analytics.html", {
        "page": "analytics",
    })


@csrf_exempt
def api_calculate(request):
    data = json.loads(request.body) if request.method == "POST" and request.body else request.GET
    factory_id = int(data.get("factory_id", 1))
    garment_key = data.get("garment", "tshirt")
    quantity = int(data.get("quantity", 20000))
    cal_days = int(data.get("days", 21))
    shift_hours = float(data.get("shift_hours", 8.0))
    custom_eff = data.get("efficiency")
    custom_eff = float(custom_eff) if custom_eff not in (None, "") else None

    factory = next((f for f in FACTORIES if f["id"] == factory_id), FACTORIES[0])
    result = calculate_feasibility(factory, garment_key, quantity, cal_days, shift_hours, custom_eff=custom_eff)

    # Сравнение всех подходящих фабрик для страницы заказчика
    ranking = []
    for f in FACTORIES:
        if garment_key in f["specs"]:
            calc = calculate_feasibility(f, garment_key, quantity, cal_days, shift_hours)
            ranking.append({
                "id": f["id"],
                "name": f["name"],
                "district": f["district"],
                "lines_free": f["lines_free"],
                "verified_orders": f["verified_orders"],
                "last_sync_days": f["last_sync_days"],
                "total_deficit": calc["total_deficit"],
                "new_cal_days": calc["solutions"]["new_cal_days"],
            })
    ranking.sort(key=lambda x: (x["total_deficit"], x["last_sync_days"]))
    result["ranking"] = ranking
    return JsonResponse(result)