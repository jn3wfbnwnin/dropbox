from flask import Flask, request
import dropbox
import os

app = Flask(__name__)

TOKEN_A = os.environ["TOKEN_A"]   # токен аккаунта-источника
TOKEN_B = os.environ["TOKEN_B"]   # токен аккаунта-приёмника
WATCH_FOLDER = ""                 # корень дропбокса, для теста

@app.route("/webhook", methods=["GET", "POST"])
def webhook():
    if request.method == "GET":
        # верификация вебхука
        return request.args.get("challenge", "")
    
    # POST — реальное событие
    process_changes()
    return "", 200

def process_changes():
    dbx_a = dropbox.Dropbox(TOKEN_A)
    dbx_b = dropbox.Dropbox(TOKEN_B)
    
    # получаем последние изменения
    try:
        result = dbx_a.files_list_folder(WATCH_FOLDER, limit=10)
    except Exception as e:
        print(f"Ошибка при листинге: {e}")
        return
    
    for entry in result.entries:
        if isinstance(entry, dropbox.files.FileMetadata):
            try:
                # 1. Запросить copy_reference у аккаунта A
                ref = dbx_a.files_copy_reference_get(entry.path_lower)
                
                # 2. Сохранить файл в аккаунте B под тем же путём
                dbx_b.files_copy_reference_save(
                    ref.copy_reference,
                    entry.path_lower
                )
                print(f"Скопировано: {entry.name}")
            except dropbox.exceptions.ApiError as e:
                if "conflict" in str(e):
                    print(f"Файл уже существует: {entry.name}")
                else:
                    print(f"Ошибка копирования {entry.name}: {e}")