"""
Dashboard de reservas y cancelaciones (Hotel Booking Demand, Antonio, Almeida y Nunes, 2019, CC BY 4.0).
Hecho con Pandas y matplotlib, con la misma limpieza que limpiar.py.

Uso: python datos/dashboard.py
Salida: docs/dashboard/*.png
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tablero_base import recortes, tablero

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI.parent / "docs" / "dashboard" / "dashboard.png"
P = {"fondo": "#0E1220", "panel": "#171C2E", "borde": "#262D45", "texto": "#F5F6FA", "suave": "#959BB3",
     "acento": "#2DD4BF", "atencion": "#F5B544", "apagado": "#3A4262", "profundo": "#0E766E",
     "titulo": "Sora", "cuerpo": "Inter", "fuente_etiqueta": "Sora-ExtraBold.ttf",
     "etiqueta": "#2DD4BF", "tinta_etiqueta": "#0E1220"}
MESES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MESES_ES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def pct(v):
    return f"{v:.1f} %".replace(".", ",")


def main():
    d = pd.read_csv(AQUI / "crudo" / "hotel_bookings.csv")
    d = d[(d.adults + d.children.fillna(0) + d.babies > 0) & d.adr.between(0, 1000)]
    canc = d.is_canceled.mean() * 100
    tramos = pd.cut(d.lead_time, [-1, 7, 30, 90, 180, 9999], labels=["0–7 días", "8–30", "31–90", "91–180", "+180"])
    por_anticipo = d.groupby(tramos, observed=True).is_canceled.mean() * 100
    seg = (d[d.market_segment.isin(["Online TA", "Offline TA/TO", "Groups", "Direct", "Corporate"])]
           .groupby("market_segment").is_canceled.mean() * 100).sort_values()
    nombres_seg = {"Online TA": "Agencia online", "Offline TA/TO": "Agencia / operador", "Groups": "Grupos",
                   "Direct": "Directo", "Corporate": "Corporativo"}
    alojadas = d[d.is_canceled == 0]
    adr = alojadas.groupby(["hotel", "arrival_date_month"]).adr.mean().unstack(0).reindex(MESES)
    dep = d.groupby("deposit_type").is_canceled.mean() * 100

    def anticipo(ax, p):
        x = np.arange(len(por_anticipo))
        colores = [p["acento"] if v < 30 else p["atencion"] for v in por_anticipo]
        ax.bar(x, por_anticipo, color=colores, width=0.6)
        for i, v in enumerate(por_anticipo):
            ax.text(i, v + 1.5, pct(v), ha="center", fontsize=11.5, color=p["texto"])
        ax.axhline(canc, color=p["suave"], ls="--", lw=1)
        ax.set_xticks(x, por_anticipo.index); ax.set_ylim(0, 70)
        ax.yaxis.set_major_formatter(lambda y, _: f"{y:.0f} %")
        return [(0, por_anticipo.iloc[0] + 10, "Quien reserva para esta semana casi siempre viene"),
                (4, por_anticipo.iloc[4] + 10, "Con más de 6 meses de anticipación cancela más de la mitad")]

    def segmentos(ax, p):
        ax.barh(range(len(seg)), seg.values, color=[p["acento"] if v < 25 else p["atencion"] for v in seg.values], height=0.6)
        for i, v in enumerate(seg.values):
            ax.text(v + 1, i, pct(v), va="center", fontsize=10.5, color=p["texto"])
        ax.set_yticks(range(len(seg)), [nombres_seg[s] for s in seg.index])
        ax.set_xticks([]); ax.set_xlim(0, 80); ax.grid(False)
        i = list(seg.index).index("Direct")
        return [(seg.loc["Direct"] + 14, i, "La reserva directa cancela menos de la mitad que la agencia online")]

    def tarifa(ax, p):
        x = np.arange(12)
        ax.plot(x, adr["Resort Hotel"], color=p["acento"], lw=3, marker="o", ms=7, label="Hotel de playa")
        ax.plot(x, adr["City Hotel"], color=p["suave"], lw=2.5, marker="o", ms=6, label="Hotel de ciudad")
        ax.set_xticks(x, MESES_ES); ax.set_ylim(0, 220)
        ax.yaxis.set_major_formatter(lambda y, _: f"€{y:.0f}")
        ax.legend(frameon=False, labelcolor=p["texto"], loc="upper left")
        pico = int(np.nanargmax(adr["Resort Hotel"].values))
        return [(pico, adr["Resort Hotel"].iloc[pico] + 18, "En agosto la tarifa del hotel de playa casi cuadruplica la de enero: la meta no puede ser igual todo el año")]

    def deposito(ax, p):
        orden = ["Refundable", "No Deposit", "Non Refund"]
        vals = [dep[o] for o in orden]
        ax.bar(range(3), vals, color=[p["acento"], p["acento"], p["atencion"]], width=0.55)
        for i, v in enumerate(vals):
            ax.text(i, v + 2, pct(v), ha="center", fontsize=11, color=p["texto"])
        ax.set_xticks(range(3), ["reembolsable", "sin depósito", "no reembolsable"]); ax.set_ylim(0, 115)
        ax.set_yticks([])
        return [(2, vals[2] - 18, "El no reembolsable cancela casi todo: un dato raro que hay que revisar antes de usarlo")]

    meta = tablero(SALIDA, P, "Visu Hotel · Reservas y cancelaciones",
                   "Hotel Booking Demand · 119.208 reservas de un hotel de ciudad y uno de playa en Portugal · jul. 2015 – ago. 2017",
                   [(f"{len(d):,}".replace(",", "."), "reservas analizadas", P["acento"]),
                    (pct(canc), "de las reservas se cancela", P["atencion"]),
                    (pct(por_anticipo.iloc[-1]), "cancela con más de 6 meses de anticipación", P["atencion"]),
                    (pct(seg.loc["Direct"]), "cancela la reserva directa", P["acento"])],
                   [("Cancelación según anticipación", "% de reservas canceladas según los días entre la reserva y la llegada · línea: promedio", anticipo),
                    ("Cancelación por canal", "% de reservas canceladas", segmentos),
                    ("Tarifa diaria por mes", "Promedio por noche de las reservas que se alojaron, en euros", tarifa),
                    ("Cancelación según depósito", "% de reservas canceladas", deposito)],
                   "Fuente: Antonio, Almeida y Nunes (2019), Hotel Booking Demand, Data in Brief 22 · CC BY 4.0 · Hecho con Python, Pandas y matplotlib")
    recortes(SALIDA, meta, ["recorte-anticipacion", "recorte-canal", "recorte-tarifa", "recorte-deposito"], P)
    print(SALIDA)


if __name__ == "__main__":
    main()
