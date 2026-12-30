# -*- coding: utf-8 -*-
"""Retaining-wall seismic design engine (AASHTO 2024 checks).

Extracted from Code.py. Inputs are function arguments; outputs are a
structured dict plus Result.txt and optional wall_profile.dxf.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict, fields
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Tuple


# ---------------------------------------------------------------------------
# Original functions from Code.py (lines 1–172)
# ---------------------------------------------------------------------------

def Kaecalculator(phi: float, psi: float, delta: float, alfa: float, kh: float, kv: float) -> float:
    """Mononobe-Okabe active earth-pressure coefficient Kae."""
    phi, psi, delta, alfa = map(math.radians, (phi, psi, delta, alfa))
    denom = 1.0 - kv
    if abs(denom) < 1e-12:
        raise ValueError("kv cannot be 1.0 (division by zero in seismic inertia angle).")
    theta = math.atan(kh / denom)
    p1 = math.cos(phi - theta - psi) ** 2
    p2 = math.cos(theta) * (math.cos(psi) ** 2) * math.cos(delta + psi + theta)
    p3 = math.sin(phi + delta) * math.sin(phi - theta - alfa)
    p4 = math.cos(delta + psi + theta) * math.cos(alfa - psi)
    if p2 == 0 or p4 == 0:
        raise ValueError("Invalid geometry/strength angles for Kae (zero denominator).")
    inner = p3 / p4
    if inner < 0:
        inner = 0.0
    kae = (p1 / p2) * (1.0 + math.sqrt(inner)) ** -2
    return kae


def Kpecalculator(phi: float, psi: float, delta: float, alfa: float, kh: float, kv: float) -> float:
    """Mononobe-Okabe passive earth-pressure coefficient Kpe."""
    phi, psi, delta, alfa = map(math.radians, (phi, psi, delta, alfa))
    denom = 1.0 - kv
    if abs(denom) < 1e-12:
        raise ValueError("kv cannot be 1.0 (division by zero in seismic inertia angle).")
    theta = math.atan(kh / denom)
    p1 = math.cos(phi - theta + psi) ** 2
    p2 = math.cos(theta) * (math.cos(psi) ** 2) * math.cos(delta - psi + theta)
    p3 = math.sin(phi + delta) * math.sin(phi - theta + alfa)
    p4 = math.cos(delta - psi + theta) * math.cos(alfa - psi)
    if p2 == 0 or p4 == 0:
        raise ValueError("Invalid geometry/strength angles for Kpe (zero denominator).")
    inner = p3 / p4
    if inner < 0:
        inner = 0.0
    kpe = (p1 / p2) * (1.0 - math.sqrt(inner)) ** -2
    return kpe


def eccentricity(
    DC_weight: float,
    EH_weight: float,
    EH_Active: float,
    WeightBody: float,
    WeightSoil: float,
    Mresistant_Body: float,
    Mresistant_Soil: float,
    M: float,
    bt: float,
) -> Tuple[float, float, float, float]:
    """Eccentricity, overturning D/C, and toe/heel stresses about point O."""
    Nv = DC_weight * WeightBody + EH_weight * WeightSoil
    Mr = DC_weight * Mresistant_Body + EH_weight * Mresistant_Soil
    Mot = EH_Active * M
    if abs(Nv) < 1e-12:
        raise ValueError("Vertical resultant is zero; check weights and load factors.")
    x_bar = (Mr - Mot) / Nv
    e = bt / 2.0 - x_bar
    DbC = Mot / Mr if abs(Mr) > 1e-12 else float("inf")
    I = bt ** 3 / 12.0
    if I == 0:
        raise ValueError("Foundation width bt cannot be zero.")
    c = bt / 2.0
    Smax = Nv / bt + Nv * e * c / I
    Smin = Nv / bt - Nv * e * c / I
    return e, DbC, Smax, Smin


def Sigma_V_Cal(vertical_force: float, bt: float, ec: float, soil_type: int) -> Tuple[float, float, float]:
    """Meyerhof-type vertical soil stress (clay vs cohesionless)."""
    e = abs(ec)
    sv=0
    sv_max=0
    sv_min=0
    if soil_type == 1:  # clay
        denom = bt - 2.0 * e
        if denom <= 0:
            raise ValueError("Effective clay bearing width (bt - 2e) is not positive.")
        sv = vertical_force / denom

    if soil_type == 0:
        sv_max = vertical_force / bt*(1+6*e/bt)
        sv_min = vertical_force / bt*(1-6*e/bt)
        if e > bt / 6.0:
            sv_max=2*vertical_force/(1.5*bt-3*e)
            sv_min = 0
        
    return sv, sv_max, sv_min


def draw_retaining_wall(
    h1: float,
    h2: float,
    h3: float,
    h4: float,
    b1: float,
    b2: float,
    b3: float,
    t1: float,
    t2: float,
    t3: float,
    filename: str,
) -> str:
    """Draw wall / key / stem / foundation polylines (ezdxf R2007)."""
    try:
        import ezdxf
    except ImportError as exc:
        raise RuntimeError("ezdxf is required to draw the DXF profile. pip install ezdxf") from exc

    # Footing: toe (b1) + stem seat (b2) + heel (b3), thickness t1
    # Stem: width t3 on the stem seat, height h1+h3 (front face / stem)
    # Key: width t2, depth h2 under the footing
    # Slope fill guide: height h4 above heel
    doc = ezdxf.new('R2007') # type: ignore
    msp = doc.modelspace()
    
        # مختصات شروع (گوشه پایین سمت چپ پاشنه)
        # فرض می‌کنیم نقطه (0,0) گوشه پایین سمت چپِ فونداسیون است
        
        # 1. ترسیم پایه (فونداسیون)
         # عرض دقیق پاشنه باید با توجه به شکل محاسبه شود
    total_width = b1 +t1+ t2 + b2
        
        # رئوس فونداسیون
    p_base_bottom_left = (0, 0)
    p_base_bottom_right = (total_width, 0)
    p_base_top_right = (total_width, h2)
    p_base_top_left = (0, h2)
        
        # ترسیم مستطیل پایه
    msp.add_lwpolyline([p_base_bottom_left, p_base_bottom_right, p_base_top_right, p_base_top_left], close=True)
        
        # 2. ترسیم کلید (Key)
        # کلید زیر فونداسیون قرار دارد و عمق آن h1 است
    p_key_left = (b3, 0)
    p_key_right = (b3 + t3, 0)
    p_key_bottom_right = (b3 + t3, -h1)
    p_key_bottom_left = (b3, -h1)
        
    msp.add_lwpolyline([p_key_left, p_key_bottom_left, p_key_bottom_right, p_key_right], close=True)
        
        # 3. ترسیم بدنه (Stem)
        # بدنه روی فونداسیون قرار دارد
        # شروع بدنه از b1 است
    stem_start_x = b1
    stem_bottom_y = h2
        
        # راس‌های بدنه (با تغییر ضخامت در ارتفاع)
        # تراز اول (t2)
    n1 = (stem_start_x, stem_bottom_y)
    n2 = (stem_start_x + t1+t2, stem_bottom_y)
        
        # تراز دوم (بالای h3)
    n3 = (stem_start_x+ t1+t2, stem_bottom_y + h3)
    n4 = (stem_start_x + t1, stem_bottom_y + h3)
        
        # تراز سوم (بالای h4)
    n5 = (stem_start_x + t1 , stem_bottom_y + h3 + h4)
    n6 = (stem_start_x , stem_bottom_y + h3 + h4)
        
        # ترسیم بدنه
    msp.add_lwpolyline([n5, n6, n1, n2, n3, n4], close=True)

    out = Path(filename)
    doc.saveas(str(out))
    return str(out.resolve())


# ---------------------------------------------------------------------------
# Input container (defaults = Code.py lines 174–196)
# ---------------------------------------------------------------------------

@dataclass
class WallInputs:
    Phi_Backfill: float = 30.0
    gamma_backfill: float = 1.9
    gamma_soil: float = 1.75
    gamma_body: float = 2.4
    Phi_Soil: float = 22.0
    Su_Soil: float = 5.1
    soilType: int = 1  # 1 = Soil, 0 = Rock
    CsoilType: int = 1  # 1 = Cohessive, 0 = Cohesionless
    qu: float = 30.0
    Ax: float = 0.3
    kv: float = 0.0
    Alfa: float = 17.3
    delta: float = 0.0
    psi: float = 0.0  # wall-face inclination from vertical (deg)
    b1: float = 2.0
    b2: float = 2.0
    b3: float = 2.39
    t1: float = 0.5
    t2: float = 0.5
    t3: float = 1.5
    h1: float = 1.0
    h2: float = 1.0
    h3: float = 3.0
    h4: float = 2.0
    Hpassive: float = 1.76

    def as_plain(self) -> Dict[str, float]:
        return asdict(self)


def default_inputs() -> WallInputs:
    return WallInputs()


def _pf(ok: bool) -> str:
    return "Pass" if ok else "Fail"


# ---------------------------------------------------------------------------
# Full calculation sequence from Code.py (geometry → report)
# ---------------------------------------------------------------------------

def calculate(inp: WallInputs,filename: str) -> Dict[str, Any]:
    """Run the original design sequence and return a structured result dict."""
    g = inp
    bt = g.b1 + g.b2 + g.t1+g.t2
    if bt <= 0:
        raise ValueError("Foundation width bt = b1+b2+t1+t2 must be positive.")

    kh = 0.5 * g.Ax
    alfa_rad = math.radians(g.Alfa)
    hslope = (g.b2 + g.t2)*math.tan(g.Alfa*math.pi/180)
    h = g.h2 + g.h3 + g.h4 + hslope
    # -------------- wall body calculation --------------- #
    Aslope = 0.5 * (g.b2 + g.t2) * hslope
    A1 = g.t1 * (g.h3 + g.h4)
    A2 = g.t2 * g.h3
    A3 = bt * g.h2
    A4 = g.t3 * g.h1
    A5 = g.h4 * g.t2
    A6 = (g.h4 + g.h3) * g.b2

    BA_Slope = g.b1 + g.t1 + 2/3 *(g.b2 + g.t2)
    BA1 = g.b1 + g.t1 / 2
    BA2 = g.b1 + g.t1 + g.t2 / 2
    BA3 = bt / 2
    BA4 = g.b3 + g.t3 / 2
    BA5 = BA2
    BA6 = g.b1 + g.t1 + g.t2 + g.b2 / 2

    LA1 = g.h2 + (g.h3 + g.h4) / 2
    LA2 = g.h2 + g.h3 / 2
    LA3 = g.h2 / 2
    LA5 = g.h2 + g.h3 + g.h4 / 2
    LA6 = (g.h3 + g.h4) / 2 + g.h2
    LA_Slope = g.h2 + g.h3 + g.h4 + hslope / 3

    # ------- Resistance Moments Calculation -------------- #
    Mr1 = A1*BA1 * g.gamma_body
    Mr2 = A2 * BA2*  g.gamma_body
    Mr3 = A3*  BA3*  g.gamma_body
    Mr4 = A4 * BA4 * g.gamma_body
    Mr5 = A5*  BA5*  g.gamma_backfill
    Mr6 = A6 * BA6*  g.gamma_backfill
    MrSlope = Aslope*  g.gamma_backfill * BA_Slope

    Mresistant_Soil = Mr5 + MrSlope + Mr6
    Mresistant_Body = Mr1 + Mr2 + Mr3 + Mr4
    WeightBody = g.gamma_body * (A1 + A2 + A3 + A4)
    WeightSoil = g.gamma_backfill * (A5 + A6 + Aslope)



    # ------- Inertia Force and Moments Calculation -------------- #
    F_Inertia_A1 = A1*g.gamma_body*kh
    F_Inertia_A2 = A2*g.gamma_body*kh
    F_Inertia_A3 = A3*g.gamma_body*kh
    F_Inertia_A5 = A5*g.gamma_backfill*kh
    F_Inertia_A6 = A6*g.gamma_backfill*kh
    F_Inertia_A_slope = Aslope*g.gamma_backfill*kh

    F_inertia = F_Inertia_A1 + F_Inertia_A2 + F_Inertia_A3 + F_Inertia_A5 + F_Inertia_A6 + F_Inertia_A_slope

    MinertA1 = F_Inertia_A1*LA1
    MinertA2 = F_Inertia_A2 * LA2
    MinertA3 = F_Inertia_A3 * LA3
    MinertA5 = F_Inertia_A5 * LA5
    MinertA6 = F_Inertia_A6 * LA6
    MinertA_A_slope = F_Inertia_A_slope * LA_Slope
    Minertia = MinertA1 + MinertA2 + MinertA3 + MinertA5 + MinertA6 + MinertA_A_slope



    # Static Rankine / Coulomb active and front Rankine passive
    Kpassive = math.tan(math.radians(45.0 + g.Phi_Soil / 2.0)) ** 2
    Fpassive = 0.5 * g.gamma_soil * (g.Hpassive ** 2) * Kpassive

    H_active = h
    psi = g.psi
    Kae = Kaecalculator(g.Phi_Backfill, psi, g.delta, g.Alfa, kh, g.kv)
    Ka = Kaecalculator(g.Phi_Backfill, psi, g.delta, g.Alfa, 0.0, 0.0)
    Pae = 0.5 * g.gamma_backfill * (H_active ** 2) * Kae
    Pa = 0.5 * g.gamma_backfill * (H_active ** 2) * Ka
    dp = Pae - Pa
    delta_rad = math.radians(g.delta)
    MomentStatics = Pa * (H_active / 3.0) * math.cos(delta_rad)
    MomentDynamics = dp * 0.6 * H_active * math.cos(delta_rad)
    Mquake = MomentDynamics + MomentStatics

    # ------------------------------------------------------------------
    # Strength Limit State  (AASHTO 11.6.3)
    # ------------------------------------------------------------------
    # Eccentricity Strength
    DC_w, EH_w, EH_a = 0.9, 1.0, 1.5
    e_SLS, DbC_SLS, Smax_SLS, Smin_SLS = eccentricity(
        DC_w, EH_w, EH_a, WeightBody, WeightSoil,
        Mresistant_Body, Mresistant_Soil, MomentStatics, bt,
    )
    e_lim_sls = bt / 3.0
    ecc_ok_sls = abs(e_SLS) < e_lim_sls  # 11.6.3.3, p.1500
    DbC_Str_Ecc=DbC_SLS
    Smax_Str_Ecc=Smax_SLS
    Smin_Str_Ecc=Smin_SLS
    
    #---------------------------------------------------
    # Slide Strength 

    Nv_sls = DC_w * WeightBody + EH_w * WeightSoil
    sv,sv_max_sls, sv_min_sls = Sigma_V_Cal(Nv_sls, bt, e_SLS, g.soilType)
    sv_sls=max(sv,0.5*(sv_max_sls+sv_min_sls))
    sv_Strength_bearing_loadcombo01=max(sv,sv_max_sls)

    Phi_t = 0.85 if g.CsoilType == 1 else 0.8
    Phi_ep = 0.5
    if g.CsoilType == 1:
        Rt = min(g.Su_Soil * bt, 0.5 * sv_sls * bt)
    else:
        Rt = Nv_sls * math.tan(math.radians(g.Phi_Soil))
    Rr_sls = Phi_t * Rt + Phi_ep * Fpassive
    sliding_demand_sls = EH_a * Pa
    DIC_sliding_sls = sliding_demand_sls / Rr_sls if Rr_sls else float("inf")
    sliding_ok_sls = DIC_sliding_sls <= 1.0  # 11.6.3.6 p.1500 / 10.6.3.4 p.1380

    # Bearing: load factors 1.5 / 1.35 / 1.25  (11.6.3.2 p.1497)
    Nv_br = 1.25 * WeightBody + 1.35 * WeightSoil
    e_br, _, _, _ = eccentricity(
        1.25, 1.35, 1.5, WeightBody, WeightSoil,
        Mresistant_Body, Mresistant_Soil, MomentStatics, bt,
    )
    sv_bearing,sv_maxb,sv_minb = Sigma_V_Cal(Nv_br, bt, e_br, g.soilType)
    sv_br=max(sv_bearing,sv_maxb)

    sv_br=max(sv_Strength_bearing_loadcombo01,sv_br) #-- Compare with the sigma_v Come From Load combination sliding


    DIC_bearing_sls = sv_br / (0.55 * g.qu) if g.qu else float("inf")
    bearing_ok_sls = DIC_bearing_sls <= 1.0

    # ------------------------------------------------------------------
    # Extreme Event Limit State  (AASHTO 11.6.5, p.1501)
    # ------------------------------------------------------------------
    #   Eccentricity
    M_state01 = Mquake + 0.5 * Minertia
    M_state02 = Minertia + max(0.5 * Mquake, MomentStatics)

    e01, DbC01, Smax01, Smin01 = eccentricity(
        1.0, 1.0, 1.0, WeightBody, WeightSoil,
        Mresistant_Body, Mresistant_Soil, M_state01, bt,
    )
    e02, DbC02, Smax02, Smin02 = eccentricity(
        1.0, 1.0, 1.0, WeightBody, WeightSoil,
        Mresistant_Body, Mresistant_Soil, M_state02, bt,
    )
    e_ext = max(abs(e01), abs(e02))
    ecc_ok_ext = e_ext < 0.4 * bt
    #----------------------------------------------------------------------
    # Bearing

    Nv_ext = WeightBody + WeightSoil
    sv1,sv_mx,sv_mn = Sigma_V_Cal(Nv_ext, bt, e_ext, g.soilType)
    sv_ext=max(sv1,sv_mx)

    DIC_bearing_ext = sv_ext / (0.8 * g.qu) if g.qu else float("inf")  # p.1494
    bearing_ok_ext = DIC_bearing_ext <= 1.0
    #-----------------------------------------------------------------------
    # Sliding
    sv_ext=max(sv1,0.5*(sv_mx+sv_mn))


    F_active_dynamic = max(Pae + 0.5 * F_inertia, F_inertia + max(0.5 * Pae, Pa))
    try:
        Kpe = Kpecalculator(g.Phi_Soil, psi, g.delta, 0.0, kh, g.kv)
    except ValueError:
        Kpe = Kpassive
    Fpea = 0.5 * g.gamma_soil * (g.Hpassive ** 2) * Kpe
    if g.CsoilType == 1:
        Rt_ext = min(g.Su_Soil * bt, 0.5 * sv_ext * bt)
    else:
        Rt_ext = Nv_ext * math.tan(math.radians(g.Phi_Soil))
    Rr_ext = Rt_ext + Fpea  # Φt = Φep = 1
    DIC_sliding_ext = F_active_dynamic / Rr_ext if Rr_ext else float("inf")
    sliding_ok_ext = DIC_sliding_ext <= 1.0

    results: Dict[str, Any] = {
        "inputs": g.as_plain(),
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "geometry": {
            "bt": bt,
            "H_active": H_active,
            "A1": A1, "A2": A2, "A3": A3, "A4": A4, "A5": A5, "A6": A6,
            "WeightBody": WeightBody, "WeightSoil": WeightSoil,
            "Mresistant_Body": Mresistant_Body, "Mresistant_Soil": Mresistant_Soil,
        },
        "Lateral_Loading": {
            "kh": kh, "Kactive_Dynamic": Kae, "Kactive_static": Ka, "Kpassive_Dynamic": Kpe, "Kpassive_Static": Kpassive,
            "Pactive_Dynamic": Pae, "Pactive_Static": Pa, 
            "F_inertia": F_inertia, "Fpassive_Static": Fpassive, "Fpassive_Dynamic": Fpea,
            "Active_Moment_Statics": MomentStatics, "Active_Moment_Dynamics": Mquake,
            "Moment_Body_inertia": Minertia,
        },
        "strength": {
            "e": e_SLS,  # fixed: original wrote e_Strength_Limit_State without _Ecc
            "e_limit": e_lim_sls,
            "DbC_overturning": DbC_SLS,
            "Smax": Smax_SLS, "Smin": Smin_SLS,
            "sv_max": sv_max_sls, "sv_min": sv_min_sls,
            "Rt": Rt, "Rr": Rr_sls,
            "FpStatic":Fpassive,
            "sliding_demand": sliding_demand_sls,
            "DIC_sliding": DIC_sliding_sls,
            "sv_bearing": sv_br, "DIC_bearing": DIC_bearing_sls,
            "ecc_status": _pf(ecc_ok_sls),
            "sliding_status": _pf(sliding_ok_sls),
            "bearing_status": _pf(bearing_ok_sls),
            "load_factors": {"DC_weight": DC_w, "EH_weight": EH_w, "EH_active": EH_a},
        },
        "extreme": {
            "e_state01": e01, "e_state02": e02, "e_max": e_ext,
            "e_limit": 0.4 * bt,
            "DbC_01": DbC01, "DbC_02": DbC02,
            "sv_01": 0, "sv_02": 0, "sv_max": sv_ext,
            "F_active_dynamic": F_active_dynamic,
            "Rt": Rt_ext, "Rr": Rr_ext, "Fpea": Fpea,
            "DIC_sliding": DIC_sliding_ext,
            "DIC_bearing": DIC_bearing_ext,
            "ecc_status": _pf(ecc_ok_ext),
            "sliding_status": _pf(sliding_ok_ext),
            "bearing_status": _pf(bearing_ok_ext),
        },
    }
    results["report_text"] = format_report(results)

    with open(filename, 'w', encoding='utf-8') as file_01:
        file_01.write(results["report_text"])
    #result_txt = Here /"static/resulta/Result.txt"
    #Path(result_txt).write_text(results["report_text"], encoding="utf-8")
    #results["result_txt"] = str(Path(result_txt).resolve())
    return results


def format_report(r: Dict[str, Any]) -> str:
    """Same section layout as Code.py Result.txt writer (lines 508–606)."""
    inp = r["inputs"]
    geo = r["geometry"]
    seis = r["Lateral_Loading"]
    s = r["strength"]
    x = r["extreme"]
    soil_name = "Wall is on a Soil Foundation" if int(inp["soilType"]) == 1 else "Wall is on a Rock Foundation"
    Csoil_name = "Soil Beneath Foundation is Cohesive" if int(inp["CsoilType"]) == 1 else "Soil Beneath Foundation is Cohesionless"

    def f(v: Any, n: int = 4) -> str:
        try:
            return f"{float(v):.{n}f}"
        except (TypeError, ValueError):
            return str(v)

    lines = [
        #"RETAINING WALL SUMMARY DESIGN REPORT",
        "AASHTO LRFD Bridge Design Specifications 2020 ",
        f" Generated: {r.get('timestamp', '')} ",
        "",
        "=" * 72,
        "1. GEOMETRY",
        "=" * 72,
        f"b1                    = {f(inp['b1'])} m",
        f"b2                    = {f(inp['b2'])} m",
        f"b3                    = {f(inp['b3'])} m",
        f"bt                    = {f(geo['bt'])} m",
        f"t1                    = {f(inp['t1'])} m",
        f"t2                    = {f(inp['t2'])} m",
        f"t3                    = {f(inp['t3'])} m",
        f"h1                    = {f(inp['h1'])} m",
        f"h2                    = {f(inp['h2'])} m",
        f"h3                    = {f(inp['h3'])} m",
        f"h4                    = {f(inp['h4'])} m",
        f"hpassive              = {f(inp['Hpassive'])} m",
        f"H_active              = {f(geo['H_active'])} m",
        f"Weight of the Concrete Structure      = {f(geo['WeightBody'])} t/m",
        f"Weight of the Soil Over the Structure = {f(geo['WeightSoil'])} t/m",
        "",
        "=" * 72,
        "2. SOIL AND SEISMIC PARAMETERS",
        "=" * 72,
        f"Phi_Backfill          = {f(inp['Phi_Backfill'], 2)} deg",
        f"Gamma_backfill        = {f(inp['gamma_backfill'], 3)} t/m3",
        f"Gamma_soil            = {f(inp['gamma_soil'], 3)} t/m3",
        f"Gamma_body            = {f(inp['gamma_body'], 3)} t/m3",
        f"Phi_Soil              = {f(inp['Phi_Soil'], 2)} deg",
        f"Su_Soil               = {f(inp['Su_Soil'], 3)} t/m2",
        f"Foundation Type               = {soil_name}",
        f"Soil Beneath Foundation Type  = {Csoil_name}",   
        f"Ultimate Bearing Stress = {f(inp['qu'], 2)} t/m2",
        f"Alfa                  = {f(inp['Alfa'], 2)} deg",
        f"delta                 = {f(inp['delta'], 2)} deg",
        f"Ax                    = {f(inp['Ax'], 3)}",
        f"kh (Seismic Horizontal Accelaration Coefficient (Page 1502))= {f(seis['kh'], 3)}",
        f"Kactive_Static        = {f(seis['Kactive_static'])}",
        f"Kactive_Dynamic       = {f(seis['Kactive_Dynamic'])}",
        f"Kpassive_Static       = {f(seis['Kpassive_Static'])}",
        f"Kpassive_Dynamic      = {f(seis['Kpassive_Dynamic'])}",
        f"Static Active Force   = {f(seis['Pactive_Static'])} t/m",
        f"Dynamic Active Force  = {f(seis['Pactive_Dynamic'])} t/m",
        "",
        "=" * 72,
        "3. STRENGTH LIMIT STATE",
        "=" * 72,
        "3.1 Eccentricity  (AASHTO 11.6.3.3, p.1500)",
        "    Load factors (According to Figure C11.5.6.2 Page (1489)):",
        "    Active Soil Pressure= 1.5, soil Weight = 1.0, Wall Body Weight = 0.9",
        f"    Eccentricity      = {f(s['e'])} m",
        f"    Maximum Allowable Eccentricity at Strength Limit State = {f(s['e_limit'])} m",
        f"    Overturning D/C at this Load Combination = {f(s['DbC_overturning'])}",
        f"    Maximum and Minimum Stress on Soil = {f(s['Smax'])} and {f(s['Smin'])} t/m2",
        f"    Status = {s['ecc_status']}",
        "",
        "3.2 Sliding  (AASHTO 11.6.3.6, p.1500 / 10.6.3.4, p.1380)",
        "    Load factors (According to Figure C11.5.6.2 Page (1489)):",
        "    Active Soil Pressure= 1.5, soil Weight = 1.0, Wall Body Weight = 0.9",
        "    Resistance Factors According to Table 10.5.5.2.2-1 Page (1338)",
        f"    Nominal Frictional Resistance Force = {f(s['Rt'])} t/m",
        f"    Nominal Passive Resistance Force= {f(s['FpStatic'])} t/m",
        f"    Factored Resistant Forces = {f(s['Rr'])} t/m",
        f"    Factored Sliding Force    = {f(s['sliding_demand'])} t/m",
        f"    D/C               = {f(s['DIC_sliding'])}",
        f"    Status            = {s['sliding_status']}",
        "",
        "3.3 Bearing  (AASHTO 11.6.3.2, p.1497)",
        "    Load factors (According to Figure C11.5.6.1 Page (1489)):",
        "    Load Factor 01:",
        "    Active Soil Pressure= 1.5, soil Weight = 1.35, Wall Body Weight = 1.25",
        "    Load Factor 02:",
        "    Active Soil Pressure= 1.5, soil Weight = 1.00, Wall Body Weight = 0.9",
        f"    Maximum Factored Stress on Foundation Soil   = {f(s['sv_bearing'])} t/m2",
        f"    Allowable Stress (0.55 qu According to Page (1493)) = {f(0.55 * inp['qu'])} t/m2",
        f"    D/C               = {f(s['DIC_bearing'])}",
        f"    Status            = {s['bearing_status']}",
        "",
        "=" * 72,
        "4. EXTREME EVENT LIMIT STATE",
        "=" * 72,
        "This Section is in Accordance to AASHTO 11.6.5 Page(1501)",
        "Load factors = 1.0, According to Figure C11.5.6-4 Page (1491)",
        "",
        "According to Page 1502, Two Loading Shall Be Condidered:",
        "  State 01:((",
        "  Dynamic Lateral Earth Force + 0.5 Inertial Seismic Loading of the Mass))",
        "",
        "  State 02:((",
        "  max(0.5 Dynamic Lateral Earth Force, Static Lateral Earth Force) +",
        "      0.5 Inertial Seismic Loading of the Mass))",
        "",
        "4.1 Eccentricity  (AASHTO 11.6.5, p.1501)",
        f"    Eccentricity Value at State 01           = {f(x['e_state01'])} m",
        f"    Eccentricity Value at State 02           = {f(x['e_state02'])} m",
        f"    Allowable Eccentricity (Equal to 0.4 Foundation Width) = {f(x['e_limit'])} m",
        f"    Status            = {x['ecc_status']}",
        "",
        "4.2 Sliding  (AASHTO 10.6.3.4 Page (1380))",
        f"    Active Soil Dynamic Force                                 = {f(x['F_active_dynamic'])} t/m",
        f"    Nominal Friction Resistance                               = {f(x['Rt'])} t/m",
        f"    Nomonal Dynamic Passive Force Resistance (Using hpassive) = {f(x['Fpea'])} t/m",
        f"    Factored Resistance Forces                                = {f(x['Rr'])} t/m",
        f"    Demand/Capacity                                           = {f(x['DIC_sliding'])}",
        f"    Status                                                    = {x['sliding_status']}",
        "",
        "4.3 Bearing   (AASHTO 11.6.3.2 Page (1497))",
        f"    Maximum Factored Stress on Foundation Soil  = {f(x['sv_max'])} t/m2",
        f"    Allowable Stress (According to AASHTO 11.5.8.) = {f(0.8 * inp['qu'])} t/m2",
        f"    D/C               = {f(x['DIC_bearing'])}",
        f"    Status            = {x['bearing_status']}",
        "",
    
        "=" * 72,
        "END OF REPORT",
        "=" * 72,
    ]
    return "\n".join(lines) + "\n"


def inputs_from_mapping(data: Dict[str, Any]) -> WallInputs:
    allowed = {f.name for f in fields(WallInputs)}
    cleaned = {}
    for key, value in data.items():
        if key not in allowed:
            continue
        if key == "soilType":
            cleaned[key] = int(value)
        else:
            cleaned[key] = float(value)
    return WallInputs(**cleaned)
