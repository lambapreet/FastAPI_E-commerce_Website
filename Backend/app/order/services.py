from fastapi import HTTPException,status
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.cart.models import CartItem
from app.product.models import Product
from app.shipping.models import ShippingStatus,ShippingStatusEnum
from app.order.models import Order,OrderItem,OrderStatusEnum
from app.payment.schemas import PaymentCreate
from app.payment.services import create_payment

async def checkout(
    session:AsyncSession,
    user_id:int,
    payment_data:PaymentCreate
) -> Order:
    stmt = select(CartItem).where(CartItem.user_id == user_id).options(selectinload(CartItem.product)).with_for_update()
    
    result = await session.execute(stmt)
    cart_items = result.scalars().all()
    
    if not cart_items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cart is empty")
    
    total_price = Decimal("0.0")
    order_items : list[OrderItem] = []
    
    for item in cart_items:
        if not item.product:
            continue
        
        if item.product.stock_quantity < item.quantity:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Insufficient stock")
        
        if item.product.price != item.price:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Price mismatch")
        
        total_price += Decimal(str(item.price)) * item.quantity
        
        order_items.append(OrderItem(
            product_id = item.product_id,
            quantity = item.quantity,
            price = item.price
        ))
        
    if abs(total_price - Decimal(str(payment_data.amount))) > Decimal("0.01"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,detail="Payment amount does not match cart item")
    
    order = Order(
        user_id = user_id,
        total_price = float(total_price),
        shipping_address_id = payment_data.shipping_address_id
    )
    session.add(order)
    await session.flush()
    
    payment = await create_payment(
        session=session,
        data=payment_data,
        user_id=user_id,
        order_id=order.id
    )
    
    if not payment.is_paid:
        await session.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,detail="Payment failed")
    
    order.status = OrderStatusEnum.confirmed
    session.add(order)
    
    shipping_status = ShippingStatus(
        order_id = order.id,
        status = ShippingStatusEnum.pending
    )
    session.add(shipping_status)
    
    for oi in order_items:
        oi.order_id = order.id
        session.add(oi)
        product = await session.get(Product, oi.product_id)
        if product:
            product.stock_quantity -= oi.quantity
            
    for item in cart_items:
        await session.delete(item)
        
    await session.commit()
    await session.refresh(order)
    
    stmt = select(Order).where(Order.id == order.id).options(selectinload(Order.order_items),selectinload(Order.shipping_address),selectinload(Order.shipping_status))
    
    result = await session.execute(stmt)
    return result.scalar_one()



async def get_placed_order_for_user(session:AsyncSession,user_id:int):
    stmt = (select(Order).where(Order.user_id == user_id).options(selectinload(Order.order_items),selectinload(Order.order_items).selectinload(OrderItem.product)))
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_order_by_id(
    session:AsyncSession,
    user_id:int,
    order_id:int
):
    stmt = select(Order).where(Order.user_id == user_id).options(selectinload(Order.order_items))
    result = await session.execute(stmt)
    return result.scalar_one_or_none()

async def cancel_order(
    session:AsyncSession,
    user_id:int,
    order_id:int
):
    order = await get_order_by_id(session,user_id,order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Order not found")
    if not order.shipping_status or order.shipping_status.status != ShippingStatusEnum.pending:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Only orders with pending shipping status can be cancelled")
    
    order.status == OrderStatusEnum.cancelled
    order.shipping_status.status = ShippingStatusEnum.cancelled
    await session.commit()
    await session.refresh(order)
    return order