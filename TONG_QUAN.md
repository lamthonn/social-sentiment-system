# Tổng quan hệ thống thu thập và phân tích cảm xúc, xu hướng mạng xã hội

Tài liệu duy nhất mô tả **ý tưởng, thiết kế và cách ứng dụng** hệ thống. Lịch sử sửa đổi nằm ở [LICH_SU_CHINH_SUA.md](LICH_SU_CHINH_SUA.md). Hướng dẫn riêng cho Claude nằm ở [CLAUDE.md](CLAUDE.md).

---

## 1. Ý tưởng

### 1.1. Đề tài

*Nghiên cứu các kỹ thuật máy học hiện đại kết hợp đảm bảo an ninh an toàn ứng dụng trong phát triển thử nghiệm hệ thống thông tin hỗ trợ thu thập, lưu trữ tự động dữ liệu mạng xã hội để nhận diện và phân loại cảm xúc và xu hướng của người dùng.*

Đề tài KH-CN cấp trường, Trường ĐH Điện lực, Khoa Điện toán và Công nghệ số năng lượng. Nhóm thực hiện trên repo: **Nam** và **Lâm**. GV hướng dẫn: ThS. Lê Thanh Trà.

### 1.2. Bài toán

Người Việt bày tỏ rất nhiều cảm xúc và quan điểm trên mạng xã hội. Doanh nghiệp, cơ quan quản lý cần biết **dư luận đang tích cực hay tiêu cực** và **chủ đề nào đang nổi lên**, nhưng đọc thủ công thì không xuể. Hệ thống làm bốn việc:

1. **Thu thập, lưu trữ tự động** bình luận công khai, liên tục.
2. **Nhận diện và phân loại cảm xúc**: tích cực / trung tính / tiêu cực, và cảm xúc cụ thể (vui, buồn, giận, sợ, ghê tởm, ngạc nhiên).
3. **Phát hiện và phân loại xu hướng**: chủ đề nào đang nổi, tăng hay giảm, cảm xúc về chủ đề đó đổi ra sao.
4. **Bảo đảm an ninh an toàn** cho cả hệ thống (bảo mật, phân quyền) lẫn quá trình học máy (ẩn danh, học máy bảo toàn quyền riêng tư, chống tấn công mô hình).

Trọng tâm nghiên cứu là **kỹ thuật máy học hiện đại kết hợp an ninh an toàn**. Hệ thống thông tin là nơi thử nghiệm các kỹ thuật đó. Điểm mới là gộp thu thập, cảm xúc, xu hướng và an ninh thành một hệ thống liền mạch cho tiếng Việt thay vì làm rời từng phần.

Khó khăn riêng của tiếng Việt trên mạng: teencode, viết tắt, không dấu, emoji, trộn tiếng Anh, nói mỉa.

### 1.3. Mục tiêu và câu hỏi nghiên cứu

| Mục tiêu | Nội dung | Câu hỏi nghiên cứu |
|---|---|---|
| MT1 | Tổng quan, chọn phương pháp | |
| MT2 | Thu thập và lưu trữ tự động | CH3: kiến trúc nào chạy ổn định, mở rộng được? |
| MT3 | Nhận diện, phân loại cảm xúc | CH1: mô hình nào tốt nhất cho tiếng Việt mạng xã hội? |
| MT4 | Phát hiện, phân loại xu hướng | CH2: phát hiện xu hướng theo thời gian thế nào? |
| MT5 | An ninh, an toàn, tuân thủ luật | CH4: bảo vệ dữ liệu mà vẫn giữ được độ chính xác? |
| MT6 | Hệ thống tích hợp và dashboard | CH5: ghép được cả 4 phần không? |
| MT7 | Đánh giá thực nghiệm, đề xuất | |

Sản phẩm đầu ra: phần mềm prototype, bộ dữ liệu (thô, đã làm sạch, đã gán nhãn, train/validation/test), bảng so sánh mô hình, báo cáo tổng kết. Bài báo chưa cam kết.

### 1.4. Quyết định đã chốt

Những quyết định này định hình toàn bộ thiết kế. Thay đổi chúng phải ghi vào [LICH_SU_CHINH_SUA.md](LICH_SU_CHINH_SUA.md).

| Quyết định | Nội dung | Lý do |
|---|---|---|
| Thu thập qua API chính thức | YouTube Data API v3, TikTok Research API. Không cào HTML | Tuân thủ điều khoản nền tảng và pháp luật |
| Băm tác giả khi thu thập | SHA-256 + salt, không lưu tên hay ID gốc | Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 |
| PostgreSQL là kho dữ liệu chính | Các bước pipeline trao đổi qua DB | Đơn giản, đủ cho quy mô quota YouTube |
| Cảm xúc hai tầng | Quan điểm 3 lớp (cho dashboard) và cảm xúc 7 nhãn theo UIT-VSMEC (để so sánh mô hình) | Tên đề tài yêu cầu "cảm xúc"; thuyết minh gốc chỉ có 3 lớp |
| "Xu hướng của người dùng" là xu hướng chủ đề của cộng đồng | Không lập hồ sơ từng người, không gom theo `author_hash` | Khớp thuyết minh, tránh rủi ro pháp lý |
| Differential privacy nằm trong phạm vi | Học liên kết (federated) chỉ mô phỏng, tùy chọn | Trả lời CH4, vừa sức hai người |
| Phân quyền 3 vai trò | Người xem, phân tích viên, quản trị. Phân tích viên chỉ xem văn bản đã che dữ liệu cá nhân | Bảo vệ người bình luận |
| Mô hình chính | Transformer tiếng Việt (PhoBERT-base-v2, ViSoBERT) hoặc kết hợp 2-3 họ mô hình | Kết quả thực nghiệm (mục 4) |
| Chọn mô hình theo F1 trên tập MXH chung, sau cổng kiểm định (Nam đề xuất, **chờ Lâm duyệt**) | Mọi lần huấn luyện được chấm thêm trên cùng tập `data/datasets/social/test.parquet` (`model_runs.f1_social`). Tự chọn = `f1_social` cao nhất trong các lần qua cổng `models/sentiment/validate.py`: artifact khớp mã băm, F1 hơn mô hình đoán lớp đông nhất ≥ 0,05 (cả UIT và MXH), không lớp nào F1 < 0,10, ≥ 90% dự đoán giữ nguyên khi chèn SĐT/email/URL/@tên. Chọn tay cũng phải qua cổng (CLI có `--force`) | F1 trên test UIT không đo được hiệu năng trên bình luận MXH (PhoBERT quan điểm 0,831 trên UIT nhưng 0,659 trên MXH) và không so được giữa các tập test khác nhau. Tập MXH hiện là **giả lập**, thay bằng nhãn thật rồi chạy `python -m pipeline assess --all` |
| Chủ đề bản đầu | TF-IDF + NMF theo chủ đề thu thập; xu hướng theo luật 3 ngày so với 7 ngày | BERTopic cần umap/hdbscan chưa có bản cho Python 3.14; luật đơn giản, dễ giải thích, làm mốc so sánh |
| Một bộ tiền xử lý cho dữ liệu vào mô hình | `preprocessing/text.py` (cả dữ liệu huấn luyện lẫn dữ liệu thu thập). Bộ `cleaner/pipeline/tokenizer` của Lâm chưa được pipeline dùng. Từ 29/11/2026 Lâm phụ trách cả hai bộ và quyết định cách hợp nhất (Nam đề xuất, **chờ Lâm xác nhận**). Điều kiện: giữ che SĐT/email/@tên (phần bảo mật của Nam) và các kiểm thử trong `preprocessing/test_text.py` | Đổi bộ làm sạch thì mọi mô hình phải huấn luyện lại, và tăng `PIPELINE_VERSION`. Bộ của Lâm hiện chưa che dữ liệu cá nhân, chưa lọc spam, ngôn ngữ |

