"""
@Author: Grey
@Time: 2026/12/29
@Desc: Define SQLAlchemy ORM models for business and Agent persistence.
       定义业务数据与 Agent 持久化所需的 SQLAlchemy ORM 模型。
"""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    ForeignKey,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


# 所有 ORM 模型共同继承的声明式基类。
# SQLAlchemy 会通过它收集模型定义，并生成 Base.metadata。
class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# Enumerations / 枚举类型
# ---------------------------------------------------------------------------

# StrEnum 同时具备字符串和枚举成员的特性。
# 用枚举约束状态和类型，避免业务代码随意传入不合法字符串。
class Platform(StrEnum):
    DOUYIN = "douyin"
    TAOBAO = "taobao"
    TMALL = "tmall"
    PINUODUODU = "pinduoduo"
    JD = "jd"
    TIKTOK_SHOP = "tiktok_shop"
    AMAZON = "amazon"
    OTHER = "other"


# 创意方案的内容类型。
class CreativePlanType(StrEnum):
    MAIN_IMAGE = "main_image"
    VIDEO_SCRIPT = "video_script"
    TITLE = "title"
    DETAIL = "detail"


# 创意方案生命周期状态。
class CreativePlanStatus(StrEnum):
    DRAFT = "draft"
    SELECTED = "selected"
    ARCHIVED = "archived"


# 素材生成任务的类型。
class GenerationJobKind(StrEnum):
    MAIN_IMAGE_ASSET = "main_image_asset"
    VIDEO_ASSET = "video_asset"


# 素材生成任务的生命周期状态。
class GenerationJobStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


# Agent 一次运行的执行状态。
class AgentRunStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    AWAITING_REVIEW = "awaiting_review"
    RESUME_QUEUED = "resume_queued"
    COMPLETED = "completed"
    REJECTED = "rejected"
    FAILED = "failed"
    CANCELLED = "cancelled"


# 人工审核 Agent 运行结果时允许作出的决定。
class AgentReviewDecision(StrEnum):
    APPROVE = "approve"
    EDIT_AND_APPROVE = "edit_and_approve"
    REJECT = "reject"


# 工作空间状态。
class WorkspaceStatus(StrEnum):
    ACTIVE = "active"
    ARCHIVED = "archived"


# 工作空间成员关系状态。
class MembershipStatus(StrEnum):
    ACTIVE = "active"
    DISABLED = "disabled"


# Agent 对话状态。
class AgentConversationStatus(StrEnum):
    ACTIVE = "active"
    ARCHIVED = "archived"


# Agent 任务状态。Task 表示业务目标，不等同于一次具体运行 Run。
class AgentTaskStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


# Agent 操作审批状态。
class AgentApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


# Agent 操作风险等级，供权限控制和审批策略使用。
class AgentRiskLevel(StrEnum):
    R0 = "R0"
    R1 = "R1"
    R2 = "R2"
    R3 = "R3"


# Agent 记忆状态。
class AgentMemoryStatus(StrEnum):
    ACTIVE = "active"
    REVOKED = "revoked"
    EXPIRED = "expired"


# Outbox 事件发布状态。
class OutboxEventStatus(StrEnum):
    PENDING = "pending"
    PUBLISHED = "published"
    FAILED = "failed"


# 模型供应商配置的用途类型。
class ModelTarget(StrEnum):
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"


# 用户在系统中的角色。
class UserRole(StrEnum):
    OWNER = "owner"
    OPERATOR = "operator"
    VIEWER = "viewer"


# 用户账号状态。
class UserStatus(StrEnum):
    ACTIVE = "active"
    DISABLED = "disabled"


# 店铺状态。
class StoreStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    CLOSED = "closed"


# 第三方平台账号授权状态。
class PlatformAccountStatus(StrEnum):
    ACTIVE = "active"
    EXPIRED = "expired"
    DISABLED = "disabled"


# SKU 状态。
class ProductSkuStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


