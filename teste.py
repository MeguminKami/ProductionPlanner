from itertools import product

# -------- Configuration --------
PRIORITY_POS = ["T2", "T3", "T1"]  # fill in this order (cheapest -> most expensive)
PRIORITY_NEG = ["T2", "T3", "T1"]  # attribute missing hours in this order (T1 last)
SHIFT_KEYS   = ["T1", "T2", "T3"]

# -------- Core helpers --------
def _hours_available(n1, n2, n3, working_days, stopping_hours, T1_HOURS, T2_HOURS, T3_HOURS):
    base = {
        "T1": T1_HOURS * working_days - stopping_hours.get("T1", 0),
        "T2": T2_HOURS * working_days - stopping_hours.get("T2", 0),
        "T3": T3_HOURS * working_days - stopping_hours.get("T3", 0),
    }
    mult = {"T1": n1, "T2": n2, "T3": n3}
    return {k: max(0.0, base[k]) * mult[k] for k in SHIFT_KEYS}

def _alloc_parts(parts, hours_by_shift, n1, n2, n3):
    """Greedy allocation T2->T3->T1. Returns detailed accounting dict."""
    prod = {
        "T1": {p["id"]: p["capacity"][n1] for p in parts},
        "T2": {p["id"]: p["capacity"][n2] for p in parts},
        "T3": {p["id"]: p["capacity"][n3] for p in parts},
    }
    remaining_hours = hours_by_shift.copy()
    used_hours      = {k: 0.0 for k in SHIFT_KEYS}
    deficit_hours   = {k: 0.0 for k in SHIFT_KEYS}

    # Allocate each part's quantity following shift priority
    for p in parts:
        q = float(p["quantity"])
        for sh in PRIORITY_POS:
            if q <= 0: break
            rate = float(prod[sh][p["id"]])  # units/hour
            if rate <= 0: continue
            max_units_here = rate * remaining_hours[sh]
            if max_units_here >= q:
                need_h = q / rate
                remaining_hours[sh] -= need_h
                used_hours[sh]      += need_h
                q = 0.0
                break
            else:
                used_hours[sh]      += remaining_hours[sh]
                q                   -= max_units_here
                remaining_hours[sh]  = 0.0

        if q > 0:  # couldn’t finish; assign missing hours to earliest (cheapest) shift
            for sh in PRIORITY_NEG:
                rate = float(prod[sh][p["id"]])
                if rate <= 0: continue
                need_h = q / rate
                deficit_hours[sh] += need_h
                q = 0.0
                break

    leftover_hours   = remaining_hours
    total_leftover   = sum(leftover_hours.values())
    total_deficit    = sum(deficit_hours.values())
    total_available  = sum(hours_by_shift.values())
    total_used       = sum(used_hours.values())
    total_required   = total_used if total_deficit == 0 else total_used + total_deficit
    balance          = total_leftover if total_deficit == 0 else -total_deficit

    return {
        "used_hours": used_hours,
        "leftover_hours": leftover_hours,
        "deficit_hours": deficit_hours,
        "total_available_hours": total_available,
        "total_required_hours": total_required,
        "balance_hours": balance
    }

def _choice_cost(ops, weights=(3, 1, 2)):
    # Penalize expensive shifts: T1 > T3 > T2
    w = {"T1": weights[0], "T2": weights[1], "T3": weights[2]}
    return w["T1"]*ops["T1"] + w["T2"]*ops["T2"] + w["T3"]*ops["T3"]

def _rank_key(option):
    # Sorting key: |balance|, total operators, expensive-shift cost, then (T1, T3, T2)
    ops = option["operators"]
    return (
        abs(option["balance_hours"]),
        ops["T1"] + ops["T2"] + ops["T3"],
        _choice_cost(ops),
        (ops["T1"], ops["T3"], ops["T2"]),
    )

