
import io
import base64
import sympy as sp
import numpy as np

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from sympy.parsing.sympy_parser import (
    parse_expr,
    standard_transformations,
    implicit_multiplication_application,
    convert_xor
)

TRANSFORMATIONS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor
)


def generar_grafica(expression: str) -> str:
    x = sp.Symbol("x", real=True)

    allowed = {
        "x": x,
        "pi": sp.pi,
        "e": sp.E,
        "E": sp.E,
        "sin": sp.sin,
        "cos": sp.cos,
        "tan": sp.tan,
        "sqrt": sp.sqrt,
        "ln": sp.log,
        "log": sp.log,
        "exp": sp.exp,
        "abs": sp.Abs
    }

    try:
        f = parse_expr(expression, local_dict=allowed, transformations=TRANSFORMATIONS)
        funcion = sp.lambdify(x, f, modules=["numpy"])

        valores_x = np.linspace(-10, 10, 1500)

        with np.errstate(all="ignore"):
            valores_y = funcion(valores_x)

        if np.isscalar(valores_y):
            valores_y = np.full_like(valores_x, valores_y)

        valores_y = np.asarray(valores_y, dtype=float)
        valores_y[~np.isfinite(valores_y)] = np.nan

        fig, ax = plt.subplots(figsize=(8, 5))
        ax.plot(valores_x, valores_y, linewidth=2)

        ax.axhline(0, color="black", linewidth=0.8)
        ax.axvline(0, color="black", linewidth=0.8)
        ax.grid(True, alpha=0.3)

        ax.set_title(f"Gráfica de f(x) = {sp.sstr(f)}")
        ax.set_xlabel("x")
        ax.set_ylabel("f(x)")

        fig.tight_layout()

        buffer = io.BytesIO()
        fig.savefig(buffer, format="png", dpi=120)
        plt.close(fig)

        buffer.seek(0)
        return base64.b64encode(buffer.read()).decode("utf-8")

    except Exception as exc:
        raise ValueError(f"No se pudo generar la gráfica: {exc}") from exc