---

## 2. Thiết kế

### 2.1. Thành phần và luồng dữ liệu

```mermaid
flowchart LR
  subgraph Nguon["Nguồn dữ liệu"]
    YT["YouTube Data API v3"]
    TT["TikTok Research API<br/>(chờ cấp key)"]
    UIT["UIT-VSFC, UIT-VSMEC<br/>(bộ dữ liệu có nhãn)"]
  end
  subgraph API["Tiến trình API (FastAPI)"]
    MW["Middleware an ninh<br/>JWT · vai trò · giới hạn tần suất · nhật ký"]
    SCH["Scheduler thu thập<br/>(APScheduler)"]
    R["Endpoint webapp"]
  end
  subgraph PIPE["Pipeline (python -m pipeline)"]
    C1["collect"] --> C2["clean<br/>làm sạch · che PII · spam · hashtag"]
    C2 --> C3["predict<br/>quan điểm + cảm xúc"]
    C3 --> C4["trends<br/>chủ đề · xu hướng"]
    C4 --> C5["monitor<br/>trôi dữ liệu · cảnh báo"]
    D1["datasets"] --> D2["train<br/>TF-IDF · BiLSTM · ViSoBERT · PhoBERT"]
  end
  DB[("PostgreSQL")]
  FS[("data/<br/>dataset · mô hình · log · sao lưu")]
  WEB["Webapp React + Ant Design"]

  YT --> SCH
  TT --> SCH
  SCH -->|"băm tác giả"| DB
  YT --> C1
  C1 --> DB
  DB <--> PIPE
  UIT --> D1
  D1 --> FS
  D2 --> FS
  D2 -->|"model_runs"| DB
  C3 -.->|"nạp mô hình đang chọn"| FS
  WEB -->|"/api"| MW --> R --> DB
  R -->|"chạy bước pipeline<br/>(tiến trình con)"| PIPE
```

| Thành phần | Mã nguồn | Ghi chú |
|---|---|---|
| Thu thập | `collector/` | API chính thức; băm tác giả trước khi ghi DB. Chi tiết ở mục 2.2 |
| Làm sạch | `preprocessing/text.py` | Unicode NFC, dấu thanh, teencode, emoji, che SĐT/email/@tên, spam, ngôn ngữ, hashtag. Đổi bộ này phải tăng `PIPELINE_VERSION`. Hiện là `clean-v2` (sửa lỗi làm hỏng số, ngày giờ, phần trăm, emoji ghép của v1); `step_clean` tự làm lại dòng khác phiên bản |
| Dataset | `pipeline/datasets.py` | Tải UIT-VSFC/UIT-VSMEC, làm sạch bằng cùng hàm, kiểm tra rò rỉ train↔test |
| Huấn luyện, đánh giá | `models/sentiment/train.py` | Mỗi lần chạy ghi `model_runs` và thư mục `data/models/<mã>` |
| Dự đoán | `models/sentiment/predict.py` | Dùng mô hình đang được chọn |
| Xu hướng | `models/trend/trends.py` | TF-IDF + NMF theo chủ đề; luật xu hướng |
| Điều phối | `pipeline/` | Mỗi bước ghi `pipeline_runs` (thời gian, số bản ghi vào/ra, lỗi) |
| API và an ninh | `api/`, `security/` | Mọi route cần đăng nhập trừ `/health`; route chưa khai báo mặc định chỉ quản trị |
| Webapp | `frontend/` | React 19 + Ant Design 5 + recharts + Vite |
| Thực nghiệm | `experiments/` | Kết quả ở `data/experiments/*.json`, hiển thị ở mục Mô hình |

Hàng đợi (Kafka/RabbitMQ) trong kiến trúc mục tiêu **chưa có**: các bước trao đổi qua PostgreSQL, mỗi bước chỉ xử lý bản ghi chưa xử lý nên chạy lại không bị trùng. Pipeline chạy theo lượt (batch), chưa xử lý luồng thời gian thực.

### 2.2. Thu thập

`<nền tảng>_client.iter_*()` (httpx, duyệt trang) → `_parse_*_comment()` (chuẩn hóa) → `_ingest()` (băm tác giả, ghi `raw_posts`, bỏ qua trùng `(platform, post_id)`). Lỗi ở một video không làm hỏng cả lượt.

**Nguồn video của mỗi lượt định kỳ** (scheduler đọc cấu hình từ DB mỗi lượt, đổi qua giao diện có hiệu lực ngay):

| Nguồn | Chi phí quota | Cấu hình |
|---|---|---|
| Video theo dõi cố định (YouTube, TikTok) | ~1 unit/video | Giao diện: "Video theo dõi cố định" |
| Kênh theo dõi | ~2 unit + 1 unit/video | Giao diện: "Kênh theo dõi" (nhận `@handle`, URL kênh hoặc ID `UCxxxx`) |
| Video thịnh hành | 1 unit + ~1 unit/video | `.env`: `COLLECTOR_TRENDING_ENABLED`, `COLLECTOR_TRENDING_REGION`, `COLLECTOR_TRENDING_MAX_VIDEOS`; category = `trending` |
| Từ khóa tìm kiếm | **100 unit/từ khóa/lượt** | Giao diện: "Từ khóa tìm kiếm" |

Từ khóa và kênh mặc định nằm trong `config/collector_seed.json`, tự nạp vào DB mới khi chạy migrate (chỉ khi bảng trống).

Quota miễn phí của YouTube là 10.000 unit/ngày, nên ưu tiên kênh và video theo dõi, dùng từ khóa vừa phải. Mỗi từ khóa tốn 100 unit mỗi lượt, nên chu kỳ và số từ khóa phải tính cùng nhau (5 từ khóa với chu kỳ 180 phút ≈ 4.000 unit/ngày chỉ riêng tìm kiếm). Video thịnh hành chỉ giữ video tiếng Việt hoặc không khai báo ngôn ngữ.

**Chế độ tăng dần.** Bình luận được duyệt từ mới tới cũ. Lượt định kỳ dừng ngay khi gặp một trang không có bình luận mới, nên chỉ tốn khoảng 1 unit/video/lượt. Muốn lấy lại toàn bộ một video thì dùng CLI `python -m collector run`. Hạn chế: trả lời mới của bình luận cũ có thể bị bỏ sót ở chế độ này. Video có `commentCount = 0` được bỏ qua.

**Dữ liệu thu mỗi lượt** (phục vụ phân tích xu hướng):

- `raw_posts`: nội dung (mã hóa khi lưu), tác giả đã băm, `posted_at`, `category` (từ khóa hoặc ghi chú của nguồn), `video_id`, `parent_id` (rỗng là bình luận gốc, có giá trị là trả lời), `like_count`, `reply_count`. Trả lời được lấy kèm bình luận gốc (tắt bằng `COLLECTOR_FETCH_REPLIES=false`).
- `video_meta`: tiêu đề, mô tả, tags, kênh, `categoryId`, ngôn ngữ, ngày đăng. Mỗi video một dòng, cập nhật mỗi lượt.
- `video_stats_snapshots`: số view/like/comment của video, **thêm một dòng mỗi lượt**, tạo thành chuỗi thời gian.

**TikTok** chưa từng thử với key thật. Tài liệu công khai của Research API không có trường tác giả bình luận, nên code dùng `unknown:<video_id>` làm tác giả dự phòng. Hash tác giả TikTok chưa đáng tin cho tới khi kiểm chứng. Endpoint lấy token trả HTTP 200 kể cả khi sai thông tin, phải kiểm tra `access_token` trong nội dung trả về.

### 2.3. Mô hình dữ liệu

