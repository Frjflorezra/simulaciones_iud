"""Simulacion reproducible de filas FIFO independientes de pago de parqueadero."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

BASE = Path(__file__).resolve().parent
OUT = BASE / "resultados"
FIG = BASE / "graficas"
P = np.array([.25, .20, .275, .275])
ARRIVAL_MEANS = np.array([3., 3., 5., 7.])
SERVICE_MEANS = np.array([1., 3., 4., 6.])
NAMES = ["Rapido", "Normal", "Lento", "Muy lento"]
MEAN_INTERARRIVAL = float(P @ ARRIVAL_MEANS)
RATE = 1 / MEAN_INTERARRIVAL
SEED = 20261129
N = 20000
PILOT_REPS = 12
MIN_REPS = 30
MAX_REPS = 100
WARMUP = 2500


def simulate(cashiers: int, seed: int, n: int = N):
    """Llegadas Poisson, mezcla de servicios exponenciales; no hay cambio de fila."""
    rng = np.random.default_rng(seed)
    arrival = np.cumsum(rng.exponential(MEAN_INTERARRIVAL, n))
    category = rng.choice(4, n, p=P)
    service = rng.exponential(SERVICE_MEANS[category])
    cashier = rng.integers(0, cashiers, n)
    start = np.empty(n)
    last = np.zeros(cashiers)
    for i in range(n):
        c = cashier[i]
        start[i] = max(arrival[i], last[c])
        last[c] = start[i] + service[i]
    wait = start - arrival
    return dict(arrival=arrival, category=category, service=service,
                cashier=cashier, wait=wait, system=wait + service)


def ci(values):
    a = np.asarray(values, dtype=float)
    mean = float(a.mean())
    half = float(stats.t.ppf(.975, len(a)-1) * a.std(ddof=1) / np.sqrt(len(a)))
    return mean, half


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    OUT.mkdir(exist_ok=True)
    FIG.mkdir(exist_ok=True)
    plt.rcParams.update({"figure.dpi": 150, "font.size": 10})
    # Piloto: media acumulada de espera por bloques; cola vacia inicialmente.
    pilots = np.stack([simulate(3, SEED+10000+r)["wait"] for r in range(PILOT_REPS)])
    blocks = np.arange(250, N+1, 250)
    means = np.array([pilots[:, :k].mean(axis=1).mean() for k in blocks])
    late = float(pilots[:, WARMUP:].mean())
    # Tres ventanas consecutivas de 500 clientes deben aproximarse a la media tardia.
    window = np.array([pilots[:, k:k+500].mean() for k in range(0, N-500, 500)])
    deviations = abs(window-late)/late
    stable = next((int(i*500) for i in range(2, len(window))
                   if np.all(deviations[i-2:i+1] <= .15)), None)
    chosen = max(WARMUP, stable or WARMUP)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(blocks, means, label="Media acumulada de 12 replicas")
    ax.axhline(late, color="tab:green", ls="--", label="Referencia tardia")
    ax.axvline(chosen, color="tab:red", ls=":", label=f"Descarte: {chosen} llegadas")
    ax.set(xlabel="Llegadas por replica", ylabel="Espera media (min)", title="Piloto de estabilizacion")
    ax.legend(); fig.tight_layout(); fig.savefig(FIG / "01_estabilizacion.png"); plt.close(fig)

    # Precision: replica independiente. El tamano se fija por IC de espera para tres cajeros.
    baseline = [simulate(3, SEED+100000+r) for r in range(MAX_REPS)]
    chosen_reps = MAX_REPS
    for r in range(MIN_REPS, MAX_REPS+1):
        values = [x["wait"][chosen:].mean() for x in baseline[:r]]
        avg, half = ci(values)
        if half <= .10 * avg:
            chosen_reps = r
            break
    rows = []
    cashier_rows = []
    type_rows = []
    paired = {}
    for c in (2, 3, 4):
        runs = baseline[:chosen_reps] if c == 3 else [simulate(c, SEED+100000+r) for r in range(chosen_reps)]
        for r, x in enumerate(runs, 1):
            for stage, mask in (("antes", np.ones(N, bool)), ("despues", np.arange(N)>=chosen)):
                w = x["wait"][mask]
                s = x["service"][mask]
                rows.append(dict(cajeros=c, replica=r, periodo=stage, usuarios=len(w),
                                 espera_media=float(w.mean()), espera_p90=float(np.quantile(w,.9)),
                                 espera_mayor_5=float(np.mean(w>5)), servicio_medio=float(s.mean()),
                                 sistema_medio=float(x["system"][mask].mean())))
            mask = np.arange(N)>=chosen
            paired[c, r] = float(x["wait"][mask].mean())
            for k in range(c):
                m = mask & (x["cashier"]==k)
                cashier_rows.append(dict(cajeros=c, replica=r, cajero=k+1, usuarios=int(m.sum()),
                                         servicio_medio=float(x["service"][m].mean()),
                                         servicio_desviacion=float(x["service"][m].std(ddof=1)),
                                         servicio_minimo=float(x["service"][m].min()),
                                         servicio_maximo=float(x["service"][m].max()),
                                         espera_media=float(x["wait"][m].mean()),
                                         sistema_medio=float(x["system"][m].mean())))
            for t, name in enumerate(NAMES):
                m = mask & (x["category"]==t)
                type_rows.append(dict(cajeros=c, replica=r, tipo=name, usuarios=int(m.sum()),
                                      usuarios_por_cajero=float(m.sum()/c),
                                      fraccion=float(m.sum()/mask.sum()),
                                      servicio_medio=float(x["service"][m].mean()),
                                      espera_media=float(x["wait"][m].mean())))
    write_csv(OUT / "replicas.csv", list(rows[0]), rows)
    write_csv(OUT / "cajeros.csv", list(cashier_rows[0]), cashier_rows)
    write_csv(OUT / "tipos.csv", list(type_rows[0]), type_rows)

    summary = {}
    for c in (2, 3, 4):
        sr = [x for x in rows if x["cajeros"]==c and x["periodo"]=="despues"]
        summary[str(c)] = {key: dict(media=ci([x[key] for x in sr])[0], semiancho95=ci([x[key] for x in sr])[1])
                           for key in ("espera_media", "espera_p90", "espera_mayor_5", "servicio_medio", "sistema_medio")}
        summary[str(c)]["rho_teorico"] = RATE * float(P @ SERVICE_MEANS) / c
        summary[str(c)]["cola_media_por_cajero"] = {
            "media": RATE * summary[str(c)]["espera_media"]["media"] / c,
            "semiancho95": RATE * summary[str(c)]["espera_media"]["semiancho95"] / c,
        }
    summary["comparacion_espera_2_menos_3"] = dict(zip(("media", "semiancho95"), ci([paired[2,r]-paired[3,r] for r in range(1,chosen_reps+1)])))
    summary["comparacion_espera_3_menos_4"] = dict(zip(("media", "semiancho95"), ci([paired[3,r]-paired[4,r] for r in range(1,chosen_reps+1)])))
    summary["cajeros_3"] = {str(k): {key: dict(zip(("media", "semiancho95"), ci([x[key] for x in cashier_rows if x["cajeros"]==3 and x["cajero"]==k])))
                                      for key in ("usuarios", "servicio_medio", "servicio_desviacion", "espera_media", "sistema_medio")}
                                | {"servicio_minimo": min(x["servicio_minimo"] for x in cashier_rows if x["cajeros"]==3 and x["cajero"]==k),
                                   "servicio_maximo": max(x["servicio_maximo"] for x in cashier_rows if x["cajeros"]==3 and x["cajero"]==k)} for k in (1,2,3)}
    summary["tipos_3"] = {name: {key: dict(zip(("media", "semiancho95"), ci([x[key] for x in type_rows if x["cajeros"]==3 and x["tipo"]==name])))
                                  for key in ("usuarios", "usuarios_por_cajero", "fraccion", "servicio_medio", "espera_media")} for name in NAMES}
    summary["parametros"] = dict(semilla=SEED, llegadas_por_replica=N, replicas_piloto=PILOT_REPS,
                                 replicas_elegidas=chosen_reps, descarte=chosen, estabilidad_piloto=stable,
                                 media_entre_llegadas=MEAN_INTERARRIVAL, lambda_total=RATE,
                                 media_servicio=float(P @ SERVICE_MEANS), porcentajes=P.tolist(),
                                 medias_llegada_referencia=ARRIVAL_MEANS.tolist(), medias_servicio=SERVICE_MEANS.tolist())
    (OUT / "resumen.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(8,4))
    for c in (2,3,4):
        before = np.mean([x["espera_media"] for x in rows if x["cajeros"]==c and x["periodo"]=="antes"])
        after = summary[str(c)]["espera_media"]["media"]
        ax.bar(c-.17,before,width=.33,label="Antes" if c==2 else None,color="#6A8EB0")
        ax.bar(c+.17,after,width=.33,label="Despues" if c==2 else None,color="#F58220")
    ax.set(xticks=(2,3,4),xlabel="Numero de cajeros",ylabel="Espera media (min)",title="Efecto del descarte transitorio")
    ax.legend(); fig.tight_layout(); fig.savefig(FIG / "02_antes_despues.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8,4))
    cc = [2,3,4]
    v = [summary[str(c)]["espera_media"]["media"] for c in cc]
    e = [summary[str(c)]["espera_media"]["semiancho95"] for c in cc]
    ax.bar(cc,v,yerr=e,capsize=5,color=["#6A8EB0", "#F58220", "#6A8EB0"])
    ax.axhline(5,color="tab:red",ls="--",label="Criterio: media <= 5 min")
    ax.set(xticks=cc,xlabel="Numero de cajeros",ylabel="Espera media (min)",title="Escenarios e IC del 95 %")
    ax.legend(); fig.tight_layout(); fig.savefig(FIG / "03_escenarios.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8,4))
    observed = [summary["tipos_3"][name]["fraccion"]["media"] for name in NAMES]
    pos = np.arange(4)
    ax.bar(pos-.18,P,width=.36,label="Entrada",color="#6A8EB0")
    ax.bar(pos+.18,observed,width=.36,label="Simulado",color="#F58220")
    ax.set(xticks=pos,xticklabels=NAMES,ylabel="Proporcion",title="Calibracion de mezcla de usuarios")
    ax.legend(); fig.tight_layout(); fig.savefig(FIG / "04_calibracion.png"); plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, 2.8))
    ax.set_xlim(0, 10); ax.set_ylim(0, 3); ax.axis("off")
    labels = ["Entradas y\nsupuestos", "Pruebas de\neventos FIFO", "Control de\nparámetros", "Comparación\nanalítica", "Alcance de\nvalidación"]
    for i, label in enumerate(labels):
        ax.text(.95 + 2*i, 1.5, label, ha="center", va="center", fontsize=10,
                bbox=dict(boxstyle="round,pad=.5", fc="#DCEAF5", ec="#003B71"))
        if i < 4:
            ax.annotate("", xy=(2.37+2*i, 1.5), xytext=(1.63+2*i, 1.5),
                        arrowprops=dict(arrowstyle="->", color="#F58220", lw=2))
    fig.tight_layout(); fig.savefig(FIG / "05_verificacion_validacion.png"); plt.close(fig)
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
