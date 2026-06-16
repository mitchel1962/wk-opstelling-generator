import re
import math
import random
from html import escape
from typing import Optional, Dict, Any, List, Tuple

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="WK Opstelling Generator V18", layout="wide")

FORMATIONS = {
    "4-3-3": [["LW", "ST", "RW"], ["LCM", "CM", "RCM"], ["LB", "LCB", "RCB", "RB"], ["GK"]],
    "4-2-3-1": [["ST"], ["LW", "CAM", "RW"], ["LDM", "RDM"], ["LB", "LCB", "RCB", "RB"], ["GK"]],
    "4-4-2": [["LS", "RS"], ["LM", "LCM", "RCM", "RM"], ["LB", "LCB", "RCB", "RB"], ["GK"]],
    "3-5-2": [["LS", "RS"], ["LM", "LCM", "CM", "RCM", "RM"], ["LCB", "CB", "RCB"], ["GK"]],
    "5-3-2": [["LS", "RS"], ["LCM", "CM", "RCM"], ["LWB", "LCB", "CB", "RCB", "RWB"], ["GK"]],
    "4-1-2-1-2": [["LS", "RS"], ["CAM"], ["LCM", "RCM"], ["CDM"], ["LB", "LCB", "RCB", "RB"], ["GK"]],
    "4-3-2-1": [["ST"], ["LAM", "RAM"], ["LCM", "CM", "RCM"], ["LB", "LCB", "RCB", "RB"], ["GK"]],
}

BASE_SLOT = {
    "LCB": "CB", "RCB": "CB", "CB": "CB",
    "LDM": "CDM", "RDM": "CDM", "CDM": "CDM",
    "LCM": "CM", "RCM": "CM", "CM": "CM",
    "LAM": "CAM", "RAM": "CAM", "CAM": "CAM",
    "LS": "ST", "RS": "ST", "ST": "ST",
    "LWB": "LWB", "RWB": "RWB", "LB": "LB", "RB": "RB",
    "LM": "LM", "RM": "RM", "LW": "LW", "RW": "RW", "GK": "GK",
}

POSITION_RULES = {
    "GK":  {"full": {"GK"}, "penalty": set()},
    "CB":  {"full": {"CB"}, "penalty": {"LB", "RB"}},
    "RB":  {"full": {"RB", "RWB"}, "penalty": {"CB", "LB", "LWB", "RM"}},
    "RWB": {"full": {"RB", "RWB"}, "penalty": {"CB", "LB", "LWB", "RM"}},
    "LB":  {"full": {"LB", "LWB"}, "penalty": {"CB", "RB", "RWB", "LM"}},
    "LWB": {"full": {"LB", "LWB"}, "penalty": {"CB", "RB", "RWB", "LM"}},
    "CDM": {"full": {"CDM", "CM"}, "penalty": set()},
    "CM":  {"full": {"CM", "CDM", "CAM"}, "penalty": set()},
    "CAM": {"full": {"CAM"}, "penalty": {"LW", "RW"}},
    "RM":  {"full": {"RM", "RW"}, "penalty": {"LM"}},
    "LM":  {"full": {"LM", "LW"}, "penalty": {"RM"}},
    "LW":  {"full": {"LW", "LM"}, "penalty": {"RW"}},
    "RW":  {"full": {"RW", "RM"}, "penalty": {"LW"}},
    "ST":  {"full": {"ST"}, "penalty": {"LW", "RW"}},
}

DEFAULT_ALTS = {
    "GK": "GK",
    "CB": "CB,LB(-2),RB(-2)",
    "RB": "RB,RWB,CB(-2),LB(-2),LWB(-2),RM(-2)",
    "RWB": "RWB,RB,CB(-2),LB(-2),LWB(-2),RM(-2)",
    "LB": "LB,LWB,CB(-2),RB(-2),RWB(-2),LM(-2)",
    "LWB": "LWB,LB,CB(-2),RB(-2),RWB(-2),LM(-2)",
    "CDM": "CDM,CM",
    "CM": "CM,CDM,CAM",
    "CAM": "CAM,LW(-2),RW(-2)",
    "RM": "RM,RW,LM(-2)",
    "LM": "LM,LW,RM(-2)",
    "LW": "LW,LM,RW(-2)",
    "RW": "RW,RM,LW(-2)",
    "ST": "ST,LW(-2),RW(-2)",
}

