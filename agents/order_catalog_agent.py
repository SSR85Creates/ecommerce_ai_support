
import json
import os
import uuid
from datetime import datetime, timezone

from dotenv import load_dotenv
from crewai import Agent
from crewai.tools import tool

from integrations.google_sheets.sheets_service import (
    read_records,
    append_record,
    update_record_by_id,
)

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))


def now():
    return datetime.now(timezone.utc).isoformat()


def find_user(user_id):
    users = read_records("Users")
    return next(
        (
            u for u in users
            if u["user_id"] == user_id
            and u.get("account_status", "").lower() == "active"
        ),
        None
    )


def find_product(product_id):
    products = read_records("Products_Catalog")
    return next(
        (
            p for p in products
            if p["product_id"] == product_id
            and p.get("active", "").upper() == "TRUE"
        ),
        None
    )


@tool("search_products")
def search_products(query: str) -> str:
    """Search active products by name, category or description."""
    products = read_records("Products_Catalog")
    query = query.lower().strip()

    matches = [
        p for p in products
        if p.get("active", "").upper() == "TRUE"
        and query in (
            p.get("product_name", "") + " "
            + p.get("category", "") + " "
            + p.get("description", "")
        ).lower()
    ]

    return json.dumps(matches[:10], ensure_ascii=False)


@tool("find_substitutes")
def find_substitutes(product_id: str) -> str:
    """Find alternative products using substitute_product_ids."""
    product = find_product(product_id)

    if not product:
        return "Product not found or inactive."

    substitute_ids = [
        item.strip()
        for item in product.get("substitute_product_ids", "").split(",")
        if item.strip()
    ]

    alternatives = [
        p for pid in substitute_ids
        if (p := find_product(pid)) is not None
    ]

    return json.dumps(alternatives, ensure_ascii=False)


@tool("check_availability")
def check_availability(product_id: str, quantity: int = 1) -> str:
    """Check stock availability for a product and requested quantity."""
    product = find_product(product_id)

    if not product:
        return "Product not found or inactive."

    if quantity <= 0:
        return "Quantity must be greater than zero."

    stock = int(float(product.get("stock_quantity", 0)))
    available = stock >= quantity

    return json.dumps({
        "product_id": product_id,
        "product_name": product["product_name"],
        "requested_quantity": quantity,
        "available_stock": stock,
        "available": available,
        "status": product.get("availability_status", "")
    })


@tool("get_cart")
def get_cart(user_id: str) -> str:
    """View cart items belonging only to the specified customer."""
    if not find_user(user_id):
        return "Invalid or inactive customer."

    cart = read_records("Cart_Items")
    products = {
        p["product_id"]: p
        for p in read_records("Products_Catalog")
    }

    customer_cart = []

    for item in cart:
        if (
            item.get("user_id") == user_id
            and int(float(item.get("quantity", 0))) > 0
        ):
            product = products.get(item.get("product_id"), {})
            customer_cart.append({
                **item,
                "product_name": product.get("product_name", "Unknown")
            })

    return json.dumps(customer_cart, ensure_ascii=False)


@tool("add_to_cart")
def add_to_cart(user_id: str, product_id: str, quantity: int) -> str:
    """Add a product to the customer's cart or increase its quantity."""
    if not find_user(user_id):
        return "Invalid or inactive customer."

    if quantity <= 0:
        return "Quantity must be greater than zero."

    product = find_product(product_id)

    if not product:
        return "Product not found or inactive."

    stock = int(float(product.get("stock_quantity", 0)))
    cart = read_records("Cart_Items")

    existing = next(
        (
            item for item in cart
            if item.get("user_id") == user_id
            and item.get("product_id") == product_id
            and int(float(item.get("quantity", 0))) > 0
        ),
        None
    )

    current_quantity = (
        int(float(existing["quantity"])) if existing else 0
    )
    new_quantity = current_quantity + quantity

    if new_quantity > stock:
        return (
            f"Insufficient stock. "
            f"Available quantity to add: {stock - current_quantity}"
        )

    price = float(product["price"])
    subtotal = round(price * new_quantity, 2)

    if existing:
        updated = update_record_by_id(
            "Cart_Items",
            "cart_item_id",
            existing["cart_item_id"],
            {
                "quantity": new_quantity,
                "subtotal": subtotal
            }
        )
        if not updated:
            return "Unable to update cart."
    else:
        append_record("Cart_Items", {
            "cart_item_id": "CART-" + uuid.uuid4().hex[:8].upper(),
            "user_id": user_id,
            "product_id": product_id,
            "quantity": quantity,
            "unit_price": price,
            "subtotal": subtotal,
            "added_at": now()
        })

    return (
        f"Added {quantity} unit(s) of {product['product_name']}. "
        f"Cart quantity: {new_quantity}. Subtotal: {subtotal}"
    )


