import math
from .demo_data import GARMENT_SMV, FACTORIES, WORKERS_POOL


def calculate_feasibility(factory, garment_key, quantity, cal_days, shift_hours=8.0, custom_smv=None, custom_eff=None):
    smv_data = custom_smv if custom_smv else GARMENT_SMV.get(garment_key, GARMENT_SMV["tshirt"])
    eff = float(custom_eff) if custom_eff is not None else factory["efficiency"]
    work_days = max(1, math.floor(int(cal_days) * 6 / 7))
    eff_hours_per_worker = work_days * float(shift_hours) * eff

    stages = ["cutting", "sewing", "finishing"]
    breakdown = {}
    total_deficit = 0
    max_days_needed = work_days

    for stage in stages:
        smv = float(smv_data[stage])
        hours_needed = (int(quantity) * smv) / 60.0
        workers_needed = math.ceil(hours_needed / eff_hours_per_worker) if eff_hours_per_worker > 0 else 0
        workers_have = factory["staff"][stage]
        raw_deficit = max(0, workers_needed - workers_have)

        available_in_pool = [
            w for w in WORKERS_POOL
            if w["role"] == stage and w["available"]
        ]
        pool_cover = min(raw_deficit, len(available_in_pool), 2 if stage == "sewing" else 1)
        final_deficit = raw_deficit - pool_cover
        total_deficit += final_deficit

        effective_staff = workers_have + pool_cover
        if effective_staff > 0:
            days_with_pool = math.ceil(hours_needed / (effective_staff * float(shift_hours) * eff))
            if days_with_pool > max_days_needed:
                max_days_needed = days_with_pool

        breakdown[stage] = {
            "smv": round(smv, 2),
            "hours_needed": round(hours_needed),
            "workers_needed": workers_needed,
            "workers_have": workers_have,
            "raw_deficit": raw_deficit,
            "pool_available": pool_cover,
            "final_deficit": final_deficit,
            "candidates": available_in_pool[:pool_cover],
        }

    extra_work_days = max(0, max_days_needed - work_days)
    subcontract_qty = 0
    if total_deficit > 0:
        ratios = []
        for stage in stages:
            need = breakdown[stage]["workers_needed"]
            have_plus_pool = breakdown[stage]["workers_have"] + breakdown[stage]["pool_available"]
            if need > 0:
                ratios.append(have_plus_pool / need)
        min_ratio = min(ratios) if ratios else 1.0
        subcontract_qty = math.ceil(int(quantity) * (1 - min_ratio))

    return {
        "factory": factory,
        "garment_key": garment_key,
        "quantity": int(quantity),
        "cal_days": int(cal_days),
        "work_days": work_days,
        "shift_hours": float(shift_hours),
        "efficiency": round(eff, 2),
        "eff_hours_per_worker": round(eff_hours_per_worker, 1),
        "breakdown": breakdown,
        "total_deficit": total_deficit,
        "solutions": {
            "shift_extra_days": extra_work_days,
            "new_work_days": work_days + extra_work_days,
            "new_cal_days": math.ceil((work_days + extra_work_days) * 7 / 6),
            "subcontract_qty": subcontract_qty,
            "partner_factory": next((f["name"] for f in FACTORIES if f["id"] != factory["id"] and garment_key in f["specs"]), "Chortoq Sewing Line"),
        },
    }