COUNTRY_STYLE = {
    "Nederland": ("🇳🇱", "#ff7a00", "#ffffff"), "Frankrijk": ("🇫🇷", "#1d4ed8", "#ffffff"),
    "België": ("🇧🇪", "#facc15", "#111111"), "Argentinië": ("🇦🇷", "#75aadb", "#111111"),
    "Portugal": ("🇵🇹", "#006600", "#ffffff"), "Spanje": ("🇪🇸", "#c60b1e", "#ffffff"),
    "Duitsland": ("🇩🇪", "#111111", "#ffffff"), "Engeland": ("🏴", "#ffffff", "#111111"),
    "Brazilië": ("🇧🇷", "#009c3b", "#ffdf00"), "Zuid-Korea": ("🇰🇷", "#cd2e3a", "#ffffff"),
    "Mexico": ("🇲🇽", "#006847", "#ffffff"), "Algerije": ("🇩🇿", "#006233", "#ffffff"),
    "Egypte": ("🇪🇬", "#ce1126", "#ffffff"), "Australië": ("🇦🇺", "#006b3f", "#ffcd00"),
    "Uruguay": ("🇺🇾", "#60a5fa", "#111111"), "Zwitserland": ("🇨🇭", "#ef4444", "#ffffff"),
    "Canada": ("🇨🇦", "#ef4444", "#ffffff"), "Marokko": ("🇲🇦", "#c1272d", "#ffffff"),
    "Zweden": ("🇸🇪", "#005293", "#fecb00"), "Japan": ("🇯🇵", "#ffffff", "#111111"),
    "Verenigde-Staten": ("🇺🇸", "#1d4ed8", "#ffffff"), "Kroatië": ("🇭🇷", "#ef4444", "#ffffff"),
    "Ghana": ("🇬🇭", "#facc15", "#111111"), "Colombia": ("🇨🇴", "#facc15", "#111111"),
}

POS_NL_MAP = {
    "keeper": "GK", "doelman": "GK", "goalkeeper": "GK",
    "centrale verdediger": "CB", "centrumverdediger": "CB", "verdediger": "CB",
    "linkervleugelverdediger": "LB", "linksback": "LB", "linker verdediger": "LB",
    "rechtervleugelverdediger": "RB", "rechtsback": "RB", "rechter verdediger": "RB",
    "defensief middenveld": "CDM", "controlerende middenvelder": "CDM",
    "centraal middenveld": "CM", "middenveld": "CM", "middenvelder": "CM",
    "aanvallend middenveld": "CAM", "schaduwspits": "CAM",
    "linker middenveld": "LM", "rechter middenveld": "RM",
    "linksbuiten": "LW", "linkervleugel": "LW", "linkervleugelspeler": "LW",
    "rechtsbuiten": "RW", "rechtervleugel": "RW", "rechtervleugelspeler": "RW",
    "centrumspits": "ST", "spits": "ST", "aanvaller": "ST",
}

GROUPS_2026 = {
    "A": ["Mexico", "Zuid-Afrika", "Zuid-Korea", "Tsjechië"],
    "B": ["Canada", "Bosnië en Herzegovina", "Qatar", "Zwitserland"],
    "C": ["Brazilië", "Marokko", "Haïti", "Schotland"],
    "D": ["Verenigde-Staten", "Paraguay", "Australië", "Turkije"],
    "E": ["Duitsland", "Curaçao", "Ivoorkust", "Ecuador"],
    "F": ["Nederland", "Japan", "Zweden", "Tunesië"],
    "G": ["België", "Egypte", "Iran", "Nieuw-Zeeland"],
    "H": ["Spanje", "Kaapverdië", "Saoedi-Arabië", "Uruguay"],
    "I": ["Frankrijk", "Senegal", "Irak", "Noorwegen"],
    "J": ["Argentinië", "Algerije", "Oostenrijk", "Jordanië"],
    "K": ["Portugal", "Democratische Republiek Congo", "Oezbekistan", "Colombia"],
    "L": ["Engeland", "Kroatië", "Ghana", "Panama"],
}


def parse_market_value(v) -> float:
    if pd.isna(v):
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace("\xa0", " ").lower().strip()
    num = re.search(r"([0-9]+(?:[\.,][0-9]+)?)", s)
    if not num:
        return 0.0
    val = float(num.group(1).replace(".", "").replace(",", "."))
    if "dzd" in s or "k" in s:
        val /= 1000
    return val


