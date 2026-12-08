
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from crews.ecommerce_crew import run_customer_support

app = FastAPI(
    title="ShopEase E-Commerce Customer Support",
    description="AI-powered customer support using CrewAI",
    version="1.0.0",
)


class ChatRequest(BaseModel):
    user_id: str = Field(min_length=1)
    message: str = Field(min_length=1)


class ChatResponse(BaseModel):
    user_id: str
    response: str


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "application": "ShopEase Customer Support API",
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        response = await run_customer_support(
            user_id=request.user_id,
            customer_message=request.message,
        )

        return ChatResponse(
            user_id=request.user_id,
            response=response,
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Customer support processing failed: {str(exc)}",
        ) from exc
