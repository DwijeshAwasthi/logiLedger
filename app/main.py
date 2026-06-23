from fastapi import FastAPI, Depends, HTTPException
import psycopg2
import uuid
from app.database import get_db

from app.schemas import OrderCreate, StockResponse

app= FastAPI(title="LogiLedger : High-Throughput Event Ledger API ")

@app.get("/")
def read_root():
    return {"message": "Welcome to LogiLedger API Gateway! The engine is online"}

@app.get("/stock/{sku}" , response_model=StockResponse)
def get_product_stock(sku : str , db=Depends(get_db)):
    cursor=db.cursor()
    query="""SELECT 
    p.name,
    p.sku,
    COALESCE(SUM(il.quantity_change), 0 ) AS current_stock
    FROM products p
    LEFT JOIN inventory_ledger il ON p.id=il.product_id
    WHERE p.sku=%s
    GROUP BY p.name, p.sku
    """

    try:
        cursor.execute(query, (sku,))
        result=cursor.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail=f"Product with SKU {sku} not found")
        return{
            "product_name": result["name"],
            "sku": result["sku"],
            "current_stock" : int(result["current_stock"])
        }
    except psycopg2.Error as e:
        raise HTTPException(status_code=500, detail="Database query execution failed")
    finally:
        cursor.close()

@app.post("/orders", status_code=201)
def create_order(order_data: OrderCreate, db= Depends(get_db)):
    cursor=db.cursor()
    try:
        stock_query= """SELECT COALESCE(SUM(quantity_change), 0) AS current_stock
        FROM inventory_ledger
        WHERE product_id= %s;
        """
        cursor.execute(stock_query, (order_data.product_id,))
        result=cursor.fetchone()
        current_stock=result["current_stock"] if result else 0
        if order_data.quantity>current_stock:
            raise HTTPException(
                status_code=400, 
                detail=f"Inadequate stock. Available {current_stock}, Requested {order_data.quantity}"
            )
        new_order_id=str(uuid.uuid4())
        order_query=""" INSERT INTO orders (id, user_id, status) VALUES (%s, %s, 'COMPLETED');"""
        cursor.execute(order_query, (new_order_id,order_data.user_id))

        ledger_query="""INSERT INTO inventory_ledger (product_id, order_id, quantity_change) VALUES (%s, %s, %s);"""
        negative_quantity=-abs(order_data.quantity)
        cursor.execute(ledger_query, (order_data.product_id, new_order_id, negative_quantity))
        db.commit()
        return{
            "message": "Order placed successfully!",
            "order_id": new_order_id,
            "product_id": order_data.product_id,
            "quantity_bought": order_data.quantity
        }
    except Exception as e:
        db.rollback()
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail="Failed to process data")
    finally:
        cursor.close()