from pathlib import Path

app_path = Path(r"C:\Users\PABLO\Desktop\Monopolio Cero\app.py")
lines = app_path.read_text(encoding="utf-8").splitlines(keepends=True)

new_lines = []
for idx, line in enumerate(lines):
    new_lines.append(line)
    if 'add_log(f"🎯 Tema de consenso aprobado por el Enjambre:' in line:
        indent = " " * 8
        check_code = (
            f"\n{indent}else:\n"
            f"{indent}    # Validar contra el Cerebro Permanente si el tema fue manual\n"
            f"{indent}    from brain.brain import check_topic_duplicate\n"
            f"{indent}    is_dup, matched_name, reason = check_topic_duplicate(tema)\n"
            f"{indent}    if is_dup:\n"
            f"{indent}        add_log(f\"🛑 [Cerebro Permanente]: El tema '{{tema}}' colisiona con '{{matched_name}}' ({{reason}}). Operación detenida.\", 0)\n"
            f"{indent}        CURRENT_TASK['error'] = f\"Tema duplicado: Ya existe un video sobre '{{matched_name}}' en el historial permanente del canal.\"\n"
            f"{indent}        CURRENT_TASK['is_running'] = False\n"
            f"{indent}        return\n\n"
        )
        new_lines.append(check_code)

app_path.write_text("".join(new_lines), encoding="utf-8")
print("app.py successfully patched with manual duplicate prevention.")
