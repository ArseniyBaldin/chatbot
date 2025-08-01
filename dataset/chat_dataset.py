import json

# Названия файлов
INPUT_FILE = 'dialogues_grouped.jsonl'
OUTPUT_FILE = 'chat_dataset.jsonl'

# Кто ассистент, кто пользователь
ASSISTANT_NAME = 'Арс'

# Чтение исходных данных
dialogues = []
with open(INPUT_FILE, 'r', encoding='utf-8') as f:
    for line in f:
        dialogues.append(json.loads(line))

# Преобразование в формат user/assistant
output_dialogues = []

for session in dialogues:
    messages = []
    for group in session["message_groups"]:
        role = "assistant" if group["author"] == ASSISTANT_NAME else "user"
        messages.append({
            "role": role,
            "content": group["text"]
        })
    if messages:
        output_dialogues.append({"messages": messages})

# Сохранение в файл
with open(OUTPUT_FILE, 'w', encoding='utf-8') as fout:
    for dialogue in output_dialogues:
        fout.write(json.dumps(dialogue, ensure_ascii=False) + '\n')
