from pydantic import BaseModel, Field

class OrderCreate(BaseModel):
    user_id : int
    product_id : int 
    quantity : int = Field(gt=0, description="Quantity must be greater than zero")

    
class StockResponse(BaseModel):
    product_name : str
    sku : str
    current_stock: int




   