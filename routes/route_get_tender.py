import logging.config

from core import dict_config
from database import get_db
from fastapi import APIRouter, File, UploadFile
from fastapi.params import Depends
from schemas import TenderOut
from sqlalchemy.ext.asyncio import AsyncSession
from src import (
    add_info_tender,
    get_information_on_tender,
    information_on_tender,
)
from starlette.exceptions import HTTPException

logging.config.dictConfig(dict_config)

main_log = logging.getLogger("main")
main_log.setLevel(logging.DEBUG)

router = APIRouter()


@router.post("/add/tenders", response_model=TenderOut)
async def get_tenders(
    file: UploadFile = File(
        ..., description="Файл формата .pdf с информацией о закупке"
    ),
    db: AsyncSession = Depends(get_db),
):
    """
        Эндпоинт загрузки и обработки тендерной документации.

        Принимает PDF-файл, сохраняет на диск и в БД, отправляет в Claude (ClaudeHub)
        для извлечения структурированных данных: суммы контракта, сроков,
        требований к исполнителю и списка штрафов.

        Args:
            file: PDF-документ закупки (multipart/form-data).
            db: Асинхронная сессия SQLAlchemy.

        Returns:
            TenderOut: result + description + data (JSON с результатом AI).

        Raises:
            HTTPException: 500 при внутренней ошибке сервера.
        """
    main_log.info("Эндпоинт <POST: /add/tenders> получил данные на вход.")
    main_log.debug(f"Получен файл: name={file.filename}, content_type={file.content_type}")
    main_log.debug("Началась проверка расширения файла.")
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        main_log.error("Расширение файла не соответствует ожидаемому формату .pdf")
        return TenderOut(
            result=False,
            description="Расширение файла не соответствует ожидаемому формату .pdf",
        )
    main_log.debug("Расширение файла .pdf подтверждено.")

    try:
        main_log.error("Вызов функции <add_info_tender>")
        result = await add_info_tender(db=db, information_file=file)
        main_log.debug(f"Результат add_info_tender: {result is not False}")
        if result:
            main_log.error("Вызов функции <get_information_on_tender>")
            request_ai = await get_information_on_tender(
                result.filepath, result.id, db
            )
            main_log.debug(f"Результат get_information_on_tender: id={request_ai}")
            if request_ai:
                main_log.error("Вызов функции <information_on_tender>")
                request_ai_return = await information_on_tender(db, request_ai)
                main_log.debug(f"Результат information_on_tender: {request_ai_return is not False}")
                if request_ai_return:
                    main_log.info("Эндпоинт успешно обработал запрос и вернул результат.")
                    return TenderOut(
                        result=True,
                        description="Успешное получение информации",
                        data=request_ai_return,
                    )
                else:
                    main_log.warning("information_on_tender вернул False.")
                    return TenderOut(
                        result=False, description="Ошибка получения данных."
                    )
            main_log.error("Произошла ошибка добавления файла.")
            return TenderOut(
                result=True,
                description="Файл с информацией о закупке не добавлен.",
            )
        else:
            main_log.error("add_info_tender вернул False.")
            return TenderOut(
                result=False,
                description="Ошибка добавления информации о тендере.",
            )

    except Exception as e:
        main_log.error(f"Критическая ошибка в эндпоинте: {e}")
        raise HTTPException(
            status_code=500, detail=f"Ошибка сервера: {str(e)}"
        )