```mermaid
erDiagram
  raw_posts ||--o| clean_posts : "làm sạch"
  raw_posts ||--o{ analysis_results : "gán nhãn"
  pipeline_runs ||--o{ topics : "lượt phân tích xu hướng"
  topics ||--o{ topic_daily : "chuỗi theo ngày"
  video_meta ||--o{ video_stats_snapshots : "số liệu theo thời gian"
  raw_posts {
    int id PK
    string platform
    string post_id "duy nhất cùng platform"
    string author_hash "SHA-256 + salt"
    text content "mã hóa khi lưu"
    string category "từ khóa/video/kênh nguồn"
    string video_id
    string parent_id
    int like_count
    int reply_count
    datetime posted_at
  }
  clean_posts {
    int raw_post_id PK
    text clean_text "đã che PII"
    string lang
    bool is_spam
    bool is_duplicate
    text hashtags
  }
  analysis_results {
    int raw_post_id FK
    string task "sentiment | emotion"
    string sentiment_label
    float sentiment_score
    string model_name
  }
  model_runs {
    string run_code
    string task
    float f1_macro
    bool selected
    string selected_by
  }
  topics {
    string category
    string keywords
    string trend_label
    string sentiment_shift
  }
  video_meta {
    string video_id
    string title
    string channel_id
    string category_id
  }
  video_stats_snapshots {
    string video_id
    datetime captured_at
    int view_count
    int like_count
    int comment_count
  }
  users {
    string username
    string password_hash "PBKDF2-SHA256"
    string role "viewer | analyst | admin"
  }
  audit_logs {
    datetime at
    string username
    string action
    bool success
  }
```

Bảng cấu hình thu thập (`search_queries`, `tracked_videos`, `tracked_channels`, `scheduler_state`) và `pipeline_runs` không vẽ để sơ đồ gọn. `analysis_results` có một dòng cho mỗi bộ (bài, task, mô hình); cột `sentiment_label` chứa nhãn của cả hai task. Nhãn là chuỗi tiếng Việt:

- Quan điểm: Tích cực / Trung tính / Tiêu cực.
- Cảm xúc: Vui vẻ / Buồn bã / Tức giận / Ghê tởm / Sợ hãi / Ngạc nhiên / Khác.

Thay đổi cấu trúc bảng đã có phải thêm câu SQL chạy lại được vào `storage/migrate.py` (`UPGRADES`), vì `init_db()` chỉ tạo bảng còn thiếu.

**Hai bộ bảng dữ liệu (T-53).** Hệ thống có hai bộ bảng cùng cấu trúc: bộ **train** (menu 1: `raw_posts`, `clean_posts`, `video_meta`, `video_stats_snapshots`, `analysis_results`; dữ liệu thu trước T-53 nằm ở đây) và bộ **predict** (menu 2: các bảng cùng tên có tiền tố `predict_`). Code chọn bộ qua `storage/datasets.py` (`get(tên)`, `use(tên)`). Cấu hình thu thập (`search_queries`, `tracked_videos`, `tracked_channels`) có cột `dataset`; `scheduler_state` có hai dòng (id 1 = train, id 2 = predict) và cột `target_posts` (số bình luận mục tiêu, job train tự tắt khi bộ train đạt mức này). Gán nhãn, huấn luyện và tập vàng chỉ dùng bộ train. Dự đoán, xu hướng, giám sát, Tổng quan và "Bài đã phân tích" chỉ dùng bộ predict. Chưa có "dự đoán chưa chắc chắn → gửi sang gán nhãn" giữa hai bộ và chưa có cảm xúc theo từng video (đề xuất, chưa làm). Mô hình chưa dùng tiêu đề video làm đầu vào: tập UIT không có tiêu đề, chỉ tập vàng từ bình luận thu thập mới có (cột `video_title` đã được ghi vào tập vàng để thử sau).

### 2.4. Phân tích

**Cảm xúc.** Hai bài toán: quan điểm 3 lớp (UIT-VSFC) và cảm xúc 7 nhãn (UIT-VSMEC). Các mô hình so sánh: TF-IDF + Logistic Regression, TF-IDF + SVM, BiLSTM, PhoBERT-base-v2, ViSoBERT, và LLM cục bộ (Qwen2.5-1.5B) zero/few-shot. Độ đo chính là **F1-macro** vì dữ liệu lệch lớp. Mô hình dùng để gán nhãn dữ liệu mới được chọn theo F1-macro trên tập MXH chung, sau cổng kiểm định (mục 1.4), trừ khi quản trị ghim tay.

- **Phiên bản.** Mã lần chạy = tên thư mục artifact = `<task>-<mô hình>-v<số>-<YYYYMMDD-HHMM>`, số phiên bản đếm riêng theo cặp (task, mô hình). Mọi lần đổi mô hình đang dùng ghi vào bảng `model_selections`; trang Mô hình có nút quay về phiên bản cũ hoặc về chọn tự động.
- **Kết hợp (ensemble).** `python -m pipeline ensemble` lấy trung bình xác suất của 2-3 họ mô hình, chọn thành viên trên tập validation (không bao giờ trên test). Artifact chỉ là `ensemble.json` (mã các thành viên + trọng số).
- **Thích nghi miền.** `train ... --extra social` ghép thêm dữ liệu MXH (`data/datasets/social/`) khi huấn luyện.
- **Gán nhãn (T-16).** Trang **Gán nhãn** trên webapp, logic ở `pipeline/labeling.py`, bảng `label_items` và `labels`:
  1. Quản trị tạo đợt. Kiểu **ngẫu nhiên** dùng làm tập **test** MXH, để đánh giá không thiên lệch. Kiểu **chủ động** chọn câu mô hình phân vân nhất (biên xác suất nhỏ nhất, mỗi chủ đề tối đa 40%) và dùng để **train**. Phần chung (mọi người cùng gán) dùng đo Cohen's kappa; phần còn lại chia đều cho những người được chọn.
  2. Mỗi người gán **độc lập**: không thấy nhãn của người khác, không thấy nhãn của mô hình. Có phím tắt, nhãn "Bỏ qua", và sửa lại được ở thẻ "Nhãn của tôi".
  3. Thẻ "Tiến độ & độ đồng thuận" hiện kappa từng cặp (thang Landis–Koch; đề xuất ≥ 0,6 mới dùng để huấn luyện), số mục mâu thuẫn, và **nhãn nghi vấn**: người gán khác hẳn dự đoán mà mô hình chắc ≥ 90%, dấu hiệu gán ẩu hoặc đầu độc dữ liệu.
  4. Gán ngoài Excel: `label-queue` xuất CSV (chặn ô dạng công thức), rồi nhập lại qua trang Quản lý hoặc `label-import`; file được kiểm định trước khi nhập (mục 2.5). Nhãn nhập luôn vào train.
  5. `python -m pipeline gold [--install]` (hoặc nút "Dựng tập vàng") lấy các mục có nhãn thống nhất và ghi `data/datasets/social_real/`: mẫu ngẫu nhiên vào test, còn lại vào train, 10% validation. Tùy chọn `--install` thay `data/datasets/social/` (bản cũ chuyển sang `social_backup-<thời điểm>/`); sau đó chạy `assess --all`. Cột `text` = `clean_text`, để không ghi nội dung gốc có PII ra đĩa.
  - Chỉ lấy bình luận thu thập thật (không lấy `platform='sim'`), tiếng Việt, không spam, không trùng.
- **Dữ liệu MXH giả lập.** `python -m pipeline simulate` sinh tập có nhãn và luồng 21 ngày (`platform='sim'`, ghi vào bộ bảng **dự đoán** `predict_raw_posts` từ T-53) để chạy thử cả chuỗi khi chưa có nhãn thật; `simulate --purge` xóa ở cả hai bộ bảng; `simulate --move` chuyển luồng cũ (ghi vào bộ train trước T-53) sang bộ dự đoán mà không sinh lại. Số liệu trên dữ liệu giả lập **không** dùng làm kết quả thật.

