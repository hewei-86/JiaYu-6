from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field, StringConstraints, model_validator


class DemoLoginRequest(BaseModel):
    nickname: str | None = Field(default=None, max_length=40)
    handle: str | None = Field(default=None, max_length=64)


class AdminLoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=60)
    password: str = Field(min_length=1, max_length=200)


class NailDesignIn(BaseModel):
    color_code: str
    color_name: str
    hex: str
    finish: str = "gloss"
    decor: str = "none"


def validate_nail_hands(nails: dict) -> dict:
    if not isinstance(nails, dict):
        raise ValueError("nails must be an object")
    for hand in ("left", "right"):
        if hand not in nails:
            continue
        entries = nails[hand]
        if not isinstance(entries, list) or any(
            not isinstance(nail, dict) or ("finish" in nail and not isinstance(nail["finish"], str))
            for nail in entries
        ):
            raise ValueError(f"{hand} must contain a list of nail designs with string finishes")
    return nails


NailHands = Annotated[dict, AfterValidator(validate_nail_hands)]


class LookCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    subtitle: str = ""
    shape: str = "almond"
    nails: NailHands | None = None
    client_key: str | None = Field(default=None, min_length=1, max_length=96, pattern=r"^[A-Za-z0-9_-]+$")


class ProfileUpdateRequest(BaseModel):
    nickname: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    bio: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
    avatar_data: str | None = Field(default=None, max_length=2_800_000)


class PostCreateRequest(BaseModel):
    look_id: int | None = None
    name: str = Field(default="我的一套十指", max_length=80)
    subtitle: str = ""
    shape: str = "almond"
    title: str = Field(min_length=1, max_length=80)
    caption: str = Field(default="", max_length=1000)
    tags: list[str] = Field(default_factory=list)
    nails: NailHands | None = None
    images: list[str] = Field(default_factory=list, max_length=9)


class MessageCreateRequest(BaseModel):
    content: str = Field(default="", max_length=1000)
    kind: str = Field(default="text", pattern="^(text|post)$")
    post_id: int | None = None


class ConversationCreateRequest(BaseModel):
    peer_id: int


class ImageUploadRequest(BaseModel):
    data: str = Field(min_length=32, max_length=20_000_000)


class CommentCreateRequest(BaseModel):
    content: str = Field(min_length=1, max_length=500)


class AssistantMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=1000)


def validate_snapshot(snapshot: dict) -> dict:
    if snapshot.get("nails") is not None:
        validate_nail_hands(snapshot["nails"])
    return snapshot


LookSnapshot = Annotated[dict, AfterValidator(validate_snapshot)]


class TryonJobRequest(BaseModel):
    hand_asset_url: str | None = None
    reference_asset_url: str | None = None
    look_snapshot: LookSnapshot = Field(default_factory=dict)
    fidelity_settings: dict = Field(default_factory=dict)


class AdminUserPatch(BaseModel):
    status: str | None = Field(default=None, pattern="^(active|disabled|deleted)$")
    generation_quota: int | None = Field(default=None, ge=0, le=1000)


class AdminPostPatch(BaseModel):
    status: str | None = Field(default=None, pattern="^(published|hidden|deleted|draft)$")
    featured: bool | None = None


class AdminCommentPatch(BaseModel):
    status: str = Field(pattern="^(published|hidden|deleted)$")


class AdminReportPatch(BaseModel):
    status: str = Field(pattern="^(pending|resolved|rejected)$")
    hide_target: bool = False
    note: str = Field(default="", max_length=500)


class ColorCreateRequest(BaseModel):
    is_new: bool = False
    brand: str = "NAILTALE"
    code: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=1, max_length=60)
    hex: str = Field(pattern="^#[0-9a-fA-F]{6}$")
    color_family: str = "nude"
    finish: str = "gloss"
    status: str = "active"
    sort_order: int = 0


class ColorUpdateRequest(BaseModel):
    is_new: bool | None = None
    brand: str | None = None
    name: str | None = None
    hex: str | None = Field(default=None, pattern="^#[0-9a-fA-F]{6}$")
    color_family: str | None = None
    finish: str | None = None
    status: str | None = Field(default=None, pattern="^(active|hidden)$")
    sort_order: int | None = None


class AiTryonCreateRequest(BaseModel):
    request_key: str | None = Field(default=None, pattern=r"^[a-z0-9-]{16,64}$")
    hand_image: str = Field(min_length=100)
    reference_image: str | None = Field(default=None, min_length=100)
    design_hand: Literal["left", "right"] | None = None
    prompt: str = Field(default="", max_length=800)
    look_snapshot: LookSnapshot = Field(default_factory=dict)
    shape: str = "almond"

    @model_validator(mode="after")
    def validate_reference(self):
        if (self.reference_image is None) == (self.design_hand is None):
            raise ValueError("请使用一张美甲参考图，或选择一只手的已保存设计")
        return self


class AiTryonPublishRequest(BaseModel):
    request_key: str | None = Field(default=None, min_length=1, max_length=80)
    title: str = Field(default="AI 一键穿戴", min_length=1, max_length=80)
    caption: str = Field(default="", max_length=1000)
    tags: list[str] = Field(default_factory=list)


class PostDraftRequest(BaseModel):
    client_key: str | None = Field(default=None, min_length=1, max_length=96)
    title: str = Field(default="", max_length=80)
    caption: str = Field(default="", max_length=1000)
    tags: list[str] = Field(default_factory=list)
    images: list[str] = Field(default_factory=list, max_length=9)
    look_id: int | None = None
    ai_job_id: int | None = None
    source: str = Field(default="manual", pattern="^(manual|ai-tryon|design)$")


class TryonDraftRequest(BaseModel):
    title: str = Field(default="", max_length=80)
    caption: str = Field(default="", max_length=1000)
    tags: list[str] = Field(default_factory=list)
