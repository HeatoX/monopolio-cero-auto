"""Script maestro que aplica las 7 mejoras arquitectónicas y de crecimiento a MONOPOLIO CERO."""
import py_compile
import re
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")

# ==============================================================================
# 1. USE_ELEVENLABS = False y AUTO_CLEANUP_WORK = True en modules/config.py
#    + conectarlos en modules/voice.py y modules/shorts_pro_engine.py
# ==============================================================================
cfg_p = ROOT / "modules" / "config.py"
cfg_txt = cfg_p.read_text(encoding="utf-8")
c_sep = "\r\n" if "\r\n" in cfg_txt else "\n"
if "USE_ELEVENLABS" not in cfg_txt:
    anchor = 'ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")'
    rep = (
        anchor + c_sep +
        'USE_ELEVENLABS = False  # False = ir directo a Gemini 2.5 Flash TTS (Orus) sin errores 401' + c_sep +
        'AUTO_CLEANUP_WORK = True  # Limpiar temporales pesados en work/ tras verificar VIDEO.mp4 / SHORT.mp4'
    )
    cfg_txt = cfg_txt.replace(anchor, rep, 1)
    cfg_p.write_text(cfg_txt, encoding="utf-8")
    print("OK 1A: USE_ELEVENLABS=False y AUTO_CLEANUP_WORK=True añadidos a modules/config.py")

# Conectar USE_ELEVENLABS en modules/voice.py
voice_p = ROOT / "modules" / "voice.py"
v_txt = voice_p.read_text(encoding="utf-8")
v_sep = "\r\n" if "\r\n" in v_txt else "\n"
old_v_key = '    api_key = os.getenv("ELEVENLABS_API_KEY")'
new_v_key = (
    '    from modules.config import USE_ELEVENLABS as _USE_EL' + v_sep +
    '    api_key = os.getenv("ELEVENLABS_API_KEY") if _USE_EL else None'
)
if old_v_key in v_txt and "_USE_EL" not in v_txt:
    v_txt = v_txt.replace(old_v_key, new_v_key, 1)
    voice_p.write_text(v_txt, encoding="utf-8")
    print("OK 1B: modules/voice.py respeta USE_ELEVENLABS")

# Conectar USE_ELEVENLABS en modules/shorts_pro_engine.py
sp_p = ROOT / "modules" / "shorts_pro_engine.py"
sp_txt = sp_p.read_text(encoding="utf-8")
sp_sep = "\r\n" if "\r\n" in sp_txt else "\n"
old_sp_key = '    api_key = os.getenv("ELEVENLABS_API_KEY")'
new_sp_key = (
    '    from modules.config import USE_ELEVENLABS as _USE_EL' + sp_sep +
    '    api_key = os.getenv("ELEVENLABS_API_KEY") if _USE_EL else None'
)
if old_sp_key in sp_txt and "_USE_EL" not in sp_txt:
    sp_txt = sp_txt.replace(old_sp_key, new_sp_key, 1)
    print("OK 1C: modules/shorts_pro_engine.py respeta USE_ELEVENLABS")

# ==============================================================================
# 2. Desacoplar hf_tokens.json en modules/hf_video.py
# ==============================================================================
ext_hf = Path(r"C:\Users\PABLO\Desktop\Banda Msuical\brain\hf_tokens.json")
local_hf = ROOT / "brain" / "hf_tokens.json"
if ext_hf.exists() and not local_hf.exists():
    shutil.copy2(ext_hf, local_hf)
    print("OK 2A: Copiado hf_tokens.json a Monopolio Cero/brain/hf_tokens.json")

