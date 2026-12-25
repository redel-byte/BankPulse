from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException

from bankpulse.core.config import settings
from bankpulse.core.rbac import require_roles
from bankpulse.role.role_model import RoleName

from .assistant_schema import (
    AssistantAnswer,
    AssistantQuestion,
)
from .assistant_service import (
    AssistantService,
    LLMAssistantService,
)

router = APIRouter(prefix="/assistant", tags=["Assistant"])


def get_assistant_service() -> AssistantService:
    api_key = settings.api_key.get_secret_value()
    if not all(value.strip() for value in (settings.api_url, api_key, settings.model)):
        raise HTTPException(status_code=503, detail="Assistant is not configured")
    return LLMAssistantService(
        api_url=settings.api_url,
        api_key=api_key,
        model=settings.model,
    )


@router.post(
    "/chat",
    response_model=AssistantAnswer,
    dependencies=[
        Depends(require_roles((RoleName.CLIENT, RoleName.GESTIONNAIRE, RoleName.ADMIN)))
    ],
)
async def chat(
    payload: AssistantQuestion,
    service: Annotated[AssistantService, Depends(get_assistant_service)],
) -> AssistantAnswer:
    try:
        answer = await service.ask(payload.question)
    except (
        httpx.HTTPError,
        httpx.InvalidURL,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
    ):
        raise HTTPException(
            status_code=502,
            detail="Assistant service unavailable",
        ) from None

    return AssistantAnswer(answer=answer)
