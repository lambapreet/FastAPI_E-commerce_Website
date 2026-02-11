from fastapi import APIRouter,Depends,HTTPException,status
from typing import Union
from app.db.config import SessionDep
from app.account.dependency import get_current_user
from app.account.models import User
from .schemas import CartItemOut, CartItemCreate,CartSummary
from .services import add_to_item,list_user_cart,change_cart_item_quantity_by_product,delete_cart_item


router = APIRouter()

@router.get("", response_model=CartSummary)
async def cart_user_list(session:SessionDep,user:User = Depends(get_current_user)):
    return await list_user_cart(session,user.id)

@router.post("/add", response_model=CartItemOut)
async def item_add(session:SessionDep,item:CartItemCreate,user:User = Depends(get_current_user)):
    return await add_to_item(session,item,user.id)

@router.patch("/increase/{product_id}", response_model=Union[CartItemOut, dict])
async def increase_quantity_by_product(
    session:SessionDep,
    product_id:int,
    user:User = Depends(get_current_user)
):
    return change_cart_item_quantity_by_product(session, product_id,user.id,delta=1)

@router.delete("/delete/{item_id}",status_code=status.HTTP_204_NO_CONTENT)
async def cart_item_delete(
    session:SessionDep,
    item_id:int,
    user:User = Depends(get_current_user)
):
    return await delete_cart_item(session,item_id)