Mỗi thư mục mô hình có `pipeline_meta.json` ghi cách đọc đầu vào (`tokenizer`: `spm` hoặc `hf`, `word_segment`, `max_len`):

- PhoBERT cần tách từ bằng underthesea. ViSoBERT đọc theo âm tiết, không tách từ.
- `uitnlp/visobert` không có cấu hình tokenizer và transformers 5.x sinh ra tokenizer toàn `<unk>`. Dùng `models/sentiment/spm_tokenizer.SpmXlmrTokenizer`; huấn luyện dừng nếu tỉ lệ `<unk>` quá 20%.

**Xu hướng.** `models/trend/trends.py` gom chủ đề bằng TF-IDF + NMF theo từng `category`. Nhãn xu hướng theo luật so sánh 3 ngày gần nhất với tối đa 7 ngày trước đó:

| Nhãn | Điều kiện |
|---|---|
| Mới nổi | Trước đó không có bài và có ít nhất 5 bài gần đây |
| Đang tăng / Đang giảm | Số bài lệch từ 50% trở lên |
| Ổn định | Còn lại |
| Chưa đủ dữ liệu | Dữ liệu chưa trải đủ ngày |

Kèm chiều cảm xúc: Tích cực hóa / Tiêu cực hóa / Ổn định. Kết quả ghi vào `topics`, `topic_daily`. Xu hướng chỉ ở mức cộng đồng.

**Tách nguồn dữ liệu.** Bước trends chạy riêng một lượt cho dữ liệu thật và một lượt cho dữ liệu giả lập (`platform='sim'`), ghi `source` trong `pipeline_runs.message`. Màn hình Xu hướng ưu tiên lượt chạy trên dữ liệu thật và báo rõ khi đang hiện dữ liệu giả lập. Bước monitor chỉ tính số liệu và cảnh báo trên dữ liệu thật; dữ liệu giả lập được báo riêng ở `info.sim`. Trang Tổng quan mặc định chỉ hiện dữ liệu thật (`/dashboard/summary?source=real|sim|all`).

Đây là mô tả xu hướng, **chưa phải dự đoán**. Hướng nâng cấp: chuỗi thời gian theo chủ đề (số bình luận, tỉ lệ cảm xúc, tổng like, tốc độ tăng view từ `video_stats_snapshots`), dự đoán nhãn xu hướng ở ngày kế tiếp, đánh giá bằng backtest theo thời gian, và thay NMF bằng BERTopic trên embedding ViSoBERT.

### 2.5. An ninh an toàn theo lớp

| Lớp | Đã có | Còn thiếu |
|---|---|---|
| Dữ liệu | Băm tác giả khi thu thập; che SĐT/email/@tên; `raw_posts.content` mã hóa Fernet (`DATA_ENCRYPTION_KEY`); sao lưu có mã hóa `python -m storage.backup`; bí mật trong `.env`; CSDL chỉ nghe 127.0.0.1. **Kiểm định file nhập** (`security/import_check.py`): chỉ nhận CSV văn bản (không bao giờ nhận pickle/joblib/parquet từ ngoài), tối đa 5 MB / 20.000 dòng, chặn file nhị phân, kiểm tra cột bắt buộc, giá trị trong danh sách, chặn ô dạng công thức Excel (CSV injection); file nhãn còn phải khớp CSDL (bình luận có thật, `clean_text` không bị sửa, không lặp, không ghi đè phần của người khác); CSV xuất ra được vô hiệu hóa công thức | Xoay vòng khóa; mã hóa toàn ổ đĩa ở máy chủ; quét mã độc cho file không phải CSV |
| Ứng dụng | Đăng nhập JWT, 3 vai trò, mật khẩu PBKDF2-SHA256, chặn dò mật khẩu (5 lần/10 phút), header bảo mật | Làm mới token, xác thực 2 lớp |
| API | HTTPS (TLS 1.3, chứng chỉ tự ký `security/tls.py`, HSTS); API chỉ nghe 127.0.0.1 sau Vite; mọi route cần quyền; giới hạn tần suất theo IP; kiểm tra đầu vào (Pydantic); chỉ chạy lệnh pipeline cố định | Chứng chỉ do CA cấp + reverse proxy khi triển khai thật |
| Mô hình | Toàn vẹn artifact: manifest SHA-256 khi huấn luyện, mã băm lưu ở `model_runs.artifact_digest`, kiểm tra trước mỗi lần nạp (joblib/pickle chạy mã khi nạp; `python -m security.integrity seal|verify`); cổng kiểm định trước khi chọn mô hình; giới hạn đầu vào dự đoán 2.000 ký tự; giám sát trôi phân phối nhãn và độ tin cậy; kiểm tra rò rỉ dataset; thực nghiệm đầu độc dữ liệu và phòng vệ; DP-SGD; mô phỏng học liên kết (FedAvg); kiểm thử độ bền | DP cho toàn bộ Transformer; học liên kết thật nhiều máy; chống trích xuất mô hình |
| Lưu vết | `audit_logs`: đăng nhập, thao tác ghi, xem dữ liệu chi tiết, bị từ chối, vượt giới hạn, token giả/hết hạn. **Che khóa bí mật trong log** (`security/logredact.py`, đề xuất): mọi dòng log và lỗi lưu ở `pipeline_runs` được che `key=...`, `access_token=...` và giá trị bí mật trong `.env` (trước đây httpx ghi nguyên API key YouTube trong URL) | Chính sách thời gian lưu nhật ký |
| Phát hiện, cảnh báo | `security/detect.py`: luật cửa sổ 10 phút và 24 giờ trên `audit_logs` (dò mật khẩu, dò quyền, token giả, truy xuất hàng loạt, vượt tần suất). Chạy trong bước monitor, hiện ở Tổng quan; chi tiết chỉ quản trị thấy | Phát hiện bất thường theo hồ sơ người dùng; gửi cảnh báo qua email/chat |

Quy tắc bắt buộc:

- **Không bao giờ lưu định danh gốc của tác giả.** Mọi ID tác giả phải qua `security.anonymize.hash_identifier()`. Đổi `ANONYMIZATION_SALT` làm hash mới không khớp hash cũ.
- Mất `DATA_ENCRYPTION_KEY` là mất dữ liệu đã mã hóa. Tìm kiếm SQL (`LIKE`, `=`) trên `raw_posts.content` chỉ thấy bản mã, hãy tìm trên `clean_posts.clean_text`.
- Không commit `.env` hay dữ liệu thô.

### 2.6. Phân quyền

| Vai trò | Được làm |
|---|---|
| Người xem (viewer) | Tổng quan, Xu hướng, Mô hình (chỉ số liệu tổng hợp) |
| Phân tích viên (analyst) | Thêm: dữ liệu chi tiết (đã che PII), cấu hình thu thập, chạy các bước pipeline (trừ huấn luyện), gán nhãn |
| Quản trị (admin) | Thêm: nội dung gốc, huấn luyện và chọn mô hình, quản lý tài khoản, xem nhật ký truy cập |

`api/security_mw.py` (`RULES`) gán quyền tối thiểu cho từng route theo phương thức và đường dẫn. **Route chưa khai báo mặc định chỉ quản trị**, nên mỗi endpoint mới phải thêm một dòng vào `RULES`.

---

## 3. Ứng dụng

### 3.1. Cài đặt và chạy

Yêu cầu: Python 3.10+ (máy hiện tại dùng 3.14), Node.js 18+, Docker. Copy `.env.example` thành `.env`, đổi `POSTGRES_PASSWORD`, `ANONYMIZATION_SALT` (chuỗi ngẫu nhiên dài, giữ bí mật), `JWT_SECRET`, điền `YOUTUBE_API_KEY`.

