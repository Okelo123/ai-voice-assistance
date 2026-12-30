import json
import re
from dataclasses import dataclass


_EMAIL_PATTERN = re.compile(
    r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
    re.IGNORECASE
)
_PHONE_PATTERN = re.compile(r"(?<!\w)\+?\d[\d\s().-]{5,}\d(?!\w)")
_PREFERRED_TIME_PATTERN = re.compile(
    r"\b(?:"
    r"(?:today|tomorrow|tonight|this\s+(?:morning|afternoon|evening)|"
    r"(?:next\s+)?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday))"
    r"(?:\s+(?:at|around|after|before)\s+\d{1,2}(?::\d{2})?\s*"
    r"(?:a\.?m\.?|p\.?m\.?)?)?"
    r"|(?:at|around|after|before)\s+\d{1,2}(?::\d{2})?\s*"
    r"(?:a\.?m\.?|p\.?m\.?)?"
    r")\b",
    re.IGNORECASE,
)
_EXPLICIT_NAME_PATTERN = re.compile(
    r"\bmy name is\s+(.+?)(?=,|;|\.|\band\b|\bbut\b|$)",
    re.IGNORECASE
)
_SIMPLE_NAME_PATTERN = re.compile(
    r"[A-Za-z][A-Za-z'’-]*(?:\s+[A-Za-z][A-Za-z'’-]*){0,2}"
)
_NAME_RESPONSE_PREFIX_PATTERN = re.compile(
    r"^(?:i am|i'm|this is)\s+",
    re.IGNORECASE,
)
_SERVICE_TERMS_TO_IGNORE = {
    "and",
    "application",
    "applications",
    "assistant",
    "assistants",
    "customer",
    "development",
    "engineering",
    "service",
    "services",
    "solution",
    "solutions",
    "support",
    "technical",
}


@dataclass
class CustomerMemory:
    name: str | None = None
    phone: str | None = None
    email: str | None = None
    interest: str | None = None
    requested_callback: bool | None = None
    preferred_time: str | None = None


