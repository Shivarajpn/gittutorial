from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field

LANGUAGES: dict[str, str] = {
    "ar": "Arabic", "bn": "Bengali", "de": "German", "en": "English", "es": "Spanish",
    "fr": "French", "hi": "Hindi", "id": "Indonesian", "it": "Italian", "ja": "Japanese",
    "kn": "Kannada", "ko": "Korean", "ml": "Malayalam", "mr": "Marathi", "pt": "Portuguese",
    "ru": "Russian", "ta": "Tamil", "te": "Telugu", "th": "Thai", "tr": "Turkish",
    "ur": "Urdu", "vi": "Vietnamese", "zh": "Chinese (Simplified)",
}


def _known_language(value: str) -> str:
    if value not in LANGUAGES:
        raise ValueError("Unsupported language")
    return value


def _bcrypt_length(value: str) -> str:
    if len(value.encode()) > 72:
        raise ValueError("Password is too long")
    return value


Language = Annotated[str, AfterValidator(_known_language)]
Password = Annotated[str, Field(min_length=8), AfterValidator(_bcrypt_length)]
Email = Annotated[EmailStr, AfterValidator(str.lower)]
Name = Annotated[str, Field(min_length=1, max_length=100)]


class RegisterRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False)

    email: Email
    password: Password
    name: Name
    native_language: Language = "en"
    is_adult: Literal[True]


class LoginRequest(BaseModel):
    email: Email
    password: str


class GoogleLoginRequest(BaseModel):
    id_token: str = Field(max_length=8192)
    native_language: Language = "en"
    is_adult: bool = False


class RefreshRequest(BaseModel):
    refresh_token: str


class DeleteAccountRequest(BaseModel):
    """Password accounts send the password. Google accounts send a new ID token."""

    password: str = ""
    id_token: str = Field(default="", max_length=8192)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"


class UserUpdate(BaseModel):
    name: Name | None = None
    native_language: Language | None = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str
    native_language: str
    has_password: bool
