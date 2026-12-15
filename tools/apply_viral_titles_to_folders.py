"""Aplica títulos virales optimizados de alto CTR directamente en las carpetas de LISTOS_PARA_SUBIR/ES."""
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")
BASE_DIR = ROOT / "LISTOS_PARA_SUBIR" / "ES"

UPDATES = {
    "2026-11-05_amd-vs-intel-monopolio-informatico": {
        "title_recommended": "Intel Pagó $1.000 Millones a Dell para Aplastar a AMD 💻",
        "title_options": [
            "Intel Pagó $1.000 Millones a Dell para Aplastar a AMD 💻",
            "El Soborno de $1.250M que Asfixió a la Informática Durante una Década ⚖️",
            "AMD vs Intel: El Desplome del Monopolio que Gobernaba la Tecnología 💥"
        ],
        "is_short": False
    },
    "2026-11-05_short_visa-y-mastercard-el-peaje-invisibl": {
        "title_recommended": "Visa y Mastercard: El Peaje Invisible en Cada Compra del Planeta 💳",
        "title_options": [
            "Visa y Mastercard: El Peaje Invisible en Cada Compra del Planeta 💳",
            "El Monopolio Financiero que Gana Más que Todos los Bancos del Mundo 💸",
            "Pagas 3% Más en Todo por Este Monopolio Silencioso 💳"
        ],
        "is_short": True
    },
    "2026-11-05_short_el-algoritmo-secreto-que-disparo-el": {
        "title_recommended": "El Algoritmo Secreto que Disparó el Precio de Tu Alquiler 🏢",
        "title_options": [
            "El Algoritmo Secreto que Disparó el Precio de Tu Alquiler 🏢",
            "RealPage: El Software Ilegal que Fija los Alquileres en EE.UU. 📈",
            "Tu Casero No Sube el Precio: Lo Hace este Cartel Matemático 🏢"
        ],
        "is_short": True
    },
    "2026-11-05_short_zara-vs-h-m-el-secreto-espanol-de-l": {
        "title_recommended": "Zara Fabrica Ropa en 14 Días y Aplasta a H&M 👗",
        "title_options": [
            "Zara Fabrica Ropa en 14 Días y Aplasta a H&M 👗",
            "El Arma Secreta de Inditex que Dejó en Ridículo a H&M ⚡",
            "Amancio Ortega Creó un Monopolio que Cambia Cada 14 Días 🛍️"
        ],
        "is_short": True
    },
    "2026-11-05_short_philip-morris-y-marlboro-la-ingenie": {
        "title_recommended": "Marlboro: La Química Secreta que Provoca Adicción en 7 Segundos 🧪",
        "title_options": [
            "Marlboro: La Química Secreta que Provoca Adicción en 7 Segundos 🧪",
            "Philip Morris Agregó Amoníaco para Acelerar la Nicotina al Cerebro 🚬",
            "El Experimento Químico de Marlboro que Creó un Imperio Multimillonario ⚡"
        ],
        "is_short": True
    },
    "2026-11-05_short_las-arterias-del-oceano-el-negocio-": {
        "title_recommended": "Google Controla el 99% del Internet del Mar 🌊",
        "title_options": [
            "Google Controla el 99% del Internet del Mar 🌊",
            "Las Arterias del Océano: El Negocio Secreto de los Cables Submarinos 🚢",
            "Cortar Estos Cables Apagaría el 99% de Internet en Minutos 🌐"
        ],
        "is_short": True
    },
    "2026-11-05_short_apple-y-el-impuesto-del-30-el-peaje": {
        "title_recommended": "Apple Cobra un Diezmo del 30% en Cada App de Tu Teléfono 📱",
        "title_options": [
            "Apple Cobra un Diezmo del 30% en Cada App de Tu Teléfono 📱",
            "El Peaje Digital de $80.000M que Apple le Cobra al Mundo 🛑",
            "Epic Games Demandó a Apple por Este Botón de la App Store ⚖️"
        ],
        "is_short": True
    },
    "2026-11-05_short_lego-el-carpintero-que-sobrevivio-a": {
        "title_recommended": "Lego: El Carpintero que Superó 3 Incendios para Dominar el Planeta 🧱",
        "title_options": [
            "Lego: El Carpintero que Superó 3 Incendios para Dominar el Planeta 🧱",
            "Lego Estuvo en Quiebra Total y se Convirtió en el Juguete Más Rentable 🏆",
            "El Monopolio de Plástico de Lego que Factura $9.000 Millones 💡"
        ],
        "is_short": True
    },
    "2026-10-30_short_worldcoin-el-negocio-secreto-de-esc": {
        "title_recommended": "Worldcoin Paga con Cripto a Cambio de Escanear Tus Ojos 👁️",
        "title_options": [
            "Worldcoin Paga con Cripto a Cambio de Escanear Tus Ojos 👁️",
            "Sam Altman Quiere el Escáner de Iris de Toda la Humanidad 🤖",
            "Las Esferas de Worldcoin: El Negocio de Tu Identidad Biométrica 🌐"
        ],
        "is_short": True
    }
}

