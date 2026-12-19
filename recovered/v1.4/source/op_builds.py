from __future__ import annotations
import random
from h3vr2save.catalog import Catalog
from h3vr2save.model.profile import Profile
from h3vr2save.model.fields import (Economy, INT_MAX, set_economy, set_xp, set_unlocks)
from h3vr2save.model.inventory import add_item, can_add
from h3vr2save.levels import XP_LIMIT

def _find_items(cat: 'Catalog', queries: 'list[str]'):
    out = []
    for q in queries:
        ql = q.casefold()
        hit = next((i for i in cat.items if i.id.casefold() == ql or i.name.casefold() == ql), None)
        if hit is None:
            hit = next((i for i in cat.items if ql in i.name.casefold() and i.storable and i.footprint), None)
        if hit is not None:
            out.append(hit)
    return out

KITS = {'explosive': {'title': 'EXPLOSIVE KIT // DEMOLITION', 'desc': 'USAS-12 Drum Shotgun + M111/M67/Mk2/No.69/Stun Grenades + Quad Damage & Infinite Ammo Capsules', 'items': ['extref://footlong.base/USAS12', 'M111 Grenade', 'M111 Grenade', 'M67 Grenade', 'M67 Grenade', 'Mk 2 Grenade', 'No. 69 Mk1 Grenade', 'M84 Stun Grenade', 'extref://footlong.base/Item/PowerupCapsule_QuadDamage', 'extref://footlong.base/Item/PowerupCapsule_InfiniteAmmo', 'extref://footlong.base/Item/PowerupCapsule_Shield']}, 'heavy': {'title': 'HEAVY KIT // JUGGERNAUT', 'desc': 'SCAR-H + AK-74 + M24A2 Sniper + Muscle Meat, Health & Shield Capsules + Security Keycards', 'items': ['extref://footlong.base/SCARH', 'extref://footlong.base/AK74', 'extref://footlong.base/M24A2', 'extref://footlong.base/Item/PowerupCapsule_MuscleMeat', 'extref://footlong.base/Item/PowerupCapsule_Health', 'extref://footlong.base/Item/PowerupCapsule_Shield', 'extref://footlong.base/SecCard_L7', 'extref://footlong.base/SecCard_WRH']}, 'cursed': {'title': 'CURSED KIT // DIABOLIC GENERATOR', 'desc': 'Randomly generates cursed guns (8x1 Longflopper / Simple Gun / Quadruple Tap) + stacked rail towers, 36x scope, Banana/Airhorn grips, Gun Nut & Oil Filter!', 'items': []}}
CURSED_GUNS = ['extref://footlong.base/M1911A1Longflopper', 'extref://footlong.base/SimpleGun', 'extref://footlong.base/QuadrupleTap', 'extref://footlong.base/SharpsPepperbox', 'extref://footlong.base/HPoint380Tactical']
CURSED_PARTS = ['extref://footlong.base/Adapter_PistolRailBridge', 'extref://footlong.base/Adapter_HandleRailGoose', 'extref://footlong.base/Riser_KRailRiserHigh', 'extref://footlong.base/Riser_QuickRiser', 'extref://footlong.base/RailExtender_AxisShift', 'extref://footlong.base/RailExtender_AxisTiltDoubleSided', 'extref://footlong.base/RailAngled_TallDouble', 'extref://footlong.base/Scope_VRZ_6_36x56mm', 'extref://footlong.base/Scope_ACOGTA31', 'extref://footlong.base/Reflex_SeeMoreRailroad', 'extref://footlong.base/Foregrip_Banana', 'extref://footlong.base/Foregrip_MLGAirhorn', 'extref://footlong.base/Decoration_GunNut', 'extref://footlong.base/Decoration_RailCharm_Hotdog', 'extref://footlong.base/Flagtachment', 'extref://footlong.base/Suppressor_OilFilter', 'extref://footlong.base/M7Bayonet']

def apply_op_kit(p: 'Profile', cat: 'Catalog', kit_key: 'str', max_stats: 'bool'=True) -> 'tuple[int, list[str]]':
    set_economy(p, Economy(money=INT_MAX, meat=INT_MAX, metal=INT_MAX, mustard=INT_MAX), uncapped=False)
    set_xp(p, XP_LIMIT - 1, uncapped=False)
    set_unlocks(p, [i.id for i in cat.items])
    if kit_key == 'cursed':
        rng = random.Random()
        queries = rng.sample(CURSED_GUNS, 2) + rng.sample(CURSED_PARTS, 10) + ['extref://footlong.base/Item/PowerupCapsule_InfiniteAmmo', 'extref://footlong.base/Item/PowerupCapsule_QuadDamage', 'extref://footlong.base/Item/PowerupCapsule_Slowmo', 'extref://footlong.base/Item/PowerupCapsule_Float']
    else:
        queries = KITS[kit_key]['items']
    added, skipped = 0, []
    for item in _find_items(cat, queries):
        if not can_add(item):
            skipped.append(item.name)
            continue
        try:
            add_item(p, item)
            added += 1
        except Exception:
            skipped.append(item.name)
            continue
    return added, skipped