class ConversationMemory:
    def __init__(self) -> None:
        self.customer = CustomerMemory()
        self.messages: list[dict[str, str]] = []
        self._pending_field: str | None = None
        self.callback_intake_active = False

    def add_user_message(self, text: str, services: list[str]) -> None:
        pending_field = self._pending_field
        self._update_callback_intake(text)
        self._remember_customer_details(text, services, pending_field)
        safe_text = self._redact_personal_details(text)

        if pending_field == "name":
            safe_text = "[customer responded to a name request]"
        elif pending_field == "phone" and self.customer.phone:
            safe_text = "[customer provided their phone number]"
        elif pending_field == "email" and self.customer.email:
            safe_text = "[customer provided their email address]"
        elif pending_field == "preferred_time" and self.customer.preferred_time:
            safe_text = "[customer provided a preferred callback time]"

        self.messages.append({"role": "user", "content": safe_text})
        self._pending_field = None

    def add_assistant_message(self, text: str) -> None:
        safe_text = text
        for personal_value in (
            self.customer.name,
            self.customer.phone,
            self.customer.email,
            self.customer.preferred_time,
        ):
            if personal_value:
                safe_text = re.sub(
                    re.escape(personal_value),
                    "[personal detail redacted]",
                    safe_text,
                    flags=re.IGNORECASE,
                )

        self.messages.append({"role": "assistant", "content": safe_text})
        self._pending_field = self._get_pending_field(text)

    def answer_memory_question(self, text: str) -> str | None:
        normalized = text.casefold()
        asks_name = re.search(
            r"\bwhat(?:'s| is) my name\b"
            r"|\bwhat did i say my name (?:was|is)\b"
            r"|\bdo you remember my name\b",
            normalized,
        )
        if asks_name:
            if self.customer.name:
                return f"You told me your name is {self.customer.name}."
            return "You haven't told me your name yet."

        return None

    def next_missing_detail(self) -> str | None:
        if not self.callback_intake_active:
            return None

        if self.customer.name is None:
            return "name"
        if self.customer.phone is None:
            return "phone"
        if self.customer.interest is None:
            return "interest"
        if self.customer.requested_callback is None:
            return "callback_preference"
        if (
            self.customer.requested_callback
            and self.customer.preferred_time is None
        ):
            return "preferred_time"
        return None

    def model_messages(self, system_prompt: str) -> list[dict[str, str]]:
        profile_status = {
            "callback_intake_active": self.callback_intake_active,
            "name_collected": self.customer.name is not None,
            "phone_collected": self.customer.phone is not None,
            "email_collected": self.customer.email is not None,
            "interest": self.customer.interest,
            "callback_requested": self.customer.requested_callback,
            "preferred_time_collected": self.customer.preferred_time is not None,
            "next_missing_detail": self.next_missing_detail(),
            "retention": "current conversation only",
        }
        contextual_prompt = (
            f"{system_prompt}\n\n"
            "Customer details collected in this conversation "
            "(contact values are kept locally and omitted):\n"
            f"{json.dumps(profile_status, ensure_ascii=False)}"
        )
        return [
            {"role": "system", "content": contextual_prompt},
            *self.messages,
        ]

    def _remember_customer_details(
        self,
        text: str,
        services: list[str],
        pending_field: str | None,
    ) -> None:
        name_match = _EXPLICIT_NAME_PATTERN.search(text)
        if name_match:
            self.customer.name = name_match.group(1).strip()
        elif pending_field == "name":
            candidate = text.strip().strip(" ,.;")
            candidate = _NAME_RESPONSE_PREFIX_PATTERN.sub("", candidate)
            candidate = candidate.strip(" ,.;")
            if _SIMPLE_NAME_PATTERN.fullmatch(candidate):
                self.customer.name = candidate

        email_match = _EMAIL_PATTERN.search(text)
        if email_match:
            self.customer.email = email_match.group(0)

        for phone_match in _PHONE_PATTERN.finditer(text):
            digits = re.sub(r"\D", "", phone_match.group(0))
            if 7 <= len(digits) <= 15:
                self.customer.phone = phone_match.group(0).strip()
                break

        self.customer.interest = (
            self._match_service(text, services) or self.customer.interest
        )

        if self.callback_intake_active or pending_field == "preferred_time":
            time_match = _PREFERRED_TIME_PATTERN.search(text)
            if time_match:
                self.customer.preferred_time = time_match.group(0).strip()
            elif re.search(r"\b(any time|anytime|no preference)\b", text, re.I):
                self.customer.preferred_time = "No preference"

        if re.search(
            r"\b(?:don't|do not|no|not)\s+(?:want|need|request)\b.{0,30}"
            r"\b(callback|call back|follow[- ]?up)\b",
            text,
            re.IGNORECASE,
        ):
            self.customer.requested_callback = False
        elif re.search(
            r"\b(callback|call me back|call back|follow[- ]?up)\b",
            text,
            re.IGNORECASE,
        ):
            self.customer.requested_callback = True
        elif pending_field == "callback":
            answer = text.casefold().strip(" .,!?")
            if answer in {"yes", "yeah", "yep", "please", "sure"}:
                self.customer.requested_callback = True
            elif answer in {"no", "nope", "not now"}:
                self.customer.requested_callback = False

    def _update_callback_intake(self, text: str) -> None:
        normalized = text.casefold()
        declined_callback = re.search(
            r"\b(?:don't|do not|no|not interested in)\b.{0,30}"
            r"\b(callback|call back|follow[- ]?up)\b",
            normalized,
        )
        requests_brian = re.search(
            r"\b(?:need|speak|talk|call|reach|contact|get|connect)\b"
            r".{0,35}\bbrian\b"
            r"|\bbrian\b.{0,35}\b(?:available|appointment|call|speak|talk)\b",
            normalized,
        )
        requests_appointment = re.search(
            r"\b(appointment|schedule|book a time)\b",
            normalized,
        )
        requests_callback = re.search(
            r"\b(callback|call me back|call back|follow[- ]?up)\b",
            normalized,
        )

        if requests_brian or requests_appointment or (
            requests_callback and not declined_callback
        ):
            self.callback_intake_active = True

    @staticmethod
    def _match_service(text: str, services: list[str]) -> str | None:
        normalized = text.casefold()
        for service in services:
            terms = re.findall(r"[a-z0-9]+", service.casefold())
            significant_terms = [
                term for term in terms
                if (
                    len(term) > 3 or term in {"ai", "iot"}
                ) and term not in _SERVICE_TERMS_TO_IGNORE
            ]
            if any(
                re.search(rf"\b{re.escape(term)}\b", normalized)
                for term in significant_terms
            ):
                return service
        return None

    @staticmethod
    def _get_pending_field(text: str) -> str | None:
        questions = re.findall(r"[^?]*\?", text)
        if not questions:
            return None

        normalized = questions[-1].casefold()
        if re.search(r"\b(what time|preferred time|convenient time)\b", normalized):
            return "preferred_time"
        if "email" in normalized:
            return "email"
        if re.search(r"\b(phone|mobile|phone number)\b", normalized):
            return "phone"
        if re.search(r"\bname\b", normalized):
            return "name"
        if "callback" in normalized or "call back" in normalized:
            return "callback"
        if re.search(
            r"\b(service|purpose|assistance|help|what do you need|"
            r"what are you looking for)\b",
            normalized,
        ):
            return "interest"
        return None

    @staticmethod
    def _redact_personal_details(text: str) -> str:
        redacted = _EXPLICIT_NAME_PATTERN.sub(
            "my name is [name redacted]",
            text,
        )
        redacted = _EMAIL_PATTERN.sub("[email redacted]", redacted)
        redacted = _PREFERRED_TIME_PATTERN.sub(
            "[preferred time redacted]",
            redacted,
        )

        def redact_phone(match: re.Match[str]) -> str:
            digits = re.sub(r"\D", "", match.group(0))
            if 7 <= len(digits) <= 15:
                return "[phone redacted]"
            return match.group(0)

        return _PHONE_PATTERN.sub(redact_phone, redacted)
