"""Reproduce el ejemplo didáctico del artículo sobre supuestos estadísticos.

Requisitos: Python 3, NumPy, SciPy. Para regenerar figuras: Matplotlib.
Uso: python scripts/ejemplo-supuestos-estadisticos.py [--figuras]
Los datos son SIMULADOS: no proceden de una investigación de campo.
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--figuras", action="store_true")
    args = parser.parse_args()

    # Semilla fija y poblaciones normales con dispersión distinta.
    rng = np.random.default_rng(42)
    groups = {"A": rng.normal(74, 10, 20), "B": rng.normal(70, 3, 60)}
    a, b = groups.values()
    difference = float(a.mean() - b.mean())
    summary = {"tipo": "simulación didáctica", "semilla": 42, "grupos": {}}
    for label, values in groups.items():
        summary["grupos"][label] = {
            "n": len(values), "media": float(values.mean()),
            "desviacion_estandar": float(values.std(ddof=1)),
            "shapiro_w": float(stats.shapiro(values).statistic),
            "shapiro_p": float(stats.shapiro(values).pvalue),
        }
    summary["razon_varianzas_A_B"] = float(a.var(ddof=1) / b.var(ddof=1))
    results = []
    for name, equal in [("Student", True), ("Welch", False)]:
        result = stats.ttest_ind(a, b, equal_var=equal)
        ci = result.confidence_interval(confidence_level=0.95)
        record = {
            "metodo": name, "diferencia_A_B": difference,
            "error_estandar": difference / float(result.statistic),
            "t": float(result.statistic), "gl": float(result.df),
            "p_bilateral": float(result.pvalue),
            "ic95": [float(ci.low), float(ci.high)],
        }
        results.append(record)
    summary["comparacion"] = results
    levene = stats.levene(a, b, center="median")
    summary["brown_forsythe"] = {"F": float(levene.statistic), "p": float(levene.pvalue)}
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    if not args.figuras:
        return

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    (ROOT / "datos").mkdir(exist_ok=True)
    with (ROOT / "datos/supuestos-estadisticos.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "grupo", "puntaje_simulado"])
        for label, values in groups.items():
            for index, value in enumerate(values, start=1):
                writer.writerow([f"{label}{index:02}", label, format(float(value), ".17g")])

    colors = ["#168697", "#7865bb"]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12,
                         "svg.fonttype": "path", "axes.spines.top": False,
                         "axes.spines.right": False, "axes.labelcolor": "#354155",
                         "text.color": "#152238", "xtick.color": "#354155",
                         "ytick.color": "#354155"})
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.5), layout="constrained")
    for ax, (label, values), color in zip(axes, groups.items(), colors):
        (theoretical, ordered), (slope, intercept, _) = stats.probplot(values)
        ax.scatter(theoretical, ordered, s=32, color=color, zorder=3)
        ax.plot(theoretical, intercept + slope * theoretical, color="#7c8797", ls="--", lw=1.4)
        ax.set(title=f"Grupo {label} · n = {len(values)}", xlabel="Cuantil normal teórico", ylabel="Puntaje simulado")
        ax.set_ylim(48, 91)
        ax.grid(alpha=.16)
    fig.suptitle("Q–Q por grupo: forma aproximadamente normal\nLa escala común permite ver la distinta dispersión", fontsize=15)
    fig.savefig(ROOT / "img/supuestos-diagnostico.svg", metadata={"Date": None})
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 4.8), layout="constrained")
    for y, record, color in zip([1, 0], results, colors):
        lo, hi = record["ic95"]
        ax.errorbar(difference, y, xerr=[[difference-lo], [hi-difference]],
                    fmt="o", capsize=9, color=color, lw=3, ms=9)
        label = f"{lo:.2f} a {hi:.2f}".replace(".", ",")
        ax.text((lo+hi)/2, y+.19, f"IC 95 %: {label}", ha="center", fontsize=13)
    ax.axvline(0, color="#687487", ls="--", lw=1.3)
    ax.set(yticks=[1, 0], yticklabels=["Student\n(varianza común)", "Welch\n(varianzas distintas)"],
           ylim=(-.5, 1.6), xlim=(-1.5, 8.5), xlabel="Diferencia media A − B (puntos)",
           title="Mismos datos, misma diferencia: cambia la incertidumbre")
    ax.grid(axis="x", alpha=.16)
    fig.savefig(ROOT / "img/supuestos-intervalos.svg", metadata={"Date": None})
    plt.close(fig)

    # Matplotlib deja espacios al final de las líneas de los trazados SVG.
    for name in ["supuestos-diagnostico.svg", "supuestos-intervalos.svg"]:
        svg = ROOT / "img" / name
        content = svg.read_text(encoding="utf-8")
        svg.write_text("\n".join(line.rstrip() for line in content.splitlines()) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
