"""Generates a realistically messy customer list to demo the cleaner on."""

import random

import pandas as pd

random.seed(7)

first = ["jan", "Sanne", "PIETER", "lisa ", "Mohammed", "emma", "Daan", "  sophie", "Ahmed", "Fleur"]
last = ["de vries", "JANSEN", "van den Berg", "bakker", "El Amrani", "visser ", "Smit", "de Jong"]
cities = ["amsterdam", "Utrecht ", "ROTTERDAM", "den haag", "Eindhoven", "utrecht"]


def phone():
    n = "6" + "".join(random.choice("0123456789") for _ in range(8))
    return random.choice([f"0{n}", f"0{n[0]}-{n[1:]}", f"+31 {n[0]} {n[1:5]} {n[5:]}",
                          f"0031{n}", f"(0{n[0]}) {n[1:]}", "", "n/a", "12345"])


def date():
    d, m, y = random.randint(1, 28), random.randint(1, 12), random.choice([2023, 2024, 2025])
    months = ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]
    return random.choice([f"{y}-{m:02d}-{d:02d}", f"{d:02d}-{m:02d}-{y}", f"{d}/{m}/{y}",
                          f"{d} {months[m - 1]} {y}", "", "onbekend"])


def amount():
    v = round(random.uniform(10, 4000), 2)
    s = f"{v:,.2f}"  # 1,234.56
    nl = s.replace(",", "X").replace(".", ",").replace("X", ".")  # 1.234,56
    return random.choice([f"€ {nl}", nl, str(v), f"EUR {v}", f"{v:.0f}", ""])


def postcode():
    p = f"{random.randint(1000, 9999)}{random.choice('ABCDEFGHJ')}{random.choice('KLMNPRST')}"
    return random.choice([p, p.lower(), f"{p[:4]} {p[4:]}", f" {p[:4]}  {p[4:].lower()} ", "123"])


rows = []
for _ in range(120):
    f, l = random.choice(first), random.choice(last)
    email = f"{f.strip().lower()}.{l.strip().lower().replace(' ', '')}{random.randint(1, 999)}@example.com"
    email = random.choice([email, email.upper(), f" {email} ", email.replace("@", ""),
                           email.replace(".com", ",com")])
    rows.append({
        "Naam": f"{f} {l}",
        "E-mail": email,
        "Telefoon": phone(),
        "Postcode": postcode(),
        "Plaats": random.choice(cities),
        "Klant sinds": date(),
        "Omzet": amount(),
    })

# exact and near duplicates + empty rows, like a real export
for r in random.sample(rows, 15):
    dup = dict(r)
    dup["Naam"] = dup["Naam"].upper()
    dup["E-mail"] = f"  {dup['E-mail']}"
    rows.append(dup)
rows += random.sample(rows, 6)
rows += [{k: "" for k in rows[0]} for _ in range(4)]
random.shuffle(rows)

pd.DataFrame(rows).to_excel("klanten_rommelig.xlsx", index=False)
print(f"wrote klanten_rommelig.xlsx ({len(rows)} rows)")
