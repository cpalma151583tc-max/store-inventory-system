import csv
import json
import os
from datetime import datetime

CSV_FILE = "products.csv"
INVENTORY_FILE = "inventory.json"
TRANSACTIONS_FILE = "transactions.json"


# ==========================================
# 1. FILE LOADING & SAVING FUNCTIONS
# ==========================================

def load_inventory():
    """Loads inventory from inventory.json if it exists; otherwise initializes from products.csv."""
    if os.path.exists(INVENTORY_FILE):
        with open(INVENTORY_FILE, mode="r", encoding="utf-8") as f:
            return json.load(f)

    inventory = []
    if not os.path.exists(CSV_FILE):
        raise FileNotFoundError(f"Initial inventory file '{CSV_FILE}' not found.")

    with open(CSV_FILE, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            inventory.append({
                "product_id": row["product_id"].strip(),
                "product_name": row["product_name"].strip(),
                "price": float(row["price"]),
                "stock": int(row["stock"])
            })

    save_inventory(inventory)
    return inventory


def save_inventory(inventory):
    """Saves the current inventory list to inventory.json."""
    with open(INVENTORY_FILE, mode="w", encoding="utf-8") as f:
        json.dump(inventory, f, indent=4)


def load_transactions():
    """Loads past transactions from transactions.json if it exists."""
    if os.path.exists(TRANSACTIONS_FILE):
        with open(TRANSACTIONS_FILE, mode="r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_transactions(transactions):
    """Saves all transaction records to transactions.json."""
    with open(TRANSACTIONS_FILE, mode="w", encoding="utf-8") as f:
        json.dump(transactions, f, indent=4)


# ==========================================
# 2. CORE STORE FUNCTIONS
# ==========================================

def display_products(inventory):
    """Displays all available products in a formatted table."""
    print("\n" + "=" * 58)
    print(f"{'ID':<8} {'Product Name':<20} {'Price (₱)':<15} {'Stock':<10}")
    print("=" * 58)
    for item in inventory:
        print(f"{item['product_id']:<8} {item['product_name']:<20} ₱{item['price']:<14,.2f} {item['stock']:<10}")
    print("=" * 58)


def find_product(inventory, product_id):
    """Helper function to locate a product dictionary by its ID."""
    for item in inventory:
        if item["product_id"].upper() == product_id.upper():
            return item
    return None


def calculate_discount(subtotal):
    """Applies tiered discount rules based on total purchase amount."""
    if subtotal >= 10000:
        rate = 0.15
    elif subtotal >= 5000:
        rate = 0.10
    elif subtotal >= 2000:
        rate = 0.05
    else:
        rate = 0.00

    discount_amount = subtotal * rate
    final_total = subtotal - discount_amount
    return rate, discount_amount, final_total


def generate_receipt(transaction):
    """Prints a formatted customer receipt."""
    print("\n" + "*" * 50)
    print("           COMPUTER ACCESSORIES STORE")
    print("                 OFFICIAL RECEIPT")
    print("*" * 50)
    print(f"Transaction ID : {transaction['transaction_id']}")
    print(f"Date & Time    : {transaction['timestamp']}")
    print("-" * 50)
    print(f"{'Item':<18} {'Qty':<6} {'Price':<12} {'Total':<12}")
    print("-" * 50)

    for item in transaction["items"]:
        print(f"{item['product_name']:<18} {item['quantity']:<6} ₱{item['price']:<11,.2f} ₱{item['item_total']:<11,.2f}")

    print("-" * 50)
    print(f"{'Subtotal:':<36} ₱{transaction['subtotal']:,.2f}")
    print(f"{f'Discount ({int(transaction['discount_rate']*100)}%):':<36} -₱{transaction['discount_amount']:,.2f}")
    print(f"{'FINAL TOTAL:':<36} ₱{transaction['final_total']:,.2f}")
    print("*" * 50)
    print("          Thank you for your purchase!\n")


def process_order(inventory, transactions):
    """Handles multi-item customer purchases with strict validation."""
    cart = []

    while True:
        display_products(inventory)
        try:
            prod_id = input("\nEnter Product ID to purchase (or 'DONE' to checkout / 'CANCEL' to abort): ").strip()

            if prod_id.upper() == "CANCEL":
                print("Order cancelled. Returning to main menu.")
                return

            if prod_id.upper() == "DONE":
                if not cart:
                    raise ValueError("Cannot checkout with an empty cart.")
                break

            product = find_product(inventory, prod_id)
            if not product:
                raise KeyError(f"Product ID '{prod_id}' does not exist.")

            if product["stock"] <= 0:
                raise ValueError(f"'{product['product_name']}' is currently out of stock.")

            qty_input = input(f"Enter quantity for {product['product_name']} (Available: {product['stock']}): ").strip()
            if not qty_input.isdigit():
                raise ValueError("Quantity must be a positive whole number.")

            qty = int(qty_input)
            if qty <= 0:
                raise ValueError("Quantity must be greater than zero.")

            already_in_cart = sum(item["quantity"] for item in cart if item["product_id"] == product["product_id"])
            if qty + already_in_cart > product["stock"]:
                raise ValueError(
                    f"Insufficient stock! Only {product['stock'] - already_in_cart} more unit(s) available."
                )

            existing_cart_item = next((item for item in cart if item["product_id"] == product["product_id"]), None)
            if existing_cart_item:
                existing_cart_item["quantity"] += qty
                existing_cart_item["item_total"] = existing_cart_item["quantity"] * product["price"]
            else:
                cart.append({
                    "product_id": product["product_id"],
                    "product_name": product["product_name"],
                    "price": product["price"],
                    "quantity": qty,
                    "item_total": product["price"] * qty
                })

            print(f"Added {qty}x {product['product_name']} to cart.")

        except (ValueError, KeyError) as e:
            print(f"\n[INVALID INPUT]: {e}")

    for cart_item in cart:
        inv_item = find_product(inventory, cart_item["product_id"])
        inv_item["stock"] -= cart_item["quantity"]

    subtotal = sum(item["item_total"] for item in cart)
    rate, discount_amount, final_total = calculate_discount(subtotal)

    transaction_record = {
        "transaction_id": f"TXN-{len(transactions) + 1:04d}",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "items": cart,
        "subtotal": subtotal,
        "discount_rate": rate,
        "discount_amount": discount_amount,
        "final_total": final_total
    }

    transactions.append(transaction_record)
    save_inventory(inventory)
    save_transactions(transactions)

    generate_receipt(transaction_record)


def restock_product(inventory):
    """Allows the store administrator to add stock to an existing product."""
    display_products(inventory)
    try:
        prod_id = input("\nEnter Product ID to restock: ").strip()
        product = find_product(inventory, prod_id)

        if not product:
            raise KeyError(f"Product ID '{prod_id}' not found.")

        add_qty_str = input(f"Enter quantity to add to '{product['product_name']}': ").strip()
        if not add_qty_str.isdigit():
            raise ValueError("Restock quantity must be a positive whole number.")

        add_qty = int(add_qty_str)
        if add_qty <= 0:
            raise ValueError("Restock quantity must be greater than zero.")

        product["stock"] += add_qty
        save_inventory(inventory)
        print(f"\n[SUCCESS]: Updated '{product['product_name']}' stock to {product['stock']} units.")

    except (ValueError, KeyError) as e:
        print(f"\n[RESTOCK ERROR]: {e}")


def view_sales_summary(transactions):
    """Generates a sales summary from transactions.json."""
    print("\n" + "=" * 50)
    print("                 SALES SUMMARY")
    print("=" * 50)

    if not transactions:
        print("No sales transactions recorded yet.")
        print("=" * 50)
        return

    total_transactions = len(transactions)
    gross_sales = sum(t["subtotal"] for t in transactions)
    total_discounts = sum(t["discount_amount"] for t in transactions)
    net_revenue = sum(t["final_total"] for t in transactions)

    product_sales = {}
    for t in transactions:
        for item in t["items"]:
            name = item["product_name"]
            product_sales[name] = product_sales.get(name, 0) + item["quantity"]

    print(f"Total Transactions : {total_transactions}")
    print(f"Gross Sales        : ₱{gross_sales:,.2f}")
    print(f"Total Discounts    : ₱{total_discounts:,.2f}")
    print(f"Net Revenue        : ₱{net_revenue:,.2f}")
    print("-" * 50)
    print("Units Sold by Product:")
    for prod_name, qty_sold in product_sales.items():
        print(f"  - {prod_name:<20}: {qty_sold} unit(s)")
    print("=" * 50)


# ==========================================
# 3. ADDITIONAL TASK: CUSTOM FUNCTION
# ==========================================

def low_stock_alert(inventory, threshold=5):
    """Custom Function: Checks and displays products running low on stock."""
    print("\n" + "=" * 50)
    print(f"       LOW-STOCK ALERT REPORT (Threshold <= {threshold})")
    print("=" * 50)
    low_items = [item for item in inventory if item["stock"] <= threshold]

    if not low_items:
        print("All products have sufficient stock levels.")
    else:
        for item in low_items:
            status = "OUT OF STOCK" if item["stock"] == 0 else f"Only {item['stock']} left"
            print(f"[!] {item['product_id']} - {item['product_name']:<18} -> {status}")
    print("=" * 50)


# ==========================================
# 4. MAIN APPLICATION LOOP
# ==========================================

def main():
    try:
        inventory = load_inventory()
        transactions = load_transactions()
    except Exception as e:
        print(f"Startup Error: {e}")
        return

    while True:
        print("\n=== COMPUTER ACCESSORIES STORE SYSTEM ===")
        print("1. View Available Products")
        print("2. Process Customer Order")
        print("3. Restock Product (Admin)")
        print("4. View Sales Summary")
        print("5. Low-Stock Alert Report (Custom Feature)")
        print("6. Exit")

        choice = input("\nSelect an option (1-6): ").strip()

        if choice == "1":
            display_products(inventory)
        elif choice == "2":
            process_order(inventory, transactions)
        elif choice == "3":
            restock_product(inventory)
        elif choice == "4":
            view_sales_summary(transactions)
        elif choice == "5":
            low_stock_alert(inventory)
        elif choice == "6":
            print("Saving data and exiting system. Goodbye!")
            break
        else:
            print("\n[ERROR]: Invalid menu option. Please choose 1 to 6.")


if __name__ == "__main__":
    main()
