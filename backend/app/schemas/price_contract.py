from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

ContractStatus = Literal["초안", "확정"]
Price = Annotated[int, Field(strict=True, gt=0, le=2_147_483_647)]
ItemCode = Annotated[str, StringConstraints(min_length=1, max_length=6)]
KindCode = Annotated[str, StringConstraints(min_length=1, max_length=2)]


class ContractItem(BaseModel):
    item_code: str
    kind_code: str
    item_name: str
    kind_name: str
    category: str
    unit_price: int


class UserContract(BaseModel):
    contract_id: str | None
    start_date: date | None
    end_date: date | None
    items: list[ContractItem]


class ContractHeader(BaseModel):
    contract_id: str
    client_id: str
    client_name: str
    start_date: date
    end_date: date
    status: ContractStatus
    confirmed_by: str | None
    confirmed_at: datetime | None


class ContractLine(BaseModel):
    item_code: str
    kind_code: str
    item_name: str
    kind_name: str
    valid_from: date
    recent_price: int
    pred_price: int | None
    buffer_rate: float
    base_cost: int
    suggested_price: int
    unit_price: int
    volatile: int
    is_active: int
    reason: str | None
    changed_by: str | None
    current: bool


class ContractDetail(ContractHeader):
    margin: float
    lines: list[ContractLine]


class ContractChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_code: ItemCode
    kind_code: KindCode
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    unit_price: Price | None = None
    is_active: Annotated[int, Field(strict=True, ge=0, le=0)] | None = None
