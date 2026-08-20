import base64
import json
import logging.config
import os

from anthropic import AsyncAnthropic
from core import dict_config
from database import Fines, ReadyInformation

logging.config.dictConfig(dict_config)

main_log = logging.getLogger("main")
main_log.setLevel(logging.DEBUG)
async def get_information_on_tender(file_path, id_tender, db):
    """
        Отправляет PDF в Claude (ClaudeHub) и сохраняет результат в БД.

        Кодирует PDF в base64, формирует промпт для извлечения данных
        (сумма, сроки, требования, штрафы), парсит JSON-ответ AI
        и записывает результат в ReadyInformation + Fines.

        Args:
            file_path: Абсолютный путь к PDF на диске.
            id_tender: ID оригинального файла (information_original_file.id).
            db: Асинхронная сессия SQLAlchemy.

        Returns:
            int: ID созданной записи в reading_information.
            None: Если AI не вернул результат.

        Raises:
            ValueError: Если отсутствует API-ключ, PDF не читается,
                        AI вернул невалидный JSON или ошибка БД.
        """
    main_log.debug("Функция <get_information_on_tender> начала свою работу.")
    api_key_anthropic = os.getenv("API_KEY_ANTHROPIC")
    if not api_key_anthropic:
        main_log.error("Ошибка. Отсутствует ключ API_KEY_ANTHROPIC.")
        raise ValueError("Ошибка. Отсутствует ключ API_KEY_ANTHROPIC.")

    # --- 1. Читаем PDF и кодируем в base64 ---
    main_log.debug(f"Начинается чтение PDF-файла: {file_path}")
    try:
        with open(file_path, "rb") as f:
            pdf_base64 = base64.b64encode(f.read()).decode("utf-8")
        main_log.debug(f"PDF успешно прочитан. Размер base64: {len(pdf_base64)} символов.")
    except Exception as e:
        main_log.error(f"Не удалось прочитать PDF: {e}")
        raise ValueError(f"Не удалось прочитать PDF: {e}")

    # --- 2. Клиент ClaudeHub ---
    client = AsyncAnthropic(
        api_key=api_key_anthropic, base_url="https://api.claudehub.fun"
    )
    main_log.debug("Клиент AsyncAnthropic для ClaudeHub создан.")

    system_msg = (
        "Ты — аналитик государственных закупок. "
        "Проанализируй PDF-документ и извлеки строго следующие данные:\n"
        "- сумму контракта (НМЦК или итоговая цена)\n"
        "- сроки выполнения работ/поставки\n"
        "- ключевые требования к исполнителю\n"
        "- список штрафов и пени\n\n"
        "Верни СТРОГО JSON без markdown:\n"
        "{\n"
        '  "contract_amount": "...",\n'
        '  "deadline": "...",\n'
        '  "requirements": "...",\n'
        '  "fines": [\n'
        '    {"type": "penalty", "description": "...", "amount": "...", "condition": "..."}\n'
        "  ]\n"
        "}\n"
        "Если данных нет — пустая строка или []. Отвечай ТОЛЬКО JSON."
    )

    # --- 3. Запрос к AI ---
    main_log.debug("Отправка запроса к AI (Claude)...")
    try:
        response = await client.messages.create(
            model="claude-opus-4.8",
            max_tokens=4096,
            system=system_msg,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "document",
                            "source": {
                                "type": "base64",
                                "media_type": "application/pdf",
                                "data": pdf_base64,
                            },
                        },
                        {
                            "type": "text",
                            "text": "Извлеки данные из документа по форме выше.",
                        },
                    ],
                }
            ],
        )

        raw = response.content[0].text
        main_log.debug(f"Получен сырой ответ от AI. Длина: {len(raw)} символов.")

        # Чистим markdown если Claude обернул в ```json
        if "```json" in raw:
            raw = raw.split("```json")[1].split("```")[0].strip()
            main_log.debug("Обнаружена обёртка ```json...```, очищена.")
        elif "```" in raw:
            raw = raw.split("```")[1].split("```")[0].strip()
            main_log.debug("Обнаружена обёртка ```...```, очищена.")

        main_log.debug("Попытка распарсить JSON-ответ от AI...")
        data = json.loads(raw)
        main_log.debug("JSON от AI успешно распарсен.")
        main_log.debug(
            f"Извлечённые данные: сумма='{data.get('contract_amount')}', "
            f"сроки='{data.get('deadline')}', "
            f"количество штрафов={len(data.get('fines', []))}"
        )

    except json.JSONDecodeError:
        main_log.error(f"AI вернул невалидный JSON. Сырой ответ: {raw[:500]}")
        raise ValueError(
            f"AI вернул невалидный JSON. Сырой ответ: {raw[:500]}"
        )
    except Exception as e:
        main_log.error(f"Ошибка запроса к AI: {e}")
        raise ValueError(f"Ошибка запроса к AI: {e}")

    # --- 4. Сохраняем в БД ---
    main_log.debug("Начинается сохранение результата в БД...")
    try:
        ready = ReadyInformation(
            original_id=id_tender,
            summ_contract=data.get("contract_amount", ""),
            period_of_execution=data.get("deadline", ""),
            key_requirements=data.get("requirements", ""),
        )

        for fine in data.get("fines", []):
            ready.list_of_fines.append(
                Fines(
                    fine_type=fine.get("type", "unknown"),
                    description=fine.get("description", ""),
                    amount=fine.get("amount"),
                    condition=fine.get("condition"),
                )
            )
        main_log.debug(f"Подготовлено объектов Fines: {len(ready.list_of_fines)}")

        db.add(ready)
        await db.commit()
        await db.refresh(ready)
        main_log.debug(f"Создана запись ReadyInformation с id={ready.id}.")
        main_log.debug("Функция <get_information_on_tender> успешно завершила работу.")
        return ready.id

    except Exception as e:
        main_log.error(f"Ошибка сохранения в БД: {e}")
        await db.rollback()
        raise ValueError(f"Ошибка сохранения в БД: {e}")