```bash
# Cách nhanh: một lệnh làm hết (tạo venv, cài thư viện, bật Docker + DB, migrate, chạy API + webapp)
start.bat            # Windows; Linux/WSL: python run.py   (Ctrl+C dừng tất cả)

# Hoặc từng bước
make up               # PostgreSQL + Adminer (http://localhost:8080)
make migrate          # tạo/nâng cấp bảng, chạy lại sau mỗi lần cập nhật code
make api              # API ở :8000 (GET /health là route công khai duy nhất)
make frontend-install # một lần
make frontend         # webapp ở :5500
make down
```

Làm một lần mỗi máy:

```bash
python -m security.crypto genkey          # dán vào .env: DATA_ENCRYPTION_KEY=...
python -m security.tls                    # chứng chỉ HTTPS tự ký; webapp chạy https://localhost:5500
python -m security.users add <tên> --role admin   # tài khoản quản trị đầu tiên
```

Các lệnh luôn chạy từ thư mục gốc repo với `.venv` đã kích hoạt (`config/settings.py` đọc `.env` theo thư mục hiện tại). Đặt `PYTHONIOENCODING=utf-8` để in tiếng Việt đúng trên console Windows.

Lỗi hay gặp: cổng 5432 bị chiếm (đặt `POSTGRES_PORT=5433`), `make` không có (dùng lệnh tương ứng trong `Makefile`), đổi `.env` không có tác dụng (khởi động lại API), venv Windows và WSL không dùng chung được.

### 3.2. Pipeline

```bash
python -m pipeline datasets                 # tải + làm sạch UIT-VSFC, UIT-VSMEC vào data/datasets/
python -m pipeline train --task sentiment|emotion --model tfidf-lr|tfidf-svm|bilstm|visobert|phobert [--epochs 4]
python -m pipeline collect|clean [--dataset train|predict]  # thu thập / làm sạch một bộ dữ liệu (mặc định train)
python -m pipeline predict|trends|monitor                   # dự đoán / xu hướng / giám sát (bộ predict)
python -m pipeline run                      # chuỗi menu 2 trên bộ predict: 5 bước
python -m pipeline predict --sentiment-run <mã> [--emotion-run <mã>]   # (T-58) dự đoán bằng mô hình khác mô hình đang dùng (cũng nhận ở run); kết quả lưu riêng theo mô hình
python -m pipeline select --task sentiment --run-code <mã>  # chọn tay một mô hình (phải qua cổng kiểm định, hoặc --force)
python -m pipeline select --task sentiment --auto           # bỏ ghim, về chọn tự động
python -m pipeline train ... --extra social                 # huấn luyện UIT + dữ liệu MXH (thích nghi miền)
python -m pipeline assess [--all]                           # chấm f1_social + cổng kiểm định, rồi chọn lại
python -m pipeline ensemble --task sentiment|emotion        # kết hợp 2-3 họ mô hình
python -m pipeline label-queue --task sentiment --n 200     # hàng đợi gán nhãn chủ động -> data/datasets/labeling/*.csv
python -m pipeline label-import --task sentiment --file <x.csv> --user <tên>   # nhập nhãn gán ngoài (có kiểm định)
python -m pipeline gold [--install]                         # dựng tập MXH thật từ nhãn thống nhất (--install: thay tập giả lập)
python -m pipeline simulate [--seed 42] | simulate --purge | simulate --move  # dữ liệu MXH GIẢ LẬP (platform='sim', bộ dự đoán)
python -m security.integrity seal|verify                    # niêm phong / kiểm tra mã băm artifact mô hình
python -m models.sentiment.rename_runs [--dry-run]          # một lần: đổi tên thư mục mô hình cũ sang mã mới
python -m experiments.<poisoning|topics_eval|dp|federated|robustness|llm|perf|security_eval|domain_eval|e2e_eval|labeling_eval>
python -m storage.backup                    # pg_dump có mã hóa vào data/backups/
python -m pytest -q                         # kiểm thử Python
```

Mỗi bước ghi một dòng vào `pipeline_runs`; mỗi lần huấn luyện ghi vào `model_runs` (chỉ số, ma trận nhầm lẫn, tham số). Thiếu `YOUTUBE_API_KEY` thì bước thu thập ghi "Bỏ qua". Webapp chạy bước pipeline bằng tiến trình con; `train` và `datasets` chỉ quản trị được chạy. Máy huấn luyện hiện có GPU GTX 1050 Ti 4 GB (Pascal), dùng torch bản `cu126`; các bản CUDA mới hơn đã bỏ Pascal.

### 3.3. Webapp

Quy trình thường dùng: thêm nguồn thu thập → bật thu thập tự động → chạy pipeline → xem Tổng quan và Xu hướng.

Giao diện chia hai menu cha, mỗi menu một pipeline và một bộ dữ liệu riêng (xem 2.3):

| Menu | Mục con | Nội dung | Ai dùng |
|---|---|---|---|
| 1 · Tạo model | Thu thập | Job thu thập dữ liệu train, có nút tắt và số bình luận mục tiêu (đạt thì job tự tắt); nút "Thu thập ngay"; từ khóa, kênh, video theo dõi; tab Video; dữ liệu thô chưa làm sạch (chỉ quản trị) | Phân tích viên trở lên |
| | Làm sạch | Nút "Làm sạch dữ liệu" (liệt kê các bước, chạy bước clean), kết quả lượt gần nhất, danh sách bài đã làm sạch kèm cờ spam/trùng/ngôn ngữ | Phân tích viên trở lên |
| | Training | Tab Gán nhãn (độc lập, sửa nhãn của mình, tiến độ, kappa; quản trị: tạo đợt, nhập CSV, dựng tập vàng; có hiện tiêu đề video làm ngữ cảnh); tab Huấn luyện (chỉ quản trị) | Gán nhãn: phân tích viên trở lên |
| | Danh sách model | Trên cùng: đóng gói mô hình thành `.sssmodel` và tải về, đẩy gói lên (quản trị). Tab Quan điểm 3 lớp / Cảm xúc 7 nhãn: bảng cha-con (họ mô hình → các phiên bản), lọc, phân trang, icon mắt xem chi tiết (chỉ số, cổng kiểm định, ma trận nhầm lẫn, tham số), chọn mô hình, nút xem lịch sử đổi mô hình. Tab Thực nghiệm khoa học: câu hỏi nghiên cứu, phương pháp, kết quả chính, bảng số liệu | Xem: mọi vai trò; chọn, đóng gói, đẩy: quản trị |
| 2 · Dự đoán | Thu thập | Như trên nhưng thu liên tục, vào bộ dữ liệu dự đoán | Phân tích viên trở lên |
| | Làm sạch | Như trên, trên bộ dữ liệu dự đoán | Phân tích viên trở lên |
| | Dự đoán | Tổng quan cảm xúc, Xu hướng, Bài đã phân tích (đã che PII), Chạy dự đoán (chuỗi 5 bước, chọn mô hình mặc định hoặc mô hình khác). Ô "Xem kết quả của mô hình" đổi kết quả hiển thị sang mô hình đã chạy dự đoán. Kết quả từng lượt chạy xem bằng modal, hiển thị bằng nhãn | Tổng quan và Xu hướng: mọi vai trò; còn lại: phân tích viên trở lên |
| | Người dùng và nhật ký | Tài khoản, nhật ký truy cập | Quản trị |

Giao diện lưu JWT trong `sessionStorage`; mã 401 phát sự kiện `sss-logout`. Vite chuyển `/api/*` sang `localhost:8000`. Kiểu dữ liệu phản hồi được khai báo tay trong `frontend/src/api.ts`.

### 3.4. Triển khai lên server (Docker)