# 库存流水类型，用于区分入库、出库、调整、锁定和释放。
class InventoryMovementType(StrEnum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"
    ADJUSTMENT = "adjustment"
    LOCK = "lock"
    RELEASE = "release"


def enum_values(enum_class: type[StrEnum]) -> list[str]:
    """Return enum values for SQLAlchemy Enum columns.
    返回 SQLAlchemy Enum 字段使用的枚举值。
    """
    # 遍历枚举成员，提取其 value 字符串，而不是成员名称。
    return [item.value for item in enum_class]


# ---------------------------------------------------------------------------
# Common fields / 公共字段
# ---------------------------------------------------------------------------

# Mixin 是可复用字段集合，不单独映射成数据库表。
# 继承它的模型都会获得 created_at 和 updated_at 两个字段。
class TimestampMixin:
    # 创建时间由数据库的当前时间生成。
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    # 更新时间在插入时生成，ORM 更新对象时由 onupdate 更新。
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


# ---------------------------------------------------------------------------
# Product and store / 商品与店铺
# ---------------------------------------------------------------------------

# 商品是电商运营的核心实体。
# 诊断、竞品、创意、广告、素材、库存等业务围绕商品建立关联。
class Product(TimestampMixin, Base):
    # 指定数据库表名。
    __tablename__ = "products"

    # primary_key：主键；index：为该字段建立索引。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # workspace_id：所属工作空间；允许为空，便于兼容尚未绑定工作空间的数据。
    # ForeignKey 指向 workspaces 表的 id 字段。
    workspace_id: Mapped[int | None] = mapped_column(ForeignKey("workspaces.id"), index=True)

    # 商品所属店铺，允许暂时不关联店铺。
    store_id: Mapped[int | None] = mapped_column(ForeignKey("stores.id"), index=True)

    # 商品名称，最多 255 个字符；不能为空并建立索引。
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # 商品所属平台；values_callable 指定数据库保存枚举的 value。
    # default 仅在创建对象未指定该字段时提供默认值。
    platform: Mapped[Platform] = mapped_column(
        Enum(Platform, values_callable=enum_values),
        default=Platform.DOUYIN,
    )

    # 商品类目、售价和成本；允许为空。
    category: Mapped[str | None] = mapped_column(String(120))
    price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    cost: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    # 面向的目标人群和商品卖点。
    target_audience: Mapped[str | None] = mapped_column(Text)
    selling_points: Mapped[list[str]] = mapped_column(JSON, default=list)

    # 商品链接、平台商品 ID、平台侧状态和商品图片地址。
    product_url: Mapped[str | None] = mapped_column(String(1024))
    external_product_id: Mapped[str | None] = mapped_column(String(120), index=True)
    platform_status: Mapped[str | None] = mapped_column(String(50))
    images: Mapped[list[str]] = mapped_column(JSON, default=list)

    # relationship 定义 ORM 对象之间的关联，不会单独创建数据库字段。
    # back_populates 与 Store.products 配对，建立双向关系。
    store: Mapped["Store | None"] = relationship(back_populates="products")

    # 一个商品可以有多个 SKU。
    # cascade="all, delete-orphan" 表示删除商品时级联删除其从属 SKU。
    # order_by 按 SKU 创建时间倒序排列。
    skus: Mapped[list["ProductSku"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="ProductSku.created_at.desc()",
    )

    # 商品的平台映射记录。
    platform_mappings: Mapped[list["PlatformProductMapping"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
    )

    # 商品关联的竞品资料。
    competitors: Mapped[list["Competitor"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
    )

    # 商品关联的竞品监控任务，按创建时间倒序排列。
    competitor_monitors: Mapped[list["CompetitorMonitor"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="CompetitorMonitor.created_at.desc()",
    )

    # 商品关联的创意方案。
    creative_plans: Mapped[list["CreativePlan"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
    )

    # 商品关联的经营表现记录。
    performance_records: Mapped[list["PerformanceRecord"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
    )

    # 商品关联的经营复盘报告。
    review_reports: Mapped[list["ReviewReport"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
    )

    # 商品关联的广告建议，按创建时间倒序排列。
    ad_recommendations: Mapped[list["AdRecommendation"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="AdRecommendation.created_at.desc()",
    )

    # 商品关联的广告实验，按创建时间倒序排列。
    ad_experiments: Mapped[list["AdExperiment"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="AdExperiment.created_at.desc()",
    )

    # 商品关联的推广链接，按创建时间倒序排列。
    promotion_links: Mapped[list["PromotionLink"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="PromotionLink.created_at.desc()",
    )

    # 商品关联的推广链接点击记录。
    promotion_link_clicks: Mapped[list["PromotionLinkClick"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
    )

    # 商品关联的生成素材，按创建时间倒序排列。
    generated_assets: Mapped[list["GeneratedAsset"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="GeneratedAsset.created_at.desc()",
    )

    # 商品关联的诊断记录，按创建时间倒序排列。
    diagnoses: Mapped[list["ProductDiagnosis"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="ProductDiagnosis.created_at.desc()",
    )

    # 商品关联的素材生成任务，按创建时间倒序排列。
    generation_jobs: Mapped[list["GenerationJob"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="GenerationJob.created_at.desc()",
    )

    # 商品关联的公开链接解析任务，按创建时间倒序排列。
    public_link_parse_tasks: Mapped[list["PublicLinkParseTask"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="PublicLinkParseTask.created_at.desc()",
    )

    # 商品关联的 Agent 运行记录，按创建时间倒序排列。
    agent_runs: Mapped[list["AgentRun"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="AgentRun.created_at.desc()",
    )

    # 商品关联的 Agent 运行记录，按创建时间倒序排列。
    agent_runs: Mapped[list["AgentRun"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="AgentRun.created_at.desc()",
    )


# 模型供应商配置：分别保存文本、图片和视频模型的供应商及调用参数。
class ModelProviderSetting(TimestampMixin, Base):
    __tablename__ = "model_provider_settings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # target 唯一，保证每种用途只有一条当前配置。
    target: Mapped[ModelTarget] = mapped_column(
        Enum(ModelTarget, values_callable=enum_values),
        nullable=False,
        unique=True,
        index=True,
    )
    provider: Mapped[str | None] = mapped_column(String(50))
    base_url: Mapped[str | None] = mapped_column(String(1024))

    # API Key 属于敏感配置，实际使用时还需要配合加密和访问控制。
    api_key: Mapped[str | None] = mapped_column(Text)

    model: Mapped[str | None] = mapped_column(String(120))
    size: Mapped[str | None] = mapped_column(String(50))
    duration: Mapped[int | None]
    workspace_id: Mapped[str | None] = mapped_column(String(120))
    poll_interval_seconds: Mapped[int | None]
    poll_max_attempts: Mapped[int | None]


# 系统用户账号。
class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # email 唯一且不能为空，用作用户登录标识。
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)

    # role 表示用户角色；status 表示账号是否可用。
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, values_callable=enum_values),
        default=UserRole.OPERATOR,
        nullable=False,
        index=True,
    )
    status: Mapped[UserStatus] = mapped_column(
        Enum(UserStatus, values_callable=enum_values),
        default=UserStatus.ACTIVE,
        nullable=False,
        index=True,
    )

    # 保存密码哈希，不保存用户密码明文。
    password_hash: Mapped[str | None] = mapped_column(String(255))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# 工作空间是多租户数据隔离的主要边界。
class Workspace(TimestampMixin, Base):
    __tablename__ = "workspaces"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # slug 是工作空间的唯一标识，适合用于 URL 或内部引用。
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[WorkspaceStatus] = mapped_column(
        Enum(WorkspaceStatus, values_callable=enum_values),
        default=WorkspaceStatus.ACTIVE,
        nullable=False,
        index=True,
    )

    # JSON 用于保存工作空间级别的扩展设置。
    settings: Mapped[dict] = mapped_column(JSON, default=dict)


# 用户与工作空间之间的多对多关联表，同时保存用户在该工作空间中的角色。
class WorkspaceMembership(TimestampMixin, Base):
    __tablename__ = "workspace_memberships"

    # 联合唯一约束：同一个用户不能重复加入同一个工作空间。
    __table_args__ = (
        UniqueConstraint("workspace_id", "user_id", name="uq_workspace_membership"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)

    # 这里的 role 是工作空间内角色，不一定等同于用户的全局角色。
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, values_callable=enum_values),
        default=UserRole.OPERATOR,
        nullable=False,
        index=True,
    )
    status: Mapped[MembershipStatus] = mapped_column(
        Enum(MembershipStatus, values_callable=enum_values),
        default=MembershipStatus.ACTIVE,
        nullable=False,
        index=True,
    )


# 店铺实体，归属于工作空间，并对应一个电商平台。
class Store(TimestampMixin, Base):
    __tablename__ = "stores"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    workspace_id: Mapped[int | None] = mapped_column(ForeignKey("workspaces.id"), index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    platform: Mapped[Platform] = mapped_column(
        Enum(Platform, values_callable=enum_values),
        nullable=False,
        index=True,
    )
    status: Mapped[StoreStatus] = mapped_column(
        Enum(StoreStatus, values_callable=enum_values),
        default=StoreStatus.ACTIVE,
        nullable=False,
        index=True,
    )
    external_store_id: Mapped[str | None] = mapped_column(String(120), index=True)
    owner_name: Mapped[str | None] = mapped_column(String(120))
    note: Mapped[str | None] = mapped_column(Text)

    # 一个店铺可以关联多个商品。
    products: Mapped[list[Product]] = relationship(
        back_populates="store",
        order_by="Product.created_at.desc()",
    )

    # 一个店铺可以关联多个平台账号。
    platform_accounts: Mapped[list["PlatformAccount"]] = relationship(
        back_populates="store",
        cascade="all, delete-orphan",
    )


# 店铺在第三方电商平台上的授权账号信息。
class PlatformAccount(TimestampMixin, Base):
    __tablename__ = "platform_accounts"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"), nullable=False, index=True)
    platform: Mapped[Platform] = mapped_column(
        Enum(Platform, values_callable=enum_values),
        nullable=False,
        index=True,
    )
    account_name: Mapped[str] = mapped_column(String(255), nullable=False)
    external_account_id: Mapped[str | None] = mapped_column(String(120), index=True)
    status: Mapped[PlatformAccountStatus] = mapped_column(
        Enum(PlatformAccountStatus, values_callable=enum_values),
        default=PlatformAccountStatus.ACTIVE,
        nullable=False,
        index=True,
    )

    # 保存授权相关的非固定结构元数据。
    auth_metadata: Mapped[dict] = mapped_column(JSON, default=dict)
    note: Mapped[str | None] = mapped_column(Text)

    store: Mapped[Store] = relationship(back_populates="platform_accounts")


# ---------------------------------------------------------------------------
# SKU and inventory / SKU 与库存
# ---------------------------------------------------------------------------

# SKU 是商品的具体规格单元，例如颜色、尺寸不同的商品规格。
class ProductSku(TimestampMixin, Base):
    __tablename__ = "product_skus"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False, index=True)
    sku_code: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    # attributes 保存规格组合，例如颜色、尺寸等键值数据。
    attributes: Mapped[dict] = mapped_column(JSON, default=dict)
    price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    cost: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    status: Mapped[ProductSkuStatus] = mapped_column(
        Enum(ProductSkuStatus, values_callable=enum_values),
        default=ProductSkuStatus.ACTIVE,
        nullable=False,
        index=True,
    )

    product: Mapped[Product] = relationship(back_populates="skus")

    # 每个 SKU 对应一个当前库存快照。
    inventory_item: Mapped["InventoryItem | None"] = relationship(
        back_populates="sku",
        cascade="all, delete-orphan",
    )

    # 一个 SKU 可以产生多条库存变化流水。
    inventory_movements: Mapped[list["InventoryMovement"]] = relationship(
        back_populates="sku",
        order_by="InventoryMovement.created_at.desc()",
    )

    # SKU 可以对应不同平台上的外部商品规格 ID。
    platform_mappings: Mapped[list["PlatformProductMapping"]] = relationship(
        back_populates="sku",
        cascade="all, delete-orphan",
    )


# 当前库存快照，记录某个 SKU 此刻的库存数量。
class InventoryItem(TimestampMixin, Base):
    __tablename__ = "inventory_items"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # unique=True 保证一个 SKU 只有一条库存快照记录。
    sku_id: Mapped[int] = mapped_column(
        ForeignKey("product_skus.id"),
        nullable=False,
        unique=True,
        index=True,
    )

    # quantity 是实际库存数量；locked_quantity 是已锁定、暂不可自由使用的数量。
    quantity: Mapped[int] = mapped_column(default=0, nullable=False)
    locked_quantity: Mapped[int] = mapped_column(default=0, nullable=False)

    # 库存低于或达到预警阈值时，可由业务服务触发库存预警。
    warning_threshold: Mapped[int] = mapped_column(default=0, nullable=False)
    location: Mapped[str | None] = mapped_column(String(120))

    sku: Mapped[ProductSku] = relationship(back_populates="inventory_item")
    movements: Mapped[list["InventoryMovement"]] = relationship(
        back_populates="inventory_item",
        cascade="all, delete-orphan",
        order_by="InventoryMovement.created_at.desc()",
    )


# 库存流水：记录库存变化的原因、变化前后数量和操作信息。
class InventoryMovement(TimestampMixin, Base):
    __tablename__ = "inventory_movements"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    inventory_item_id: Mapped[int] = mapped_column(
        ForeignKey("inventory_items.id"),
        nullable=False,
        index=True,
    )
    sku_id: Mapped[int] = mapped_column(ForeignKey("product_skus.id"), nullable=False, index=True)
    movement_type: Mapped[InventoryMovementType] = mapped_column(
        Enum(InventoryMovementType, values_callable=enum_values),
        nullable=False,
        index=True,
    )

    # quantity_delta 表示实际库存变化量；locked_delta 表示锁定库存变化量。
    quantity_delta: Mapped[int] = mapped_column(nullable=False)
    locked_delta: Mapped[int] = mapped_column(default=0, nullable=False)

    # 保存变更前后的数值，便于审计和追溯。
    before_quantity: Mapped[int] = mapped_column(nullable=False)
    after_quantity: Mapped[int] = mapped_column(nullable=False)
    before_locked_quantity: Mapped[int] = mapped_column(nullable=False)
    after_locked_quantity: Mapped[int] = mapped_column(nullable=False)

    # reason 记录变化原因；reference 字段可关联订单、任务等业务来源。
    reason: Mapped[str | None] = mapped_column(String(255))
    reference_type: Mapped[str | None] = mapped_column(String(50))
    reference_id: Mapped[str | None] = mapped_column(String(120))
    operator_name: Mapped[str | None] = mapped_column(String(120))

    inventory_item: Mapped[InventoryItem] = relationship(back_populates="movements")
    sku: Mapped[ProductSku] = relationship(back_populates="inventory_movements")


# 内部商品/SKU 与第三方平台商品/SKU 的映射关系。
class PlatformProductMapping(TimestampMixin, Base):
    __tablename__ = "platform_product_mappings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    store_id: Mapped[int | None] = mapped_column(ForeignKey("stores.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False, index=True)
    sku_id: Mapped[int | None] = mapped_column(ForeignKey("product_skus.id"), index=True)
    platform: Mapped[Platform] = mapped_column(
        Enum(Platform, values_callable=enum_values),
        nullable=False,
        index=True,
    )
    external_product_id: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    external_sku_id: Mapped[str | None] = mapped_column(String(120), index=True)
    listing_url: Mapped[str | None] = mapped_column(String(1024))
    status: Mapped[str | None] = mapped_column(String(50))

    # 保存平台返回的原始结构化信息，便于后续兼容不同平台字段。
    raw_payload: Mapped[dict] = mapped_column(JSON, default=dict)

    store: Mapped[Store | None] = relationship()
    product: Mapped[Product] = relationship(back_populates="platform_mappings")
    sku: Mapped[ProductSku | None] = relationship(back_populates="platform_mappings")


# ---------------------------------------------------------------------------
# Competitor research / 竞品研究
# ---------------------------------------------------------------------------

# 竞品基础信息，与自身商品 Product 分开建模。
class Competitor(TimestampMixin, Base):
    __tablename__ = "competitors"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    platform: Mapped[Platform] = mapped_column(
        Enum(Platform, values_callable=enum_values),
        default=Platform.DOUYIN,
    )
    url: Mapped[str | None] = mapped_column(String(1024))
    price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    sales_hint: Mapped[str | None] = mapped_column(String(255))
    title: Mapped[str | None] = mapped_column(String(255))
    main_image: Mapped[str | None] = mapped_column(String(1024))
    selling_points: Mapped[list[str]] = mapped_column(JSON, default=list)
    review_keywords: Mapped[list[str]] = mapped_column(JSON, default=list)

    product: Mapped[Product] = relationship(back_populates="competitors")
    monitors: Mapped[list["CompetitorMonitor"]] = relationship(
        back_populates="competitor",
        cascade="all, delete-orphan",
    )


# 竞品监控任务：定义监控频率、下次检查时间和最近一次快照。
class CompetitorMonitor(TimestampMixin, Base):
    __tablename__ = "competitor_monitors"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False, index=True)
    competitor_id: Mapped[int] = mapped_column(ForeignKey("competitors.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), default="active", nullable=False, index=True)
    interval_days: Mapped[int] = mapped_column(default=1, nullable=False)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_check_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)

    # 指向最近一次快照；该字段与 snapshots 集合形成不同用途的关联。
    last_snapshot_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "competitor_monitor_snapshots.id",
            name="fk_competitor_monitors_last_snapshot_id",
        )
    )
    note: Mapped[str | None] = mapped_column(Text)

    product: Mapped[Product] = relationship(back_populates="competitor_monitors")
    competitor: Mapped[Competitor] = relationship(back_populates="monitors")

    # 该监控任务产生的全部历史快照。
    snapshots: Mapped[list["CompetitorMonitorSnapshot"]] = relationship(
        back_populates="monitor",
        cascade="all, delete-orphan",
        foreign_keys="CompetitorMonitorSnapshot.monitor_id",
        order_by="CompetitorMonitorSnapshot.checked_at.desc()",
    )

    # 最近一次快照的快捷引用。
    # post_update=True 让 SQLAlchemy 在必要时通过额外 UPDATE 处理循环外键依赖。
    last_snapshot: Mapped["CompetitorMonitorSnapshot | None"] = relationship(
        foreign_keys=[last_snapshot_id],
        post_update=True,
    )


# 某次竞品检查的结果快照，保留历史数据而不是覆盖旧结果。
class CompetitorMonitorSnapshot(Base):
    __tablename__ = "competitor_monitor_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    monitor_id: Mapped[int] = mapped_column(
        ForeignKey("competitor_monitors.id"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False, index=True)
    competitor_id: Mapped[int] = mapped_column(
        ForeignKey("competitors.id"),
        nullable=False,
        index=True,
    )
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(50), default="succeeded", nullable=False, index=True)
    title: Mapped[str | None] = mapped_column(String(255))
    price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    sales_hint: Mapped[str | None] = mapped_column(String(255))
    main_image: Mapped[str | None] = mapped_column(String(1024))
    selling_points: Mapped[list[str]] = mapped_column(JSON, default=list)
    changes: Mapped[list[str]] = mapped_column(JSON, default=list)
    raw_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(Text)

    monitor: Mapped[CompetitorMonitor] = relationship(
        back_populates="snapshots",
        foreign_keys=[monitor_id],
    )
    product: Mapped[Product] = relationship()
    competitor: Mapped[Competitor] = relationship()


# 用户提交公开链接后形成的解析任务记录。
class PublicLinkParseTask(TimestampMixin, Base):
    __tablename__ = "public_link_parse_tasks"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False, index=True)
    task_type: Mapped[str] = mapped_column(
        String(50),
        default="competitor_import",
        nullable=False,
        index=True,
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    platform: Mapped[Platform] = mapped_column(
        Enum(Platform, values_callable=enum_values),
        default=Platform.DOUYIN,
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False, index=True)
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(default=3, nullable=False)
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    product: Mapped[Product] = relationship(back_populates="public_link_parse_tasks")

# ---------------------------------------------------------------------------
# Creative, generation and performance
# 创意方案、内容生成与经营表现
# ---------------------------------------------------------------------------


class CreativePlan(TimestampMixin, Base):
    """Store a creative plan for a product.
    保存商品对应的创意方案。
    """

    __tablename__ = "creative_plans"

    # 主键，数据库自动生成。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属商品。删除商品时，该关系由 Product 端的级联规则处理。
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        index=True,
    )

    # 创建该方案的 Agent 执行记录。
    # SET NULL 表示 AgentRun 被删除时保留创意方案，只清空关联 ID。
    agent_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("agent_runs.id", ondelete="SET NULL"),
        index=True,
    )

    # 方案类型，例如主图、视频脚本、标题或详情页。
    type: Mapped[CreativePlanType] = mapped_column(
        Enum(CreativePlanType, values_callable=enum_values),
        nullable=False,
    )

    # 方案名称。
    title: Mapped[str] = mapped_column(String(255), nullable=False)

    # 方案主体内容，使用 JSON 保存结构化数据。
    # default=dict 为每条记录创建独立字典。
    content: Mapped[dict] = mapped_column(JSON, default=dict)

    # 方案设计依据或生成理由。
    rationale: Mapped[str | None] = mapped_column(Text)

    # 方案状态，默认处于草稿状态。
    status: Mapped[CreativePlanStatus] = mapped_column(
        Enum(CreativePlanStatus, values_callable=enum_values),
        default=CreativePlanStatus.DRAFT,
    )

    # 所属商品，与 Product.creative_plans 双向关联。
    product: Mapped[Product] = relationship(back_populates="creative_plans")

    # 生成该方案的 Agent 执行记录。
    agent_run: Mapped["AgentRun | None"] = relationship(back_populates="creative_plans")

    # 该方案关联的经营表现记录。
    performance_records: Mapped[list["PerformanceRecord"]] = relationship(
        back_populates="creative_plan",
    )

    # 基于该方案创建的内容生成任务。
    generation_jobs: Mapped[list["GenerationJob"]] = relationship(
        back_populates="creative_plan",
    )

    # 基于该方案生成的图片、视频等素材。
    generated_assets: Mapped[list["GeneratedAsset"]] = relationship(
        back_populates="creative_plan",
    )


class PerformanceRecord(TimestampMixin, Base):
    """Record product, creative and advertising performance metrics.
    记录商品、创意方案及广告活动的经营表现数据。
    """

    __tablename__ = "performance_records"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属商品。
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        index=True,
    )

    # 关联的创意方案，可为空，表示该记录不针对某个具体方案。
    creative_plan_id: Mapped[int | None] = mapped_column(ForeignKey("creative_plans.id"))

    # 关联的广告实验，可为空。
    ad_experiment_id: Mapped[int | None] = mapped_column(ForeignKey("ad_experiments.id"))

    # 关联的推广链接，可为空。
    promotion_link_id: Mapped[int | None] = mapped_column(ForeignKey("promotion_links.id"))

    # 关联的生成素材，可为空。
    generated_asset_id: Mapped[int | None] = mapped_column(ForeignKey("generated_assets.id"))

    # 统计周期开始日期。
    period_start: Mapped[date] = mapped_column(Date, nullable=False)

    # 统计周期结束日期。
    period_end: Mapped[date] = mapped_column(Date, nullable=False)

    # 曝光量，允许为空，表示暂时没有采集到该指标。
    impressions: Mapped[int | None]

    # 点击量。
    clicks: Mapped[int | None]

    # 点击率，使用 Decimal 保存精确小数。
    # Numeric(8, 4) 表示总精度 8 位，其中小数位 4 位。
    ctr: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))

    # 转化次数。
    conversions: Mapped[int | None]

    # 转化率。
    conversion_rate: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))

    # 广告或推广支出，保留两位小数。
    spend: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))

    # 统计周期内产生的收入。
    revenue: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))

    # 投资回报率。
    roi: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))

    # 其他补充说明。
    notes: Mapped[str | None] = mapped_column(Text)

    # 所属商品。
    product: Mapped[Product] = relationship(back_populates="performance_records")

    # 对应创意方案；可为空。
    creative_plan: Mapped[CreativePlan | None] = relationship(back_populates="performance_records")

    # 对应广告实验；可为空。
    ad_experiment: Mapped["AdExperiment | None"] = relationship(back_populates="performance_records")

    # 对应推广链接；可为空。
    promotion_link: Mapped["PromotionLink | None"] = relationship(back_populates="performance_records")

    # 对应生成素材；可为空。
    generated_asset: Mapped["GeneratedAsset | None"] = relationship(back_populates="performance_records")