def parse_age(v) -> Optional[int]:
    if pd.isna(v):
        return None
    m = re.search(r"\((\d+)\)", str(v))
    return int(m.group(1)) if m else None


def rating_from_value_age(value_mln: float, age: Optional[int]) -> int:
    value_mln = max(float(value_mln or 0), 0)
    value_eur = value_mln * 1_000_000
    if value_mln >= 150:
        base = 92
    elif value_mln > 100:
        base = 91
    elif abs(value_mln - 100) < 0.000001:
        base = 90
    elif value_mln >= 20:
        base = 80 + int(value_mln // 10)
    elif value_mln >= 10:
        base = 80
    elif value_mln >= 1:
        whole = int(value_mln // 1)
        base = 70 if whole <= 1 else 70 + whole
    elif value_eur >= 100_000:
        base = 60 + int(value_eur // 100_000)
    else:
        base = 50 + int(value_eur // 10_000)
    age_bonus = 0
    if age is not None and not pd.isna(age):
        age = int(age)
        if age >= 30:
            age_bonus = age - 29
        elif age <= 20:
            age_bonus = -(21 - age)
    return int(max(40, min(99, base + age_bonus)))


def map_position(pos) -> Optional[str]:
    if pd.isna(pos):
        return None
    p = str(pos).lower().strip()
    if not p:
        return None
    up = p.upper().replace(" ", "")
    if up in POSITION_RULES:
        return up
    for key, val in POS_NL_MAP.items():
        if key in p:
            return val
    return None


def clean_dataframe(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df.columns = [str(c).strip() for c in df.columns]
    if {"Land", "Naam", "Hoofdpositie", "Posities"}.issubset(df.columns):
        out = df.copy()
    else:
        name_col = "Naam + Positie" if "Naam + Positie" in df.columns else None
        if name_col is None:
            raise ValueError("Ik kan geen kolom 'Naam + Positie' of opgeschoonde kolommen vinden.")
        records = []
        i = 0
        while i < len(df):
            row = df.iloc[i]
            name = row.get(name_col)
            if pd.isna(name) or str(name).strip() == "":
                i += 1
                continue
            pos_text = df.iloc[i + 1].get(name_col) if i + 1 < len(df) else None
            hp = map_position(pos_text)
            if hp:
                records.append({
                    "Land": row.get("Land"), "Rugnummer": row.get("Rugnummer"), "Naam": str(name).strip(),
                    "Transfermarkt positie": pos_text, "Geboortedatum": row.get("Geboortedatum"),
                    "Marktwaarde": row.get("Marktwaarde"), "Hoofdpositie": hp, "Posities": DEFAULT_ALTS.get(hp, hp),
                })
                i += 2
            else:
                i += 1
        out = pd.DataFrame(records)
    for col in ["Land", "Naam", "Hoofdpositie", "Posities"]:
        if col not in out.columns:
            out[col] = ""
    out = out.dropna(subset=["Land", "Naam"])
    out["Land"] = out["Land"].astype(str).str.strip()
    out["Naam"] = out["Naam"].astype(str).str.strip()
    out = out[(out["Land"] != "") & (out["Naam"] != "")]
    if "Marktwaarde_mln" not in out.columns:
        out["Marktwaarde_mln"] = out.get("Marktwaarde", pd.Series([0] * len(out))).apply(parse_market_value)
    else:
        fallback = out.get("Marktwaarde", pd.Series([0] * len(out))).apply(parse_market_value)
        out["Marktwaarde_mln"] = pd.to_numeric(out["Marktwaarde_mln"], errors="coerce").fillna(fallback)
    if "Leeftijd" not in out.columns:
        out["Leeftijd"] = out.get("Geboortedatum", pd.Series([None] * len(out))).apply(parse_age)
    else:
        out["Leeftijd"] = pd.to_numeric(out["Leeftijd"], errors="coerce")
    out["Hoofdpositie"] = out["Hoofdpositie"].apply(lambda x: map_position(x) or str(x).strip().upper())
    out["Posities"] = out["Hoofdpositie"].apply(lambda hp: DEFAULT_ALTS.get(str(hp).upper(), str(hp).upper()))
    out["Rating"] = out.apply(lambda r: rating_from_value_age(float(r["Marktwaarde_mln"]), None if pd.isna(r["Leeftijd"]) else int(r["Leeftijd"])), axis=1)
    if "Club" not in out.columns:
        out["Club"] = ""
    out = out.drop_duplicates(subset=["Land", "Naam"]).reset_index(drop=True)
    return out


def effective_rating_for_slot(player: pd.Series, slot: str) -> Optional[float]:
    base_slot = BASE_SLOT.get(slot, slot)
    hp = map_position(player.get("Hoofdpositie", "")) or str(player.get("Hoofdpositie", "")).upper().strip()
    rating = float(player.get("Rating", 60))
    rules = POSITION_RULES.get(hp)
    if not rules:
        return None
    if base_slot in rules["full"]:
        return rating
    if base_slot in rules["penalty"]:
        return rating - 2
    return None


def player_score(player: pd.Series, slot: str) -> float:
    eff = effective_rating_for_slot(player, slot)
    if eff is None:
        return -9999
    base_slot = BASE_SLOT.get(slot, slot)
    hp = map_position(player.get("Hoofdpositie", "")) or str(player.get("Hoofdpositie", "")).upper().strip()
    exact_bonus = 0.2 if hp == base_slot else 0.0
    return eff + exact_bonus


def pick_lineup(team: pd.DataFrame, formation_name: str) -> Dict[str, Any]:
    slots = [slot for line in FORMATIONS[formation_name] for slot in line]
    used = set()
    lineup = []
    def scarcity(s):
        b = BASE_SLOT[s]
        if s == "GK": return 0
        if b in ["LB", "RB", "LWB", "RWB"]: return 1
        if b == "CB": return 2
        if b in ["LW", "RW", "LM", "RM", "ST"]: return 3
        return 4
    order = sorted(slots, key=scarcity)
    for slot in order:
        candidates = team[~team.index.isin(used)].copy()
        if candidates.empty:
            return {"ok": False}
        candidates["_score"] = candidates.apply(lambda r: player_score(r, slot), axis=1)
        best = candidates.sort_values(["_score", "Rating"], ascending=False).iloc[0]
        if best["_score"] < 0:
            return {"ok": False}
        bp = best.copy()
        eff = effective_rating_for_slot(bp, slot)
        bp["EffectieveRating"] = int(round(eff if eff is not None else bp.get("Rating", 60)))
        bp["RatingStraf"] = int(round(float(bp.get("Rating", 60)) - float(bp["EffectieveRating"])))
        used.add(best.name)
        lineup.append((slot, bp))
    line_map = {slot: player for slot, player in lineup}
    ordered = [(slot, line_map[slot]) for slot in slots]
    total = sum(float(p.get("EffectieveRating", p["Rating"])) for _, p in ordered)
    return {"ok": True, "formation": formation_name, "lineup": ordered, "total": total, "average": total / 11, "used_idx": used}


def find_best(team: pd.DataFrame, selected: str) -> Optional[Dict[str, Any]]:
    if selected != "Automatisch beste formatie":
        return pick_lineup(team, selected)
    results = []
    for f in FORMATIONS:
        r = pick_lineup(team, f)
        if r and r.get("ok"):
            results.append(r)
    return sorted(results, key=lambda x: x["total"], reverse=True)[0] if results else None


def card_html(player: pd.Series, slot: str, accent: str) -> str:
    name = escape(str(player.get("Naam", "")))
    if len(name) > 18:
        name = name[:16] + "…"
    rating = int(player.get("EffectieveRating", player.get("Rating", 60)))
    hp = escape(str(player.get("Hoofdpositie", "")))
    straf = int(player.get("RatingStraf", 0)) if not pd.isna(player.get("RatingStraf", 0)) else 0
    penalty_txt = f" • -{straf}" if straf > 0 else ""
    return f"""
    <div class='card' style='border-color:{accent}; box-shadow:0 0 12px {accent}55;'>
      <div class='rating'>{rating}</div>
      <div class='slot'>{escape(slot)}</div>
      <div class='name'>{name}</div>
      <div class='pos'>{hp}{penalty_txt}</div>
    </div>
    """


def render_pitch(result: Dict[str, Any], country: str = "Combined XI", height: int = 785):
    flag, primary, accent = COUNTRY_STYLE.get(country, ("🏳️", "#38BDF8", "#ffffff"))
    by_slot = {s: p for s, p in result["lineup"]}
    lines_html = []
    for idx, line in enumerate(FORMATIONS[result["formation"]]):
        cards = "".join(card_html(by_slot[s], s, accent) for s in line)
        lines_html.append(f"<div class='line count-{len(line)}'>{cards}</div>")
    title = f"{flag} {escape(country)} · {escape(result['formation'])} · totaal {int(result['total'])} · gemiddeld {result['average']:.1f}"
    html = f"""
    <!doctype html><html><head><meta charset='utf-8'>
    <style>
      * {{ box-sizing:border-box; }} body {{ margin:0; background:transparent; font-family:Arial,sans-serif; color:white; }}
      .teamhead {{ font-size:28px; font-weight:900; margin:0 0 14px 0; color:{accent}; }}
      .pitch {{ width:100%; max-width:920px; height:720px; position:relative; overflow:hidden; background:radial-gradient(circle at center,#1a9b45 0,#14863b 58%,#0f6f33 100%); border:4px solid {primary}; border-radius:28px; padding:26px 22px; box-shadow:inset 0 0 60px rgba(0,0,0,.22),0 18px 40px rgba(0,0,0,.25); }}
      .pitch:before {{ content:""; position:absolute; inset:18px; border:2px solid rgba(255,255,255,.58); border-radius:18px; pointer-events:none; }}
      .centerline {{ position:absolute; top:50%; left:18px; right:18px; height:2px; background:rgba(255,255,255,.45); }}
      .centercircle {{ position:absolute; top:calc(50% - 58px); left:calc(50% - 58px); width:116px; height:116px; border:2px solid rgba(255,255,255,.45); border-radius:50%; }}
      .lines {{ position:relative; z-index:3; height:100%; display:flex; flex-direction:column; justify-content:space-between; padding:44px 42px 38px 42px; }}
      .line {{ display:grid; align-items:center; justify-items:center; width:100%; }}
      .count-1 {{ grid-template-columns:1fr; }} .count-2 {{ grid-template-columns:repeat(2,1fr); padding:0 190px; }} .count-3 {{ grid-template-columns:repeat(3,1fr); padding:0 92px; }} .count-4 {{ grid-template-columns:repeat(4,1fr); padding:0 20px; }} .count-5 {{ grid-template-columns:repeat(5,1fr); padding:0; }}
      .card {{ width:126px; height:102px; background:linear-gradient(145deg,#07111f,#111827 72%,#0b1220); border:2px solid {accent}; border-radius:16px; text-align:center; color:white; padding:9px 7px; overflow:hidden; }}
      .rating {{ font-size:25px; font-weight:900; line-height:22px; float:left; color:#f8fafc; }} .slot {{ font-size:12px; font-weight:900; color:#60a5fa; text-align:right; }} .name {{ clear:both; font-size:12px; font-weight:900; padding-top:14px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }} .pos {{ font-size:11px; color:#e5e7eb; margin-top:4px; }}
    </style></head><body><div class='teamhead'>{title}</div><div class='pitch'><div class='centerline'></div><div class='centercircle'></div><div class='lines'>{''.join(lines_html)}</div></div></body></html>
    """
    components.html(html, height=height, scrolling=False)


def lineup_df(result: Dict[str, Any]) -> pd.DataFrame:
    return pd.DataFrame([{
        "Plek": s, "Naam": p.get("Naam", ""), "Rating op plek": p.get("EffectieveRating", p.get("Rating", 60)),
        "Basisrating": p.get("Rating", 60), "Straf": p.get("RatingStraf", 0), "Hoofdpositie": p.get("Hoofdpositie", ""),
        "Land": p.get("Land", ""), "Club": p.get("Club", "")
    } for s, p in result["lineup"]])


def team_strength(data: pd.DataFrame, country: str, cache: Dict[str, float]) -> float:
    if country in cache:
        return cache[country]
    team = data[data["Land"] == country].copy().reset_index(drop=True)
    res = find_best(team, "Automatisch beste formatie")
    val = float(res["average"]) if res and res.get("ok") else 55.0
    cache[country] = val
    return val


def simulate_score(a: str, b: str, strengths: Dict[str, float], rng: random.Random, knockout: bool = False) -> Tuple[int, int, str]:
    sa, sb = strengths.get(a, 55.0), strengths.get(b, 55.0)
    base_a = 1.15 + max(-0.5, min(0.8, (sa - 70) / 30)) + max(-0.65, min(0.65, (sa - sb) / 18))
    base_b = 1.15 + max(-0.5, min(0.8, (sb - 70) / 30)) + max(-0.65, min(0.65, (sb - sa) / 18))
    ga = max(0, int(round(rng.gauss(base_a, 1.0))))
    gb = max(0, int(round(rng.gauss(base_b, 1.0))))
    winner = ""
    if knockout:
        if ga > gb:
            winner = a
        elif gb > ga:
            winner = b
        else:
            p_a = 0.5 + max(-0.25, min(0.25, (sa - sb) / 40))
            winner = a if rng.random() < p_a else b
    return ga, gb, winner


def group_table(group: List[str], strengths: Dict[str, float], rng: random.Random) -> Tuple[pd.DataFrame, pd.DataFrame]:
    rows = {t: {"Land": t, "P": 0, "W": 0, "G": 0, "V": 0, "DV": 0, "DT": 0, "DS": 0, "Punten": 0, "Sterkte": round(strengths.get(t, 55), 1)} for t in group}
    matches = []
    for i in range(len(group)):
        for j in range(i + 1, len(group)):
            a, b = group[i], group[j]
            ga, gb, _ = simulate_score(a, b, strengths, rng, knockout=False)
            for t, gf, ga2 in [(a, ga, gb), (b, gb, ga)]:
                rows[t]["P"] += 1; rows[t]["DV"] += gf; rows[t]["DT"] += ga2; rows[t]["DS"] = rows[t]["DV"] - rows[t]["DT"]
            if ga > gb:
                rows[a]["W"] += 1; rows[b]["V"] += 1; rows[a]["Punten"] += 3
            elif gb > ga:
                rows[b]["W"] += 1; rows[a]["V"] += 1; rows[b]["Punten"] += 3
            else:
                rows[a]["G"] += 1; rows[b]["G"] += 1; rows[a]["Punten"] += 1; rows[b]["Punten"] += 1
            matches.append({"Wedstrijd": f"{a} - {b}", "Uitslag": f"{ga}-{gb}"})
    table = pd.DataFrame(rows.values()).sort_values(["Punten", "DS", "DV", "Sterkte"], ascending=False).reset_index(drop=True)
    table.insert(0, "Pos", range(1, len(table)+1))
    return table, pd.DataFrame(matches)


def simulate_world_cup(data: pd.DataFrame, seed: int) -> Dict[str, Any]:
    rng = random.Random(seed)
    cache = {}
    all_teams = [t for g in GROUPS_2026.values() for t in g]
    strengths = {t: team_strength(data, t, cache) for t in all_teams}
    group_tables = {}; group_matches = {}; qualifiers = []; thirds = []
    for g, teams in GROUPS_2026.items():
        table, matches = group_table(teams, strengths, rng)
        group_tables[g] = table; group_matches[g] = matches
        qualifiers += table.iloc[:2]["Land"].tolist()
        thirds.append(table.iloc[2].to_dict())
    best_thirds = pd.DataFrame(thirds).sort_values(["Punten", "DS", "DV", "Sterkte"], ascending=False).head(8)
    qualifiers += best_thirds["Land"].tolist()
    qualifiers = sorted(qualifiers, key=lambda t: strengths.get(t, 0), reverse=True)
    rounds = []
    current = qualifiers[:32]
    round_names = ["Laatste 32", "Achtste finales", "Kwartfinales", "Halve finales", "Finale"]
    for rn in round_names:
        if len(current) <= 1: break
        nxt = []; rows = []
        pairs = list(zip(current[:len(current)//2], reversed(current[len(current)//2:])))
        for a, b in pairs:
            ga, gb, winner = simulate_score(a, b, strengths, rng, knockout=True)
            nxt.append(winner)
            rows.append({"Ronde": rn, "Wedstrijd": f"{a} - {b}", "Uitslag": f"{ga}-{gb}" + (" (p)" if ga == gb else ""), "Door": winner})
        rounds.append(pd.DataFrame(rows))
        current = sorted(nxt, key=lambda t: strengths.get(t, 0), reverse=True)
    champion = current[0] if current else ""
    return {"strengths": strengths, "group_tables": group_tables, "group_matches": group_matches, "best_thirds": best_thirds, "rounds": rounds, "champion": champion}


st.title("WK Opstelling Generator — V18")
st.caption("V18: snelle stabiele versie met landopstelling, Combined XI en WK 2026-simulatie. HTML wordt nu altijd via components.html gerenderd.")

with st.sidebar:
    mode = st.radio("Modus", ["Land opstelling", "Combined XI", "WK 2026 simulatie"])
    show_data = st.checkbox("Opgeschoonde data bekijken")

uploaded = st.file_uploader("Upload Excelbestand", type=["xlsx"])
if not uploaded:
    st.info("Upload je opgeschoonde Excelbestand om te starten.")
    st.stop()

raw = pd.read_excel(uploaded)
data = clean_dataframe(raw)
landen = sorted(data["Land"].dropna().unique().tolist())
if show_data:
    st.dataframe(data, use_container_width=True, hide_index=True)

if mode == "Land opstelling":
    with st.sidebar:
        land = st.selectbox("Land", landen)
        formation = st.selectbox("Formatie", ["Automatisch beste formatie"] + list(FORMATIONS.keys()))
    team = data[data["Land"] == land].copy().reset_index(drop=True)
    res = find_best(team, formation)
    if not res or not res.get("ok"):
        st.error("Geen volledige opstelling mogelijk voor deze selectie/formatie.")
        st.dataframe(team[["Naam", "Rating", "Hoofdpositie", "Posities", "Marktwaarde_mln", "Leeftijd"]], use_container_width=True, hide_index=True)
        st.stop()
    left, right = st.columns([2.1, 1])
    with left:
        render_pitch(res, land)
    with right:
        st.subheader("Bankspelers")
        used = {str(p["Naam"]) for _, p in res["lineup"]}
        bench = team[~team["Naam"].isin(used)].sort_values("Rating", ascending=False)
        st.dataframe(bench[["Naam", "Rating", "Hoofdpositie", "Posities", "Land"]].head(15), use_container_width=True, hide_index=True)
    st.subheader("Opstelling")
    st.dataframe(lineup_df(res), use_container_width=True, hide_index=True)

elif mode == "Combined XI":
    with st.sidebar:
        selected = st.multiselect("Kies landen", landen, default=landen[:2] if len(landen) >= 2 else landen)
        formation = st.selectbox("Formatie", ["Automatisch beste formatie"] + list(FORMATIONS.keys()))
    if len(selected) < 2:
        st.warning("Kies minimaal twee landen voor een Combined XI.")
        st.stop()
    pool = data[data["Land"].isin(selected)].copy().reset_index(drop=True)
    res = find_best(pool, formation)
    if not res or not res.get("ok"):
        st.error("Geen complete Combined XI mogelijk met deze landen/formatie.")
        st.stop()
    render_pitch(res, "Combined XI")
    st.subheader("Combined XI")
    st.dataframe(lineup_df(res), use_container_width=True, hide_index=True)

else:
    st.subheader("WK 2026 simulatie")
    st.caption("Gebaseerd op de 12 poules: top 2 per poule + 8 beste nummers 3 naar de knock-outfase.")
    missing = [t for g in GROUPS_2026.values() for t in g if t not in landen]
    if missing:
        st.warning("Deze landen ontbreken in je Excel en krijgen sterkte 55: " + ", ".join(missing))
    seed = st.number_input("Seed", min_value=1, max_value=999999, value=2026, step=1)
    if st.button("Simuleer WK", type="primary"):
        sim = simulate_world_cup(data, int(seed))
        champ = sim["champion"]
        flag = COUNTRY_STYLE.get(champ, ("🏳️", "", ""))[0]
        st.success(f"Winnaar: {flag} {champ}")
        st.subheader("Teamsterktes")
        st.dataframe(pd.DataFrame([{"Land": k, "Sterkte": round(v, 1)} for k, v in sim["strengths"].items()]).sort_values("Sterkte", ascending=False), use_container_width=True, hide_index=True)
        st.subheader("Groepsfase")
        for g in GROUPS_2026:
            with st.expander(f"Groep {g}", expanded=False):
                c1, c2 = st.columns([1, 1])
                with c1: st.dataframe(sim["group_tables"][g], use_container_width=True, hide_index=True)
                with c2: st.dataframe(sim["group_matches"][g], use_container_width=True, hide_index=True)
        st.subheader("Beste nummers 3")
        st.dataframe(sim["best_thirds"], use_container_width=True, hide_index=True)
        st.subheader("Knock-outfase")
        for df_round in sim["rounds"]:
            st.dataframe(df_round, use_container_width=True, hide_index=True)
