from fastapi import APIRouter,Depends,UploadFile,File,Form,HTTPException,status,Query
from app.account.models  import User
from app.db.config import SessionDep
from app.product.schemas import ProductCreate, ProductOut, PaginationProductOut,ProductUpdate
from app.account.dependency import required_admin
from typing import Annotated
from app.product.services import create_product, get_all_product, get_product_by_slug,search_products,update_product,delete_product


router = APIRouter()


@router.get("",response_model=ProductOut)
async def product_create(
    session:SessionDep,
    title:str = Form(...),
    description:str | None = Form(None),
    price:float = Form(...),
    stock_quantity:int = Form(...),
    category_ids: Annotated[list[int], Form()] = [],
    image: UploadFile | None = File(None),
    admin_user: User = Depends(required_admin)
):
    data = ProductCreate(
        title=title,
        description=description,
        price=price,
        stock_quantity=stock_quantity,
        category_ids=category_ids
    )
    return await create_product(session, data, image)

@router.get("", response_model=PaginationProductOut)
async def all_get_product(
    session:SessionDep,
    categories:list[str] | None = Query(default=None),
    limit:int = Query(default=5, ge=1),
    page:int = Query(default=1,ge=1)
):
    return await get_all_product(session, categories, limit, page)

@router.get("/search", response_model=PaginationProductOut)
async def products_search(
    session:SessionDep,
    categories:list[str] | None = Query(default=None),
    title:str | None = Query(None),
    description:str | None = Query(None),
    min_price:float | None = Query(None),
    max_price:float | None = Query(None),
    limit:int = Query(default=5, ge=1),
    page:int = Query(default=1,ge=1)
):
    return search_products(
        session=session,
        category_name=categories,
        title=title,
        description=description,
        min_price=min_price,
        max_price=max_price,
        limit=limit,
        page=page
    )

@router.get("/{slup}", response_model=ProductOut)
async def product_get_by_slug(session:SessionDep,slug:str):
    product = get_product_by_slug(session,slug)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='Product not found')
    return product

@router.patch("/{product_id}",response_model=ProductOut)
async def product_update_by_id(
    session:SessionDep,
    product_id:int,
    title:str = Form(None),
    description:str | None = Form(None),
    price:float = Form(None),
    stock_quantity:int = Form(None),
    category_ids: list[int] | None =  Form(None),
    image_url: UploadFile | None = File(None), 
    admin_user: User = Depends(required_admin)
):
    data = ProductUpdate(
        title=title,
        description=description,
        price=price,
        stock_quantity=stock_quantity,
        category_ids=category_ids
    )
    
    product = await update_product(
        session,
        product_id,
        data,
        image_url
    )
    
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Product not found')
    return product

@router.delete('/{product_id}', status_code=status.HTTP_204_NO_CONTENT)
async def product_delete(session:SessionDep,product_id:int, admin_user:User = Depends(required_admin)):
    success = await delete_product(session,product_id)
    
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Product not found')
    