class ReviewReport(TimestampMixin, Base):
    """Store a periodic business review report for a product.
    保存商品在指定周期内的经营复盘报告。
    """

    __tablename__ = "review_reports"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属商品。
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        index=True,
    )

    # 复盘周期开始日期。
    period_start: Mapped[date] = mapped_column(Date, nullable=False)

    # 复盘周期结束日期。
    period_end: Mapped[date] = mapped_column(Date, nullable=False)

    # 复盘总结正文。
    summary: Mapped[str] = mapped_column(Text, nullable=False)

    # 从经营数据中提炼的关键洞察。
    insights: Mapped[list[str]] = mapped_column(JSON, default=list)

    # 后续建议执行的行动。
    next_actions: Mapped[list[str]] = mapped_column(JSON, default=list)

    # 所属商品，与 Product.review_reports 双向关联。
    product: Mapped[Product] = relationship(back_populates="review_reports")


class AdRecommendation(TimestampMixin, Base):
    """Store an advertising recommendation for a product.
    保存针对商品生成的广告投放建议。
    """

    __tablename__ = "ad_recommendations"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属商品。
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        index=True,
    )

    # 建议来源，例如规则引擎或 AI Agent。
    source: Mapped[str] = mapped_column(String(50), default="rules", nullable=False)

    # 建议摘要。
    summary: Mapped[str] = mapped_column(Text, nullable=False)

    # 完整建议内容，以 JSON 保存。
    content: Mapped[dict] = mapped_column(JSON, default=dict)

    # 用户确认状态，默认 pending。
    confirmation_status: Mapped[str] = mapped_column(
        String(50),
        default="pending",
        nullable=False,
    )

    # 确认建议的用户 ID。
    confirmed_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    # 用户确认时间。
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # 用户确认时填写的备注。
    confirmation_note: Mapped[str | None] = mapped_column(Text)

    # 所属商品。
    product: Mapped[Product] = relationship(back_populates="ad_recommendations")


