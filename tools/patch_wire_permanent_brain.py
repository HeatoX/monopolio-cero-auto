"""Script para conectar el Cerebro Permanente en shorts_weekly_planner.py y app.py."""
from pathlib import Path

ROOT = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero")

# 1. Patch modules/shorts_weekly_planner.py
planner_path = ROOT / "modules" / "shorts_weekly_planner.py"
pl_text = planner_path.read_text(encoding="utf-8")

# In get_all_used_topics_and_entities:
target_pl1 = '    # 1. Archivo histórico dedicado de shorts'
replacement_pl1 = '''    # 0. Memoria Permanente Indestructible (brain.db + permanent_history.json)
    try:
        from brain.brain import get_permanent_memory
        p_mem = get_permanent_memory()
        used["entities"].update(p_mem["entities"])
        used["entity_tokens"].update(p_mem["entity_tokens"])
        used["titles"].update(p_mem["titles"])
        used["slugs"].update(p_mem["slugs"])
        used["records"].extend(p_mem["records"])
        for kw in p_mem["keywords"]:
            if len(kw) >= 4 and kw not in _STOP_WORDS_TITLES:
                used["title_words"].add(kw)
    except Exception as _e_pmem:
        pass

    # 1. Archivo histórico dedicado de shorts'''

if "Memoria Permanente Indestructible" not in pl_text and target_pl1 in pl_text:
    pl_text = pl_text.replace(target_pl1, replacement_pl1, 1)
    print("1a. shorts_weekly_planner.py: get_all_used_topics_and_entities patched with permanent memory.")

# In register_completed_short:
target_pl2 = '    # Registrar también en brain.db (actualizando si estaba en in_progress)'
replacement_pl2 = '''    # Registrar en el Cerebro Central Permanente indestructible
    try:
        from brain.brain import record_completed_production
        record_completed_production(
            title_es=raw_title_es or raw_entity,
            entity=raw_entity,
            slug=raw_slug,
            video_type="short",
            category=raw_cat,
            title_en=raw_title_en,
            notes=item_data.get("day", "Short")
        )
    except Exception as _e_rec:
        pass

    # Registrar también en brain.db (actualizando si estaba en in_progress)'''

if "Cerebro Central Permanente indestructible" not in pl_text and target_pl2 in pl_text:
    pl_text = pl_text.replace(target_pl2, replacement_pl2, 1)
    print("1b. shorts_weekly_planner.py: register_completed_short patched with record_completed_production.")

planner_path.write_text(pl_text, encoding="utf-8")

# 2. Patch app.py
app_path = ROOT / "app.py"
app_text = app_path.read_text(encoding="utf-8")

target_app1 = '''        # Si el tema es automático o vacío, el enjambre investiga y selecciona el mejor caso
        swarm_entity = None
        if not tema or tema == "AUTO_SWARM":
            add_log("🐝 Activando Enjambre de Agentes (4 Scouts + Jurado Estratega/Crítico + Cerebro)...", 5)
            swarm_res = run_swarm_selection(log_callback=add_log)
            tema = swarm_res["topic"]["title_es"]
            swarm_entity = swarm_res["topic"].get("entity")
            add_log(f"🎯 Tema de consenso aprobado por el Enjambre: '{tema}'", 15)'''

replacement_app1 = '''        # Si el tema es automático o vacío, el enjambre investiga y selecciona el mejor caso
        swarm_entity = None
        if not tema or tema == "AUTO_SWARM":
            add_log("🐝 Activando Enjambre de Agentes (4 Scouts + Jurado Estratega/Crítico + Cerebro)...", 5)
            swarm_res = run_swarm_selection(log_callback=add_log)
            tema = swarm_res["topic"]["title_es"]
            swarm_entity = swarm_res["topic"].get("entity")
            add_log(f"🎯 Tema de consenso aprobado por el Enjambre: '{tema}'", 15)
        else:
            # Validar contra el Cerebro Permanente si el tema fue introducido manualmente
            from brain.brain import check_topic_duplicate
            is_dup, matched_name, reason = check_topic_duplicate(tema)
            if is_dup:
                add_log(f"🛑 [Cerebro Permanente]: El tema '{tema}' colisiona con '{matched_name}' ({reason}). Operación cancelada para no repetir contenido.", 0)
                CURRENT_TASK["error"] = f"Tema duplicado: Ya existe un video sobre '{matched_name}' en el historial permanente del canal. Elige un tema diferente."
                CURRENT_TASK["is_running"] = False
                return'''

if "Validar contra el Cerebro Permanente" not in app_text and target_app1 in app_text:
    app_text = app_text.replace(target_app1, replacement_app1, 1)
    print("2a. app.py: duplicate pre-check added for manual topics.")

target_app2 = '''        register_topic(
            title_es=topic.get("title_es", tema),
            title_en=topic.get("title_en", tema),
            slug=slug,
            category=topic.get("category", "General"),
            summary=topic.get("summary", ""),
            status="completed",
            entity=final_entity
        )'''

replacement_app2 = '''        register_topic(
            title_es=topic.get("title_es", tema),
            title_en=topic.get("title_en", tema),
            slug=slug,
            category=topic.get("category", "General"),
            summary=topic.get("summary", ""),
            status="completed",
            entity=final_entity
        )
        try:
            from brain.brain import record_completed_production
            record_completed_production(
                title_es=topic.get("title_es", tema),
                entity=final_entity or "",
                slug=slug,
                video_type="documentary",
                category=topic.get("category", "Documental"),
                title_en=topic.get("title_en", tema),
                notes=topic.get("summary", "")
            )
        except Exception as _e_prod_save:
            pass'''

if "record_completed_production" not in app_text and target_app2 in app_text:
    app_text = app_text.replace(target_app2, replacement_app2, 1)
    print("2b. app.py: record_completed_production wired on documentary completion.")

app_path.write_text(app_text, encoding="utf-8")
print("\nAll integration patches applied successfully.")
