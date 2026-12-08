"""Cấu hình tập trung, đọc từ biến môi trường / file .env."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # PostgreSQL
    postgres_user: str = "sss_user"
    postgres_password: str = "change_me"
    postgres_db: str = "sss_db"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    # Ẩn danh
    anonymization_salt: str = "change_this_to_a_long_random_secret"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    # Origin của frontend (React dev server) được phép gọi API - phân tách bởi dấu phẩy
    cors_origins: str = "http://localhost:5500"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    # Collector - credentials (Giai đoạn 2). Video ID theo dõi & từ khóa search được cấu
    # hình qua UI (bảng tracked_videos/search_queries - xem collector/scheduler.py), KHÔNG
    # còn nằm trong .env.
    youtube_api_key: str = ""
    collector_poll_interval_minutes: int = 60
    # Lâm: lấy cả trả lời (reply) của bình luận; thêm video đang thịnh hành (videos.list chart=mostPopular, 1 unit/lượt)
    collector_fetch_replies: bool = True
    collector_trending_enabled: bool = False
    collector_trending_region: str = "VN"
    collector_trending_max_videos: int = 20

    # TikTok (cần đăng ký & được duyệt Research API trước)
    tiktok_client_key: str = ""
    tiktok_client_secret: str = ""

    # Threads (Lâm): access token của app Meta, quyền threads_basic + threads_keyword_search
    threads_access_token: str = ""

    # Webapp: khóa ký JWT (để trống -> sinh ngẫu nhiên mỗi lần chạy API, đăng nhập lại sau restart)
    jwt_secret: str = ""
    jwt_expire_minutes: int = 480

    # Mã hóa khi lưu (security/crypto.py): khóa Fernet cho raw_posts.content và bản sao lưu.
    # Sinh bằng: python -m security.crypto genkey. Để trống -> lưu dạng rõ (monitor sẽ cảnh báo).
    data_encryption_key: str = ""

    # (Nam, T-56) Khóa HMAC ký gói mô hình (models/sentiment/bundle.py) - đặt GIỐNG NHAU ở máy huấn luyện và server.
    # Thiếu khóa thì không xuất/nhập được mô hình (file joblib là pickle, nạp là chạy mã).
    model_signing_key: str = ""
    # (Nam, T-57) Kích thước mỗi phần khi tải gói mô hình lên qua webapp/CLI push (MB). Phải nhỏ hơn client_max_body_size
    # của mọi proxy đứng trước server (proxy ngoài của sss.codestech.site chặn khoảng 100 MB).
    model_upload_chunk_mb: int = 8

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()

# Nam: che khóa bí mật (key=..., token, giá trị trong .env) trong MỌI dòng log - security/logredact.py
from security.logredact import install as _install_log_redaction  # noqa: E402

_install_log_redaction(settings)
