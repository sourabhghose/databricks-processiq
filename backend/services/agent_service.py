import json
import logging
import os
import uuid
from collections.abc import AsyncGenerator
from pathlib import Path

from backend.services.delta_service import DeltaService
from backend.services.knowledge_service import KnowledgeService

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).resolve().parent.parent.parent / "prompts" / "interview_system_prompt.txt"


class AgentService:
    def __init__(self, delta_service: DeltaService, knowledge_service: KnowledgeService):
        self.delta = delta_service
        self.knowledge = knowledge_service
        self.model = os.environ.get("SERVING_ENDPOINT_NAME", "claude-sonnet-4-5")

    def _get_client(self):
        from backend.services import get_openai_client
        return get_openai_client()

    def _load_system_prompt(
        self, process_name: str, sme_name: str, sme_role: str, partial_context: str
    ) -> str:
        template = PROMPT_PATH.read_text()
        return template.format(
            process_name=process_name,
            sme_name=sme_name,
            sme_role=sme_role,
            partial_context=partial_context,
        )

    def _build_messages(
        self,
        system_prompt: str,
        history: list[dict],
        new_user_message: str | None = None,
    ) -> list[dict]:
        messages = [{"role": "system", "content": system_prompt}]

        if len(history) > 20:
            early = history[:-10]
            recent = history[-10:]
            summary_text = self._summarize_history(early)
            messages.append({"role": "system", "content": f"Summary of the interview so far: {summary_text}"})
            conversation = recent
        else:
            conversation = history

        for turn in conversation:
            if turn.get("user_message"):
                messages.append({"role": "user", "content": turn["user_message"]})
            if turn.get("agent_message"):
                messages.append({"role": "assistant", "content": turn["agent_message"]})

        if new_user_message:
            messages.append({"role": "user", "content": new_user_message})
        return messages

    def _summarize_history(self, turns: list[dict]) -> str:
        lines = []
        for t in turns:
            if t.get("user_message"):
                lines.append(f"SME: {t['user_message'][:200]}")
            if t.get("agent_message"):
                lines.append(f"Agent: {t['agent_message'][:200]}")
        transcript = "\n".join(lines)

        try:
            resp = self._get_client().chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Summarize this interview conversation concisely, preserving key facts about process steps, owners, systems, decisions, and gaps."},
                    {"role": "user", "content": transcript},
                ],
                max_tokens=512,
                temperature=0,
            )
            return resp.choices[0].message.content
        except Exception:
            return transcript[:1000]

    async def start_interview(self, request) -> dict:
        session_id = str(uuid.uuid4())
        process_id = self.delta.get_process_id(request.process_name) or str(uuid.uuid4())

        ka_context = self.knowledge.retrieve_context_for_process(request.process_name)
        structured_context = self.delta.get_partial_context_structured(request.process_name)
        partial_context = f"{ka_context}\n\n{structured_context}".strip()

        system_prompt = self._load_system_prompt(
            request.process_name, request.sme_name, request.sme_role, partial_context
        )

        if request.followup_mode and request.followup_context:
            opening_prompt = (
                f"This is a follow-up interview for the {request.process_name} process. "
                f"Context from the gap analysis: {request.followup_context}. "
                "Please greet the SME and ask the first targeted follow-up question."
            )
        else:
            opening_prompt = f"Please greet {request.sme_name} and ask the first interview question about the {request.process_name} process."

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": opening_prompt},
        ]

        response = self._get_client().chat.completions.create(
            model=self.model, messages=messages, max_tokens=1024, temperature=0.7
        )
        opening_message = response.choices[0].message.content

        self.delta.write_interview_turn(
            session_id=session_id,
            process_id=process_id,
            process_name=request.process_name,
            sme_email=request.sme_email,
            sme_role=request.sme_role,
            user_message="[INTERVIEW_START]",
            agent_message=opening_message,
        )

        return {
            "session_id": session_id,
            "opening_message": opening_message,
            "retrieved_sources": [],
        }

    async def stream_response(self, request) -> AsyncGenerator[str, None]:
        history = self.delta.get_conversation_history(request.session_id)

        ka_context = self.knowledge.retrieve_context_for_process(request.process_name)
        structured_context = self.delta.get_partial_context_structured(request.process_name)
        partial_context = f"{ka_context}\n\n{structured_context}".strip()

        first_turn = history[0] if history else {}
        sme_name = request.sme_email.split("@")[0]
        system_prompt = self._load_system_prompt(
            request.process_name, sme_name, first_turn.get("sme_role", ""), partial_context
        )

        messages = self._build_messages(system_prompt, history, request.message)

        full_response = ""
        try:
            stream = self._get_client().chat.completions.create(
                model=self.model, messages=messages, max_tokens=1024,
                temperature=0.7, stream=True,
            )
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    text = chunk.choices[0].delta.content
                    full_response += text
                    yield f"data: {text}\n\n"
        except Exception as e:
            logger.error("Streaming error: %s", e)
            yield f"data: I encountered an error. Please try again.\n\n"

        is_complete = "[INTERVIEW_COMPLETE]" in full_response

        process_id = self.delta.get_process_id(request.process_name) or str(uuid.uuid4())
        self.delta.write_interview_turn(
            session_id=request.session_id,
            process_id=process_id,
            process_name=request.process_name,
            sme_email=request.sme_email,
            sme_role="",
            user_message=request.message,
            agent_message=full_response,
            interview_complete=is_complete,
        )

        if is_complete:
            yield "data: [INTERVIEW_COMPLETE]\n\n"

        yield "data: [DONE]\n\n"