class AdExperiment(TimestampMixin, Base):
    """Represent an advertising experiment for a product.
    表示针对商品开展的一项广告实验。
    """

    __tablename__ = "ad_experiments"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属商品。
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        index=True,
    )

    # 实验使用的生成素材，可为空。
    generated_asset_id: Mapped[int | None] = mapped_column(ForeignKey("generated_assets.id"))

    # 实验使用的推广链接，可为空。
    promotion_link_id: Mapped[int | None] = mapped_column(ForeignKey("promotion_links.id"))

    # 实验名称。
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    # 实验目标。
    objective: Mapped[str] = mapped_column(Text, nullable=False)

    # 目标受众描述。
    audience: Mapped[str | None] = mapped_column(Text)

    # 每日预算。
    daily_budget: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    # 实验状态，默认草稿。
    status: Mapped[str] = mapped_column(String(50), default="draft", nullable=False)

    # 用于判断实验是否成功的指标。
    success_metric: Mapped[str | None] = mapped_column(Text)

    # 实验假设，用于后续对照实际结果。
    hypothesis: Mapped[str | None] = mapped_column(Text)

    # 其他实验说明。
    note: Mapped[str | None] = mapped_column(Text)

    # 所属商品。
    product: Mapped[Product] = relationship(back_populates="ad_experiments")

    # 实验使用的生成素材。
    generated_asset: Mapped["GeneratedAsset | None"] = relationship(back_populates="ad_experiments")

    # 实验使用的推广链接。
    promotion_link: Mapped["PromotionLink | None"] = relationship(back_populates="ad_experiments")

    # 实验产生的经营表现记录。
    performance_records: Mapped[list[PerformanceRecord]] = relationship(
        back_populates="ad_experiment",
    )


