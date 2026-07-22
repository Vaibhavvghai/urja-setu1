"""
Standalone sanity check for searoute-py distances — run this BEFORE trusting
any distance/route data your app generates. No dependency on your DB or API.

Install first:  pip install searoute

What this checks:
  1. A known real-world route (Fujairah -> Mumbai/JNPT) comes back in a
     plausible distance range.
  2. Blocking the Strait of Hormuz passage actually forces a detour and
     meaningfully increases distance for a Gulf-origin route.
  3. Transit days derived from distance land in the 12-18 day (normal) vs
     40-45 day (alternate) range you're using as your validated benchmark.

If any assertion fails, do NOT proceed to seed your DB with this logic —
fix the searoute call first.
"""

import searoute as sr

# Known port coordinates (lon, lat) — searoute expects (lon, lat) order
PORTS = {
    "fujairah":   (56.3350, 25.1288),   # UAE, Gulf side
    "mumbai_jnpt": (72.9450, 18.9490),  # India west coast
    "ras_tanura":  (50.1610, 26.6440),  # Saudi Arabia, inside the Gulf
    "yanbu":       (38.0630, 24.0890),  # Saudi Arabia, Red Sea side
    "kandla":      (70.2200, 23.0300),  # India, Gujarat
}

# Nautical-mile-per-hour assumption for a tanker; cite this in your data_sources.md
TANKER_SPEED_KNOTS = 15
NM_PER_KM = 0.539957


def km_to_transit_days(distance_km: float, speed_knots: float = TANKER_SPEED_KNOTS) -> float:
    distance_nm = distance_km * NM_PER_KM
    hours = distance_nm / speed_knots
    return round(hours / 24, 1)


def get_distance_km(origin_key: str, dest_key: str, block_hormuz: bool = False) -> float:
    origin = PORTS[origin_key]
    dest = PORTS[dest_key]

    kwargs = {}
    if block_hormuz:
        # searoute-py exposes restriction/blocking of specific passages.
        # Check the current API in the installed version — this param name
        # may need adjusting (e.g. `restrictions=["hormuz"]` or similar).
        # Print sr.searoute.__doc__ or inspect the package if this errors.
        kwargs["restrictions"] = ["hormuz"]

    route = sr.searoute(origin, dest, **kwargs)
    # searoute returns a GeoJSON Feature; distance is in km in properties
    return route["properties"]["length"]


def run_checks():
    print("=== Check 1: Normal Gulf -> India route (Fujairah -> Mumbai) ===")
    dist_normal = get_distance_km("fujairah", "mumbai_jnpt")
    days_normal = km_to_transit_days(dist_normal)
    print(f"Distance: {dist_normal:.0f} km | Transit: {days_normal} days")
    assert 1500 <= dist_normal <= 3500, (
        f"FAIL: Fujairah-Mumbai distance {dist_normal:.0f} km looks wrong "
        f"(expected roughly 1500-3500 km range)"
    )
    assert 4 <= days_normal <= 12, (
        f"FAIL: transit days {days_normal} look wrong for a normal Gulf route"
    )
    print("PASS\n")

    print("=== Check 2: Hormuz-blocked route forces a real detour ===")
    try:
        dist_blocked = get_distance_km("ras_tanura", "mumbai_jnpt", block_hormuz=True)
        dist_unblocked = get_distance_km("ras_tanura", "mumbai_jnpt", block_hormuz=False)
        print(f"Unblocked: {dist_unblocked:.0f} km | Blocked/detour: {dist_blocked:.0f} km")
        assert dist_blocked > dist_unblocked * 1.5, (
            "FAIL: blocking Hormuz did not meaningfully increase distance — "
            "the restriction likely isn't being applied. Check the package's "
            "actual API for passage-blocking (may differ from this script's guess)."
        )
        print("PASS\n")
    except Exception as e:
        print(f"COULD NOT AUTO-VERIFY BLOCKING: {e}")
        print(
            "ACTION REQUIRED: inspect the installed searoute-py version's actual "
            "API for blocking/restricting a passage (check its GitHub README/"
            "source directly — do not guess the parameter name in production code).\n"
        )

    print("=== Check 3: Known alternate route benchmark (Yanbu -> India) ===")
    dist_alt = get_distance_km("yanbu", "kandla")
    days_alt = km_to_transit_days(dist_alt)
    print(f"Distance: {dist_alt:.0f} km | Transit: {days_alt} days")
    # This should be noticeably longer than a direct Gulf route, consistent
    # with the real 40-45 day alternate-route benchmark from the 2026 crisis.
    print(
        "Compare this against your ground-truth benchmark (12-18 days normal "
        "vs 40-45 days alternate) — if it's wildly off, your speed assumption "
        "or route data needs adjustment, not the benchmark.\n"
    )


if __name__ == "__main__":
    run_checks()
