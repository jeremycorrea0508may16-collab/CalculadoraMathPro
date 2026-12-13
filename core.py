from __future__ import annotations
from dataclasses import dataclass, field
import sympy as sp
from sympy.calculus.util import continuous_domain
from sympy import S

x = sp.Symbol("x", real=True)
y = sp.Symbol("y", real=True)
ALLOWED = {
    "x": x, "y": y, "pi": sp.pi, "E": sp.E, "e": sp.E,
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "cot": sp.cot, "sec": sp.sec, "csc": sp.csc,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "acot": sp.acot, "asec": sp.asec, "acsc": sp.acsc,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "asinh": sp.asinh, "acosh": sp.acosh, "atanh": sp.atanh,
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
    if expr.free_symbols - {x, y}:
        raise ValueError("Por ahora solo se permiten las variables x e y.")
    return expr

def latex(expr):
    return sp.latex(expr)

def fmt(expr):
    return str(sp.simplify(expr))

def _differentiate_with_steps(expr):
    steps = []

    def derive(node):
        node = sp.sympify(node)

        if not node.has(x):
            return sp.S.Zero

        if node == x:
            steps.append(Step(
                "Derivada de la variable",
                "La derivada de x respecto a x es 1.",
                latex(sp.Eq(sp.Derivative(x, x), 1))
            ))
            return sp.S.One

        # Regla de la suma y resta
        if isinstance(node, sp.Add):
            derivatives = []

            for term in node.args:
                dterm = derive(term)
                derivatives.append(dterm)

                steps.append(Step(
                    "Derivar un término",
                    f"Se deriva el término {sp.sstr(term)} y se obtiene {sp.sstr(dterm)}.",
                    latex(sp.Eq(sp.Derivative(term, x), dterm))
                ))

            result = sp.Add(*derivatives)

            steps.append(Step(
                "Aplicar la regla de la suma",
                "Se suman las derivadas de todos los términos.",
                latex(sp.Eq(sp.Derivative(node, x), result))
            ))
            return result

        # Regla del cociente
        numerator, denominator = sp.fraction(node, exact=True)

        if denominator != 1 and denominator.has(x):
            du = derive(numerator)
            dv = derive(denominator)

            result = sp.simplify(
                (du * denominator - numerator * dv) / denominator**2
            )

            steps.append(Step(
                "Aplicar la regla del cociente",
                "Se identifican numerador y denominador. Se deriva cada uno y se aplica (u'v - uv') / v².",
                latex(sp.Eq(
                    sp.Derivative(node, x),
                    (du * denominator - numerator * dv) / denominator**2
                ))
            ))
            return result

        # Regla del producto
        if isinstance(node, sp.Mul):
            factors = list(node.as_ordered_factors())

            if len(factors) >= 2:
                u = factors[0]
                v = sp.Mul(*factors[1:])

                du = derive(u)
                dv = derive(v)

                result = sp.simplify(du * v + u * dv)

                steps.append(Step(
                    "Aplicar la regla del producto",
                    "Se deriva el primer factor y se multiplica por el segundo; después se suma el primer factor por la derivada del segundo.",
                    latex(sp.Eq(
                        sp.Derivative(node, x),
                        du * v + u * dv
                    ))
                ))
                return result

        # Regla de la potencia y potencia compuesta
        if isinstance(node, sp.Pow):
            base, exponent = node.as_base_exp()
            du = derive(base)

            if not exponent.has(x):
                result = sp.simplify(
                    exponent * base**(exponent - 1) * du
                )

                steps.append(Step(
                    "Aplicar la regla de la potencia",
                    f"El exponente es {sp.sstr(exponent)}. Se multiplica por la base elevada a una unidad menos de su exponente y por la derivada de la base.",
                    latex(sp.Eq(
                        sp.Derivative(node, x),
                        exponent * base**(exponent - 1) * du
                    ))
                ))
                return result

            dv = derive(exponent)
            result = sp.simplify(
                node * (dv * sp.log(base) + exponent * du / base)
            )

            steps.append(Step(
                "Derivar una potencia con exponente variable",
                "Se aplica la derivación logarítmica porque tanto la base como el exponente pueden depender de x.",
                latex(sp.Eq(
                    sp.Derivative(node, x),
                    node * (dv * sp.log(base) + exponent * du / base)
                ))
            ))
            return result

        # Regla de la cadena para funciones
        if node.is_Function:
            inner = node.args[0]
            inner_derivative = derive(inner)

            t = sp.Symbol("_t", real=True)
            outer_derivative = sp.diff(node.func(t), t).subs(t, inner)

            result = sp.simplify(
                outer_derivative * inner_derivative
            )

            steps.append(Step(
                "Aplicar la regla de la cadena",
                f"Se deriva la función exterior {sp.sstr(node.func(t))} conservando su argumento. Después se multiplica por la derivada del argumento {sp.sstr(inner)}.",
                latex(sp.Eq(
                    sp.Derivative(node, x),
                    outer_derivative * inner_derivative
                ))
            ))
            return result

        # Último recurso para expresiones no clasificadas
        result = sp.diff(node, x)

        steps.append(Step(
            "Derivación de expresión",
            "Se deriva la expresión mediante SymPy porque no se identificó una regla específica.",
            latex(sp.Eq(sp.Derivative(node, x), result))
        ))

        return result

    result = sp.simplify(derive(expr))
    return result, steps
def _detected_derivative_rules(expr):
    """Detecta las reglas presentes en la expresión para explicar el cálculo."""
    rules = []
    seen = set()

    def add(key, title, explanation, formula):
        if key not in seen:
            seen.add(key)
            rules.append((title, explanation, formula))

    nodes = list(sp.preorder_traversal(expr))
    functions = {
        sp.sin: ("Trigonométrica: seno", "La derivada del seno es el coseno; si su argumento depende de x, se multiplica por la derivada del argumento.", r"\frac{d}{dx}\sin(u)=\cos(u)u'"),
        sp.cos: ("Trigonométrica: coseno", "La derivada del coseno es el seno negativo; se aplica la regla de la cadena cuando corresponde.", r"\frac{d}{dx}\cos(u)=-\sin(u)u'"),
        sp.tan: ("Trigonométrica: tangente", "La derivada de la tangente es la secante al cuadrado, multiplicada por la derivada del argumento.", r"\frac{d}{dx}\tan(u)=\sec^2(u)u'"),
        sp.cot: ("Trigonométrica: cotangente", "La derivada de la cotangente es menos cosecante al cuadrado, multiplicada por la derivada del argumento.", r"\frac{d}{dx}\cot(u)=-\csc^2(u)u'"),
        sp.sec: ("Trigonométrica: secante", "La derivada de la secante es secante por tangente, multiplicada por la derivada del argumento.", r"\frac{d}{dx}\sec(u)=\sec(u)\tan(u)u'"),
        sp.csc: ("Trigonométrica: cosecante", "La derivada de la cosecante es menos cosecante por cotangente, multiplicada por la derivada del argumento.", r"\frac{d}{dx}\csc(u)=-\csc(u)\cot(u)u'"),
        sp.asin: ("Trigonométrica inversa: arcoseno", "Se utiliza la regla de la derivada del arcoseno y, si procede, la regla de la cadena.", r"\frac{d}{dx}\arcsin(u)=\frac{u'}{\sqrt{1-u^2}}"),
        sp.acos: ("Trigonométrica inversa: arcocoseno", "Se utiliza la regla de la derivada del arcocoseno y la regla de la cadena.", r"\frac{d}{dx}\arccos(u)=-\frac{u'}{\sqrt{1-u^2}}"),
        sp.atan: ("Trigonométrica inversa: arcotangente", "Se utiliza la regla de la derivada de la arcotangente y la regla de la cadena.", r"\frac{d}{dx}\arctan(u)=\frac{u'}{1+u^2}"),
        sp.acot: ("Trigonométrica inversa: arcocotangente", "Se utiliza la derivada de la arcocotangente y la regla de la cadena.", r"\frac{d}{dx}\operatorname{arccot}(u)=-\frac{u'}{1+u^2}"),
        sp.asec: ("Trigonométrica inversa: arcosecante", "Se utiliza la derivada de la arcosecante y la regla de la cadena.", r"\frac{d}{dx}\operatorname{arcsec}(u)=\frac{u'}{|u|\sqrt{u^2-1}}"),
        sp.acsc: ("Trigonométrica inversa: arcocosecante", "Se utiliza la derivada de la arcocosecante y la regla de la cadena.", r"\frac{d}{dx}\operatorname{arccsc}(u)=-\frac{u'}{|u|\sqrt{u^2-1}}"),
        sp.sinh: ("Hiperbólica: seno hiperbólico", "La derivada del seno hiperbólico es el coseno hiperbólico.", r"\frac{d}{dx}\sinh(u)=\cosh(u)u'"),
        sp.cosh: ("Hiperbólica: coseno hiperbólico", "La derivada del coseno hiperbólico es el seno hiperbólico.", r"\frac{d}{dx}\cosh(u)=\sinh(u)u'"),
        sp.tanh: ("Hiperbólica: tangente hiperbólica", "La derivada de la tangente hiperbólica es la secante hiperbólica al cuadrado.", r"\frac{d}{dx}\tanh(u)=\operatorname{sech}^2(u)u'"),
        sp.asinh: ("Hiperbólica inversa: argumento seno", "Se aplica la derivada del arcoseno hiperbólico y la regla de la cadena.", r"\frac{d}{dx}\operatorname{asinh}(u)=\frac{u'}{\sqrt{u^2+1}}"),
        sp.acosh: ("Hiperbólica inversa: argumento coseno", "Se aplica la derivada del arcocoseno hiperbólico y la regla de la cadena.", r"\frac{d}{dx}\operatorname{acosh}(u)=\frac{u'}{\sqrt{u-1}\sqrt{u+1}}"),
        sp.atanh: ("Hiperbólica inversa: argumento tangente", "Se aplica la derivada del arcotangente hiperbólico y la regla de la cadena.", r"\frac{d}{dx}\operatorname{atanh}(u)=\frac{u'}{1-u^2}"),
        sp.exp: ("Exponencial", "La derivada de una exponencial de base e conserva la exponencial y multiplica por la derivada del exponente.", r"\frac{d}{dx}e^{u}=e^{u}u'"),
        sp.log: ("Logarítmica", "La derivada del logaritmo natural es la derivada del argumento dividida para el argumento.", r"\frac{d}{dx}\ln(u)=\frac{u'}{u}"),
        sp.Abs: ("Valor absoluto", "Se aplica la derivada del valor absoluto por intervalos, donde la expresión interior no sea cero.", r"\frac{d}{dx}|u|=\frac{u}{|u|}u'\quad(u\ne0)"),
    }

    for node in nodes:
        if node.func in functions:
            title, explanation, formula = functions[node.func]
            add(str(node.func), title, explanation, formula)
        if isinstance(node, sp.Add):
            add("sum", "Regla de la suma y la resta", "Se deriva cada término por separado, conservando los signos.", r"(u\pm v)'=u'\pm v'")
        if isinstance(node, sp.Mul):
            num, den = sp.fraction(node)
            variable_factors = [arg for arg in node.args if arg.has(x) or arg.has(y)]
            constant_factors = [arg for arg in node.args if not (arg.has(x) or arg.has(y))]
            if den != 1 and den.has(x):
                add("quotient", "Regla del cociente", "Cuando una expresión está dividida para otra, se deriva como numerador por derivada del denominador restado del denominador por derivada del numerador, todo sobre el denominador al cuadrado.", r"\left(\frac{u}{v}\right)'=\frac{u'v-uv'}{v^2}")
            elif len(variable_factors) >= 2:
                add("product", "Regla del producto", "Para dos factores dependientes de x, se deriva el primero por el segundo sin derivar, más el primero sin derivar por la derivada del segundo.", r"(uv)'=u'v+uv'")
            elif len(variable_factors) == 1 and constant_factors:
                add("constant-multiple", "Regla del factor constante", "El factor constante se conserva y se deriva únicamente la función que depende de x.", r"(c\,u)'=c\,u'")
        if isinstance(node, sp.Pow) and node.has(x):
            if node.exp.has(x):
                add("general-power", "Potencia de base y exponente variables", "Cuando la base y el exponente dependen de x, se puede usar diferenciación logarítmica.", r"(u^v)'=u^v\left(v'\ln u+v\frac{u'}{u}\right)")
            else:
                add("power", "Regla de la potencia", "Se multiplica por el exponente y se reduce el exponente en una unidad; si la base es una función, se aplica además la regla de la cadena.", r"(u^n)'=nu^{n-1}u'")

    # Toda función compuesta requiere derivar también su argumento.
    for node in nodes:
        if getattr(node, "args", ()) and node.has(x):
            if node.func in (sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc,
                             sp.asin, sp.acos, sp.atan, sp.acot, sp.asec, sp.acsc,
                             sp.sinh, sp.cosh, sp.tanh, sp.asinh, sp.acosh, sp.atanh,
                             sp.exp, sp.log, sp.Abs):
                inner = node.args[0]
                if inner != x and sp.diff(inner, x) != 1:
                    add("chain", "Regla de la cadena", "Se deriva la función exterior y se multiplica por la derivada de la función interior.", r"(f(g(x)))'=f'(g(x))g'(x)")
                break

    if not rules:
        add("constant", "Regla de la constante", "La derivada de una constante es cero; para una variable sola, la derivada de x es uno.", r"(c)'=0\qquad (x)'=1")
    return rules


def derivative(raw: str, order: int = 1) -> Solution:
    f = parse_expr(raw)

    if not 1 <= int(order) <= 10:
        raise ValueError("El orden debe estar entre 1 y 10.")

    implicit = y in f.free_symbols

    steps = [Step(
        "1. Identificar la función",
        "La relación que se va a derivar es:",
        latex(sp.Eq(f, 0) if implicit else sp.Eq(sp.Function("f")(x), f))
    )]

    if implicit:
        steps.append(Step(
            "2. Derivación implícita",
            "Se considera y como una función dependiente de x. Se deriva ambos lados respecto de x y se despeja la derivada de y.",
            r"\frac{dy}{dx}=-\frac{F_x}{F_y}"
        ))

        current = sp.idiff(f, y, x, int(order))

        steps.append(Step(
            "3. Aplicar las reglas de derivación",
            "Se obtiene la derivada implícita de la relación.",
            latex(current)
        ))

        steps.append(Step(
            "Resultado final",
            f"Derivada implícita de orden {order}.",
            latex(current)
        ))

        return Solution(
            "Derivadas", raw, latex(current), steps,
            f"Derivación implícita de orden {order}",
            "Se interpreta la expresión ingresada como una relación igualada a cero, F(x,y)=0."
        )

    current = f

    for n in range(1, int(order) + 1):
        nxt, derivation_steps = _differentiate_with_steps(current)

        for detail in derivation_steps:
            steps.append(Step(
                f"{len(steps)+1}. {detail.title}",
                detail.explanation,
                detail.expression
            ))

        steps.append(Step(
            f"Derivada de orden {n}",
            "Resultado obtenido después de desarrollar las reglas de derivación.",
            latex(nxt)
        ))

        current = nxt

    # Analizar dominio y rango de cada derivada calculada.
    derivada_n = f

    for n in range(1, int(order) + 1):
        derivada_n = sp.simplify(sp.diff(derivada_n, x))
        expresion = sp.sstr(derivada_n)

        try:
            dom = domain(expresion).result
        except Exception:
            dom = "No se pudo determinar simbólicamente."

        try:
            ran = range_function(expresion).result
        except Exception:
            ran = "No se pudo determinar simbólicamente."

        steps.append(Step(
            f"Análisis de la derivada de orden {n}",
            f"Derivada: {sp.sstr(derivada_n)} | Dominio: {dom} | Rango: {ran}",
            latex(derivada_n)
        ))

    steps.append(Step(
        "Resultado final",
        f"Derivada de orden {order}.",
        latex(current)
    ))

    return Solution(
        "Derivadas",
        raw,
        latex(current),
        steps,
        f"Derivación de orden {order}"
    )
    steps.append(Step("Resultado final", "Resultado obtenido mediante diferenciación simbólica.", latex(current)))
    rule_names = ", ".join(title for title, _, _ in _detected_derivative_rules(f))
    return Solution("Derivadas", raw, latex(current), steps,
                    f"Derivación simbólica de orden {order}; reglas detectadas: {rule_names}",
                    "Las reglas mostradas se identifican a partir de la expresión. En expresiones combinadas pueden intervenir varias reglas a la vez.")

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

def _real_function(raw: str):
    """Valida una función real de una sola variable."""
    f = parse_expr(raw)

    if y in f.free_symbols:
        raise ValueError(
            "Esta herramienta analiza funciones de una variable: x."
        )

    return f


def domain(raw: str) -> Solution:
    """Calcula el dominio real de una función."""
    f = _real_function(raw)

    steps = [
        Step(
            "1. Identificar la función",
            "Se identifica la expresión matemática que se va a analizar.",
            latex(sp.Eq(sp.Function("f")(x), f))
        ),
        Step(
            "2. Analizar las restricciones",
            "Se comprueban las restricciones de raíces, denominadores, "
            "logaritmos y demás operaciones presentes."
        )
    ]

    try:
        result = continuous_domain(f, x, S.Reals)
    except (NotImplementedError, ValueError, TypeError) as exc:
        raise ValueError(
            "No fue posible determinar simbólicamente el dominio "
            "de esta expresión."
        ) from exc

    if result is sp.S.EmptySet:
        raise ValueError("La función no tiene dominio real.")

    steps.append(
        Step(
            "3. Expresar el dominio",
            "Se presenta el conjunto de valores reales para los que "
            "la función está definida y es continua.",
            latex(result)
        )
    )

    return Solution(
        "Dominio",
        raw,
        latex(result),
        steps,
        "Análisis simbólico del dominio real",
        "El resultado corresponde al conjunto de continuidad real "
        "determinado por SymPy. Algunas funciones especiales pueden "
        "requerir análisis adicional."
    )


def range_function(raw: str) -> Solution:
    """Calcula el recorrido o rango real de una función."""
    f = _real_function(raw)

    steps = [
        Step(
            "1. Identificar la función",
            "Se identifica la función cuyo recorrido se desea calcular.",
            latex(sp.Eq(sp.Function("f")(x), f))
        )
    ]

    try:
        dom = continuous_domain(f, x, S.Reals)
        steps.append(
            Step(
                "2. Determinar el dominio real",
                "Se establece el conjunto de valores reales admisibles.",
                latex(dom)
            )
        )

        if dom is sp.S.EmptySet:
            raise ValueError("La función no tiene dominio real.")

        from sympy.calculus.util import function_range
        result = function_range(f, x, dom)

    except ValueError:
        raise
    except (NotImplementedError, TypeError, Exception) as exc:
        raise ValueError(
            "No fue posible determinar simbólicamente el rango "
            "de esta expresión."
        ) from exc

    if result is sp.S.EmptySet:
        raise ValueError("No se pudo obtener un rango real.")

    steps.append(
        Step(
            "3. Calcular el recorrido",
            "Se determinan los valores que puede tomar la función "
            "en todo su dominio real.",
            latex(result)
        )
    )

    return Solution(
        "Rango",
        raw,
        latex(result),
        steps,
        "Análisis simbólico del recorrido real",
        "El rango se calcula mediante el análisis simbólico de SymPy. "
        "Algunas funciones pueden no admitir una solución automática."
    )
