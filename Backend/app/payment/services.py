import uuid
import random
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
from app.payment.models import Payment,PaymentGatewayEnum,PaymentStatusEnum
from .schemas import PaymentCreate
from app.shipping.models import ShippingAddress
from .utils import generate_mock_ids


async def create_payment(
    session:AsyncSession,
    data:PaymentCreate,
    user_id:int,
    order_id:int
) -> Payment:
    address = await session.get(ShippingAddress, data.shipping_address_id)
    
    if not address or address.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,detail="Invalid shiping address")
    
    gateway = PaymentGatewayEnum(data.gateway)
    
    if gateway == PaymentGatewayEnum.mock:
        is_success = data.simulate_success
        status = PaymentStatusEnum.success if is_success else PaymentStatusEnum.failed
        pg_order_id,pg_payment_id,pg_signature = generate_mock_ids()    
        
    elif gateway == PaymentGatewayEnum.razorpay:
        pass
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupoorted payment")
    
    payment = Payment(
        order_id=order_id,
        user_id=user_id,
        amount = data.amount,
        status=status,
        is_paid = (status == PaymentStatusEnum.success),
        payment_gateway = gateway,
        pg_order_id = pg_order_id,
        pg_payment_id = pg_payment_id,
        pg_signature = pg_signature
    )
    
    session.add(Payment)
    await session.commit()
    await session.refresh(Payment)
    return Payment


async def get_payment_by_order_id(
    session:AsyncSession,
    order_id:int,
    user_id:int
):
    stmt = select(Payment).where(Payment.order_id == order_id, Payment.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_payment_by_user(session:AsyncSession,user_id:int):
    stmt = select(Payment).where(Payment.user_id == user_id)
    result = await session.execute(stmt)
    return  result.scalars()