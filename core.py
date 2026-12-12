from __future__ import annotations
from dataclasses import dataclass, field
import sympy as sp
from sympy.calculus.util import continuous_domain
from sympy import S

x = sp.Symbol("x", real=True)
ALLOWED = {
    "x": x, "pi": sp.pi, "E": sp.E, "e": sp.E,
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "ln": sp.log, "log": sp.log, "exp": sp.exp,
    "sqrt": sp.sqrt, "abs": sp.Abs
}

@dataclass
class Step:
    title: str
    explanation: str
    expression: str = ""

@dataclass
class Solution:
    topic: str
    original: str
    result: str
    steps: list[Step] = field(default_factory=list)
    method: str = ""
    note: str = ""

def parse_expr(raw: str):
    raw = (raw or "").strip().replace("^", "**").replace("−", "-").replace("×", "*").replace("÷", "/")
    if not raw:
        raise ValueError("Escribe una expresión matemática.")
    # SymPy parser accepts implicit multiplication through transformations.
    from sympy.parsing.sympy_parser import (
        parse_expr as sympy_parse, standard_transformations,
        implicit_multiplication_application, convert_xor
    )
    transformations = standard_transformations + (implicit_multiplication_application, convert_xor)
    try:
        expr = sympy_parse(raw, local_dict=ALLOWED, transformations=transformations,
                           evaluate=True)
    except Exception as exc:
        raise ValueError("No se pudo interpretar la expresión. Revisa paréntesis, funciones y operadores.") from exc
    if expr.free_symbols - {x}:
        raise ValueError("Por ahora la variable permitida es x.")
    return expr

def latex(expr):
    return sp.latex(expr)

def fmt(expr):
    return str(sp.simplify(expr))

def derivative(raw: str, order: int = 1) -> Solution:
    f = parse_expr(raw)
    if not 1 <= int(order) <= 10:
        raise ValueError("El orden debe estar entre 1 y 10.")
    steps = [
        Step("1. Identificar la función", "La función que se va a derivar es:", latex(sp.Eq(sp.Function("f")(x), f))),
        Step("2. Aplicar las reglas de derivación", "Se calcula la derivada respetando las reglas de potencia, suma, producto, cociente y cadena según corresponda.")
    ]
    current = f
    for n in range(1, int(order)+1):
        nxt = sp.diff(current, x)
        steps.append(Step(f"{n+2}. Derivada de orden {n}", 
                          f"Se deriva la expresión anterior respecto de x.",
                          latex(sp.Eq(sp.Derivative(sp.Function("f")(x), (x,n)), nxt))))
        current = nxt
    steps.append(Step("Resultado", "Expresión simplificada:", latex(current)))
    return Solution("Derivadas", raw, latex(current), steps, f"Derivación simbólica de orden {order}",
                    "Los pasos intermedios muestran las expresiones sucesivas. Para funciones compuestas complejas, la expansión didáctica de cada regla puede requerir más detalle.")

def _indeterminate_kind(value):
    if value is sp.nan:
        return None
    if value == S.Zero:
        return "0"
    if value in (sp.oo, -sp.oo):
        return "infinito"
    return None

def limit(raw: str, point: str, side: str = "+", use_lhopital: bool = True) -> Solution:
    f = parse_expr(raw)
    ptxt = (point or "").strip().lower().replace("infinito", "oo").replace("∞", "oo")
    if not ptxt:
        raise ValueError("Indica hacia qué valor tiende x.")
    p = sp.oo if ptxt in ("oo","+oo","inf","+inf") else (-sp.oo if ptxt in ("-oo","-inf") else parse_expr(ptxt))
    if side not in ("+", "-", "+-"):
        raise ValueError("Lado inválido.")
    steps = [Step("1. Identificar el límite", "Se analiza el comportamiento de la función cuando x se aproxima al punto indicado.",
                  latex(sp.Limit(f, x, p, dir=side if p not in (sp.oo,-sp.oo) else "+")))]
    direct = None
    if p not in (sp.oo, -sp.oo):
        try:
            direct = sp.simplify(f.subs(x,p))
        except Exception:
            pass
    if direct is not None and direct not in (sp.nan, sp.zoo, sp.oo, -sp.oo):
        steps.append(Step("2. Sustitución directa", "Se sustituye x por el valor al que tiende. La sustitución determina el límite directamente.",
                          latex(sp.Eq(sp.Symbol("L"), direct))))
        result = sp.limit(f, x, p, dir=side)
        steps.append(Step("3. Resultado", "El valor obtenido es el límite.", latex(result)))
        return Solution("Límites", raw, latex(result), steps, "Sustitución directa")
    steps.append(Step("2. Comprobar la forma indeterminada",
                      "La sustitución directa no entrega un valor finito. Se simplifica la expresión y se analiza la forma límite."))
    # Try common algebraic simplification first
    simplified = sp.cancel(sp.together(f))
    if simplified != f:
        steps.append(Step("3. Simplificación algebraica", "Se combinan fracciones y se cancelan factores comunes cuando es válido en el entorno del punto.",
                          latex(simplified)))
    # L'Hopital only for 0/0 or inf/inf
    num, den = sp.fraction(sp.together(simplified))
    if use_lhopital and den != 1:
        nval = sp.limit(num, x, p, dir=side if p not in (sp.oo,-sp.oo) else "+")
        dval = sp.limit(den, x, p, dir=side if p not in (sp.oo,-sp.oo) else "+")
        if (nval == 0 and dval == 0) or (nval in (sp.oo,-sp.oo) and dval in (sp.oo,-sp.oo)):
            current_num, current_den = num, den
            for k in range(1, 6):
                dn, dd = sp.diff(current_num,x), sp.diff(current_den,x)
                if dd == 0:
                    break
                steps.append(Step(f"{len(steps)+1}. Regla de L'Hôpital (aplicación {k})",
                                  "Se deriva el numerador y el denominador por separado. La regla solo se aplica a formas 0/0 o infinito/infinito.",
                                  latex(sp.Eq(sp.Symbol("L"), dn/dd))))
                current_num, current_den = dn, dd
                nv = sp.limit(current_num,x,p,dir=side if p not in (sp.oo,-sp.oo) else "+")
                dv = sp.limit(current_den,x,p,dir=side if p not in (sp.oo,-sp.oo) else "+")
                if dv != 0 and not (nv == 0 and dv == 0) and not (nv in (sp.oo,-sp.oo) and dv in (sp.oo,-sp.oo)):
                    break
            steps.append(Step(f"{len(steps)+1}. Evaluar el límite resultante",
                              "Se evalúa el cociente obtenido después de derivar.",
                              latex(sp.Limit(current_num/current_den,x,p,dir=side if p not in (sp.oo,-sp.oo) else "+"))))
    result = sp.limit(f, x, p, dir=side if p not in (sp.oo,-sp.oo) else "+")
    if result is sp.nan:
        raise ValueError("El límite no existe o no pudo determinarse simbólicamente.")
    steps.append(Step(f"{len(steps)+1}. Resultado final", "SymPy evalúa el límite original y verifica el resultado.", latex(result)))
    return Solution("Límites", raw, latex(result), steps,
                    "Simplificación algebraica y, cuando corresponde, regla de L'Hôpital",
                    "El motor verifica el valor del límite. La secuencia mostrada es una explicación de los pasos principales; no constituye una demostración exhaustiva para todos los casos.")