`docker-compose.prod.yml` chạy 3 container: `db` (Postgres), `api` (FastAPI + scheduler, tự `migrate` khi khởi động) và `web` (nginx phục vụ bản build frontend, chuyển `/api/` sang `api`). Chỉ `web` mở cổng, bind theo `BIND_ADDR` (IP Tailscale để chỉ người trong Tailscale vào được) và `WEB_PORT` (mặc định 8600). API dùng torch bản CPU nên không có GPU thì chỉ chạy được dự đoán, không huấn luyện nhanh; mô hình và dữ liệu nằm trong volume `appdata` (`/app/data`).

```bash
# trên server, trong thư mục repo, sau khi tạo .env (xem .env.example, thêm BIND_ADDR và WEB_PORT)
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml exec api python -m security.users add <tên> --role admin --random
# cập nhật: git pull rồi chạy lại lệnh up -d --build
```

**Đẩy mô hình đã huấn luyện ở máy khác lên server (T-56, đề xuất).** Server chỉ có CPU, nên huấn luyện ở máy có GPU rồi đẩy lên. `models/sentiment/bundle.py` đóng gói artifact cùng bản ghi `model_runs` thành file `.sssmodel` và ký HMAC-SHA256 bằng `MODEL_SIGNING_KEY`. Khóa này phải **giống nhau** trong `.env` của hai máy và không đưa vào git. Server kiểm chữ ký **trước** khi giải nén, vì `model.joblib` là pickle, nạp là chạy mã. Sau đó server kiểm tên và loại file, SHA-256 từng file, mã băm artifact, rồi niêm phong lại, chạy cổng kiểm định trên server và nạp thử. Lỗi ở bất kỳ bước nào thì gỡ hết. Mô hình nhập xong hiện ở trang Mô hình (thẻ "nhập từ máy khác") và chọn hoặc tự chọn như mô hình huấn luyện tại chỗ. Ensemble tự kéo theo các thành viên.

```bash
# máy huấn luyện: tạo gói (mặc định ghi vào data/exports/, đã có trong .gitignore)
python -m models.sentiment.bundle export --selected        # (T-57) mọi mô hình đang dùng gộp vào 1 file models-<thời gian>.sssmodel
python -m models.sentiment.bundle export --run-code sentiment-visobert-v2-20261118-2308   # hoặc chọn từng mô hình (lặp --run-code để gộp)

# cách 1 - lệnh push (nên dùng, T-57): chia phần 8 MB, 4 luồng song song, tự thử lại; đứt mạng thì chạy lại đúng lệnh để tải tiếp
python -m models.sentiment.bundle push data/exports/sentiment-visobert-v2-20261118-2308.sssmodel --url http://sss.codestech.site --user <admin> [--select]

# (T-58) hoặc đóng gói ngay trên webapp máy huấn luyện: Danh sách model -> "Đóng gói mô hình" -> chọn mô hình -> Đóng gói -> Tải về
# cách 2 - webapp: Danh sách model -> "Đẩy mô hình lên" (quản trị): chọn hoặc kéo thả gói, cùng cơ chế chia phần; dừng giữa chừng thì chọn lại đúng file để tải tiếp

# cách 3 - qua SSH (khi không vào được webapp)
scp data/exports/sentiment-visobert-v2-20261118-2308.sssmodel <server>:/tmp/
ssh <server>
docker cp /tmp/sentiment-visobert-v2-20261118-2308.sssmodel sss-api-1:/app/data/
docker exec sss-api-1 python -m models.sentiment.bundle import /app/data/sentiment-visobert-v2-20261118-2308.sssmodel --by nam --delete-after [--select]
rm /tmp/*.sssmodel
```

**Tải lên theo từng phần (T-57, đề xuất).** Proxy ngoài của `sss.codestech.site` chặn request trên khoảng 100 MB (đo 08/12/2026: 20 MB qua, 120 MB bị 413), nên gửi nguyên gói 373-520 MB không được. API `/models/import/uploads`: `POST` mở phiên (trả `upload_id`, `chunk_size` = `MODEL_UPLOAD_CHUNK_MB`, mặc định 8), `PUT ...?offset=` ghi từng phần vào đúng vị trí (kiểm `X-Chunk-Sha256` nếu có), `GET` xem các đoạn đã nhận để tải tiếp, `POST .../finish` kiểm đủ phần, kiểm chữ ký rồi nhập nền như trước, `DELETE` hủy. Server ghi vào 1 file cấp sẵn kích thước nên không phải ghép file (chỉ tốn 1 lần dung lượng). Phiên bỏ dở bị xóa sau 24 giờ. Khi server đang nhập gói khác, `finish` trả 423 và giữ nguyên phần đã tải, client tự chờ rồi kết thúc lại. Không nén thêm: trọng số `model.safetensors` nén zlib còn to hơn 5,7%. Nhập chạy nền, kết quả ở `/pipeline/runs?step=model-import`. `POST /models/import` (gửi nguyên file) vẫn giữ cho mạng nội bộ.

Nếu server chưa có tập MXH (`data/datasets/social/`), cổng kiểm định vẫn chạy các kiểm tra còn lại, và F1 MXH giữ số của máy gốc. Gói ghi phiên bản Python, scikit-learn, torch và transformers của máy xuất. Mô hình TF-IDF (joblib) có thể lỗi nếu scikit-learn hai máy khác nhau, khi đó bước nạp thử sẽ từ chối.

---

## 4. Kết quả thực nghiệm hiện có

Tất cả trên bộ dữ liệu công khai (UIT-VSFC 16.175 câu, UIT-VSMEC 6.927 câu), **chưa có kết quả trên dữ liệu YouTube thật**.

| Lần chạy | Task | Mô hình | Accuracy | F1-macro |
|---|---|---|---|---|
| R-01 | Quan điểm | TF-IDF + Logistic Regression | 0.8895 | 0.7632 |
| R-02 | Quan điểm | TF-IDF + Linear SVM | 0.8992 | 0.7624 |
| R-08 | Quan điểm | BiLSTM | 0.8778 | 0.7566 |
| R-05 | Quan điểm | ViSoBERT | 0.9305 | 0.8089 |
| R-09 | Quan điểm | PhoBERT-base-v2 | 0.9384 | **0.8314** |
| R-03 | Cảm xúc | TF-IDF + Logistic Regression | 0.6089 | 0.5954 |
| R-04 | Cảm xúc | TF-IDF + Linear SVM | 0.6147 | 0.5880 |
| R-07 | Cảm xúc | BiLSTM | 0.5224 | 0.5026 |
| R-10 | Cảm xúc | PhoBERT-base-v2 | 0.6522 | 0.5896 |
| R-06 | Cảm xúc | ViSoBERT | 0.7013 | **0.6650** |

Trả lời CH1: PhoBERT-base-v2 tốt nhất cho quan điểm, ViSoBERT tốt nhất cho cảm xúc 7 nhãn. Lớp "Trung tính" của UIT-VSFC yếu (chỉ khoảng 4% dữ liệu, F1 baseline 45,6%).

Các thực nghiệm bổ sung:

