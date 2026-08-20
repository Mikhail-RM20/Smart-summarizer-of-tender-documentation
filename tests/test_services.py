import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import io
import pytest
from unittest.mock import MagicMock
from fastapi import UploadFile

from src.add_original_info_tender import add_info_tender
from src.tender_return_info import information_on_tender
from database.models import InformationOriginalFile, ReadyInformation, Fines

pytestmark = pytest.mark.asyncio


class TestAddInfoTender:
    async def test_success(self, async_session, tmp_path, monkeypatch):
        monkeypatch.setattr(
            "src.add_original_info_tender.files_path", tmp_path
        )

        upload_file = UploadFile(
            filename="test.pdf", file=io.BytesIO(b"%PDF-1.4 fake content")
        )

        result = await add_info_tender(async_session, upload_file)

        assert result is not False
        assert isinstance(result, InformationOriginalFile)
        assert result.filename == "test.pdf"
        assert (tmp_path / "test.pdf").exists()

    async def test_rollback_on_error(self, async_session, tmp_path, monkeypatch):
        monkeypatch.setattr(
            "src.add_original_info_tender.files_path", tmp_path
        )

        bad_file = MagicMock()
        bad_file.filename = None

        result = await add_info_tender(async_session, bad_file)
        assert result is False


class TestInformationOnTender:
    async def test_success(self, async_session):
        file = InformationOriginalFile(
            filename="test.pdf", filepath="/tmp/test.pdf"
        )
        async_session.add(file)
        await async_session.commit()
        await async_session.refresh(file)

        ready = ReadyInformation(
            original_id=file.id,
            summ_contract="5 000 000 ₽",
            period_of_execution="45 дней",
            key_requirements="ISO 9001",
        )
        ready.list_of_fines = [
            Fines(
                fine_type="penalty",
                description="Пени",
                amount="1/300",
                condition="Просрочка",
            )
        ]
        async_session.add(ready)
        await async_session.commit()
        await async_session.refresh(ready)

        result = await information_on_tender(async_session, ready.id)

        assert result is not False
        assert result["contract_amount"] == "5 000 000 ₽"
        assert result["deadline"] == "45 дней"
        assert len(result["fines"]) == 1
        assert result["fines"][0]["type"] == "penalty"

    async def test_not_found(self, async_session):
        result = await information_on_tender(async_session, 99999)
        assert result is False