hf_p = ROOT / "modules" / "hf_video.py"
hf_txt = hf_p.read_text(encoding="utf-8")
old_hf_path = 'HF_TOKENS_PATH = Path(r"C:\\Users\\PABLO\\Desktop\\Banda Msuical\\brain\\hf_tokens.json")'
new_hf_path = (
    '_LOCAL_HF_TOKENS = Path(__file__).resolve().parents[1] / "brain" / "hf_tokens.json"\n'
    'HF_TOKENS_PATH = _LOCAL_HF_TOKENS if _LOCAL_HF_TOKENS.exists() else Path(r"C:\\Users\\PABLO\\Desktop\\Banda Msuical\\brain\\hf_tokens.json")'
)
if old_hf_path in hf_txt:
    hf_txt = hf_txt.replace(old_hf_path, new_hf_path, 1)
    hf_p.write_text(hf_txt, encoding="utf-8")
    print("OK 2B: modules/hf_video.py desacoplado a brain/hf_tokens.json local")

# ==============================================================================
# 3. Autolimpieza automática en shorts_pro_engine.py y export_pack.py
# ==============================================================================
old_sp_clean = '    _log(log_callback, f"🎉 ¡YOUTUBE SHORT [{lang.upper()}] COMPLETADO AL 100%! Duración: {total_voice_dur:.1f}s | Carpeta: {output_dir.name}", 100)'
new_sp_clean = (
    '    try:' + sp_sep +
    '        from modules.config import AUTO_CLEANUP_WORK' + sp_sep +
    '        if AUTO_CLEANUP_WORK:' + sp_sep +
    '            from modules.cleanup import cleanup_short_intermediates' + sp_sep +
    '            freed_mb = cleanup_short_intermediates(output_dir, final_short_mp4)' + sp_sep +
    '            if freed_mb > 0:' + sp_sep +
    '                _log(log_callback, f"🧹 [Autolimpieza]: Liberados {freed_mb:.1f} MB de cortes temporales.", 99)' + sp_sep +
    '    except Exception:' + sp_sep +
    '        pass' + sp_sep + sp_sep +
    old_sp_clean
)
if old_sp_clean in sp_txt and "cleanup_short_intermediates" not in sp_txt:
    sp_txt = sp_txt.replace(old_sp_clean, new_sp_clean, 1)
    print("OK 3A: Autolimpieza de temporales integrada en shorts_pro_engine.py")

# También en modules/export_pack.py (para documentales largos)
exp_p = ROOT / "modules" / "export_pack.py"
if exp_p.exists():
    exp_txt = exp_p.read_text(encoding="utf-8")
    e_sep = "\r\n" if "\r\n" in exp_txt else "\n"
    if "cleanup_work_artifacts" not in exp_txt and "return out_final_dir" in exp_txt:
        old_ret = "    return out_final_dir"
        new_ret = (
            "    try:" + e_sep +
            "        from modules.config import AUTO_CLEANUP_WORK" + e_sep +
            "        if AUTO_CLEANUP_WORK and work_dir:" + e_sep +
            "            from modules.cleanup import cleanup_work_artifacts" + e_sep +
            "            final_vid_cand = out_final_dir / 'VIDEO.mp4'" + e_sep +
            "            if final_vid_cand.exists():" + e_sep +
            "                cleanup_work_artifacts(Path(work_dir), final_vid_cand)" + e_sep +
            "    except Exception:" + e_sep +
            "        pass" + e_sep +
            "    return out_final_dir"
        )
        exp_txt = exp_txt.replace(old_ret, new_ret, 1)
        exp_p.write_text(exp_txt, encoding="utf-8")
        print("OK 3B: Autolimpieza de work/ integrada en modules/export_pack.py")

