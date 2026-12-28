from pathlib import Path

from dotenv import load_dotenv    
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.security import APIKeyHeader
from openai import OpenAIError
import secrets
import os
from pydantic import BaseModel, ConfigDict, Field, field_validator

from extractor import extract_claim
from models.claimrecord import ClaimRecord
from usage_store import BudgetExceeded, StoreUnavailable, UsageStore

app = FastAPI(title="Fast API Claim email extractor")

load_dotenv() 

 # the key is checked before extract_claim would load .env
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(key: str | None = Depends(api_key_header)) -> None:
    expected = os.getenv("APP_API_KEY")
    if not expected or not key:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    if not secrets.compare_digest(key.encode("utf-8"), expected.encode("utf-8")):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


MAX_EMAIL_CHARS = 10_000
EXTRACTION_FAILED = "Could not extract a valid claim record from this email"


class EmailIn(BaseModel):
    # Automatically strips leading/trailing spaces & newlines; rejects null (None)
    model_config = ConfigDict(str_strip_whitespace=True)
    
    # Rejects empty or whitespace-only strings ("", "   ", "\n\n") with 422
    email_text: str = Field(min_length=1, max_length=MAX_EMAIL_CHARS)

    @field_validator("email_text")
    @classmethod
    def clean_blank_lines(cls, value: str) -> str:
        cleaned = "\n".join(line.strip() for line in value.splitlines() if line.strip())
        if not cleaned:
            raise ValueError("Email text cannot be blank")
        return cleaned



@app.post("/extract", dependencies=[Depends(require_api_key)])
def extract(body: EmailIn) -> ClaimRecord:
    # The store checks the budget and saves each cost. "api" marks these rows as
    # live traffic, apart from "eval" and "cli" runs.
    store = UsageStore.from_env("api")
    if store is None:
        # Never run the live API without a spending limit.
        raise HTTPException(status_code=503, detail="Cost tracking is not set up")
    try:
        return extract_claim(body.email_text, store)
    except ValueError:
        # Fixed text: the error can contain the model's reply, with claim details.
        raise HTTPException(status_code=422, detail=EXTRACTION_FAILED)
    # 503, not 429: slowing down does not help, the service itself is paused.
    except BudgetExceeded:
        raise HTTPException(status_code=503, detail="Monthly budget reached")
    except StoreUnavailable:
        raise HTTPException(status_code=503, detail="Cost tracking is unavailable")
    except OpenAIError:
               raise HTTPException(status_code=502, detail="Failed to extract claim from AI service")


# Public on purpose: a read-only design document, with no data and no model call.
@app.get("/architecture", include_in_schema=False)
def architecture() -> FileResponse:
    return FileResponse(Path(__file__).parent.parent / "docs" / "architecture.html")