class PromotionLink(TimestampMixin, Base):
    """Manage a tracked promotion link for a product.
    管理商品使用的推广链接及其跟踪信息。
    """

    __tablename__ = "promotion_links"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属商品。
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        index=True,
    )

    # 推广链接名称或用途标签。
    label: Mapped[str] = mapped_column(String(120), nullable=False)

    # 实际推广地址。
    url: Mapped[str] = mapped_column(String(2048), nullable=False)

    # 链接类型，默认 landing。
    link_type: Mapped[str] = mapped_column(String(50), default="landing", nullable=False)

    # 推广场景，例如直播、短视频或活动页。
    scenario: Mapped[str | None] = mapped_column(String(120))

    # 链接状态，默认 active。
    status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)

    # 跟踪编码，唯一且建立索引。
    tracking_code: Mapped[str | None] = mapped_column(String(64), unique=True, index=True)

    # 短链接编码，唯一且建立索引。
    short_code: Mapped[str | None] = mapped_column(String(32), unique=True, index=True)

    # 对外使用的跟踪链接。
    tracking_url: Mapped[str | None] = mapped_column(String(2048))

    # 累计点击次数，默认 0。
    click_count: Mapped[int] = mapped_column(default=0, nullable=False)

    # 其他说明。
    note: Mapped[str | None] = mapped_column(Text)

    # 所属商品。
    product: Mapped[Product] = relationship(back_populates="promotion_links")

    # 该推广链接对应的经营表现记录。
    performance_records: Mapped[list["PerformanceRecord"]] = relationship(
        back_populates="promotion_link",
    )

    # 使用该推广链接的广告实验。
    ad_experiments: Mapped[list["AdExperiment"]] = relationship(
        back_populates="promotion_link",
    )

    # 该推广链接产生的点击记录。
    # 删除推广链接时，关联点击记录一并删除。
    clicks: Mapped[list["PromotionLinkClick"]] = relationship(
        back_populates="promotion_link",
        cascade="all, delete-orphan",
    )


class PromotionLinkClick(Base):
    """Record an individual click on a promotion link.
    记录一次推广链接点击行为。
    """

    __tablename__ = "promotion_link_clicks"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属商品。
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        index=True,
    )

    # 被点击的推广链接。
    promotion_link_id: Mapped[int] = mapped_column(
        ForeignKey("promotion_links.id"),
        nullable=False,
        index=True,
    )

    # 点击时使用的跟踪编码。
    tracking_code: Mapped[str | None] = mapped_column(String(64), index=True)

    # 点击请求的来源页面。
    referer: Mapped[str | None] = mapped_column(String(2048))

    # 点击请求携带的 User-Agent。
    user_agent: Mapped[str | None] = mapped_column(String(512))

    # 点击时间，默认由数据库当前时间生成。
    clicked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # 所属商品。
    product: Mapped[Product] = relationship(back_populates="promotion_link_clicks")

    # 被点击的推广链接。
    promotion_link: Mapped[PromotionLink] = relationship(back_populates="clicks")


class GeneratedAsset(TimestampMixin, Base):
    """Store an asset generated from a creative plan.
    保存根据创意方案生成的图片、视频等素材。
    """

    __tablename__ = "generated_assets"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属商品。
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        index=True,
    )

    # 生成该素材所依据的创意方案。
    creative_plan_id: Mapped[int] = mapped_column(
        ForeignKey("creative_plans.id"),
        nullable=False,
        index=True,
    )

    # 生成该素材的任务 ID，可为空。
    generation_job_id: Mapped[int | None] = mapped_column(ForeignKey("generation_jobs.id"))

    # 素材类型，例如 image 或 video。
    asset_type: Mapped[str] = mapped_column(String(50), nullable=False)

    # 素材名称。
    title: Mapped[str | None] = mapped_column(String(255))

    # 素材文件地址。
    url: Mapped[str] = mapped_column(String(2048), nullable=False)

    # 生成素材所使用的模型名称。
    model: Mapped[str | None] = mapped_column(String(120))

    # 素材尺寸。
    size: Mapped[str | None] = mapped_column(String(50))

    # 视频时长等持续时间信息。
    duration: Mapped[int | None]

    # 素材状态，默认待评估。
    status: Mapped[str] = mapped_column(String(50), default="待评估", nullable=False)

    # 素材版本号，默认从 1 开始。
    asset_version: Mapped[int] = mapped_column(default=1, nullable=False)

    # 素材适用场景列表。
    usage_contexts: Mapped[list[str]] = mapped_column(JSON, default=list)

    # 素材评分。
    rating: Mapped[int | None]

    # 素材标签。
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)

    # 素材补充说明。
    note: Mapped[str | None] = mapped_column(Text)

    # 素材扩展元数据。
    # Python 属性名为 asset_metadata，数据库列名映射为 metadata。
    asset_metadata: Mapped[dict] = mapped_column("metadata", JSON, default=dict)

    # 所属商品。
    product: Mapped[Product] = relationship(back_populates="generated_assets")

    # 生成素材所依据的创意方案。
    creative_plan: Mapped[CreativePlan] = relationship(back_populates="generated_assets")

    # 生成该素材的任务；一个素材对应的任务关系可为空。
    generation_job: Mapped["GenerationJob | None"] = relationship(back_populates="generated_asset")

    # 使用该素材产生的经营表现记录。
    performance_records: Mapped[list[PerformanceRecord]] = relationship(
        back_populates="generated_asset",
    )

    # 使用该素材开展的广告实验。
    ad_experiments: Mapped[list[AdExperiment]] = relationship(
        back_populates="generated_asset",
    )


