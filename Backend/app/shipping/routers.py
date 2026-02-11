from fastapi import APIRouter,Depends,HTTPException
from app.db.config import SessionDep
from app.account.models import User
from app.account.dependency import get_current_user,required_admin
from .models import ShippingAddress
from .schemas import ShippingAddressCreate,ShippingAddressOut,ShippingAddressUpdate,ShippingStatusOut,ShippingStatusUpdate
from .services import create_shipping_address,list_user_shipping_address,get_user_shipping_address_by_address_id,update_user_shipping_address_by_address_id,delete_user_shipping_address_by_address_id,get_user_order_shipping_status,update_shipping_status



router = APIRouter()


@router.post("/addresses",response_model=ShippingAddressOut)
async def shipping_address_create(
    session:SessionDep,
    data:ShippingAddressCreate,
    user:User=Depends(get_current_user)
):
    return await create_shipping_address(session,user.id,data)


@router.get('/addresses',response_model=list[ShippingAddressOut])
async def shipping_address_user_list(
    session:SessionDep,
    user:User = Depends(get_current_user)
):
    return await list_user_shipping_address(session,user.id)

@router.get('/addresses/{address_id}',response_model=ShippingAddressOut)
async def shipping_address_user_list(
    session:SessionDep,
    address_id:int,
    user:User = Depends(get_current_user)
):
    return await get_user_shipping_address_by_address_id(session,address_id,user.id)


@router.put('/addresses/{address_id}',response_model=ShippingAddressOut)
async def shipping_address_user_update(
    session:SessionDep,
    address_id:int,
    data:ShippingAddressUpdate,
    user:User = Depends(get_current_user)
):
    return await update_user_shipping_address_by_address_id(session,address_id,user.id,data)

@router.put('/addresses/{address_id}',response_model=ShippingAddressOut)
async def shipping_address_user_delete(
    session:SessionDep,
    address_id:int,
    user:User = Depends(get_current_user)
):
    return await delete_user_shipping_address_by_address_id(session,address_id,user.id)


@router.get("/status/{order_id}",response_model=ShippingAddressOut)
async def shipping_status_for_user_order(session:SessionDep,order_id:int, user:User=Depends(get_current_user)):
    return await get_user_order_shipping_status(session,order_id,user.id)


@router.patch("/status{order_id}",response_model=ShippingStatusOut)
async def change_shipping_status(
    order_id:int,
    data:ShippingStatusUpdate,
    session:SessionDep,
    admin_user:User = Depends(required_admin)
):
    return await update_shipping_status(session,order_id,data.status)