# -------- Main solver --------
def stp_optimizer_topN(line_parts, working_days, stopping_hours, T1_HOURS, T2_HOURS, T3_HOURS, top_n=10):
    max_ops = min(len(p["capacity"]) for p in line_parts)
    positives = []
    negatives = []

    # Enforce operator dominance: N_T2 ≥ N_T3 ≥ N_T1
    for n1 in range(1, max_ops+1):
        for n3 in range(n1, max_ops+1):
            for n2 in range(n3, max_ops+1):
                hours_av = _hours_available(n1, n2, n3, working_days, stopping_hours, T1_HOURS, T2_HOURS, T3_HOURS)
                alloc = _alloc_parts(line_parts, hours_av, n1, n2, n3)
                shift_balance = {
                    "T1": alloc["leftover_hours"]["T1"] if alloc["balance_hours"] >= 0 else -alloc["deficit_hours"]["T1"],
                    "T2": alloc["leftover_hours"]["T2"] if alloc["balance_hours"] >= 0 else -alloc["deficit_hours"]["T2"],
                    "T3": alloc["leftover_hours"]["T3"] if alloc["balance_hours"] >= 0 else -alloc["deficit_hours"]["T3"],
                }
                option = {
                    "operators": {"T1": n1, "T2": n2, "T3": n3},
                    "balance_hours": alloc["balance_hours"],
                    "shift_balance": shift_balance,
                    "total_available_hours": alloc["total_available_hours"],
                    "total_required_hours": alloc["total_required_hours"],
                }
                if alloc["balance_hours"] >= 0:
                    positives.append(option)
                else:
                    negatives.append(option)

    positives.sort(key=_rank_key)
    negatives.sort(key=_rank_key)
    return {
        "best_positive": positives[:top_n],
        "best_negative": negatives[:top_n]
    }


# -------- Pretty printer --------
def pretty_print_results(results, title="STP Optimization Top Options"):
    def fmt(h):
        return f"{h:,.2f}"
    print("="*len(title))
    print(title)
    print("="*len(title))

    for sec in ["best_positive", "best_negative"]:
        subset = results.get(sec, []) or []
        header = "Top Positive Balances (idle hours minimized)" if sec=="best_positive" else "Top Negative Balances (shortfall minimized)"
        print("\n" + header)
        print("-"*len(header))
        if not subset:
            print("(no options)")
            continue

        print(f"{'#':>2}  {'Ops (T1/T2/T3)':<18}  {'Balance(h)':>12}  {'ShiftBalance [T1,T2,T3] (h)':<34}  {'Avail(h)':>10}  {'Req(h)':>10}")
        for i, opt in enumerate(subset, 1):
            ops = opt["operators"]
            sb  = opt["shift_balance"]
            print(
                f"{i:>2}  "
                f"{ops['T1']}/{ops['T2']}/{ops['T3']:<13}  "
                f"{fmt(opt['balance_hours']):>12}  "
                f"[{fmt(sb['T1'])}, {fmt(sb['T2'])}, {fmt(sb['T3'])}]{'':<3}  "
                f"{fmt(opt['total_available_hours']):>10}  "
                f"{fmt(opt['total_required_hours']):>10}"
            )

# 1. Parts list
line_parts = [
    {
        "id": "#1",
        "quantity": 16940,
        "capacity": {1: 40, 2: 75, 3: 99, 4: 99, 5: 99}  # adjust keys/values as needed
    },
    {
        "id": "#2",
        "quantity": 28460,
        "capacity": {1: 33, 2: 65, 3: 93, 4: 99, 5: 99}  # adjust keys/values as needed
    },
    {
        "id": "#3",
        "quantity": 1440,
        "capacity": {1: 36, 2: 67, 3: 93, 4: 100, 5: 100}  # adjust keys/values as needed
    },
    {
        "id": "#4",
        "quantity": 29480,
        "capacity": {1: 28, 2: 52, 3: 87, 4: 99, 5: 99}  # adjust keys/values as needed
    },
]


# 2. Month info
working_days = 21
stopping_hours = {"T1": 0.1, "T2": 0, "T3": 0}

# 3. Shift hours
T1_HOURS, T2_HOURS, T3_HOURS = 6.7, 7.75, 7.75

# Compute and print
results = stp_optimizer_topN(line_parts, working_days, stopping_hours, T1_HOURS, T2_HOURS, T3_HOURS, top_n=10)
pretty_print_results(results, title="STP Optimization – Top 10 Options per Balance Type")
