import io
import pytest
from unittest.mock import patch, AsyncMock

pytestmark = pytest.mark.asyncio


class TestRoutes:
    async def test_wrong_extension(self, client):
        response = await client.post(
            "/add/tenders",
            files={"file": ("test.txt", io.BytesIO(b"not pdf"), "text/plain")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["result"] is False
        assert "pdf" in data["description"].lower()

    async def test_success(self, client):
        # Мокаем add_info_tender — возвращаем фейковый объект
        fake_record = AsyncMock()
        fake_record.filepath = "/tmp/test.pdf"
        fake_record.id = 1

        with patch(
            "routes.route_get_tender.add_info_tender",
            new=AsyncMock(return_value=fake_record),
        ):
            with patch(
                "routes.route_get_tender.get_information_on_tender",
                new=AsyncMock(return_value=1),
            ) as mock_ai:
                with patch(
                    "routes.route_get_tender.information_on_tender",
                    new=AsyncMock(
                        return_value={
                            "contract_amount": "5 000 000 ₽",
                            "deadline": "45 дней",
                            "requirements": "ISO 9001",
                            "fines": [],
                        }
                    ),
                ) as mock_info:

                    response = await client.post(
                        "/add/tenders",
                        files={
                            "file": (
                                "test.pdf",
                                io.BytesIO(b"%PDF-1.4 test"),
                                "application/pdf",
                            )
                        },
                    )

                    assert response.status_code == 200
                    data = response.json()
                    assert data["result"] is True
                    assert data["data"]["contract_amount"] == "5 000 000 ₽"
                    mock_ai.assert_called_once()
                    mock_info.assert_called_once()

    async def test_ai_error(self, client):
        fake_record = AsyncMock()
        fake_record.filepath = "/tmp/test.pdf"
        fake_record.id = 1

        with patch(
            "routes.route_get_tender.add_info_tender",
            new=AsyncMock(return_value=fake_record),
        ):
            with patch(
                "routes.route_get_tender.get_information_on_tender",
                new=AsyncMock(return_value=None),
            ):
                response = await client.post(
                    "/add/tenders",
                    files={
                        "file": (
                            "test.pdf",
                            io.BytesIO(b"%PDF-1.4 test"),
                            "application/pdf",
                        )
                    },
                )

                assert response.status_code == 200
                data = response.json()
                assert data["result"] is True
                assert "успешно добавлен" in data["description"]