class ProductDiagnosis(TimestampMixin, Base):
    """Store a diagnosis and optimization suggestions for a product.
    保存商品诊断结果与优化建议。
    """

    __tablename__ = "product_diagnoses"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 被诊断的商品。
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        index=True,
    )

    # 生成该诊断结果的 Agent 执行记录。
    # SET NULL 表示执行记录删除后保留诊断结果。
    agent_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("agent_runs.id", ondelete="SET NULL"),
        index=True,
    )

    # 诊断来源，默认使用规则方式。
    source: Mapped[str] = mapped_column(String(50), default="rules", nullable=False)

    # 商品定位分析。
    positioning: Mapped[str] = mapped_column(Text, nullable=False)

    # 商品价格带分析。
    price_band: Mapped[str] = mapped_column(String(255), nullable=False)

    # 目标受众洞察。
    audience_insights: Mapped[list[str]] = mapped_column(JSON, default=list)

    # 用户痛点列表。
    pain_points: Mapped[list[str]] = mapped_column(JSON, default=list)

    # 商品卖点分析。
    selling_point_analysis: Mapped[list[str]] = mapped_column(JSON, default=list)

    # 商品经营风险。
    risks: Mapped[list[str]] = mapped_column(JSON, default=list)

    # 优化建议列表。
    recommendations: Mapped[list[str]] = mapped_column(JSON, default=list)

    # 保存诊断过程或模型返回的原始结构化结果。
    raw_output: Mapped[dict] = mapped_column(JSON, default=dict)

    # 所属商品。
    product: Mapped[Product] = relationship(back_populates="diagnoses")

    # 生成该诊断结果的 Agent 执行记录。
    agent_run: Mapped["AgentRun | None"] = relationship(back_populates="diagnoses")

# ---------------------------------------------------------------------------
# Agent persistence
# Agent 持久化数据
# ---------------------------------------------------------------------------


class AgentConversation(TimestampMixin, Base):
    """Store an Agent conversation.
    保存 Agent 对话会话。
    """

    __tablename__ = "agent_conversations"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属工作空间。
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id"),
        nullable=False,
        index=True,
    )

    # 创建会话的用户。
    created_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    # 会话标题。
    title: Mapped[str] = mapped_column(String(255), nullable=False)

    # 会话状态，默认启用。
    status: Mapped[AgentConversationStatus] = mapped_column(
        Enum(AgentConversationStatus, values_callable=enum_values),
        default=AgentConversationStatus.ACTIVE,
        nullable=False,
        index=True,
    )

    # 会话上下文范围，例如当前工作空间、商品或业务对象。
    context_scope: Mapped[dict] = mapped_column(JSON, default=dict)


class AgentConversationMessage(TimestampMixin, Base):
    """Store an individual message in an Agent conversation.
    保存 Agent 会话中的单条消息。
    """

    __tablename__ = "agent_conversation_messages"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属会话。
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("agent_conversations.id"),
        nullable=False,
        index=True,
    )

    # 所属工作空间。
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id"),
        nullable=False,
        index=True,
    )

    # 消息作者用户 ID；系统或 Agent 消息可以为空。
    author_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        index=True,
    )

    # 消息角色，例如 user、assistant 或 system。
    role: Mapped[str] = mapped_column(String(30), nullable=False, index=True)

    # 消息文本内容。
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # 消息附带的结构化内容，例如工具调用信息或其他扩展数据。
    structured_content: Mapped[dict] = mapped_column(JSON, default=dict)


class AgentTask(TimestampMixin, Base):
    """Represent a business task submitted to the Agent system.
    表示提交给 Agent 系统执行的业务任务。
    """

    __tablename__ = "agent_tasks"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属工作空间。
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id"),
        nullable=False,
        index=True,
    )

    # 关联会话，可为空，表示任务不一定来自对话。
    conversation_id: Mapped[int | None] = mapped_column(
        ForeignKey("agent_conversations.id"),
        index=True,
    )

    # 发起任务的用户。
    requested_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    # 工作流标识，用于定位具体工作流定义。
    workflow_key: Mapped[str] = mapped_column(String(100), nullable=False, index=True)

    # 工作流版本，用于记录任务执行时使用的版本。
    workflow_version: Mapped[str] = mapped_column(String(50), nullable=False)

    # 任务标题。
    title: Mapped[str] = mapped_column(String(255), nullable=False)

    # 用户提出的任务意图或需求描述。
    intent: Mapped[str | None] = mapped_column(Text)

    # 任务状态，默认排队等待执行。
    status: Mapped[AgentTaskStatus] = mapped_column(
        Enum(AgentTaskStatus, values_callable=enum_values),
        default=AgentTaskStatus.QUEUED,
        nullable=False,
        index=True,
    )

    # 任务风险等级，默认 R1。
    risk_level: Mapped[AgentRiskLevel] = mapped_column(
        Enum(AgentRiskLevel, values_callable=enum_values),
        default=AgentRiskLevel.R1,
        nullable=False,
        index=True,
    )

    # 任务上下文范围。
    context_scope: Mapped[dict] = mapped_column(JSON, default=dict)

    # 任务输入参数。
    input_payload: Mapped[dict] = mapped_column(JSON, default=dict)

    # 任务结果摘要。
    result_summary: Mapped[dict] = mapped_column(JSON, default=dict)

    # 执行版本清单，用于记录任务执行时依赖的版本信息。
    version_manifest: Mapped[dict] = mapped_column(JSON, default=dict)

    # 任务失败时保存的错误信息。
    error: Mapped[str | None] = mapped_column(Text)

    # 任务取消时间。
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # 任务完成时间。
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AgentRun(TimestampMixin, Base):
    """Store one concrete execution of an Agent workflow.
    保存一次具体的 Agent 工作流执行记录。
    """

    __tablename__ = "agent_runs"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # LangGraph thread 标识，用于关联同一执行线程的状态。
    # 唯一约束确保一个 thread_id 对应一条执行记录。
    thread_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        unique=True,
        index=True,
    )

    # 所属工作空间，可为空。
    workspace_id: Mapped[int | None] = mapped_column(
        ForeignKey("workspaces.id"),
        index=True,
    )

    # 所属 Agent 任务，可为空。
    task_id: Mapped[int | None] = mapped_column(
        ForeignKey("agent_tasks.id"),
        index=True,
    )

    # 关联商品，可为空。
    product_id: Mapped[int | None] = mapped_column(
        ForeignKey("products.id"),
        index=True,
    )

    # 发起执行的用户。
    requested_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    # 工作流标识。
    workflow_key: Mapped[str] = mapped_column(String(100), nullable=False)

    # 本次执行使用的工作流版本。
    workflow_version: Mapped[str] = mapped_column(String(50), nullable=False)

    # 当前执行尝试次数，默认第一次。
    attempt: Mapped[int] = mapped_column(default=1, nullable=False)

    # 当前执行所在的任务队列名称。
    queue_name: Mapped[str | None] = mapped_column(String(100))

    # 执行状态，默认排队等待。
    status: Mapped[AgentRunStatus] = mapped_column(
        Enum(AgentRunStatus, values_callable=enum_values),
        default=AgentRunStatus.QUEUED,
        nullable=False,
        index=True,
    )

    # 当前正在执行的 Agent 名称。
    current_agent: Mapped[str | None] = mapped_column(String(100))

    # 已经发生的修订次数。
    revision_count: Mapped[int] = mapped_column(default=0, nullable=False)

    # 最大允许修订次数。
    max_revisions: Mapped[int] = mapped_column(default=1, nullable=False)

    # 执行预算，例如 Token 或其他资源限制。
    budget: Mapped[dict] = mapped_column(JSON, default=dict)

    # 实际资源使用情况。
    usage: Mapped[dict] = mapped_column(JSON, default=dict)

    # 本次执行涉及的版本清单。
    version_manifest: Mapped[dict] = mapped_column(JSON, default=dict)

    # 执行开始时保存的上下文快照。
    context_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)

    # Agent 生成的中间草稿结果。
    draft_output: Mapped[dict] = mapped_column(JSON, default=dict)

    # 输出质量评估报告。
    quality_report: Mapped[dict] = mapped_column(JSON, default=dict)

    # 最终输出结果。
    final_output: Mapped[dict] = mapped_column(JSON, default=dict)

    # 执行失败时保存的错误信息。
    error: Mapped[str | None] = mapped_column(Text)

    # 当前持有执行租约的 Worker 标识。
    lease_owner: Mapped[str | None] = mapped_column(String(120), index=True)

    # 执行租约过期时间。
    lease_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        index=True,
    )

    # 本次执行超时时间。
    timeout_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        index=True,
    )

    # 收到取消请求的时间。
    cancel_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # 实际开始执行的时间。
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # 执行结束时间。
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # 关联商品；商品可以为空。
    product: Mapped[Product | None] = relationship(back_populates="agent_runs")

    # 发起执行的用户。
    # foreign_keys 明确指定关联使用 requested_by_user_id。
    requested_by: Mapped[User] = relationship(foreign_keys=[requested_by_user_id])

    # 本次执行产生的事件，按事件 ID 升序排列。
    # 删除执行记录时，关联事件一并删除。
    events: Mapped[list["AgentRunEvent"]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="AgentRunEvent.id.asc()",
    )

    # 本次执行产生的人工审核记录，按 ID 升序排列。
    reviews: Mapped[list["AgentRunReview"]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="AgentRunReview.id.asc()",
    )

    # 本次执行产生的操作记录，按 ID 升序排列。
    operations: Mapped[list["AgentRunOperation"]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="AgentRunOperation.id.asc()",
    )

    # 本次执行产生的商品诊断结果。
    diagnoses: Mapped[list[ProductDiagnosis]] = relationship(back_populates="agent_run")

    # 本次执行产生的创意方案。
    creative_plans: Mapped[list[CreativePlan]] = relationship(back_populates="agent_run")


