from fastapi import UploadFile,HTTPException,status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.product.models import Product, Category
from .schemas import CategoryCreate, CategoryOut, ProductCreate,ProductOut,PaginationProductOut, ProductUpdate 
from sqlalchemy import select, func, and_
from .utils import save_upload_file,genreate_slug


async def create_category(session:AsyncSession, category:CategoryCreate) -> CategoryOut:
    category = Category(name=category.name)
    session.add(category)
    await session.commit()
    await session.refresh(category)
    return category

async def get_all_categories(session:AsyncSession) -> list[CategoryOut]:
    stmt = select(Category)
    result = await session.execute(stmt)
    return result.scalars().all()

async def delete_category(session:AsyncSession, category_id:int) -> bool:
    category = select(Category).where(Category.id == category_id)
    if not category:
        return None
    
    await session.delete(category)
    await session.commit()
    return True


########################<------Product------>#################################
async def create_product(session:AsyncSession, data:ProductCreate, image_url:UploadFile | None=None) -> Product:
    if data.stock_quantity < 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Stock quantity cannot be nagative")
    
    image_path = await save_upload_file(image_url,'images')
    
    categories = []
    if data.category_ids:
        categories_stmt = select(Category).where(Category.id.in_(data.category_ids))
        categories_result = await session.execute(categories_stmt)
        categories = categories_result.scalars().all
        
    product_dict = data.model_dump(exclude={'category_ids'})
    if not product_dict.get("slug"):
        product_dict["slug"] = genreate_slug(product_dict.get('title'))
        
    new_product = Product(**product_dict,image_url=image_path,categories=categories)
    session.add(new_product)
    await session.commit()
    await session.refresh(new_product)
    return new_product


async def get_all_product(
    session:AsyncSession,
    category_name: list[str] | None = None,
    limit: int = 5,
    page: int = 1
) -> dict:
    stmt = select(Product).options(selectinload(Product.categories))
    
    if category_name:
        stmt = stmt.join(Product.categories).where(Category.name.in_(category_name)).distinct()
        
    count_stmt = stmt.with_only_columns(func.count(Product.id)).order_by(None)
    total = await session.scalar(count_stmt)
    
    stmt = stmt.limit(limit).offset((page-1)*limit)
    
    result = await session.execute(stmt)
    products = result.scalars().all()
    
    return{
        "total":total,
        "page":page,
        "limit":limit,
        "items":products
    }
    
async def search_products(
    session:AsyncSession,
    category_name: list[str] | None = None,
    title: str | None = None,
    description: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    limit: int = 5,
    page: int = 1
) -> PaginationProductOut:
    stmt = select(Product).options(selectinload(Product.categories))
    
    if category_name:
        stmt = stmt.join(Product.categories).where(Category.name.in_(category_name)).distinct()
        
    filters = []
    
    if title:
        filters.append(Product.title.like(f"%{title}%"))
        
    if description:
        filters.append(Product.title.like(f"%{description}%"))
        
    if min_price is not None:
        filters.append(Product.price >= min_price)
    
    if max_price is not None:
        filters.append(Product.price <= max_price)
        
    if filters:
        stmt = stmt.where(and_(*filters))
    
    count_stmt = stmt.with_only_columns(func.count(Product.id)).order_by(None)
    total = await session.scalar(count_stmt)
    
    stmt = stmt.limit(limit).offset((page-1)*limit)
    
    result = await session.execute(stmt)
    products = result.scalars().all()
    
    return{
        "total":total,
        "page":page,
        "limit":limit,
        "items":products
    }

async def get_product_by_slug(session:AsyncSession,slug:str) -> ProductOut | None:
    stmt = select(Product).options(selectinload(Product.categories)).where(Product.slug == slug)
    result = await session.execute(stmt)
    return result.scalar()

async def update_product(
    session:AsyncSession, 
    product_id:int,
    data:ProductUpdate, 
    image_url:UploadFile | None=None
) -> ProductOut:
    stmt = select(Product).options(selectinload(Product.categories)).where(Product.id == product_id)
    result = await session.execute(stmt)
    product = await result.scalar_one_or_none()
    
    if not product:
        return None
    
    if data.category_ids is not None:
        category_stmt = select(Category).where(Category.id.in_(data.category_ids))
        category_result = await session.execute(category_stmt)
        product.categoies = category_result.scalars().all()       
        
    for key, value in data.model_dump(exclude={"category_id"},exclude_none=True).items():
        setattr(product,key,value)
        
    if image_url is not None:
        image_path = await save_upload_file(image_url,'images')
        product.image_url = image_path
    
    await session.commit()
    await session.refresh(product)
    return product


async def delete_product(session:AsyncSession,product_id:int):
    stmt = select(Product).where(Product.id == product_id)
    result = await session.execute(stmt)
    product = result.scalar()
    
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='Product not found')
    await session.delete(product)
    await session.commit()
    return True
