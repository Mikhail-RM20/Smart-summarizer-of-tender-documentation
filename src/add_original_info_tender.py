import logging.config
import shutil
from pathlib import Path
from typing import Any

from core import dict_config
from database import InformationOriginalFile

files_path = Path(__file__).resolve().parent.parent / "files_tenders"

logging.config.dictConfig(dict_config)

main_log = logging.getLogger("main")
main_log.setLevel(logging.DEBUG)

async def add_info_tender(db, information_file) -> Any:
    """
       Сохраняет загруженный PDF на диск и добавляет метаданные в БД.

       Файл записывается в директорию files_tenders/, а имя и путь
       сохраняются в таблицу information_original_file.

       Args:
           db: Асинхронная сессия SQLAlchemy.
           information_file: Объект UploadFile из FastAPI.

       Returns:
           InformationOriginalFile: ORM-объект созданной записи.
           False: При ошибке сохранения (транзакция откатывается).
       """
    main_log.debug("Функция <add_info_tender> начала свою работу.")
    try:
        filename = information_file.filename
        file_path = files_path / filename
        main_log.debug(f"Сохранение файла на диск: {filename} -> {file_path}")

        with open(file_path, "wb") as buff:
            shutil.copyfileobj(information_file.file, buff)
        main_log.debug(f"Файл успешно записан на диск: {file_path}")

        db_record_file = InformationOriginalFile(
            filename=filename,
            filepath=str(file_path),
        )
        db.add(db_record_file)
        main_log.debug("Добавлена запись InformationOriginalFile в сессию БД.")
        await db.commit()
        await db.refresh(db_record_file)
        main_log.debug(f"Создана запись InformationOriginalFile с id={db_record_file.id}.")
        main_log.debug("Данные успешно добавлены в функции <add_info_tender>.")
        return db_record_file

    except Exception as e:
        main_log.error(f"Ошибка добавления данных в функции <add_info_tender>: {e}")
        await db.rollback()
        return False
