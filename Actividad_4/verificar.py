"""Comprobaciones reproducibles de eventos y parametros."""
import json
import numpy as np
from simulacion_parqueadero import simulate, P, SERVICE_MEANS, MEAN_INTERARRIVAL, BASE

x = simulate(3, 918273, 100000)
assert np.all(x["wait"] >= -1e-10)
assert np.allclose(x["system"], x["wait"] + x["service"])
for c in range(3):
    ids = np.flatnonzero(x["cashier"] == c)
    start = x["arrival"][ids] + x["wait"][ids]
    assert np.all(np.diff(start) >= 0)
    assert np.all(start[1:] >= start[:-1] + x["service"][ids[:-1]] - 1e-8)
assert abs(np.diff(x["arrival"]).mean() - MEAN_INTERARRIVAL) < .06
assert np.max(abs(np.bincount(x["category"], minlength=4)/len(x["category"])-P)) < .01
for t in range(4):
    m = x["category"] == t
    assert abs(x["service"][m].mean() / SERVICE_MEANS[t] - 1) < .04
s = json.loads((BASE / "resultados" / "resumen.json").read_text(encoding="utf8"))
rho = s["3"]["rho_teorico"]
es2 = 2 * float(P @ (SERVICE_MEANS**2))
lambda_c = 1/(MEAN_INTERARRIVAL*3)
analytic = lambda_c*es2/(2*(1-rho))
observed = s["3"]["espera_media"]["media"]
assert abs(observed-analytic) < .08
print(f"OK: FIFO, ausencia de desercion, entradas y servicios calibrados. Wq M/G/1={analytic:.4f}; simulacion={observed:.4f} min")