class AgentRunEvent(TimestampMixin, Base):
    """Record an event emitted during an Agent run.
    记录 Agent 执行过程中产生的事件。
    """

    __tablename__ = "agent_run_events"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属 Agent 执行记录。
    run_id: Mapped[int] = mapped_column(
        ForeignKey("agent_runs.id"),
        nullable=False,
        index=True,
    )

    # 事件类型，例如节点开始、工具调用或执行完成。
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)

    # 产生事件的 Agent 名称。
    agent_name: Mapped[str | None] = mapped_column(String(100), index=True)

    # 事件涉及的操作名称。
    operation_name: Mapped[str | None] = mapped_column(String(120))

    # 事件状态。
    status: Mapped[str | None] = mapped_column(String(30), index=True)

    # 事件描述。
    message: Mapped[str | None] = mapped_column(Text)

    # 事件发生时的输入快照。
    input_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)

    # 事件产生的输出快照。
    output_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)

    # 事件相关指标，例如 Token 使用量或耗时。
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)

    # OpenTelemetry Trace ID。
    trace_id: Mapped[str | None] = mapped_column(String(64), index=True)

    # OpenTelemetry Span ID。
    span_id: Mapped[str | None] = mapped_column(String(32))

    # 所属 Agent 执行记录。
    run: Mapped[AgentRun] = relationship(back_populates="events")


class AgentRunReview(TimestampMixin, Base):
    """Store a human review decision for an Agent run.
    保存针对 Agent 执行结果的人工审核记录。
    """

    __tablename__ = "agent_run_reviews"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属 Agent 执行记录。
    # unique=True 表示一条执行记录最多对应一条审核记录。
    run_id: Mapped[int] = mapped_column(
        ForeignKey("agent_runs.id"),
        nullable=False,
        unique=True,
        index=True,
    )

    # 审核人用户 ID。
    reviewed_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    # 审核决定，例如批准、修改后批准或拒绝。
    decision: Mapped[AgentReviewDecision] = mapped_column(
        Enum(AgentReviewDecision, values_callable=enum_values),
        nullable=False,
        index=True,
    )

    # 审核人修改后的输出内容。
    edited_output: Mapped[dict] = mapped_column(JSON, default=dict)

    # 审核备注。
    note: Mapped[str | None] = mapped_column(Text)

    # 所属 Agent 执行记录。
    run: Mapped[AgentRun] = relationship(back_populates="reviews")

    # 审核人。
    reviewed_by: Mapped[User] = relationship(foreign_keys=[reviewed_by_user_id])


class AgentRunOperation(TimestampMixin, Base):
    """Track an operation executed during an Agent run.
    跟踪 Agent 执行过程中执行的操作及其结果。
    """

    __tablename__ = "agent_run_operations"

    # 联合唯一约束：同一次执行中 operation_key 不允许重复。
    # 用于识别同一执行中的同一业务操作。
    __table_args__ = (
        UniqueConstraint("run_id", "operation_key", name="uq_agent_run_operation"),
    )

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属 Agent 执行记录。
    run_id: Mapped[int] = mapped_column(
        ForeignKey("agent_runs.id"),
        nullable=False,
        index=True,
    )

    # 操作唯一标识，与 run_id 共同构成唯一键。
    operation_key: Mapped[str] = mapped_column(String(120), nullable=False)

    # 操作状态。
    status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)

    # 操作执行结果。
    result: Mapped[dict] = mapped_column(JSON, default=dict)

    # 操作失败时的错误信息。
    error: Mapped[str | None] = mapped_column(Text)

    # 操作完成时间。
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # 所属 Agent 执行记录。
    run: Mapped[AgentRun] = relationship(back_populates="operations")


