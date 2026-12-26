
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from linkedin_agent import generate_linkedin_post


# --------------------------------------------------
# 1. CREATE FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="LinkedIn AI Studio API",
    description="AI-powered LinkedIn post generation using LangGraph",
    version="1.0.0"
)


# --------------------------------------------------
# 2. CORS CONFIGURATION
# --------------------------------------------------


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://create-linked-in-post.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# 3. REQUEST MODEL
# --------------------------------------------------

class TopicRequest(BaseModel):
    topic: str


# --------------------------------------------------
# 4. HOME ROUTE
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "LinkedIn AI Studio API is running!"
    }


# --------------------------------------------------
# 5. GENERATE LINKEDIN POST
# --------------------------------------------------

@app.post("/generate")
def generate_post(request: TopicRequest):

    topic = request.topic.strip()

    if not topic:
        raise HTTPException(
            status_code=400,
            detail="Please enter a topic."
        )

    try:

        result = generate_linkedin_post(topic)

        return result

    except Exception as error:

        print("Generation error:", error)

        raise HTTPException(
            status_code=500,
            detail="Something went wrong while generating the post."
        )