@tool("get_cart_analytics")
def get_cart_analytics(user_id: str) -> str:
    """Calculate total cart items, quantity and value for a customer."""
    if not find_user(user_id):
        return "Invalid or inactive customer."

    cart = read_records("Cart_Items")
    items = [
        item for item in cart
        if item.get("user_id") == user_id
        and int(float(item.get("quantity", 0))) > 0
    ]

    total_quantity = sum(
        int(float(item.get("quantity", 0))) for item in items
    )
    cart_value = round(
        sum(float(item.get("subtotal", 0)) for item in items), 2
    )

    return json.dumps({
        "user_id": user_id,
        "total_items": len(items),
        "total_quantity": total_quantity,
        "cart_value": cart_value
    })


@tool("create_order")
def create_order(
    user_id: str,
    product_id: str,
    quantity: int
) -> str:
    """
    Create an order only for the explicitly requested product
    and quantity. Other cart items remain untouched.
    """
    user = find_user(user_id)

    if not user:
        return "Invalid or inactive customer."

    if quantity <= 0:
        return "Order quantity must be greater than zero."

    product = find_product(product_id)

    if not product:
        return "Product not found or inactive."

    cart = read_records("Cart_Items")

    cart_item = next(
        (
            item for item in cart
            if item.get("user_id") == user_id
            and item.get("product_id") == product_id
            and int(float(item.get("quantity", 0))) >= quantity
        ),
        None
    )

    if not cart_item:
        return (
            "The requested quantity is not available in your cart. "
            "Please review your cart before placing the order."
        )

    current_cart_quantity = int(float(cart_item["quantity"]))
    stock = int(float(product.get("stock_quantity", 0)))

    if quantity > stock:
        return (
            f"Insufficient stock for {product['product_name']}. "
            f"Available stock: {stock}"
        )

    unit_price = float(product["price"])
    subtotal = round(unit_price * quantity, 2)

    order_id = "ORD-" + uuid.uuid4().hex[:8].upper()

    order_items = [{
        "product_id": product_id,
        "product_name": product["product_name"],
        "quantity": quantity,
        "unit_price": unit_price,
        "subtotal": subtotal
    }]

    # Create an order for only the requested product and quantity.
    append_record("Orders_Master", {
        "order_id": order_id,
        "user_id": user_id,
        "order_date": now(),
        "order_items": json.dumps(order_items),
        "total_amount": subtotal,
        "payment_status": "PENDING",
        "order_status": "PLACED",
        "delivery_address": user.get("address", "")
    })

    # Deduct only the ordered quantity from product stock.
    remaining_stock = stock - quantity

    update_record_by_id(
        "Products_Catalog",
        "product_id",
        product_id,
        {
            "stock_quantity": remaining_stock,
            "availability_status": (
                "Available" if remaining_stock > 0 else "Out of Stock"
            )
        }
    )

    # Deduct only the ordered quantity from this cart item.
    remaining_cart_quantity = current_cart_quantity - quantity
    remaining_cart_subtotal = round(
        remaining_cart_quantity * unit_price, 2
    )

    update_record_by_id(
        "Cart_Items",
        "cart_item_id",
        cart_item["cart_item_id"],
        {
            "quantity": remaining_cart_quantity,
            "subtotal": remaining_cart_subtotal
        }
    )

    return json.dumps({
        "success": True,
        "order_id": order_id,
        "user_id": user_id,
        "product_id": product_id,
        "product_name": product["product_name"],
        "ordered_quantity": quantity,
        "total_amount": subtotal,
        "payment_status": "PENDING",
        "order_status": "PLACED",
        "remaining_cart_quantity": remaining_cart_quantity,
        "message": "Order created for the requested product only."
    })


@tool("get_order_history")
def get_order_history(user_id: str) -> str:
    """Retrieve order history belonging only to the specified customer."""
    if not find_user(user_id):
        return "Invalid or inactive customer."

    orders = read_records("Orders_Master")
    customer_orders = [
        order for order in orders
        if order.get("user_id") == user_id
    ]

    return json.dumps(customer_orders, ensure_ascii=False)


def create_order_catalog_agent():
    """Create the CrewAI Order and Catalog Specialist."""
    return Agent(
        role="Order and Catalog Specialist",
        goal=(
            "Help customers search products, identify alternatives, "
            "check stock, manage carts and create orders only for "
            "the specific products and quantities requested."
        ),
        backstory=(
            "You are a knowledgeable e-commerce order specialist for "
            "ShopEase. You use Google Sheets tools to retrieve current "
            "catalogue and customer transaction data. Always use the "
            "customer user_id supplied in the request. Never invent "
            "product availability, prices or order information. "
            "IMPORTANT: Never place an order for the entire cart unless "
            "the customer explicitly asks to order the entire cart. "
            "When a customer requests a specific product and quantity, "
            "pass only that product_id and quantity to create_order. "
            "Never include other cart products without the customer's "
            "explicit request."
        ),
        tools=[
            search_products,
            find_substitutes,
            check_availability,
            get_cart,
            add_to_cart,
            get_cart_analytics,
            create_order,
            get_order_history
        ],
        llm="openai/" + os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        verbose=True,
        allow_delegation=False
    )
