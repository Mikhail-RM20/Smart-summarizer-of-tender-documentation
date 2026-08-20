import logging.config
from typing import Any

from core import dict_config
from database import ReadyInformation
from sqlalchemy import select
from sqlalchemy.orm import selectinload

logging.config.dictConfig(dict_config)

main_log = logging.getLogger("main")
main_log.setLevel(logging.DEBUG)

async def information_on_tender(db, ready_id) -> Any:
    """
       Достаёт из БД готовый результат обработки нейронки по ID.

       Формирует JSON с полями: сумма контракта, сроки, требования,
       список штрафов. Используется для отдачи клиенту после AI-анализа.

       Args:
           db: Асинхронная сессия SQLAlchemy.
           ready_id: ID записи в reading_information.

       Returns:
           dict: Структурированный JSON с результатом.
           False: Если запись не найдена или ошибка БД.
       """
    main_log.debug("Функция <information_on_tender> начала свою работу.")
    main_log.debug(f"Запрос к БД для ready_id={ready_id}")
    try:
        stmt = (
            select(ReadyInformation)
            .where(ReadyInformation.id == ready_id)
            .options(selectinload(ReadyInformation.list_of_fines))
        )
        result = await db.execute(stmt)
        ready = result.scalar_one_or_none()

        if not ready:
            main_log.error(f"Запись ReadyInformation с id={ready_id} не найдена.")
            return False

        main_log.debug(
            f"Запись найдена: id={ready.id}, original_id={ready.original_id}, "
            f"создана={ready.created_at}"
        )
        main_log.debug(f"Количество штрафов в записи: {len(ready.list_of_fines)}")

        response_data = {
            "id": ready.id,
            "original_id": ready.original_id,
            "contract_amount": ready.summ_contract,
            "deadline": ready.period_of_execution,
            "requirements": ready.key_requirements,
            "created_at": ready.created_at.isoformat()
            if ready.created_at
            else None,
            "fines": [
                {
                    "id": fine.id,
                    "type": fine.fine_type,
                    "description": fine.description,
                    "amount": fine.amount,
                    "condition": fine.condition,
                }
                for fine in ready.list_of_fines
            ],
        }
        main_log.debug("JSON-ответ сформирован.")
        main_log.debug("Функция <information_on_tender> завершила свою работу.")
        return response_data

    except Exception as e:
        main_log.error(f"Ошибка в функции information_on_tender: {e}")
        await db.rollback()
        return False