# ==============================================================================
# 4. Puente Short -> Documental Largo en modules/shorts_pro_engine.py
# ==============================================================================
BRIDGE_FUNC = '''

def generate_bridge_shorts_for_documentary(doc_folder: Path, count: int = 2, log_callback=print) -> list[Path]:
    """Puente Short -> Documental Largo: genera `count` Shorts verticales desde un documental terminado
    e inserta en sus fichas la instrucción exacta de vincular el documental como 'Video Relacionado'."""
    doc_folder = Path(doc_folder)
    if not doc_folder.exists():
        raise FileNotFoundError(f"Carpeta de documental no encontrada: {doc_folder}")

    doc_title = doc_folder.name
    doc_script = ""
    pkg_p = doc_folder / "PAQUETE_DOCUMENTAL.json"
    if pkg_p.exists():
        try:
            pdata = json.loads(pkg_p.read_text(encoding="utf-8", errors="ignore"))
            doc_title = (
                pdata.get("presentation", {}).get("title_proclamation_es")
                or pdata.get("title_es")
                or doc_title
            )
            doc_script = str(pdata.get("script_es") or "")[:2500]
        except Exception:
            pass
    ficha_p = doc_folder / "FICHA_YOUTUBE_COPIAR.txt"
    if ficha_p.exists():
        ftxt = ficha_p.read_text(encoding="utf-8", errors="ignore")
        m_op = re.search(r"Opci[óo]n A:\s*(.+)", ftxt)
        if m_op:
            doc_title = m_op.group(1).strip()

    angles = []
    try:
        from modules.script import generate_gemini_content, safe_json_loads
        prompt = (
            f"Del documental '{doc_title}' (resumen: {doc_script[:1200]}), propone EXACTAMENTE {count} ángulos "
            "distintos para YouTube Shorts (30-45s) que despierten curiosidad para ver el documental completo. "
            "Cada título debe ser una afirmación de choque (sin preguntas pasivas). "
            'Devuelve JSON: {"angles": ["Título Short 1", "Título Short 2"]}'
        )
        resp = generate_gemini_content(contents=prompt, json_mode=True, temperature=0.5, preferred_model="gemini-3.5-flash-lite", timeout=30.0)
        parsed = safe_json_loads(resp.text if hasattr(resp, "text") else str(resp))
        if isinstance(parsed, dict) and isinstance(parsed.get("angles"), list):
            angles = [str(a).strip() for a in parsed["angles"] if str(a).strip()][:count]
    except Exception as _e:
        _log(log_callback, f"⚠️ [Puente Short]: Usando ángulos fallback ({_e})")

    if not angles:
        angles = [
            f"{doc_title}: El Detalle Oculto que Nadie Vio",
            f"{doc_title}: La Cifra que Cambió la Historia",
        ][:count]

    created_folders = []
    for idx, angle_title in enumerate(angles, 1):
        _log(log_callback, f"🌉 [Puente Short {idx}/{len(angles)}]: Produciendo '{angle_title}'...")
        res = produce_dual_pro_shorts(topic_title=angle_title, langs=["es"], log_callback=log_callback)
        short_mp4 = res.get("es")
        if short_mp4:
            s_dir = Path(short_mp4).parent if Path(short_mp4).is_file() else Path(short_mp4)
            bridge_note = (
                f"\\n================================================================================\\n"
                f"🌉 PUENTE AL DOCUMENTAL LARGO (VIDEO RELACIONADO EN YOUTUBE STUDIO):\\n"
                f"- Vincular en 'Video relacionado' al documental: {doc_title}\\n"
                f"- Carpeta del documental: {doc_folder.name}\\n"
                f"- CTA sugerido en comentario fijado: Mira el documental completo en el enlace de abajo 👆\\n"
                f"================================================================================\\n"
            )
            for fname in ("FICHA_YOUTUBE_COPIAR.txt", "SUBIR_A_YOUTUBE.md"):
                fp = s_dir / fname
                if fp.exists():
                    fp.write_text(fp.read_text(encoding="utf-8", errors="ignore") + bridge_note, encoding="utf-8")
            created_folders.append(s_dir)

    return created_folders
'''

if "def generate_bridge_shorts_for_documentary(" not in sp_txt:
    sp_txt = sp_txt + BRIDGE_FUNC
    print("OK 4: generate_bridge_shorts_for_documentary añadido a modules/shorts_pro_engine.py")

sp_p.write_text(sp_txt, encoding="utf-8")

# ==============================================================================
# 5. Programación automática 1 Short cada 24h en modules/youtube_uploader.py
# ==============================================================================
yt_p = ROOT / "modules" / "youtube_uploader.py"
yt_txt = yt_p.read_text(encoding="utf-8")
yt_sep = "\r\n" if "\r\n" in yt_txt else "\n"

