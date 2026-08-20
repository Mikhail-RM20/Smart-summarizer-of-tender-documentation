import pytest
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from database.models import InformationOriginalFile, ReadyInformation, Fines

pytestmark = pytest.mark.asyncio


class TestDatabaseModels:
    async def test_create_original_file(self, async_session):
        file = InformationOriginalFile(
            filename="test.pdf", filepath="/tmp/test.pdf"
        )
        async_session.add(file)
        await async_session.commit()

        result = await async_session.execute(select(InformationOriginalFile))
        files = result.scalars().all()
        assert len(files) == 1
        assert files[0].filename == "test.pdf"

    async def test_ready_information_with_fines(self, async_session):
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
                description="Пени за просрочку",
                amount="1/300 ставки ЦБ",
                condition="При нарушении сроков",
            ),
            Fines(
                fine_type="fine",
                description="Штраф за брак",
                amount="5%",
                condition="При выявлении дефектов",
            ),
        ]
        async_session.add(ready)
        await async_session.commit()

        stmt = select(ReadyInformation).options(
            selectinload(ReadyInformation.list_of_fines)
        )
        result = await async_session.execute(stmt)
        info = result.scalar_one()

        assert info.summ_contract == "5 000 000 ₽"
        assert len(info.list_of_fines) == 2
        assert info.list_of_fines[0].fine_type == "penalty"
        assert info.list_of_fines[1].amount == "5%"