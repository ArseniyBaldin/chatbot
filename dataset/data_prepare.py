import json
import re
from datetime import datetime, timedelta
from pathlib import Path

# === НАСТРОЙКИ ===
DATA_PATH = Path("DataExport/result.json")
OUTPUT_RAW_PATH = Path("dialogues_raw.jsonl")
OUTPUT_GROUPED_PATH = Path("dialogues_grouped.jsonl")

TARGET_CHAT_NAME = "Катет"  # ← Сюда вводишь нужное имя чата
GROUP_SESSION_GAP_SECONDS = 3600  # Порог сессии: 1 час
GROUP_SAME_AUTHOR_GAP_SECONDS = 30  # Порог группировки одного автора: 30 сек

# === УТИЛИТЫ ===
def remove_emojis(text: str) -> str:
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F" "\U0001F300-\U0001F5FF"
        "\U0001F680-\U0001F6FF" "\U0001F1E0-\U0001F1FF"
        "\U00002700-\U000027BF" "\U0001F900-\U0001F9FF"
        "\U00002600-\U000026FF" "\U00002500-\U00002BEF"
        "\U0001FA70-\U0001FAFF"
        "]+", flags=re.UNICODE
    )
    return emoji_pattern.sub(r'', text)


def load_telegram_data(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def find_chat(data: dict, chat_name: str) -> dict:
    for chat in data.get("chats", {}).get("list", []):
        if chat.get("name") == chat_name:
            return chat
    raise ValueError(f"Чат с именем '{chat_name}' не найден.")


def filter_messages(messages: list) -> list:
    filtered = []
    excluded_keys = {
        'forwarded_from', 'file', 'photo', 'actor', 'reply_to_message_id',
        'edited', 'contact_information', 'location_information'
    }
    for msg in messages:
        if isinstance(msg.get("text"), str) and not excluded_keys & msg.keys():
            filtered.append({
                "author": msg["from"],
                "text": remove_emojis(msg["text"]),
                "timestamp": msg["date"],
                "datetime": datetime.fromisoformat(msg["date"])
            })
    return filtered


def group_sessions(messages: list, session_gap: int) -> list:
    sessions = []
    current = []
    prev_time = None
    for msg in messages:
        if prev_time is None or (msg["datetime"] - prev_time).total_seconds() > session_gap:
            if current:
                sessions.append(current)
            current = [msg]
        else:
            current.append(msg)
        prev_time = msg["datetime"]
    if current:
        sessions.append(current)
    return sessions


def group_by_author(messages: list, author_gap: int) -> list:
    grouped = []
    group = [messages[0]]
    for prev, curr in zip(messages, messages[1:]):
        gap = (curr["datetime"] - prev["datetime"]).total_seconds()
        if curr["author"] == prev["author"] and gap <= author_gap:
            group.append(curr)
        else:
            grouped.append(group)
            group = [curr]
    grouped.append(group)
    return grouped


def export_dialogues(sessions: list, raw_path: Path, grouped_path: Path):
    with open(raw_path, "w", encoding="utf-8") as fout_raw, open(grouped_path, "w", encoding="utf-8") as fout_grouped:
        for session_id, session in enumerate(sessions):
            # --- RAW ---
            raw_entry = {
                "session_id": session_id + 1,
                "start_time": session[0]["timestamp"],
                "messages": [
                    {
                        "author": msg["author"],
                        "timestamp": msg["timestamp"],
                        "text": msg["text"]
                    } for msg in session
                ]
            }
            fout_raw.write(json.dumps(raw_entry, ensure_ascii=False) + '\n')

            # --- GROUPED ---
            grouped = group_by_author(session, GROUP_SAME_AUTHOR_GAP_SECONDS)
            group_entry = {
                "session_id": session_id + 1,
                "start_time": session[0]["timestamp"],
                "message_groups": [
                    {
                        "author": group[0]["author"],
                        "start": group[0]["timestamp"],
                        "end": group[-1]["timestamp"],
                        "text": " <GROUP> ".join(m["text"] for m in group)
                    }
                    for group in grouped
                ]
            }
            fout_grouped.write(json.dumps(group_entry, ensure_ascii=False) + '\n')


# === ОСНОВНОЙ ВЫЗОВ ===
if __name__ == "__main__":
    data = load_telegram_data(DATA_PATH)
    chat = find_chat(data, TARGET_CHAT_NAME)
    messages = filter_messages(chat["messages"])
    sessions = group_sessions(messages, GROUP_SESSION_GAP_SECONDS)
    export_dialogues(sessions, OUTPUT_RAW_PATH, OUTPUT_GROUPED_PATH)
    print(f"Сохранено {len(sessions)} сессий в:\n- {OUTPUT_RAW_PATH}\n- {OUTPUT_GROUPED_PATH}")