class AgentApproval(TimestampMixin, Base):
    """Store an approval request for a risk-controlled Agent action.
    保存需要风险审批的 Agent 操作请求及审批结果。
    """

    __tablename__ = "agent_approvals"

    # 联合唯一约束：同一次执行中的同一 action_key 只能创建一条审批记录。
    __table_args__ = (
        UniqueConstraint("run_id", "action_key", name="uq_agent_approval_action"),
    )

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属工作空间。
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id"),
        nullable=False,
        index=True,
    )

    # 所属 Agent 任务。
    task_id: Mapped[int] = mapped_column(
        ForeignKey("agent_tasks.id"),
        nullable=False,
        index=True,
    )

    # 所属 Agent 执行记录。
    run_id: Mapped[int] = mapped_column(
        ForeignKey("agent_runs.id"),
        nullable=False,
        index=True,
    )

    # 发起审批请求的用户。
    requested_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    # 作出审批决定的用户；尚未审批时为空。
    decided_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        index=True,
    )

    # 待审批操作的唯一标识。
    action_key: Mapped[str] = mapped_column(String(120), nullable=False)

    # 操作风险等级。
    risk_level: Mapped[AgentRiskLevel] = mapped_column(
        Enum(AgentRiskLevel, values_callable=enum_values),
        nullable=False,
        index=True,
    )

    # 审批状态，默认等待审批。
    status: Mapped[AgentApprovalStatus] = mapped_column(
        Enum(AgentApprovalStatus, values_callable=enum_values),
        default=AgentApprovalStatus.PENDING,
        nullable=False,
        index=True,
    )

    # 审批请求携带的业务参数。
    request_payload: Mapped[dict] = mapped_column(JSON, default=dict)

    # 审批决定及其附带数据。
    decision_payload: Mapped[dict] = mapped_column(JSON, default=dict)

    # 审批备注。
    note: Mapped[str | None] = mapped_column(Text)

    # 审批请求过期时间。
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        index=True,
    )

    # 审批决定作出的时间。
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AgentMemory(TimestampMixin, Base):
    """Store persistent memory used by the Agent system.
    保存 Agent 系统使用的持久化记忆。
    """

    __tablename__ = "agent_memories"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属工作空间。
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id"),
        nullable=False,
        index=True,
    )

    # 创建记忆的用户。
    created_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    # 记忆范围类型，例如 workspace、user 或 product。
    scope_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)

    # 记忆范围对应的对象 ID。
    scope_id: Mapped[str | None] = mapped_column(String(120), index=True)

    # 记忆键，用于定位具体记忆。
    memory_key: Mapped[str] = mapped_column(String(120), nullable=False, index=True)

    # 记忆数据结构版本，默认 1.0。
    schema_version: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="1.0",
    )

    # 记忆主体内容。
    content: Mapped[dict] = mapped_column(JSON, default=dict)

    # 记忆来源类型。
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)

    # 记忆来源的扩展引用信息。
    source_reference: Mapped[dict] = mapped_column(JSON, default=dict)

    # 记忆状态，默认有效。
    status: Mapped[AgentMemoryStatus] = mapped_column(
        Enum(AgentMemoryStatus, values_callable=enum_values),
        default=AgentMemoryStatus.ACTIVE,
        nullable=False,
        index=True,
    )

    # 记忆开始生效的时间。
    effective_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # 记忆过期时间。
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        index=True,
    )

    # 记忆撤销时间。
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# ---------------------------------------------------------------------------
# Transactional outbox
# 事务发件箱
# ---------------------------------------------------------------------------


class OutboxEvent(TimestampMixin, Base):
    """Store events waiting to be published to external workers or services.
    保存等待发布到 Worker 或外部服务的事件。
    """

    __tablename__ = "outbox_events"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属工作空间，可为空。
    workspace_id: Mapped[int | None] = mapped_column(
        ForeignKey("workspaces.id"),
        index=True,
    )

    # 事件所属的业务对象类型。
    aggregate_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)

    # 业务对象 ID。
    aggregate_id: Mapped[str] = mapped_column(String(120), nullable=False, index=True)

    # 事件类型。
    event_type: Mapped[str] = mapped_column(String(120), nullable=False, index=True)

    # 事件携带的业务数据。
    payload: Mapped[dict] = mapped_column(JSON, default=dict)

    # 幂等键，唯一约束防止同一事件被重复登记。
    idempotency_key: Mapped[str] = mapped_column(
        String(160),
        nullable=False,
        unique=True,
        index=True,
    )

    # 事件发布状态，默认等待发布。
    status: Mapped[OutboxEventStatus] = mapped_column(
        Enum(OutboxEventStatus, values_callable=enum_values),
        default=OutboxEventStatus.PENDING,
        nullable=False,
        index=True,
    )

    # 已尝试发布的次数。
    attempts: Mapped[int] = mapped_column(default=0, nullable=False)

    # 事件允许再次发布的时间。
    available_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        index=True,
    )

    # 成功发布的时间。
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # 最近一次发布失败的错误信息。
    error: Mapped[str | None] = mapped_column(Text)


# ---------------------------------------------------------------------------
# Generation jobs
# 内容生成任务
# ---------------------------------------------------------------------------


class GenerationJob(TimestampMixin, Base):
    """Represent an asynchronous content generation job.
    表示一个异步内容生成任务。
    """

    __tablename__ = "generation_jobs"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属商品。
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        index=True,
    )

    # 生成任务所依据的创意方案。
    creative_plan_id: Mapped[int] = mapped_column(
        ForeignKey("creative_plans.id"),
        nullable=False,
        index=True,
    )

    # 生成任务类型，例如主图素材或视频素材。
    kind: Mapped[GenerationJobKind] = mapped_column(
        Enum(GenerationJobKind, values_callable=enum_values),
        nullable=False,
    )

    # 任务状态，默认等待执行。
    status: Mapped[GenerationJobStatus] = mapped_column(
        Enum(GenerationJobStatus, values_callable=enum_values),
        default=GenerationJobStatus.PENDING,
        nullable=False,
        index=True,
    )

    # 任务生成结果。
    result: Mapped[dict] = mapped_column(JSON, default=dict)

    # 任务失败时的错误信息。
    error: Mapped[str | None] = mapped_column(Text)

    # 已执行次数。
    attempts: Mapped[int] = mapped_column(default=0, nullable=False)

    # 最大执行次数，默认 3 次。
    max_attempts: Mapped[int] = mapped_column(default=3, nullable=False)

    # Worker 获取任务的锁定时间。
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # 当前持有任务锁的 Worker 标识。
    locked_by: Mapped[str | None] = mapped_column(String(120))

    # 下次允许执行的时间。
    next_run_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        index=True,
    )

    # 任务开始执行的时间。
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # 任务结束时间。
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # 所属商品。
    product: Mapped[Product] = relationship(back_populates="generation_jobs")

    # 生成任务对应的创意方案。
    creative_plan: Mapped[CreativePlan] = relationship(back_populates="generation_jobs")

    # 生成任务产出的素材；尚未生成时为空。
    generated_asset: Mapped[GeneratedAsset | None] = relationship(
        back_populates="generation_job",
    )

    # 任务执行过程中产生的事件。
    # 删除任务时，关联事件一并删除。
    events: Mapped[list["GenerationJobEvent"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="GenerationJobEvent.created_at.desc()",
    )


class GenerationJobEvent(TimestampMixin, Base):
    """Record an event emitted during a generation job.
    记录内容生成任务执行过程中产生的事件。
    """

    __tablename__ = "generation_job_events"

    # 主键。
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # 所属生成任务。
    job_id: Mapped[int] = mapped_column(
        ForeignKey("generation_jobs.id"),
        nullable=False,
        index=True,
    )

    # 事件类型，例如任务开始、进度更新或任务完成。
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)

    # 事件发生时的任务状态，可为空。
    status: Mapped[GenerationJobStatus | None] = mapped_column(
        Enum(GenerationJobStatus, values_callable=enum_values),
        index=True,
    )

    # 事件描述。
    message: Mapped[str | None] = mapped_column(Text)

    # 事件附带的结构化数据。
    payload: Mapped[dict] = mapped_column(JSON, default=dict)

    # 处理该任务的 Worker 标识。
    worker_id: Mapped[str | None] = mapped_column(String(120))

    # 所属生成任务。
    job: Mapped[GenerationJob] = relationship(back_populates="events")