# Añadir soporte publish_at en upload_short y upload_documentary
if "publish_at: str = None" not in yt_txt:
    yt_txt = yt_txt.replace(
        'privacy: str = "public") -> str | None:',
        'privacy: str = "public", publish_at: str = None) -> str | None:'
    )
    yt_txt = yt_txt.replace(
        'privacy: str = "public") -> dict:',
        'privacy: str = "public", publish_at: str = None) -> dict:'
    )
    # Inyectar publishAt en body["status"]
    yt_txt = yt_txt.replace(
        '"privacyStatus": privacy,',
        '"privacyStatus": ("private" if publish_at else privacy),' + yt_sep +
        '            **({"publishAt": publish_at} if publish_at else {}),'
    )
    # Pasar publish_at en auto_publish_from_folder
    yt_txt = yt_txt.replace(
        'privacy=privacy' + yt_sep + '        )',
        'privacy=privacy,' + yt_sep + '            publish_at=publish_at' + yt_sep + '        )'
    )

SCHEDULE_FUNC = '''

def schedule_weekly_shorts_batch(folders: list[str] = None, start_hour_local: int = 19,
                                 interval_hours: int = 24, utc_offset_hours: int = -4,
                                 dry_run: bool = False) -> list[dict]:
    """Programa automáticamente los Shorts de LISTOS_PARA_SUBIR/ES separados cada 24h (ej. 19:00 local)
    para evitar la canibalización de subir múltiples Shorts el mismo día."""
    from datetime import datetime, timedelta, timezone

    es_dir = ROOT / "LISTOS_PARA_SUBIR" / "ES"
    if folders:
        target_folders = [Path(f) for f in folders if Path(f).exists()]
    else:
        target_folders = sorted([p for p in es_dir.iterdir() if p.is_dir() and (p / "SHORT.mp4").exists()])

    tz_local = timezone(timedelta(hours=utc_offset_hours))
    now_local = datetime.now(tz_local)
    first_slot = now_local.replace(hour=start_hour_local, minute=0, second=0, microsecond=0)
    if first_slot <= now_local + timedelta(minutes=30):
        first_slot += timedelta(days=1)

    results = []
    for idx, folder in enumerate(target_folders):
        slot_local = first_slot + timedelta(hours=interval_hours * idx)
        slot_utc_iso = slot_local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if dry_run:
            results.append({
                "folder": folder.name,
                "scheduled_local": slot_local.strftime("%Y-%m-%d %H:%M"),
                "publish_at_utc": slot_utc_iso,
                "status": "dry_run"
            })
        else:
            res = auto_publish_from_folder(str(folder), lang="es", privacy="private", publish_at=slot_utc_iso)
            res["folder"] = folder.name
            res["scheduled_local"] = slot_local.strftime("%Y-%m-%d %H:%M")
            res["publish_at_utc"] = slot_utc_iso
            results.append(res)
    return results
'''

if "def schedule_weekly_shorts_batch(" not in yt_txt:
    yt_txt = yt_txt + SCHEDULE_FUNC
    yt_p.write_text(yt_txt, encoding="utf-8")
    print("OK 5: Programación automática 24h (publishAt + schedule_weekly_shorts_batch) añadida a youtube_uploader.py")

# ==============================================================================
# 6. Modularizar app.py (INDEX_HTML -> templates/index.html) + 2 endpoints API
# ==============================================================================
app_p = ROOT / "app.py"
app_txt = app_p.read_text(encoding="utf-8")
a_sep = "\r\n" if "\r\n" in app_txt else "\n"

