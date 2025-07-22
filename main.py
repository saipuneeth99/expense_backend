# main.py
import os
from typing import List, Optional
from fastapi import FastAPI, HTTPException, status, Body
from pydantic import BaseModel, Field
from bson import ObjectId
import motor.motor_asyncio
from fastapi.middleware.cors import CORSMiddleware

# --- IMPORTANT: PASTE YOUR CONNECTION STRING HERE ---
MONGO_URI = "mongodb+srv://expense_user:Puneeth99@cluster0.m7ycvt7.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0E"
# Make sure to replace <password> in your string with your actual database user password.

# Initialize FastAPI app
app = FastAPI()

# --- CORS Middleware ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Database Connection ---
client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_URI)
db = client.expense_tracker
expense_collection = db.get_collection("expenses")

# --- Pydantic Models ---
class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid objectid")
        return ObjectId(v)

    @classmethod
    def __modify_schema__(cls, field_schema):
        field_schema.update(type="string")

class Expense(BaseModel):
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    tittle: str
    amount: float
    date: str 
    category: str

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}

# --- API Endpoints ---
@app.post("/expenses", response_model=Expense, status_code=status.HTTP_201_CREATED)
async def create_expense(expense: Expense = Body(...)):
    expense_dict = expense.dict(by_alias=True)
    expense_dict.pop("id", None) 
    new_expense = await expense_collection.insert_one(expense_dict)
    created_expense = await expense_collection.find_one({"_id": new_expense.inserted_id})
    return created_expense

@app.get("/expenses", response_model=List[Expense])
async def list_expenses():
    expenses = await expense_collection.find().to_list(1000)
    return expenses

@app.delete("/expenses/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_expense(id: str):
    delete_result = await expense_collection.delete_one({"_id": ObjectId(id)})
    if delete_result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Expense with ID {id} not found")
    return