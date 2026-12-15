"""Disparador y monitor de la cola semanal de Shorts conectado a app.py."""
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")

PLAN = [
    {
        "day": "Lunes",
        "branch": "Monopolios Cotidianos",
        "title_es": "Visa y Mastercard: El Peaje Invisible en Cada Compra del Planeta",
        "entity": "Visa / Mastercard",
        "category": "Monopolios Cotidianos",
        "status": "completed",
        "progress": 100,
        "result_folders": {
            "es": str(ROOT / "LISTOS_PARA_SUBIR" / "ES" / "2026-11-05_short_visa-y-mastercard-el-peaje-invisibl")
        }
    },
    {
        "day": "Martes",
        "branch": "True Crime Financiero & Fraudes Corporativos",
        "title_es": "RealPage: El algoritmo secreto que disparó el precio de tu alquiler",
        "entity": "RealPage",
        "category": "True Crime Financiero & Fraudes Corporativos",
        "status": "completed",
        "progress": 100,
        "result_folders": {
            "es": str(ROOT / "LISTOS_PARA_SUBIR" / "ES" / "2026-11-05_short_el-algoritmo-secreto-que-disparo-el")
        }
    },
    {
        "day": "Miércoles",
        "branch": "Guerras Empresariales",
        "title_es": "Zara vs H&M: El Secreto Español de la Moda en 14 Días",
        "entity": "Zara / Inditex vs H&M",
        "category": "Guerras Empresariales",
        "status": "completed",
        "progress": 100,
        "result_folders": {
            "es": str(ROOT / "LISTOS_PARA_SUBIR" / "ES" / "2026-11-05_short_zara-vs-h-m-el-secreto-espanol-de-l")
        }
    },
    {
        "day": "Jueves",
        "branch": "Guerra Psicológica & Adicción",
        "title_es": "Philip Morris y Marlboro: La Ingeniería Química de la Nicotina",
        "entity": "Philip Morris International",
        "category": "Guerra Psicológica & Adicción",
        "status": "pending",
        "progress": 0
    },
    {
        "day": "Viernes",
        "branch": "Geopolítica & Cuellos de Botella",
        "title_es": "Las Arterias del Océano: El Negocio Secreto de los Cables Submarinos",
        "entity": "Cables Submarinos de Internet",
        "category": "Geopolítica & Cuellos de Botella",
        "status": "pending",
        "progress": 0
    },
    {
        "day": "Sábado",
        "branch": "Inteligencia Artificial & Big Tech",
        "title_es": "Apple y el Impuesto del 30%: El Peaje Digital de la App Store",
        "entity": "Apple Inc.",
        "category": "Inteligencia Artificial & Big Tech",
        "status": "pending",
        "progress": 0
    },
    {
        "day": "Domingo",
        "branch": "Imperios de Lujo, Dinastías & Titanes",
        "title_es": "Lego: El Carpintero que Sobrevivió a 3 Incendios para Dominar el Planeta",
        "entity": "Lego / Ole Kirk Christiansen",
        "category": "Titanes & Innovación",
        "status": "pending",
        "progress": 0
    }
]

def main():
    print("=" * 70)
    print("🚀 ACTIVANDO COLA SEMANAL DE SHORTS EN APP.PY (Jueves a Domingo)")
    print("=" * 70)

    payload = {
        "plan": PLAN,
        "idioma": "es"
    }

    req = urllib.request.Request(
        "http://127.0.0.1:7860/api/weekly_produce",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            res_data = json.loads(res.read().decode("utf-8"))
            print(f"📡 Respuesta de app.py: {res_data}")
    except Exception as e:
        print(f"❌ Error al iniciar en app.py: {e}")
        return

    # Monitoreo continuo del progreso
    print("\n⏳ Monitoreando progreso en tiempo real...")
    last_log_count = 0
    while True:
        time.sleep(8)
        try:
            with urllib.request.urlopen("http://127.0.0.1:7860/api/weekly_status", timeout=10) as s_res:
                st = json.loads(s_res.read().decode("utf-8")).get("data", {})
                is_running = st.get("is_running", False)
                global_progress = st.get("global_progress", 0)
                completed_count = st.get("completed_count", 0)
                recent_logs = st.get("recent_logs", [])

                if len(recent_logs) > last_log_count:
                    for l in recent_logs[last_log_count:]:
                        print(f"  {l}")
                    last_log_count = len(recent_logs)

                print(f"[STATUS] En ejecución: {is_running} | Completados: {completed_count}/7 | Progreso Global: {global_progress}%")

                if not is_running:
                    print("\n🎉 Cola semanal finalizada en el gestor.")
                    break
        except Exception as e:
            print(f"⚠️ Error consultando estado: {e}")

if __name__ == "__main__":
    main()
