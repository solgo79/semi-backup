from datetime import date
from typing import Literal
from pydantic import BaseModel

class OrderLineResponse(BaseModel):
    line_no : int
    item_code : str
    kind_code : str
    item_name : str
    kind_name : str
    qty : int 
    unit_price : int
    amount : int
    
class OrderDetailResponse(BaseModel):
    order_date : str
    contract_id : str
    order_date : date
    status : Literal["접수","출고","취소"]
    shipped_date : date|None
    total_amount : int
    line : list[OrderLineResponse]