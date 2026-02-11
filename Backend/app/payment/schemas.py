from pydantic import BaseModel,Field
from typing import Literal
from .models import PaymentGatewayEnum


class PaymentCreate(BaseModel):
    amount:int
    shipping_address_id:int
    gateway: Literal["mock","razorpay"] = Field(default="mock") # it means check value are same
    simulate_success: bool | None = None
    
    
class PaymentOut(BaseModel):
    id:int
    order_id:int
    amount:int
    status:int
    is_paid:bool
    payment_gateway: PaymentGatewayEnum
    model_config = {
        "from_attributes":True
    }