from fastapi import APIRouter,Depends,HTTPException,status
from app.account.dependency import get_current_user
from app.account.models import User
from app.db.config import SessionDep
from app.payment.schemas import PaymentCreate
from .schemas import OrderOut
from .services import checkout,get_placed_order_for_user,get_order_by_id,cancel_order


router = APIRouter()


@router.post("/checkout",response_model=OrderOut)
async def checkout_order(
    session:SessionDep,
    payment_data:PaymentCreate,
    user: User = Depends(get_current_user)
):
    return await checkout(session,user.id,payment_data)


@router.get("", response_model=list[OrderOut])
async def get_user_order_list(session:SessionDep,user:User = Depends(get_current_user)):
    return await get_placed_order_for_user(session,user.id)

@router.get("/{order_id}", response_model=OrderOut)
async def get_user_order_by_id(session:SessionDep,order_id:int,user:User = Depends(get_current_user)):
    order =  await get_order_by_id(session,user.id,order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Order not found")
    return order


@router.patch("/cancel/{order_id}",response_model=OrderOut)
async def order_cancel(session:SessionDep,order_id:int,user:User = Depends(get_current_user)):
    return await cancel_order(session,user.id,order_id)