| Thực nghiệm | Kết quả chính |
|---|---|
| Lỗi theo loại nhiễu (T-41) | Bỏ dấu là điểm yếu lớn nhất: PhoBERT quan điểm 0.8314 → 0.599, ViSoBERT 0.8089 → 0.7118. Chuẩn hóa teencode giữ lại +0.04–0.05 F1 cho TF-IDF/BiLSTM. Câu có emoji khó hơn ở bài toán cảm xúc |
| LLM cục bộ (T-40) | Qwen2.5-1.5B few-shot: quan điểm F1 0.7478 (fine-tune 0.80 trên cùng mẫu), cảm xúc 0.2988 (fine-tune 0.68); chậm hơn khoảng 40–56 lần |
| DP-SGD (T-44) | Lớp phân loại trên đặc trưng ViSoBERT đóng băng. Quan điểm F1 0.7522 → 0.6637 (ε=8) → 0.6058 (ε=1); cảm xúc 0.604 → 0.3885 → 0.2592. Quyền riêng tư càng chặt thì độ chính xác càng giảm |
| Đầu độc dữ liệu (T-45) | Đổi 40% nhãn: quan điểm F1 0.7508 → 0.5465 (có phòng vệ 0.5623), cảm xúc 0.5948 → 0.422 (phòng vệ 0.5025) |
| Học liên kết mô phỏng (T-48) | FedAvg 5 bên, 40 vòng, 3 seed. Quan điểm: tập trung 0.7743, FedAvg IID 0.7522, lệch nhãn mạnh (α=0.1) 0.6652, mỗi bên tự học chỉ 0.3194. Cảm xúc: 0.6182 / 0.5969 / 0.445 / 0.1831. Dữ liệu càng lệch giữa các bên thì kết quả càng kém, nhưng vẫn hơn hẳn mỗi bên tự học |

**Huấn luyện thêm dữ liệu MXH giả lập (R-11…R-22, 23/11/2026).** Cột "F1 MXH" đo trên tập test MXH **giả lập** (DS-05), chỉ để so sánh tương đối giữa các mô hình, **không phải độ chính xác thật**. 17/22 lần huấn luyện qua cổng kiểm định; không đạt là 5 bản v1 ngày 01/11 (ViSoBERT, PhoBERT quan điểm; ViSoBERT, BiLSTM, PhoBERT cảm xúc).

| Lần chạy | Task | Mô hình | Accuracy (test UIT) | F1-macro (test UIT) | F1 MXH (giả lập) |
|---|---|---|---|---|---|
| R-11 | Quan điểm | TF-IDF + Logistic Regression | 0.8923 | 0.7550 | 0.7908 |
| R-12 | Quan điểm | TF-IDF + Linear SVM | 0.9040 | 0.7662 | 0.7617 |
| R-15 | Quan điểm | BiLSTM | 0.8860 | 0.7576 | 0.6791 |
| R-17 | Quan điểm | ViSoBERT | 0.9340 | 0.8179 | **0.9066** (đang được chọn) |
| R-19 | Quan điểm | PhoBERT-base-v2 | 0.9419 | 0.8352 | 0.8890 |
| R-21 | Quan điểm | Kết hợp PhoBERT + TF-IDF SVM + BiLSTM | 0.9296 | 0.8075 | 0.8804 |
| R-13 | Cảm xúc | TF-IDF + Logistic Regression | 0.6032 | 0.5831 | 0.7802 |
| R-14 | Cảm xúc | TF-IDF + Linear SVM | 0.6104 | 0.5836 | 0.8075 |
| R-16 | Cảm xúc | BiLSTM | 0.5584 | 0.5215 | 0.7337 |
| R-18 | Cảm xúc | ViSoBERT | 0.6840 | 0.6544 | 0.8568 |
| R-20 | Cảm xúc | PhoBERT-base-v2 | 0.6522 | 0.6383 | 0.8269 |
| R-22 | Cảm xúc | Kết hợp TF-IDF LR + PhoBERT | 0.6811 | 0.6619 | **0.8583** (đang được chọn) |

| Thực nghiệm | Kết quả chính (dữ liệu MXH giả lập) |
|---|---|
| Lệch miền và thích nghi miền (`domain_eval`) | Chỉ học trên UIT: PhoBERT quan điểm 0,831 trên UIT nhưng 0,659 trên MXH. Ghép dữ liệu MXH nâng F1 MXH quan điểm 0,680 → 0,907 (ViSoBERT), cảm xúc 0,558 → 0,858 (kết hợp). Điểm yếu: câu mỉa mai (accuracy quan điểm 0,577, cảm xúc 0,115, n=26) và câu không dấu (0,813 / 0,643, n=182) |
| Cả chuỗi (`e2e_eval`) | Làm sạch loại nhầm 5/1.392 bình luận hợp lệ (0,4%); lọc spam bắt 80% (spam không kèm link/SĐT lọt qua); quan điểm F1 0,893, cảm xúc 0,863; xu hướng đúng 4/6 chủ đề, chiều cảm xúc đúng 3/6; bảo mật đầu cuối 12/12 đạt |
| Gán nhãn tối ưu (`labeling_eval`) | Kết hợp mô hình không hơn mô hình đơn tốt nhất (quan điểm −0,026, cảm xúc +0,001). Cảm xúc: ngưỡng tin cậy 0,6 tự gán 75% bình luận với accuracy 0,955. Gán nhãn chủ động: 600 nhãn đạt F1 MXH bằng 1.000 nhãn chọn ngẫu nhiên (0,764 quan điểm, 0,765 cảm xúc), tiết kiệm 40% công gán |

**Lần thu thập YouTube thật đầu tiên (23/11/2026, máy Nam).** 6 từ khóa × 6 video → 2.970 bình luận, còn 1.422 câu tiếng Việt dùng được sau làm sạch (48%; 35% không phải tiếng Việt). Tỉ lệ dự đoán độ tin cậy thấp: quan điểm 4,1% (giả lập 0,9%), cảm xúc 48,6% (giả lập 26%), nên số trên dữ liệu giả lập là lạc quan, nhất là cảm xúc. Chưa có nhãn thật để đo F1.

**Chuyển sang làm sạch clean-v2 (07/12/2026, máy Nam).** T-51 của Lâm đổi cách làm sạch: không còn chèn khoảng trắng quanh dấu câu, số và emoji. Đã làm sạch lại UIT-VSFC, UIT-VSMEC và tập MXH giả lập theo `clean-v2` rồi chấm lại 22 lần huấn luyện (`assess --all`). F1 MXH của cả 22 lần **không đổi**. Kiểm tra trực tiếp: 352/1.500 câu test MXH, 3.166/3.166 câu test VSFC và 395/693 câu test VSMEC khác nhau giữa v1 và v2, nhưng 2 mô hình đang dùng **không đổi nhãn câu nào**; xác suất chỉ lệch 1–5%. Vì vậy **không cần huấn luyện lại** khi chuyển sang clean-v2. Mô hình mới vẫn nên huấn luyện trên dữ liệu v2 cho khớp đầu vào.

Giới hạn: DP-SGD và học liên kết toàn bộ Transformer chưa làm được vì GPU 4 GB không đủ bộ nhớ; các thực nghiệm DP và gom chủ đề dùng embedding ViSoBERT **tiền huấn luyện, đóng băng** để bảo đảm DP có ý nghĩa.

---

## 5. Hiện trạng và việc còn lại

**Đã có:** thu thập YouTube (chạy được), lập lịch trong API, ẩn danh, mã hóa khi lưu, pipeline học máy đầy đủ, webapp có đăng nhập, phân quyền, nhật ký truy cập, các thực nghiệm an ninh.

**Chưa có:**

