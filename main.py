from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uuid, datetime

app = FastAPI(title="Inventory & Order Management")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── In-memory storage ─────────────────────────────────────
products = {}   # id -> product dict
orders   = {}   # id -> order dict

# ── Schemas ───────────────────────────────────────────────
class Product(BaseModel):
    name: str
    price: float
    stock: int

class OrderItem(BaseModel):
    product_id: str
    quantity: int

class Order(BaseModel):
    customer: str
    items: list[OrderItem]

# ── Products ──────────────────────────────────────────────
@app.post("/products", status_code=201)
def add_product(product: Product):
    pid = str(uuid.uuid4())[:8]
    products[pid] = {
        "id": pid,
        "name": product.name,
        "price": product.price,
        "stock": product.stock,
    }
    return {"message": "Product added", "product": products[pid]}

@app.get("/products")
def get_products():
    return {"products": list(products.values())}

# ── Orders ────────────────────────────────────────────────
@app.post("/orders", status_code=201)
def create_order(order: Order):
    # Validate stock first
    for item in order.items:
        if item.product_id not in products:
            raise HTTPException(404, f"Product {item.product_id} not found")
        if products[item.product_id]["stock"] < item.quantity:
            raise HTTPException(400, f"Insufficient stock for {products[item.product_id]['name']}")

    # Deduct stock and build line items
    line_items = []
    total = 0.0
    for item in order.items:
        p = products[item.product_id]
        p["stock"] -= item.quantity
        line_total = p["price"] * item.quantity
        total += line_total
        line_items.append({
            "product_id":   item.product_id,
            "product_name": p["name"],
            "quantity":     item.quantity,
            "unit_price":   p["price"],
            "line_total":   line_total,
        })

    oid = str(uuid.uuid4())[:8]
    orders[oid] = {
        "id":         oid,
        "customer":   order.customer,
        "items":      line_items,
        "total":      round(total, 2),
        "status":     "Confirmed",
        "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    return {"message": "Order placed", "order": orders[oid]}

@app.get("/orders")
def get_orders():
    return {"orders": list(orders.values())}