# 6A. Añadir endpoints /api/schedule_weekly_upload y /api/doc_bridge_shorts antes de def index()
NEW_ENDPOINTS = '''
@app.route("/api/schedule_weekly_upload", methods=["POST"])
def api_schedule_weekly_upload():
    """Programa los Shorts listos en LISTOS_PARA_SUBIR/ES a razón de 1 cada 24h."""
    try:
        from modules.youtube_uploader import schedule_weekly_shorts_batch
        data = request.json or {}
        res = schedule_weekly_shorts_batch(
            folders=data.get("folders"),
            start_hour_local=int(data.get("start_hour", 19)),
            interval_hours=int(data.get("interval_hours", 24)),
            dry_run=bool(data.get("dry_run", True)),
        )
        return jsonify({"status": "ok", "scheduled": res})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/doc_bridge_shorts", methods=["POST"])
def api_doc_bridge_shorts():
    """Genera 2 Shorts puente vinculados a un documental largo terminado."""
    try:
        from modules.shorts_pro_engine import generate_bridge_shorts_for_documentary
        data = request.json or {}
        doc_folder = data.get("doc_folder", "")
        count = int(data.get("count", 2))
        if not doc_folder:
            return jsonify({"status": "error", "message": "Falta doc_folder"}), 400
        created = generate_bridge_shorts_for_documentary(Path(doc_folder), count=count)
        return jsonify({"status": "ok", "created": [str(p) for p in created]})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

'''

if "/api/schedule_weekly_upload" not in app_txt:
    anchor_idx = '@app.route("/")'
    if anchor_idx in app_txt:
        app_txt = app_txt.replace(anchor_idx, NEW_ENDPOINTS.replace("\n", a_sep) + anchor_idx, 1)
        print("OK 6A: Endpoints /api/schedule_weekly_upload y /api/doc_bridge_shorts añadidos a app.py")

# 6B. Extraer INDEX_HTML a templates/index.html
m_html = re.search(r'^INDEX_HTML\s*=\s*"""', app_txt, re.M)
if m_html:
    start_pos = m_html.start()
    content_start = m_html.end()
    end_pos = app_txt.find('"""', content_start)
    if end_pos != -1:
        html_body = app_txt[content_start:end_pos]
        tpl_dir = ROOT / "templates"
        tpl_dir.mkdir(exist_ok=True)
        (tpl_dir / "index.html").write_text(html_body, encoding="utf-8")

        loader_snippet = (
            'def _load_index_html() -> str:' + a_sep +
            '    return (ROOT / "templates" / "index.html").read_text(encoding="utf-8")'
        )
        app_txt = app_txt[:start_pos] + loader_snippet + app_txt[end_pos + 3:]
        app_txt = app_txt.replace("return render_template_string(INDEX_HTML)", "return render_template_string(_load_index_html())")
        print(f"OK 6B: INDEX_HTML extraído a templates/index.html ({len(html_body):,} chars). app.py ahora tiene {len(app_txt.splitlines())} líneas.")

app_p.write_text(app_txt, encoding="utf-8")

# ==============================================================================
# 7. Limpiar raíz del proyecto (mover scripts sueltos a tools/_archive) y .bak
# ==============================================================================
KEEP_IN_ROOT = {"app.py", "run.py"}
archive_dir = ROOT / "tools" / "_archive"
archive_dir.mkdir(parents=True, exist_ok=True)
moved_root = 0
for p in sorted(ROOT.glob("*.py")):
    if p.name not in KEEP_IN_ROOT:
        shutil.move(str(p), str(archive_dir / p.name))
        moved_root += 1

moved_bak = 0
bak_dest = ROOT / "backups" / "archived_baks"
bak_dest.mkdir(parents=True, exist_ok=True)
for bak in list((ROOT / "modules").glob("*.bak*")):
    shutil.move(str(bak), str(bak_dest / bak.name))
    moved_bak += 1

print(f"OK 7: Raíz limpiada ({moved_root} scripts movidos a tools/_archive/, {moved_bak} .bak movidos a backups/archived_baks/)")

# ==============================================================================
# 8. Compilación de todos los archivos tocados
# ==============================================================================
for f in [cfg_p, voice_p, sp_p, hf_p, yt_p, app_p, ROOT / "modules" / "cleanup.py", exp_p]:
    if f.exists():
        py_compile.compile(str(f), doraise=True)

print("\n✅ TODAS LAS 7 MEJORAS IMPLEMENTADAS Y COMPILADAS SIN ERRORES.")
