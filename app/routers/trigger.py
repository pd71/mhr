import uuid
import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..config import YOXA_TRIGGER_URL, YOXA_SECRET

router = APIRouter()


class TriggerBody(BaseModel):
    patient_id: str


@router.post("/trigger")
async def trigger_workflow(body: TriggerBody):
    headers = {
        "X-Yoxa-Deployment-Secret": YOXA_SECRET,
        "Idempotency-Key": str(uuid.uuid4()),
        "Content-Type": "application/json",
    }
    payload = {"trigger_text": body.patient_id}

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(YOXA_TRIGGER_URL, json=payload, headers=headers)

    if resp.status_code >= 400:
        raise HTTPException(status_code=502, detail=f"Yoxa error: {resp.text}")

    return {"status": "triggered", "patient_id": body.patient_id, "yoxa_response": resp.json()}
