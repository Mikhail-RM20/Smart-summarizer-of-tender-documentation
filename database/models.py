from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class InformationOriginalFile(Base):
    __tablename__ = "information_original_file"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filename: Mapped[str] = mapped_column(String, nullable=False)
    filepath: Mapped[str] = mapped_column(String, nullable=False)

    ready_info: Mapped["ReadyInformation"] = relationship(
        back_populates="original_file", uselist=False
    )


class ReadyInformation(Base):
    __tablename__ = "reading_information"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    original_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("information_original_file.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    summ_contract: Mapped[str] = mapped_column(String, nullable=False)
    period_of_execution: Mapped[str] = mapped_column(String, nullable=False)
    key_requirements: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    original_file: Mapped["InformationOriginalFile"] = relationship(
        back_populates="ready_info"
    )
    list_of_fines: Mapped[list["Fines"]] = relationship(
        back_populates="reading_information", cascade="all, delete-orphan"
    )


class Fines(Base):
    __tablename__ = "fines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tender_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reading_information.id", ondelete="CASCADE"),
        nullable=False,
    )
    fine_type: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[str | None] = mapped_column(String(255), nullable=True)
    condition: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    reading_information: Mapped["ReadyInformation"] = relationship(
        back_populates="list_of_fines"
    )
