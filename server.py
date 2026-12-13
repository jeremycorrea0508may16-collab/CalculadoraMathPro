
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from core import derivative, limit, domain, range_function
import uvicorn
from grafica import generar_grafica 

ROOT = Path(__file__).parent
app = FastAPI(title="CalculadoraMathPro")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/sw.js")
def service_worker():
    return FileResponse(
        ROOT / "static" / "sw.js",
        media_type="application/javascript",
        headers={"Service-Worker-Allowed": "/"}
    )


@app.post("/api/solve")
def solve(
    topic: str = Form(...),
    expression: str = Form(...),
    point: str = Form(""),
    side: str = Form("+"),
    order: int = Form(1),
    lhopital: bool = Form(True)
):
    try:
        if topic == "derivative":
            sol = derivative(expression, order)
        elif topic == "limit":
            sol = limit(expression, point, side, lhopital)
        elif topic == "domain":
            sol = domain(expression)
        elif topic == "range":
            sol = range_function(expression)
        else:
            raise ValueError("Herramienta matemática no reconocida.")

        return {
            "ok": True,
            "topic": sol.topic,
            "original": sol.original,
            "result": sol.result,
            "method": sol.method,
            "note": sol.note,
            "steps": [
                {
                    "title": s.title,
                    "explanation": s.explanation,
                    "expression": s.expression
                }
                for s in sol.steps
            ]
        }

    except Exception as exc:
        return JSONResponse(
            {"ok": False, "error": str(exc)},
            status_code=400
        )

@app.post("/api/graph")
def graph(expression: str = Form(...)):
    try:
        image = generar_grafica(expression)
        return {
            "ok": True,
            "image": image
        }
    except Exception as exc:
        return JSONResponse(
            {"ok": False, "error": str(exc)},
            status_code=400
        )

if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=8765, reload=False)
