# main.py
import os
from typing import List, Optional
from fastapi import FastAPI, HTTPException, status, Body
from pydantic import BaseModel, Field, GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import core_schema
from bson import ObjectId
import motor.motor_asyncio
from fastapi.middleware.cors import CORSMiddleware

# --- IMPORTANT: PASTE YOUR CONNECTION STRING HERE ---
MONGO_URI = "mongodb+srv://expense_user:Puneeth99@cluster0.m7ycvt7.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"
# Make sure your connection string is pasted here.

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


# --- START OF UPDATED CODE for Pydantic v2 ---
class PyObjectId(ObjectId):
    @classmethod
    def __get_pydantic_core_schema__(
        cls, source_type: any, handler: any
    ) -> core_schema.CoreSchema:
        return core_schema.json_or_python_schema(
            json_schema=core_schema.str_schema(),
            python_schema=core_schema.is_instance_schema(ObjectId),
            serialization=core_schema.plain_serializer_function_ser_schema(
                lambda x: str(x)
            ),
        )

    @classmethod
    def __get_pydantic_json_schema__(
        cls, core_schema: core_schema.CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        return handler(core_schema)
# --- END OF UPDATED CODE ---


# --- Pydantic Models ---
class Expense(BaseModel):
    # The 'id' field is now correctly handled by PyObjectId for Pydantic v2
    id: Optional[PyObjectId] = Field(alias="_id", default=None)
    tittle: str
    amount: float
    date: str
    category: str

    class Config:
        populate_by_name = True # Changed from allow_population_by_field_name
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


# --- API Endpoints ---
@app.post("/expenses", response_model=Expense, status_code=status.HTTP_201_CREATED)
async def create_expense(expense: Expense = Body(...)):
    expense_dict = expense.dict(by_alias=True, exclude=["id"])
    if expense_dict:
        new_expense = await expense_collection.insert_one(expense_dict)
        created_expense = await expense_collection.find_one({"_id": new_expense.inserted_id})
        return created_expense
    raise HTTPException(status_code=400, detail="Invalid expense data")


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