- **Dữ liệu thật.** Chưa có dữ liệu YouTube thu thập đủ lâu. TikTok chờ key.
- **Dữ liệu gán nhãn từ bình luận thật.** Mô hình đang học trên phản hồi sinh viên (UIT-VSFC) nên lệch miền khi gặp bình luận mạng xã hội; giám sát đã đo JS = 0.32. Cần gán nhãn khoảng 1.000–2.000 bình luận YouTube (cả Nam và Lâm cùng gán một phần chung để đo độ đồng thuận), rồi huấn luyện lại và đánh giá trên tập test YouTube riêng. Đã có công cụ gán nhãn (mục 2.4): trang Gán nhãn, kappa, nhập CSV có kiểm định, dựng tập vàng. Còn thiếu hướng dẫn gán nhãn có ví dụ cho 3 lớp và 7 nhãn, và **người gán**. Đề xuất vòng đầu: một đợt ngẫu nhiên 300 câu (làm test, 200 câu chung để đo kappa), một đợt chủ động 200–400 câu (làm train); sau đó `gold --install`, `assess --all`, `simulate --purge`.
- **Duyệt tiêu chí chọn mô hình** theo F1 MXH (mục 1.4).
- **Dự đoán xu hướng thật** (mục 2.4) và BERTopic.
- **Chốt các vấn đề mở:** nền tảng và lĩnh vực áp dụng (ví dụ giá điện, giá vàng, thương hiệu), cách gán nhãn (ai, bao nhiêu mẫu), tiêu chí định lượng thế nào là một xu hướng, cơ sở pháp lý và thời gian lưu dữ liệu (rà soát tuân thủ Luật 91/2025/QH15), phân công lại phần việc thuyết minh giao cho Nguyễn Viết Doanh, và cập nhật thuyết minh theo các quyết định ở mục 1.4.
- **Hợp nhất hai bộ tiền xử lý** (xem mục 1.4).
- Hàng đợi dữ liệu (Kafka/RabbitMQ) và phân tích thời gian thực: hướng phát triển sau.

**Phạm vi không làm:** video/âm thanh/hình ảnh, cảm xúc theo khía cạnh (ABSA), học liên kết triển khai thật, cảnh báo khủng hoảng.

### Nguồn dữ liệu ngoài YouTube (đề xuất, tra cứu 25/11/2026)

Chưa có trong thuyết minh. Các mục có dấu * là kiến thức chung, chưa kiểm chứng lại bằng nguồn chính thức.

| Nguồn | Khả năng lấy bình luận công khai | Đánh giá cho đề tài |
|---|---|---|
| **Threads** (API chính thức) | Có `keyword_search` trên bài công khai, cần quyền `threads_keyword_search` qua duyệt ứng dụng của Meta | **Nên thử đầu tiên**: tiếng Việt, tìm theo từ khóa, đúng kiểu dữ liệu ngắn mang cảm xúc. **Đã có khung client (T-49, 04/12/2026), chưa test bằng JSON thật**; app Meta đã tạo, hai quyền ở trạng thái "Sẵn sàng thử nghiệm", chưa qua xét duyệt. Có thêm quyền `threads_trending_topics` (chủ đề thịnh hành), chưa dùng |
| **Telegram** (nhóm, kênh công khai)* | Đọc được bằng API chính thức (Telethon, cần `api_id`), không phải duyệt | Dễ làm, nhiều nhóm tiếng Việt về tài chính, tin tức; cần cân nhắc quyền riêng tư vì tin nhắn nhóm |
| **Tin tức qua RSS và Google Trends***: không có bình luận | Tiêu đề, thời điểm, từ khóa tìm kiếm tăng nhanh | Dùng làm tín hiệu xu hướng chung để đối chiếu, không dùng để huấn luyện cảm xúc |
| **Facebook** (Graph API) | Đọc bình luận của Page công khai cần tính năng Page Public Content Access, duyệt ứng dụng nghiêm ngặt; trường `id` của bình luận không còn trả về theo cách này | Nhiều người Việt dùng nhất nhưng khó nhất; Meta Content Library dành cho nhà nghiên cứu thuộc tổ chức học thuật, cần xin qua trường |
| **TikTok** (Research API) | Chỉ mở cho nhà nghiên cứu tại Mỹ, châu Âu, Canada, Brazil theo trang chính thức | Có thể không đủ điều kiện từ Việt Nam; code TikTok hiện có chưa dùng được, xem lại trước khi tốn công |
| **Reddit** (API) | Miễn phí cho nghiên cứu phi thương mại sau khi được duyệt; có nguồn tin cho rằng quyền truy cập công khai sẽ đóng vào 2027 (chưa xác nhận) | Ít nội dung tiếng Việt, ưu tiên thấp |

Nguồn đã tra: trang Threads API `keyword-search`, trang Research Tools của TikTok for Developers, tài liệu Meta Page Public Content Access. Không nên cào HTML các trang chưa có API công khai vì rủi ro vi phạm điều khoản và Luật 91/2025/QH15.

---

## 6. Phân công và quy ước làm việc

Hai người, mỗi người một Claude, làm song song trên các module riêng.

| Người | Phụ trách | Thư mục / file |
|---|---|---|
| **Lâm** | Thu thập, xử lý dữ liệu (làm sạch, tiền xử lý), lưu trữ thô, hạ tầng chạy | `collector/`, `preprocessing/` (cả `text.py`, trừ phần che PII), bước `collect` và `clean` trong `pipeline/steps.py`, `pipeline/datasets.py`, `tests/`, `run.py`, `start.bat`, `docker-compose.yml`, trang Thu thập (`CollectorConfig.tsx`, `PostsTable.tsx`, `VideosTab.tsx`) |
| **Nam** | 4 phần: mô hình, gán nhãn, dự đoán, bảo mật (kèm xu hướng, giám sát và webapp của các phần này) | `models/`, `experiments/`, `security/` (gồm che PII `mask_pii` trong `preprocessing/text.py`), `pipeline/` trừ bước `collect`/`clean` và `datasets.py`, `api/app_routes.py`, `api/security_mw.py`, `storage/migrate.py`, `storage/backup.py`, các trang webapp còn lại |

Ranh giới giữa hai phần là **bảng CSDL** và **API**. Đổi những thứ này là đổi "hợp đồng" và phải báo người kia: các cột của `raw_posts` (Lâm ghi, Nam đọc), việc băm tác giả, việc mã hóa `content`.

File dùng chung (`storage/models.py`, `storage/migrate.py`, `api/main.py`, `config/settings.py`, `requirements.txt`, `frontend/src/App.tsx`, `frontend/src/api.ts`, `Makefile`, `.env.example`): **chỉ thêm vào cuối phần của mình, không sắp xếp lại, không định dạng lại cả file.** Câu SQL trong `UPGRADES` phải chạy lại được nhiều lần (`IF NOT EXISTS`). Biến môi trường hoặc thư viện mới: báo người kia thêm vào máy của họ.

Quy trình: mỗi đầu việc một nhánh `nam/T-xx-...` hoặc `lam/T-xx-...`, ghép vào `main` qua pull request, không commit thẳng lên `main`, không force push. Commit bắt đầu bằng `Nam:` hoặc `Lâm:`. Chạy `python -m pytest -q` (và `npm run build --prefix frontend` nếu sửa giao diện) trước khi commit. Mỗi lần sửa đổi phải ghi vào [LICH_SU_CHINH_SUA.md](LICH_SU_CHINH_SUA.md).

---

## 7. Cấu trúc thư mục

```
config/          cấu hình tập trung (đọc từ .env)
storage/         kết nối CSDL, định nghĩa bảng, migrate.py, backup.py
security/        ẩn danh, mã hóa, đăng nhập/JWT, phát hiện tấn công, CLI tài khoản, chứng chỉ TLS
collector/       thu thập YouTube/TikTok, scheduler
preprocessing/   làm sạch văn bản mạng xã hội tiếng Việt
pipeline/        điều phối các bước + ghi nhật ký chạy (python -m pipeline)
models/
  sentiment/     huấn luyện, đánh giá, dự đoán quan điểm và cảm xúc
  trend/         phát hiện chủ đề và phân loại xu hướng
experiments/     thực nghiệm bổ sung (kết quả: data/experiments/*.json)
api/             FastAPI (main.py: thu thập; app_routes.py: webapp; security_mw.py: phân quyền)
frontend/        webapp React + Ant Design (Vite)
tests/           kiểm thử pytest cho collector và bộ tiền xử lý của Lâm
data/            dataset, mô hình, log, sao lưu (không commit)
```
