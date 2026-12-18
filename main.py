from typing import Optional

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import PriceHistory, Product
from scraper import PriceParseError, ScrapeFetchError, fetch_and_extract_price

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Price Tracker")


def _validate_http_url(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if not (cleaned.startswith("http://") or cleaned.startswith("https://")):
        raise ValueError("URL must start with http:// or https://")
    return cleaned


class ProductCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    target_price: float = Field(..., gt=0)
    url: Optional[str] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Title cannot be empty or whitespace")
        return cleaned

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: Optional[str]) -> Optional[str]:
        return _validate_http_url(value)


class ProductUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    target_price: Optional[float] = Field(default=None, gt=0)
    url: Optional[str] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Title cannot be empty or whitespace")
        return cleaned

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: Optional[str]) -> Optional[str]:
        return _validate_http_url(value)


class PriceCheck(BaseModel):
    new_price: float = Field(..., gt=0)


def apply_price_update(db: Session, item: Product, new_price: float) -> dict:
    triggered = new_price <= item.target_price
    item.current_price = new_price
    item.alert_triggered = triggered

    history_entry = PriceHistory(
        product_id=item.id,
        price=new_price,
        alert_triggered=triggered,
    )
    db.add(history_entry)
    db.commit()
    db.refresh(item)
    db.refresh(history_entry)

    return {
        "product": item,
        "history_entry": history_entry,
        "message": "Target price reached!" if triggered else "Price still above target.",
    }


@app.get("/")
def root():
    return {"status": "ok"}


@app.post("/products")
def add_product(product: ProductCreate, db: Session = Depends(get_db)):
    item = Product(
        title=product.title,
        url=product.url,
        target_price=product.target_price,
        current_price=None,
        alert_triggered=False,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.get("/products")
def list_products(db: Session = Depends(get_db)):
    return db.query(Product).all()


@app.get("/products/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    item = db.query(Product).filter(Product.id == product_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Product not found")
    return item


@app.patch("/products/{product_id}")
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
):
    item = db.query(Product).filter(Product.id == product_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Product not found")

    updates = payload.model_dump(exclude_unset=True)
    if "title" in updates:
        item.title = updates["title"]
    if "url" in updates:
        item.url = updates["url"]
    if "target_price" in updates:
        item.target_price = updates["target_price"]
        if item.current_price is not None:
            item.alert_triggered = item.current_price <= item.target_price

    db.commit()
    db.refresh(item)
    return item


@app.post("/products/{product_id}/check-price")
def check_price(product_id: int, price_data: PriceCheck, db: Session = Depends(get_db)):
    item = db.query(Product).filter(Product.id == product_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Product not found")
    return apply_price_update(db, item, price_data.new_price)


@app.post("/products/{product_id}/scrape-price")
def scrape_price(product_id: int, db: Session = Depends(get_db)):
    item = db.query(Product).filter(Product.id == product_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Product not found")
    if not item.url:
        raise HTTPException(status_code=400, detail="Product has no URL configured")

    try:
        validated_url = _validate_http_url(item.url)
        if not validated_url:
            raise HTTPException(status_code=400, detail="Product has no valid URL configured")
        extracted_price, detected_currency = fetch_and_extract_price(validated_url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ScrapeFetchError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except PriceParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    result = apply_price_update(db, item, extracted_price)
    result["scraped_url"] = validated_url
    result["currency"] = detected_currency
    return result


@app.get("/products/{product_id}/history")
def get_product_history(product_id: int, db: Session = Depends(get_db)):
    item = db.query(Product).filter(Product.id == product_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Product not found")

    return (
        db.query(PriceHistory)
        .filter(PriceHistory.product_id == product_id)
        .order_by(PriceHistory.id.desc())
        .all()
    )


@app.delete("/products/{product_id}")
def delete_product(product_id: int, db: Session = Depends(get_db)):
    item = db.query(Product).filter(Product.id == product_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Product not found")

    db.delete(item)
    db.commit()
    return {"deleted": True, "product_id": product_id}