def update_folder(folder_name: str, meta: dict):
    folder_path = BASE_DIR / folder_name
    if not folder_path.exists():
        print(f"⚠️ Carpeta no encontrada: {folder_name}")
        return

    print(f"\n📁 Procesando: {folder_name}")
    tit_rec = meta["title_recommended"]
    opts = meta["title_options"]

    # 1. FICHA_YOUTUBE_COPIAR.txt
    ficha_txt = folder_path / "FICHA_YOUTUBE_COPIAR.txt"
    if ficha_txt.exists():
        c = ficha_txt.read_text(encoding="utf-8", errors="replace")
        # Actualizar opciones A, B, C
        c = re.sub(r"Opci[óo]n A:.*", f"Opción A: {opts[0]}", c)
        c = re.sub(r"Opci[óo]n B:.*", f"Opción B: {opts[1]}", c)
        c = re.sub(r"Opci[óo]n C:.*", f"Opción C: {opts[2]}", c)
        # Si era documental sin opciones A B C:
        if "Opción A:" not in c and "[1] T" in c:
            c = re.sub(
                r"\[1\]\s*T[ÍI]TULO[^\n]*\n[^\n]*",
                f"[1] TÍTULO (Copiar una opción recomendada):\nOpción A: {opts[0]}\nOpción B: {opts[1]}\nOpción C: {opts[2]}",
                c
            )
        # Limpiar etiquetas LÍNEA 1, 2, 3
        c = re.sub(r"L[ÍI]NEA\s*\d+\s*:\s*", "", c)
        ficha_txt.write_text(c, encoding="utf-8")
        print("  ✅ FICHA_YOUTUBE_COPIAR.txt actualizada.")

    # 2. SUBIR_A_YOUTUBE.md
    subir_md = folder_path / "SUBIR_A_YOUTUBE.md"
    if subir_md.exists():
        md = subir_md.read_text(encoding="utf-8", errors="replace")
        md = re.sub(r"## 📌 Título Recomendado\s*\n`[^`]+`", f"## 📌 Título Recomendado\n`{tit_rec}`", md)
        md = re.sub(r"L[ÍI]NEA\s*\d+\s*:\s*", "", md)
        subir_md.write_text(md, encoding="utf-8")
        print("  ✅ SUBIR_A_YOUTUBE.md actualizada.")

    # 3. FICHA_TIKTOK.txt
    ficha_tt = folder_path / "FICHA_TIKTOK.txt"
    if ficha_tt.exists():
        tt = ficha_tt.read_text(encoding="utf-8", errors="replace")
        tt = re.sub(r"TEMA:\s*.*", f"TEMA: {tit_rec}", tt)
        ficha_tt.write_text(tt, encoding="utf-8")
        print("  ✅ FICHA_TIKTOK.txt actualizada.")

    # 4. FICHA_INSTAGRAM.txt
    ficha_ig = folder_path / "FICHA_INSTAGRAM.txt"
    if ficha_ig.exists():
        ig = ficha_ig.read_text(encoding="utf-8", errors="replace")
        ig = re.sub(r"TEMA:\s*.*", f"TEMA: {tit_rec}", ig)
        ficha_ig.write_text(ig, encoding="utf-8")
        print("  ✅ FICHA_INSTAGRAM.txt actualizada.")

    # 5. short_data.json
    sdata_path = folder_path / "short_data.json"
    if sdata_path.exists():
        try:
            sdata = json.loads(sdata_path.read_text(encoding="utf-8"))
            sdata["title_es"] = tit_rec
            if "youtube_metadata_es" in sdata and isinstance(sdata["youtube_metadata_es"], dict):
                sdata["youtube_metadata_es"]["title_options"] = opts
            sdata_path.write_text(json.dumps(sdata, ensure_ascii=False, indent=2), encoding="utf-8")
            print("  ✅ short_data.json actualizada.")
        except Exception as e:
            print(f"  ⚠️ Error actualizando short_data.json: {e}")

    # 6. PAQUETE_DOCUMENTAL.json (si existe)
    doc_pkg = folder_path / "PAQUETE_DOCUMENTAL.json"
    if doc_pkg.exists():
        try:
            dp = json.loads(doc_pkg.read_text(encoding="utf-8"))
            if "presentation" in dp and isinstance(dp["presentation"], dict):
                dp["presentation"]["title_proclamation_es"] = tit_rec
                dp["presentation"]["title_options_es"] = opts
            doc_pkg.write_text(json.dumps(dp, ensure_ascii=False, indent=2), encoding="utf-8")
            print("  ✅ PAQUETE_DOCUMENTAL.json actualizada.")
        except Exception as e:
            print(f"  ⚠️ Error actualizando PAQUETE_DOCUMENTAL.json: {e}")

def main():
    print("=" * 70)
    print("🚀 ACTUALIZANDO TÍTULOS DE ALTO CTR EN CARPETAS DE LISTOS_PARA_SUBIR/ES")
    print("=" * 70)
    for folder_name, meta in UPDATES.items():
        update_folder(folder_name, meta)
    print("\n" + "=" * 70)
    print("🎉 ¡TODAS LAS CARPETAS HAN SIDO ACTUALIZADAS CON TÍTULOS VIRALES!")
    print("=" * 70)

if __name__ == "__main__":
    main()
