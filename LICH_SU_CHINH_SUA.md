# Lịch sử chỉnh sửa

Mỗi lần sửa dự án thêm **một mục mới lên đầu danh sách** (mới nhất trước), không sửa hay xóa mục cũ. Tổng quan hệ thống ở [TONG_QUAN.md](TONG_QUAN.md).

Mẫu mục:

```markdown
## YYYY-MM-DD · Tên người · Tóm tắt một dòng
- **Sửa gì:** ...
- **File chính:** ...
- **Ghi chú:** việc người kia cần làm (chạy migrate, thêm biến .env...), hoặc "không"
```

Người sửa ghi tên thật (Nam hoặc Lâm). Nếu Claude làm trên máy của ai thì ghi tên người đó, thêm "(cùng Claude)". Các mục trước 2026-11-24 được dựng lại từ lịch sử git, nên chỉ ghi ở mức tổng quát.

---

## 2026-12-09 · Nam (cùng Claude) · T-58: làm lại giao diện Danh sách model và Dự đoán, đóng gói mô hình trên webapp, chọn mô hình khi dự đoán, bảng dùng chung
- **Sửa gì (đề xuất, chưa có trong thuyết minh):**
  - **Bảng dùng chung `DataTable`** (`frontend/src/DataTable.tsx`): header (tiêu đề + nút), thanh lọc khai báo (tìm kiếm / chọn / checkbox, nút "Xóa bộ lọc"), phân trang tiếng Việt, chế độ phân trang phía máy khách hoặc phía server. Cột cuối `viewColumn` = icon mắt mở modal xem chi tiết, thay cho dấu "+" mở rộng dòng. Mọi bảng dữ liệu của webapp đã chuyển sang `DataTable`.
  - **Modal tải file dùng chung `FileUploadModal`**: chọn hoặc kéo thả, kiểm đuôi / dung lượng / file rỗng trước khi gửi, thanh tiến độ, Tạm dừng (giữ phần đã gửi để tải tiếp).
  - **Danh sách model**: khung "Chuyển mô hình giữa các máy" lên đầu trang, gồm nút **Đóng gói mô hình** (chọn mô hình, mặc định các mô hình đang dùng → tạo gói `.sssmodel` đã ký trong `data/exports/` → tải về; xem / xóa các gói đã đóng) và nút **Đẩy mô hình lên** (mở `FileUploadModal`). Hai tab Quan điểm 3 lớp / Cảm xúc 7 nhãn, bảng cha-con theo họ mô hình (dòng cha = họ có nhiều phiên bản, mở bằng mũi tên), lọc theo họ / dữ liệu / kiểm định / đang dùng / nhập từ máy khác. Chi tiết một lần huấn luyện trong modal 3 tab (tổng quan + cổng kiểm định từng tiêu chí, theo lớp + ma trận nhầm lẫn, tham số + quá trình theo epoch). Lịch sử đổi mô hình chuyển vào modal mở bằng nút "Xem lịch sử đổi mô hình". Thực nghiệm bổ sung thành tab "Thực nghiệm khoa học": danh sách theo câu hỏi nghiên cứu, mỗi thực nghiệm có câu hỏi, phương pháp, kết quả chính, bảng số liệu (sửa lỗi bảng có hàng dạng mảng trước đây hiện toàn "—"), môi trường chạy.
  - **Dự đoán**: chạy dự đoán bằng **mô hình mặc định** (đang dùng) hoặc **chọn mô hình** cho từng bài toán; mô hình đang dùng không đổi. Kết quả lưu riêng theo mô hình (`analysis_results.model_name` như trước), ô "Xem kết quả của mô hình" ở Tổng quan và Bài đã phân tích đổi sang kết quả của mô hình đó. Lịch sử chạy hiển thị tóm tắt và modal kết quả bằng nhãn tiếng Việt (dự đoán, xu hướng, giám sát, làm sạch, huấn luyện, chấm lại...) thay cho chuỗi JSON.
  - **Xem nội dung gói** (bổ sung 2026-12-10): bảng "Gói đã đóng" có nút mắt mở modal liệt kê các mô hình trong gói (mô hình chính / thành viên ensemble, bài toán, phiên bản, F1 test UIT, F1 MXH, dung lượng, so với máy này: đã có / chưa có / trùng mã khác nội dung) cùng thời điểm đóng gói và phiên bản thư viện. API `GET /models/exports/{tên}.sssmodel/info` (chỉ quản trị) đọc `bundle.json` sau khi kiểm chữ ký, không giải nén; chữ ký sai trả 400.
  - API mới (chỉ quản trị): `GET/POST /models/exports`, `GET/DELETE /models/exports/{tên}.sssmodel` (tải gói, ghi nhật ký). `GET /dashboard/models` (mọi vai trò): mô hình đã có kết quả dự đoán. `POST /pipeline/run` nhận `sentiment_run` / `emotion_run` cho bước predict / run; `/dashboard/summary`, `/analysis/posts` nhận cùng tham số để xem kết quả theo mô hình. CLI: `python -m pipeline predict|run --sentiment-run <mã> --emotion-run <mã>`.
- **File chính:** `frontend/src/DataTable.tsx`, `FileUploadModal.tsx`, `RunInfo.tsx` (mới), `Models.tsx`, `ModelImport.tsx`, `PredictPage.tsx`, `Pipeline.tsx`, `Dashboard.tsx`, `AnalysisPosts.tsx`, `TrainCard.tsx`, `Admin.tsx`, `Trends.tsx`, `Labeling.tsx`, `frontend/src/api.ts` (thêm cuối), `api/app_routes.py`, `api/security_mw.py` (thêm 1 dòng RULES), `pipeline/steps.py`, `pipeline/__main__.py`, `models/sentiment/test_bundle.py`, `TONG_QUAN.md`.
- **Sửa file của Lâm (Nam đồng ý, chỉ đổi phần hiển thị bảng, không đổi cách gọi API):** `frontend/src/PostsTable.tsx`, `CleanedTable.tsx`, `VideosTab.tsx`, `CollectorConfig.tsx` (3 bảng từ khóa / video / kênh, thêm ô tìm và lọc bật/tắt) chuyển sang `DataTable`.
- **Kiểm thử:** `pytest` 103 qua. `npm run build` qua; lint chỉ còn cảnh báo cùng loại đã có. Thử API: đóng gói (gói TF-IDF 1,8 MB, 4,5 giây) → tải về → `bundle verify` hợp lệ → xóa; lỗi tên gói / mô hình sai bài toán / chưa đăng nhập đều bị chặn. Dự đoán bằng `sentiment-tfidf-lr-v2` gán 1.410 bài, mô hình đang dùng không đổi, Tổng quan đổi phân bố theo mô hình chọn. Chrome tự động 23 bước qua mọi trang (Danh sách model, Dự đoán, Training, Thu thập, Làm sạch, Xu hướng, Quản trị), gồm validate file sai đuôi, đẩy gói qua modal, đóng gói rồi tải về qua giao diện.
- **Ghi chú:** không cần migrate, không thêm biến `.env`. Tổng quan / Bài đã phân tích của bộ dự đoán hiện chỉ có dữ liệu giả lập (chọn nguồn "Giả lập" để thấy số liệu).

## 2026-12-08 · Nam (cùng Claude) · T-57: đẩy mô hình theo từng phần (vượt giới hạn proxy, song song, tải tiếp khi đứt mạng)
- **Vì sao:** proxy ngoài của `sss.codestech.site` (nginx) chặn request trên khoảng 100 MB (đo: 20 MB qua, 120 MB bị 413). Gói ViSoBERT 373 MB và ensemble cảm xúc 520 MB không đẩy được bằng 1 request như T-56. Đứt mạng giữa chừng cũng phải gửi lại từ đầu.
- **Sửa gì (đề xuất, chưa có trong thuyết minh):**
  - API `/models/import/uploads`: mở phiên, `PUT ?offset=` từng phần (kiểm SHA-256 từng phần nếu client gửi), xem phần đã nhận, `finish`, hủy. Server ghi vào file cấp sẵn kích thước, không phải ghép. Phiên bỏ dở xóa sau 24 giờ. Kiểm dung lượng đĩa trống trước khi nhận.
  - `finish` khi server đang nhập gói khác trả 423 và **giữ** phần đã tải (trước đây sẽ xóa luôn file vừa tải lên).
  - Lệnh mới `python -m models.sentiment.bundle push <gói> --url <webapp> --user <admin> [--select]`: 4 luồng song song, thử lại có giãn cách, chạy lại để tải tiếp (mã phiên lưu ở `<gói>.upload.json`).
  - Webapp: thẻ "Đẩy mô hình từ máy khác lên" dùng cùng cơ chế, có nút Tạm dừng, chọn lại đúng file để tải tiếp.
  - Cấu hình `MODEL_UPLOAD_CHUNK_MB` (mặc định 8). Route mới chỉ admin, có giới hạn tần suất riêng 3000/phút. Không ghi nhật ký từng `PUT` phần (mở và kết thúc phiên vẫn ghi).
  - Không nén: trọng số safetensors nén zlib còn to hơn 5,7%.
  - Đẩy 1 file: `export --selected` gộp mọi mô hình đang dùng vào 1 gói. Gói ghi (có ký) danh sách `primary` = mô hình người dùng xuất. Sửa lỗi T-56: nhập gói nhiều mô hình với `--select` trước đây bỏ qua mô hình không phải ensemble nếu gói có 1 ensemble bất kỳ; nay chỉ chọn mô hình trong `primary`, thành viên ensemble kéo theo không bị chọn. Đã thử trên image server với DB trống: gói gộp 893 MB nhập xong, chọn đúng ViSoBERT (3 lớp) và ensemble (7 nhãn).
- **File chính:** `api/app_routes.py`, `api/security_mw.py`, `models/sentiment/bundle.py`, `models/sentiment/test_bundle.py`, `frontend/src/api.ts`, `frontend/src/ModelImport.tsx`, `config/settings.py`, `.env.example`, `TONG_QUAN.md`.
- **Sửa file của Lâm:** `frontend/nginx.conf`: `location = /api/models/import` đổi thành `location ^~ /api/models/import` để các route `/uploads/...` cũng được gửi body lớn.
- **Sửa lỗi chung của webapp (file `frontend/src/main.tsx` do Lâm tạo):** antd v5 trên React 19 không hiện thông báo nổi (`message.success/error/info...`, dùng ở 13 trang) vì antd mặc định render kiểu React 18. Thêm `unstableSetRender` (có sẵn trong antd 5.29, không cài thêm gói) để antd dùng `createRoot` của React 19. Đã thử trên Chrome: thông báo hiện lại.
- **Thử giao diện trên Chrome (Playwright):** chọn 1 file gộp 893 MB, bấm Tạm dừng ở khoảng 50%, chọn lại đúng file thì tải tiếp từ 51%. Tổng 112 phần đúng bằng số phần của file, không gửi trùng. Nhập xong báo thành công.
- **Kiểm thử:** 102 test đạt, frontend build đạt. Thử thật trên máy Nam: gói 373 MB ngắt ở 43% rồi chạy lại thì tải tiếp từ 168 MB. Đẩy liền 2 gói thì gói thứ 2 chờ gói đầu nhập xong rồi mới nhập. Sai SHA-256 phần trả 422, chưa đủ phần trả 409, gói rác trả 400, không để lại file sót.
- **Lâm cần làm:** sau khi merge thì build lại trên server (`docker compose -f docker-compose.prod.yml up -d --build`). Proxy ngoài phải cho phép body ≥ 8 MB (hiện đã đạt); nếu nhỏ hơn thì giảm `MODEL_UPLOAD_CHUNK_MB` trong `.env` server.

## 2026-12-07 · Nam (cùng Claude) · T-56: đẩy mô hình đã huấn luyện ở máy khác lên server (SSH hoặc webapp)
- **Sửa gì:**
  - `models/sentiment/bundle.py` (đề xuất, chưa có trong thuyết minh): `export` / `verify` / `import`.
    - Gói `.sssmodel` (zip) chứa artifact, bản ghi `model_runs`, SHA-256 từng file và phiên bản thư viện, được ký HMAC-SHA256 bằng `MODEL_SIGNING_KEY`.
    - Ensemble tự kéo theo các thành viên.
  - **Bảo mật** (vì `model.joblib` là pickle):
    - Kiểm chữ ký trước khi giải nén, chỉ nhận tên và loại file đã biết, giới hạn dung lượng, kiểm SHA-256 từng file và mã băm artifact gốc.
    - Sau đó niêm phong lại, chạy cổng kiểm định trên máy nhập và nạp thử 1 câu.
    - Lỗi ở bất kỳ bước nào thì gỡ hết thư mục và bản ghi.
    - Nhập lại gói đã có (cùng mã băm) thì bỏ qua. Trùng tên nhưng khác nội dung thì từ chối, không ghi đè.
  - **Webapp:**
    - `POST /models/import` (chỉ admin, thêm dòng ở `RULES`). Thân request là luồng byte, tối đa 4 GB, không cần `python-multipart`. Chữ ký kiểm ngay, sai thì trả 400.
    - Phần nhập chạy nền và ghi `pipeline_runs` (step `model-import`).
    - Trang Mô hình có thẻ "Đẩy mô hình từ máy khác lên" (`frontend/src/ModelImport.tsx`) với thanh tiến độ, và tag "nhập từ máy khác".
  - Sau khi nhập, mô hình được chọn tự động theo QD-12 như khi huấn luyện xong, hoặc chọn luôn nếu dùng `--select`.
- **Đã thử** bằng đúng image `api` của server (Python 3.12, torch CPU), với Postgres và volume trống:
  - Nhập gói ViSoBERT 373 MB và gói ensemble cảm xúc 520 MB (3 lần huấn luyện) xuất từ máy Nam (Python 3.14, CUDA). Nạp và dự đoán được, qua kiểm định, tự chọn đúng.
  - Tải lên qua API: analyst bị 403, gói sửa 1 byte bị 400, gói không phải zip bị 400, gói hợp lệ được nhập nền.
  - File model hỏng trong gói đã ký bị từ chối, không để lại gì.
  - 101 test đạt, frontend build đạt, `nginx -t` đạt.
- **File chính:** `models/sentiment/bundle.py`, `models/sentiment/test_bundle.py`, `api/app_routes.py`, `frontend/src/ModelImport.tsx`, `frontend/src/Models.tsx`.
  - File chung (chỉ thêm): `config/settings.py` (trường `model_signing_key`), `.env.example`, `api/security_mw.py` (1 dòng `RULES`), `frontend/src/api.ts` (cuối file).
  - Che khóa trong log: `security/logredact.py`.
- **Ghi chú cho Lâm** (sửa file của Lâm, xin xem lại):
  - `frontend/nginx.conf`: thêm `location = /api/models/import` (`client_max_body_size 4g`, không đệm, timeout 600 s). Các route khác giữ giới hạn mặc định 1 MB.
  - `.dockerignore` và `.gitignore`: thêm `data/exports`, `*.sssmodel`.
- **Việc cần làm trên server:**
  1. Thêm `MODEL_SIGNING_KEY` **giống hệt** máy Nam vào `.env` cạnh `docker-compose.prod.yml`. Gửi khóa qua kênh riêng, không qua git hay chat nhóm.
  2. `git pull`, rồi `docker compose -f docker-compose.prod.yml up -d --build`.
  3. Đẩy mô hình theo hướng dẫn ở `TONG_QUAN.md` mục 3.4.

## 2026-12-07 · Nam (cùng Claude) · T-55: chuyển dữ liệu huấn luyện sang clean-v2, chấm lại mô hình; xóa sao lưu chưa mã hóa; thu lại 8 video mất bình luận
- **Sửa gì:** (chỉ chạy lệnh và cập nhật tài liệu, không sửa code)
  - **Đồng bộ làm sạch.** T-51 nâng `PIPELINE_VERSION` lên `clean-v2`, nhưng tập huấn luyện vẫn ở `clean-v1`, nên lúc học và lúc dự đoán mô hình gặp văn bản làm sạch khác nhau.
    - Đã chạy `python -m pipeline datasets`, `simulate --seed 42` (cùng câu chữ, làm sạch v2) và `assess --all`.
    - F1 MXH của cả 22 lần huấn luyện không đổi. 2 mô hình đang dùng không đổi nhãn câu nào khi đầu vào chuyển từ v1 sang v2. Không cần huấn luyện lại. Kết quả ghi ở `TONG_QUAN.md` mục 4.
  - **Sao lưu.**
    - Tạo bản sao lưu mã hóa mới `20261207-221131-sss_db.sql.gz.enc`, đã thử giải mã, có đủ bảng `predict_*`.
    - Xóa 2 bản sao lưu cũ chưa mã hóa (`20261101-...sql.gz`, `20261106-...sql.gz`), vì chúng chứa nội dung gốc ở dạng rõ.
  - **Thu lại 8 video** từng mất toàn bộ bình luận vì lỗi trùng `post_id` (Lâm đã sửa ở T-53): được 2.837 bình luận vào bộ train.
    - `clean --dataset train` làm sạch lại 5.639 bài cũ theo v2.
    - Bộ train còn 5.852 câu tiếng Việt dùng được để gán nhãn (T-16).
  - Luồng giả lập ở bộ dự đoán đã được sinh lại, rồi chạy `clean --dataset predict`, `predict`, `trends` và `monitor`. `e2e_eval` cho số liệu như cũ (12/12 kiểm tra bảo mật).
- **File chính:** `TONG_QUAN.md`, `data/experiments/e2e_eval.json`.
- **Ghi chú cho Lâm:** trên máy Lâm cần chạy `python -m pipeline datasets`, `simulate`, `assess --all` để tập huấn luyện cũng lên clean-v2.
## 2026-12-07 · Nam (cùng Claude) · Ghép T-53 của Lâm: phần mô hình, gán nhãn, giả lập, bảo mật theo 2 bộ bảng train/predict
- **Sửa gì:** (Lâm đã đổi `pipeline/steps.py` và `api/app_routes.py`; đây là phần còn lại bên Nam)
  - **Giả lập** (`pipeline/simulate.py`): luồng bình luận giả lập ghi vào bộ **dự đoán** (`predict_raw_posts`). Từ T-53, xu hướng, giám sát và Tổng quan chỉ đọc bộ này; nếu vẫn ghi vào `raw_posts`, dữ liệu giả lập sẽ không hiện ở đâu.
    - `simulate --purge` xóa ở cả hai bộ.
    - Lệnh mới `simulate --move` chuyển luồng cũ từ bộ train sang bộ dự đoán mà không sinh lại, nên `data/datasets/social/` (tập chấm mô hình) không đổi.
  - **Gán nhãn** (`pipeline/labeling.py`): ghi rõ đọc bộ **train** (`datasets.TRAIN`), vì nhãn vàng dùng để huấn luyện và chấm mô hình.
  - **Thực nghiệm cả chuỗi** (`experiments/e2e_eval.py`): đọc bộ dự đoán. Kiểm tra "không lọt ID gốc" quét cả hai bộ bảng thô.
  - **Mã hóa** (`security/crypto.py`): `status` và `encrypt-existing` tính cả `raw_posts` lẫn `predict_raw_posts`.
  - **Đổi tên lần huấn luyện** (`models/sentiment/rename_runs.py`): cập nhật `model_name` ở cả `analysis_results` và `predict_analysis_results`.
- **Đã chạy trên máy Nam:**
  - `simulate --move` (1.501 bài), rồi `clean --dataset predict`, `predict`, `trends` (32 chủ đề) và `monitor`.
  - `e2e_eval` cho số liệu như trước khi tách (quan điểm F1 0,893, cảm xúc 0,863, xu hướng đúng 4/6) và đạt 12/12 kiểm tra bảo mật.
  - 95 test đạt, frontend build đạt.
- **File chính:** `pipeline/simulate.py`, `pipeline/__main__.py`, `pipeline/labeling.py`, `pipeline/__init__.py`, `experiments/e2e_eval.py`, `security/crypto.py`, `models/sentiment/rename_runs.py`, `TONG_QUAN.md`.
- **Ghi chú cho Lâm:**
  - Máy nào còn dữ liệu giả lập ở bộ train thì chạy `python -m pipeline simulate --move`, rồi `clean --dataset predict`, `predict` và `trends`.
  - Bộ dự đoán chưa có nguồn thu thập nào: cần thêm từ khóa hoặc kênh có `dataset='predict'` trên giao diện thì `python -m pipeline run` mới có dữ liệu thật.
## 2026-12-07 · Lâm (cùng Claude) · T-53: tách hệ thống thành 2 pipeline (menu 1 tạo model, menu 2 dự đoán), 2 bộ bảng dữ liệu
- **Sửa gì:**
  - Hai bộ bảng: bộ train giữ nguyên các bảng cũ (dữ liệu đang có thuộc bộ này), bộ predict là 5 bảng mới `predict_*` (`PredictRawPost`, `PredictCleanPost`, `PredictAnalysisResult`, `PredictVideoMeta`, `PredictVideoStatSnapshot`). `storage/datasets.py` chọn bộ; `search_queries`/`tracked_videos`/`tracked_channels` thêm cột `dataset`; `scheduler_state` thêm cột `target_posts` và dòng id=2.
  - Collector: `run_once(dataset)`, hai job nền (train, predict), job train tự tắt khi đạt `target_posts`. Video thịnh hành chỉ chạy cho bộ predict.
  - Pipeline: `collect`/`clean` nhận `--dataset` (mặc định train); `predict`, `trends`, `monitor` và `run` chạy trên bộ predict. `/pipeline/run` nhận `dataset`; `/pipeline/runs` lọc theo `dataset` (lượt cũ không ghi bộ dữ liệu được tính là train).
  - API: `dataset` cho `/posts`, `/posts/categories`, `/videos`, `/scheduler`, cấu hình thu thập; endpoint mới `GET /clean-posts`. Tổng quan, Xu hướng và `/analysis/posts` đọc bộ predict.
  - Sửa lỗi: `_ingest` chặn trùng ngay trong cùng một lô (SessionLocal không autoflush nên một bình luận xuất hiện hai lần trong lô làm cả lô bị `IntegrityError`).
  - Frontend: menu chia hai nhóm (1 · Tạo model: Thu thập, Làm sạch, Training, Danh sách model; 2 · Dự đoán: Thu thập, Làm sạch, Dự đoán). Trang Pipeline cũ tách: thẻ huấn luyện sang mục Training, chuỗi 5 bước sang tab "Chạy dự đoán". Job thu thập có nút "Thu thập ngay", số bình luận mục tiêu và thanh tiến độ.
  - Gán nhãn hiện tiêu đề video làm ngữ cảnh; tập vàng ghi thêm cột `video_title`.
- **File chính:** `storage/datasets.py` (mới), `storage/models.py`, `storage/migrate.py`, `collector/scheduler.py`, `collector/pipeline.py`, `pipeline/steps.py`, `pipeline/__main__.py`, `api/main.py`, `api/app_routes.py`, `api/schemas.py`, `api/security_mw.py`, `pipeline/labeling.py`, `frontend/src/` (App, CollectPage, CleanPage, TrainPage, PredictPage, TrainCard, CleanedTable...), `tests/test_datasets.py`
- **Ghi chú:** Nam: chạy `python -m storage.migrate` (tạo bảng `predict_*`, thêm cột). Tổng quan/Xu hướng sẽ trống tới khi bộ predict có dữ liệu (thu thập, làm sạch, chạy dự đoán ở menu 2). Mô hình chưa dùng ngữ cảnh video làm đầu vào (cần quyết định cách huấn luyện, xem TONG_QUAN 2.3). Đã sửa vài dòng trong file của Nam (`api/app_routes.py`: đổi sang bảng predict và thêm tham số `dataset`; `pipeline/labeling.py`: tiêu đề video; `api/security_mw.py`: một dòng cho `/clean-posts`).

## 2026-12-06 · Nam (cùng Claude) · Che API key bị lộ trong log; rà lỗi sau khi chạy trọn pipeline trên dữ liệu thật
- **Sửa gì:**
  - **Lỗi bảo mật:** httpx ghi log INFO nguyên URL request, mà YouTube nhận khóa qua `?key=...`, nên `YOUTUBE_API_KEY` hiện ở console của `python -m pipeline`, `python -m collector` và log của API (bộ lập lịch chạy trong API). Đã kiểm tra: `data/logs/` và mọi cột văn bản trong CSDL không chứa khóa.
  - Thêm `security/logredact.py` (đề xuất). Module vá `logging.Formatter.format` một lần cho cả tiến trình, nên áp cho mọi handler và cả traceback. Nó che `key=`, `access_token=`, `client_secret=`... và giá trị bí mật thật trong `.env`. Module được bật ở cuối `config/settings.py`, nên mọi tiến trình đọc cấu hình đều được che. `pipeline/runlog.py` cũng che lỗi và traceback trước khi lưu vào `pipeline_runs` (hiện trên webapp). Có test `security/test_logredact.py`. Đã thử với request YouTube thật: log hiện `key=***`.
  - Rà lại sau khi ghép `origin/main` và chạy `python -m pipeline run`: 78 test đạt, frontend build đạt, endpoint webapp trả 200 với dữ liệu thật. Monitor đã tách dữ liệu thật và giả lập, và cảnh báo lệch phân phối nhãn (JS ≈ 0,36).
- **File chính:** `security/logredact.py`, `security/test_logredact.py`, `config/settings.py` (thêm 3 dòng cuối, file chung), `pipeline/runlog.py`, `TONG_QUAN.md` (bảng 2.5).
- **Ghi chú cho Lâm:**
  - **Lỗi mất dữ liệu ở `collector/pipeline.py` (chưa sửa, chờ Lâm).** Session dùng `autoflush=False`. Khi một bình luận có hơn 5 trả lời, lô của một trang chứa cả trả lời kèm sẵn (`replies.comments`) lẫn toàn bộ trả lời lấy lại bằng `iter_replies`, nên cùng `post_id` bị thêm 2 lần. Lỗi `IntegrityError` làm mất cả trang 100 bình luận, lượt nào cũng lặp lại.
    - Đã xác nhận trên video thật: mỗi trang có 5 `post_id` trùng.
    - Hiện có 8 video với tổng khoảng 2.700 bình luận nhưng 0 bình luận được lưu.
    - Cách sửa đề xuất: trong `_ingest`, giữ một `set` các `post_id` đã gặp trong lô và bỏ qua lần thứ hai.
  - Code thu thập mới nên dùng `logging`, không in khóa ra bằng `print`. Không cần chạy migrate hay thêm biến `.env`.
## 2026-11-29 · Nam (cùng Claude) · T-16 gán nhãn độc lập + kappa + tập vàng; kiểm định file nhập; tách dữ liệu giả lập khỏi dữ liệu thật
- **Sửa gì:**
  - **Trang Gán nhãn** (`frontend/src/Labeling.tsx`, `pipeline/labeling.py`, endpoint `/labeling/*`).
    - Quản trị tạo đợt **ngẫu nhiên** (tập test) hoặc **chủ động** (câu mô hình phân vân nhất, tập train), gồm phần chung và phần chia cho từng người.
    - Mỗi người gán độc lập, không thấy nhãn của mô hình hay của người khác.
    - Có Cohen's kappa từng cặp, số mục mâu thuẫn, nhãn nghi vấn (mô hình chắc ≥ 90% mà người gán khác hẳn).
    - Nhập nhãn từ CSV; dựng tập vàng `data/datasets/social_real/` và tùy chọn thay tập MXH giả lập (`python -m pipeline gold --install`).
  - **Kiểm định file nhập** (`security/import_check.py`): chỉ CSV văn bản, ≤ 5 MB / 20.000 dòng, chặn file nhị phân, chặn CSV injection, kiểm tra cột và giá trị. File nhãn còn phải khớp CSDL. CSV xuất ra (`label-queue`) được vô hiệu hóa công thức.
  - **Tách dữ liệu giả lập** (`platform='sim'`):
    - trends chạy riêng từng nguồn; màn hình Xu hướng ưu tiên dữ liệu thật và cảnh báo khi đang hiện dữ liệu giả lập;
    - monitor chỉ cảnh báo trên dữ liệu thật;
    - Tổng quan mặc định chỉ hiện dữ liệu thật, có nút chuyển nguồn;
    - `label-queue` không còn lấy câu giả lập.
  - Huấn luyện, chấm và kết hợp mô hình bỏ dòng thiếu nhãn của task trong tập MXH (tập thật có thể chỉ có nhãn một task).
- **File chính:** `pipeline/labeling.py`, `pipeline/steps.py`, `pipeline/__main__.py`, `pipeline/__init__.py` (`SIM_PLATFORM`), `security/import_check.py`, `api/app_routes.py`, `api/security_mw.py` (3 dòng `RULES`), `storage/models.py` (bảng mới `LabelItem`, `Label` ở cuối), `frontend/src/{Labeling,Dashboard,Trends,App}.tsx`, `frontend/src/api.ts` (khai báo thêm ở cuối), `models/sentiment/{train,validate,ensemble}.py`, `experiments/e2e_eval.py`, kiểm thử `pipeline/test_labeling.py`, `security/test_import_check.py`
- **Ghi chú:**
  - Lâm: sau khi ghép, chạy `python -m storage.migrate` để tạo 2 bảng mới (không có ALTER). `App.tsx`: thêm một mục menu ở cuối.
  - Người gán cần tài khoản phân tích viên trở lên.
  - Trang Tổng quan và Xu hướng trước đây trộn dữ liệu giả lập; sau lần chạy trends kế tiếp mới có lượt tách nguồn.

## 2026-12-06 · Lâm (cùng Claude) · T-52: nút "Làm sạch dữ liệu" ở màn dữ liệu thô
- **Sửa gì:** Màn Thu thập › Dữ liệu thô có nút "Làm sạch dữ liệu". Bấm vào mở hộp thoại liệt kê số bài đang chờ, 8 bước biến đổi văn bản theo thứ tự (NFC, che PII, bỏ URL, chữ thường, chuẩn dấu thanh, gộp ký tự lặp, teencode, khoảng trắng) và 3 cờ đánh dấu (ngôn ngữ, spam, trùng lặp), kèm nút "Chạy làm sạch" gọi bước `clean` có sẵn. Chạy xong tự tải lại bảng. Chỉ sửa frontend; các bước là chữ cố định, chưa chỉnh được (cần backend nếu muốn bật/tắt từng bước).
- **File chính:** `frontend/src/CleanDataButton.tsx` (mới), `frontend/src/PostsTable.tsx`
- **Ghi chú:** Nam không cần làm gì. Nếu đổi `clean_text`, nhớ sửa danh sách bước trong `CleanDataButton.tsx` cho khớp.

## 2026-12-06 · Lâm (cùng Claude) · T-52: màn dữ liệu thô chỉ hiện bài chưa làm sạch
- **Sửa gì:** `GET /posts` và `GET /posts/categories` (màn Thu thập › dữ liệu thô, chỉ admin) chỉ trả bài **chưa có** dòng trong `clean_posts`. Bài đã làm sạch (kể cả bị đánh dấu spam, trùng, không phải tiếng Việt) không còn hiện ở đây; xem chúng ở trang Dữ liệu đã phân tích (bật "Hiện cả spam/trùng lặp" để thấy cả bài bị loại). Dữ liệu trong DB không đổi. Thêm dòng giải thích trên màn dữ liệu thô.
- **File chính:** `api/main.py` (file dùng chung, chỉ sửa `list_posts`, `list_post_categories` và thêm `_not_cleaned`), `frontend/src/PostsTable.tsx`, `tests/test_videos_api.py`
- **Ghi chú:** Nam không cần làm gì. Sau lần làm sạch lại do đổi phiên bản, các bài đó tạm thời hiện lại ở màn thô cho tới khi chạy xong bước Làm sạch.

## 2026-12-05 · Lâm (cùng Claude) · T-51: thẻ "Kết quả làm sạch" ở trang Pipeline
- **Sửa gì:** Thêm thẻ hiện kết quả lượt làm sạch gần nhất ở trang Pipeline: số bài đã làm sạch, còn dùng được, spam, trùng lặp, theo ngôn ngữ, số chỗ che PII, hashtag, số bài làm lại do đổi phiên bản. Chỉ sửa frontend, đọc từ `/pipeline/runs?step=clean` có sẵn, không đổi API hay `api.ts`.
- **File chính:** `frontend/src/CleanResultCard.tsx` (mới), `frontend/src/Pipeline.tsx` (thêm import và một dòng, file này thuộc phần trang webapp của Nam)
- **Ghi chú:** Nam không cần làm gì. Thẻ chưa hiện phiên bản làm sạch (`clean-v2`) vì lượt chạy không ghi phiên bản; muốn hiện cần sửa backend.

## 2026-12-05 · Lâm (cùng Claude) · T-51: làm sạch `clean-v2` (sửa lỗi số/ngày giờ/emoji), làm lại dữ liệu cũ
- **Sửa gì:** Đo trên 435 bình luận YouTube thật (6 video thịnh hành VN) thì thấy `clean-v1` làm hỏng văn bản: `expand_teencode` tách rồi nối lại mọi token bằng khoảng trắng nên `75.500.000đ/lượng` thành `75. 500. 000đ / lượng`, `3,5%` thành `3, 5 %`, `10:30` thành `10: 30`, `don't` thành `don ' t`, và cắt rời emoji ghép. 126/435 bình luận (29%) đổi kết quả sau khi sửa. Nay thay từ tại chỗ, giữ nguyên ký tự còn lại; gộp emoji lặp theo từng emoji (`❤❤❤❤` thành `❤`). `PIPELINE_VERSION` = `clean-v2`. `step_clean` xóa các dòng `clean_posts` khác phiên bản rồi làm lại, nên đổi phiên bản là dữ liệu cũ tự được làm lại. Giả thuyết "còn entity/thẻ HTML" là **sai**: client đã gọi `textFormat=plainText`.
- **File chính:** `preprocessing/text.py`, `preprocessing/test_text.py`, `pipeline/steps.py` (`step_clean`), `tests/test_reclean.py`
- **Ghi chú:** **Nam phải làm:** chạy lại `python -m pipeline datasets` (bộ UIT làm sạch bằng cùng hàm), huấn luyện lại các mô hình, `python -m pipeline assess --all`, chạy `python -m pipeline clean` rồi `predict` (dự đoán cũ vẫn gắn với văn bản v1). Chưa gộp bộ `cleaner/teencode/tokenizer` cũ (QD-11 còn mở). Chưa xử lý: bình luận chỉ có emoji bị coi là spam và `unk`; dấu thời gian `0:00`; trùng nội dung giữa các tác giả (16/435).

## 2026-12-04 · Lâm (cùng Claude) · T-50: triển khai bằng Docker lên server home
- **Sửa gì:** Thêm `Dockerfile` (API, torch CPU), `frontend/Dockerfile` + `frontend/nginx.conf`, `docker-compose.prod.yml` (db + api + web, chỉ web mở cổng, bind IP Tailscale) và `.dockerignore`. API chạy với `--proxy-headers` để nhật ký truy cập ghi đúng IP người dùng thay vì IP nginx. Thêm mục 3.4 trong `TONG_QUAN.md`.
- **File chính:** `Dockerfile`, `docker-compose.prod.yml`, `.dockerignore`, `frontend/Dockerfile`, `frontend/nginx.conf`, `TONG_QUAN.md`
- **Ghi chú:** Không đổi code ứng dụng, `docker-compose.yml` dùng khi dev vẫn như cũ. Nam không cần làm gì.

## 2026-12-04 · Lâm (cùng Claude) · T-49: thêm nền tảng Threads (khung client, chưa test bằng JSON thật)
- **Sửa gì:** Thêm `collector/threads_client.py` (`search_posts` theo từ khóa, `iter_replies`, phân trang, thử lại khi bị giới hạn tốc độ) và `_parse_threads_post`, `collect_threads_post`, `discover_and_collect_threads` trong `collector/pipeline.py`. Bài gốc và reply đều lưu vào `raw_posts` với `platform='threads'`; `video_id` là ID bài gốc, reply có `parent_id` trỏ về bài gốc. Tác giả băm như các nền tảng khác; thiếu `username` thì dùng `unknown:<id>`. CLI: `python -m collector search --platform threads --query "giá vàng"` và `run --platform threads --video <id số>`.
- **Chưa làm:** lập lịch định kỳ và giao diện chọn nền tảng Threads (chờ đối chiếu JSON thật); endpoint và tên field **chưa kiểm chứng**, cần gọi thử bằng token thật rồi đối chiếu `_parse_threads_post`.
- **File chính:** `collector/threads_client.py`, `collector/pipeline.py`, `collector/__main__.py`, `config/settings.py`, `.env.example`, `tests/test_threads.py`
- **Ghi chú:** Nam không cần làm gì. Ai muốn chạy Threads thì thêm `THREADS_ACCESS_TOKEN` vào `.env` (cần quyền `threads_basic`, `threads_keyword_search`).

## 2026-11-29 · Nam (cùng Claude) · Xóa `tools/`, chia lại phạm vi: Nam chỉ giữ mô hình, gán nhãn, dự đoán, bảo mật
- **Sửa gì:** Xóa thư mục `tools/` (công cụ quản lý đọc `PROJECT.md` đã xóa, không còn chạy được). Chia lại phạm vi trong `TONG_QUAN.md` mục 6 và `CLAUDE.md`: Nam chỉ phụ trách 4 phần mô hình, gán nhãn, dự đoán, bảo mật; **thu thập và xử lý dữ liệu ưu tiên dùng code của Lâm**, Lâm phụ trách cả `preprocessing/text.py`, bước `collect`/`clean` và `pipeline/datasets.py`. Phần che SĐT/email/@tên (`mask_pii`) vẫn là phần bảo mật của Nam.
- **File chính:** `tools/` (xóa), `TONG_QUAN.md` (mục 1.4, 6, 7), `CLAUDE.md`
- **Ghi chú:**
  - Lâm: xác nhận việc nhận phần xử lý dữ liệu trong PR. Pipeline học máy vẫn dùng `preprocessing/text.py`, chưa đổi code.
  - Khi hợp nhất hai bộ làm sạch: bộ `cleaner` hiện chưa che dữ liệu cá nhân, chưa lọc spam/ngôn ngữ, chưa chuẩn dấu thanh, và từ điển teencode đổi cả `t`, `h`, `r` (dễ đổi nhầm). Đổi bộ làm sạch thì phải tăng `PIPELINE_VERSION` và huấn luyện lại mọi mô hình; báo Nam trước.

## 2026-11-29 · Nam (cùng Claude) · T-34/T-29/T-16: dữ liệu MXH giả lập, chọn mô hình theo F1 MXH, toàn vẹn artifact; ghép `main`
- **Sửa gì:**
  - **Dữ liệu MXH giả lập** (`pipeline/simulate.py`, `platform='sim'`) để chạy thử cả chuỗi khi chưa có nhãn thật; huấn luyện thêm dữ liệu MXH (`train --extra social`).
  - **Chọn mô hình theo F1 trên tập MXH chung** (`model_runs.f1_social`) sau **cổng kiểm định** (`models/sentiment/validate.py`); lệnh `assess`, `select --auto`. Tiêu chí ở `TONG_QUAN.md` mục 1.4, **chờ Lâm duyệt**.
  - **Kết hợp mô hình** (`models/sentiment/ensemble.py`, `pipeline ensemble`), **hàng đợi gán nhãn chủ động** (`pipeline/labeling.py`, `pipeline label-queue`).
  - **Toàn vẹn artifact** (`security/integrity.py`): manifest SHA-256, kiểm tra trước mỗi lần nạp mô hình; mô hình chưa niêm phong bị từ chối nạp.
  - **Phiên bản mô hình** `<task>-<mô hình>-v<số>-<YYYYMMDD-HHMM>` và lịch sử đổi mô hình (bảng `model_selections`); trang Mô hình có nút quay lại phiên bản cũ, huấn luyện, kết hợp, chấm lại.
  - Thực nghiệm mới `domain_eval`, `e2e_eval`, `labeling_eval`; kết quả R-11…R-22 (trên dữ liệu MXH **giả lập**) chép vào `TONG_QUAN.md` mục 4.
  - Ghép `origin/main` (gộp tài liệu của Lâm): đồng ý bỏ `PROJECT.md`, `team/`; nội dung mới của Nam trong `PROJECT.md` đã chuyển vào `TONG_QUAN.md`. Xung đột `storage/models.py`, `storage/migrate.py` giữ cả hai phần.
- **File chính:** `pipeline/simulate.py`, `pipeline/labeling.py`, `models/sentiment/{validate,ensemble,rename_runs}.py`, `models/sentiment/{train,predict}.py`, `security/integrity.py`, `api/app_routes.py`, `frontend/src/{Models,Pipeline}.tsx`, `storage/models.py` (cột `ModelRun.f1_social`, `validation`, `artifact_digest`, `version`; bảng `ModelSelection`), `storage/migrate.py`
- **Ghi chú:** Lâm, sau khi ghép:
  - Chạy `python -m storage.migrate`.
  - Nếu máy có mô hình đã huấn luyện: chạy `python -m models.sentiment.rename_runs --dry-run`, rồi bỏ `--dry-run`, rồi `python -m security.integrity seal`.
  - Bước monitor và trends hiện trộn dữ liệu `sim` với `youtube`. Nếu đã chạy `simulate`, xóa bằng `python -m pipeline simulate --purge` trước khi xem số liệu thật.

## 2026-11-25 · Lâm (cùng Claude) · Đưa từ khóa và kênh theo dõi mặc định vào dữ liệu khởi tạo
- **Sửa gì:** Cấu hình thu thập mặc định (5 từ khóa, 11 kênh theo dõi, trong đó VTV24 và Báo Tuổi Trẻ ở trạng thái tắt) nằm trong `config/collector_seed.json`. `python -m storage.migrate` (cũng chạy trong `start.bat`) nạp file này vào DB mới. Chỉ nạp vào bảng **đang trống** (`search_queries`, `tracked_channels` kiểm tra riêng), nên máy đã có cấu hình hoặc đã xóa có chủ ý không bị ghi đè, chạy lại không nhân đôi. Muốn đổi mặc định thì sửa file JSON, không cần sửa code. Đổi mặc định `COLLECTOR_POLL_INTERVAL_MINUTES` trong `.env.example` từ 60 sang 180 (lý do ở mục trước, về quota).
- **File chính:** `config/collector_seed.json` (mới), `storage/seed.py` (mới), `storage/migrate.py` (gọi seed ở cuối `migrate()`), `.env.example`, `tests/test_seed.py` (mới, 2 test)
- **Ghi chú:**
  - Nam: sau khi ghép, DB của bạn nếu đang trống sẽ có sẵn các nguồn này. DB đã có từ khóa hoặc kênh thì không đổi gì.
  - Seed chỉ chứa nguồn thu thập, không chứa nút bật/tắt "Thu thập tự động" (vẫn tắt mặc định, bật trên giao diện).
  - Chưa chạy migrate trên Postgres thật vì lúc làm DB đang tắt; đã kiểm bằng SQLite trong test.

## 2026-11-25 · Lâm (cùng Claude) · Xóa dữ liệu giá vàng cũ, thêm từ khóa và nguồn, lọc video thịnh hành tiếng Anh
- **Sửa gì:**
  - **Bắt đầu lại dữ liệu:** xóa 1.875 bình luận `category = 'giá vàng'` thu trước 24/11 (chưa có dòng nào trong `clean_posts` hay `analysis_results`). Giữ 141 bình luận không có category (bình luận một video nhạc, không phải giá vàng). Đã sao lưu trước khi xóa (`data/backups/20261125-092029-sss_db_nckh.sql.gz`, chưa mã hóa vì chưa đặt `DATA_ENCRYPTION_KEY`).
  - **Thêm từ khóa** (5 video/lượt, trong 3 ngày): `giá xăng`, `chứng khoán`, `bão lũ miền Trung`, `bóng đá Việt Nam`. Từ khóa `giá vàng` giữ nguyên.
  - **Thêm 8 kênh theo dõi** (5 video mới nhất/lượt): Hoàng Thùy Linh, ERIK (âm nhạc), Trực Tiếp Game, Bi Huỳnh Gaming (game), Toga TV (gia đình), W2W Movie (phim), bqThanh (giải trí), Ống Kính Sài Gòn (đời sống). Tắt VTV24 và Báo Tuổi Trẻ vì mọi video đều tắt bình luận.
  - **Chu kỳ thu thập 60 → 180 phút** (`COLLECTOR_POLL_INTERVAL_MINUTES` trong `.env`). Lý do: 5 từ khóa × 100 unit × 24 lượt = 12.000 unit/ngày, vượt hạn mức 10.000. Với 180 phút còn khoảng 8 lượt/ngày, ước tính 6.000–7.000 unit/ngày.
  - **Sửa lỗi trending:** chart `mostPopular` của VN lẫn video quốc tế (skibidi, MrBeast, Marvel), kéo về hơn 17.000 bình luận tiếng Anh chỉ trong một lượt. Nay bỏ video có `defaultLanguage` hoặc `defaultAudioLanguage` khác `vi`; video không khai báo ngôn ngữ vẫn giữ. Thêm 1 test.
- **File chính:** `collector/pipeline.py` (`_is_vietnamese_video`), `tests/test_collector.py`, cấu hình trong DB (`search_queries`, `tracked_channels`), `.env`
- **Ghi chú:**
  - **Cần khởi động lại API** để nhận chu kỳ 180 phút trong `.env`. Trước khi khởi động lại, chu kỳ 60 phút với 5 từ khóa sẽ ngốn quota rất nhanh.
  - Các bình luận tiếng Anh từ video trending đã thu trước khi sửa vẫn còn trong `raw_posts` (category `trending`, khoảng 17.000 dòng, thuộc 3 video skibidi / MrBeast Gaming / Marvel). Chưa xóa, chờ quyết định.
  - Pipeline xu hướng của Nam: category của bình luận chính là chuỗi từ khóa, nên xu hướng được tính riêng theo từng chủ đề.

## 2026-11-25 · Lâm (cùng Claude) · T-10: tab "Video" xem thông tin video và lượt like
- **Sửa gì:** Thêm tab **Video** trong trang Thu thập: bảng video (tiêu đề, kênh, lượt xem, like, bình luận, số bình luận đã thu; tìm theo tiêu đề hoặc kênh; sắp xếp theo xem, thích, bình luận, ngày đăng). Bấm một video mở ngăn chi tiết: mô tả, tag, biểu đồ lượt xem và like theo thời gian (từ `video_stats_snapshots`), 10 bình luận nhiều like nhất. Số liệu trong bảng là lần chụp gần nhất. Bình luận chỉ hiện `clean_text` (đã che PII), không bao giờ trả nội dung gốc.
- **File chính:** `api/main.py` (`GET /videos`, `GET /videos/{video_id}`), `api/schemas.py`, `api/security_mw.py`, `frontend/src/VideosTab.tsx` (mới), `frontend/src/api.ts`, `frontend/src/App.tsx`, `tests/test_videos_api.py` (mới, 4 test)
- **Ghi chú:**
  - Không đổi schema DB, không cần migrate.
  - `RULES` thêm `videos.*` cho phân tích viên trở lên (chỉ GET).
  - Tab Video hiện cho cả analyst; admin thấy thêm tab Dữ liệu thô như cũ.
  - Chưa thử trên Postgres thật vì lúc làm DB đang tắt; đã kiểm bằng SQLite trong test và `npm run build`.

## 2026-11-24 · Lâm (cùng Claude) · Gộp toàn bộ tài liệu .md thành hai file
- **Sửa gì:** Xóa 17 file .md (`PROJECT.md`, `README.md`, `HUONG_DAN_CHAY.md`, `HUONG_DAN_SU_DUNG.md`, `collector/README.md`, `preprocessing/README.md`, `frontend/README.md`, `tools/README.md`, `docs/*.md`, `docs/slide/KICH_BAN_THUYET_TRINH.md`, `team/*.md`). Viết lại thành `TONG_QUAN.md` (ý tưởng, thiết kế, ứng dụng, kết quả, phân công) và file này (lịch sử sửa đổi). `CLAUDE.md` được giữ và sửa lại cho khỏi trỏ vào file đã xóa.
- **File chính:** `TONG_QUAN.md`, `LICH_SU_CHINH_SUA.md`, `CLAUDE.md`
- **Ghi chú:**
  - **`tools/server.js` và giao diện quản lý dự án không còn dùng được**, vì chúng đọc và ghi `PROJECT.md`. Thư mục `tools/` được giữ nguyên chờ quyết định xóa hoặc viết lại.
  - Nhật ký chi tiết của từng đầu việc T-xx, mã quyết định QD-xx, lần huấn luyện R-xx từng nằm ở `PROJECT.md`. Phần đáng giữ đã gộp vào `TONG_QUAN.md` (mục 1.4 và 4); bản đầy đủ lấy lại bằng `git show 17bce11:PROJECT.md`. Tương tự cho mọi file đã xóa, ví dụ lý thuyết mô hình: `git show 17bce11:docs/LY_THUYET_MO_HINH.md`.
  - Docstring trong `collector/youtube_client.py`, `pipeline/__init__.py`, `preprocessing/*.py`, `storage/models.py`, `Makefile` còn nhắc tên các file .md cũ. Chưa sửa vì không ảnh hưởng chạy, sẽ dọn khi sửa các file đó.
  - Phần sửa của Nam: `team/nam.md`, `docs/ARCHITECTURE.md`, `HUONG_DAN_SU_DUNG.md`, `tools/README.md` nằm trong số file bị xóa. Nam xem lại trong PR.

## 2026-11-24 · Lâm (cùng Claude) · T-09: thu thập thêm like, trả lời, thông tin video; thêm nguồn kênh và thịnh hành
- **Sửa gì:**
  - `raw_posts` thêm 4 cột nullable `video_id`, `parent_id`, `like_count`, `reply_count`. Thu thêm trả lời của bình luận. Gặp lại bình luận cũ thì cập nhật số like và số trả lời.
  - Thêm bảng `video_meta` (tiêu đề, mô tả, tags, kênh, `categoryId`, ngày đăng) và `video_stats_snapshots` (view/like/comment mỗi lượt thu thập, tạo chuỗi thời gian).
  - Thêm nguồn **kênh theo dõi** (bảng `tracked_channels`, API `/tracked-channels`, panel trong tab Cấu hình thu thập; nhận `@handle`, URL hoặc ID kênh) và **video thịnh hành** (`COLLECTOR_TRENDING_*`). Rẻ hơn nhiều so với `search.list` (100 unit/lần).
  - Lượt định kỳ chạy chế độ tăng dần: dừng khi gặp trang không có bình luận mới. Video không có bình luận bị bỏ qua. Lỗi một nguồn không làm dừng các nguồn còn lại.
  - Thêm 12 test mới trong `tests/test_collector.py` (SQLite trong bộ nhớ và client YouTube giả). Toàn bộ 41 test pass, `npm run build` qua.
- **File chính:** `collector/youtube_client.py`, `collector/pipeline.py`, `collector/scheduler.py`, `storage/models.py`, `storage/migrate.py`, `api/main.py`, `api/schemas.py`, `api/security_mw.py`, `config/settings.py`, `.env.example`, `frontend/src/CollectorConfig.tsx`, `frontend/src/api.ts`, `tests/test_collector.py`
- **Ghi chú:**
  - **Phải chạy `python -m storage.migrate`** (hoặc `start.bat`) sau khi ghép. Dữ liệu cũ để NULL, code đọc `raw_posts` hiện có không bị ảnh hưởng.
  - Biến `.env` mới, đều tùy chọn và có mặc định: `COLLECTOR_FETCH_REPLIES`, `COLLECTOR_TRENDING_ENABLED`, `COLLECTOR_TRENDING_REGION`, `COLLECTOR_TRENDING_MAX_VIDEOS`.
  - Dòng `RULES` mới trong `api/security_mw.py` cho `/tracked-channels` (phân tích viên trở lên).
  - Cho pipeline xu hướng của Nam: `parent_id IS NULL` là bình luận gốc; `like_count` dùng làm trọng số; `video_stats_snapshots` là chuỗi thời gian; bình luận từ video thịnh hành có `category = 'trending'`.
  - Chưa chạy thật với YouTube vì Postgres không chạy trên máy đã làm việc này. Việc còn lại: bật Postgres, migrate, thêm kênh/video, gạt nút "Thu thập tự động".

## 2026-11-11 · Lâm · Thêm tài liệu lý thuyết và slide thuyết trình
- **Sửa gì:** Thêm `docs/LY_THUYET_MO_HINH.md` (cơ sở lý thuyết các mô hình), `docs/slide/KICH_BAN_THUYET_TRINH.md` (kịch bản 14 slide) và `docs/slide/NCKH_thuyet_trinh.pptx`.
- **File chính:** `docs/`
- **Ghi chú:** không. File .pptx vẫn còn; hai file .md bị xóa ở mục 2026-11-24.

## 2026-11-07 · Nam · Hướng dẫn sử dụng và quy trình làm việc hai người (PR #2)
- **Sửa gì:** Thêm `HUONG_DAN_SU_DUNG.md`, `team/` (hướng dẫn vibe code, sổ việc của Nam và Lâm), `CLAUDE.md`, `docs/ARCHITECTURE.md`. Sửa `api/app_routes.py`, `api/security_mw.py`, `config/settings.py`, `docker-compose.yml`, `frontend/src/App.tsx`, `.gitattributes`, `.gitignore`. Mã hóa nội dung thu thập khi lưu (`security/crypto.py`), HTTPS (`security/tls.py`), sao lưu có mã hóa (`storage/backup.py`), `pipeline/steps.py`. Chia việc theo module giữa Nam và Lâm.
- **File chính:** `CLAUDE.md`, `team/`, `security/`, `api/`
- **Ghi chú:** cần `DATA_ENCRYPTION_KEY` trong `.env` để mã hóa nội dung; chạy `python -m security.crypto genkey`.

## 2026-11-06 · Nam · Ghép `main` vào nhánh `feat/pipeline-webapp`
- **Sửa gì:** Merge `origin/main` vào nhánh pipeline và webapp để giải quyết khác biệt trước khi mở PR.
- **File chính:** không có thay đổi mới về nội dung
- **Ghi chú:** không.

## 2026-11-02 · Lâm · Bộ tiền xử lý riêng, chạy một lệnh
- **Sửa gì:** Thêm bộ tiền xử lý tiếng Việt riêng (`preprocessing/cleaner.py`, `teencode.py`, `tokenizer.py`, `pipeline.py`) và `tests/` cho nó. Thêm `run.py` và `start.bat` để chạy cả hệ thống bằng một lệnh. Ghép nhánh pipeline học máy và webapp của Nam vào nhánh này.
- **File chính:** `preprocessing/`, `tests/`, `run.py`, `start.bat`, `Makefile`, `requirements.txt`
- **Ghi chú:** Hiện có hai bộ làm sạch chạy song song (`preprocessing/text.py` của Nam, bộ của Lâm). Chỉ `text.py` đang được pipeline dùng. Việc hợp nhất chưa chốt (xem `TONG_QUAN.md` mục 1.4).

## 2026-11-01 · Nam · Đánh giá cơ chế an ninh và mô phỏng học liên kết
- **Sửa gì:** Thêm `security/detect.py` (luật phát hiện tấn công trên nhật ký truy cập), `experiments/security_eval.py` (đánh giá cơ chế an ninh) và `experiments/federated.py` (FedAvg 5 bên, IID và Non-IID, 3 seed).
- **File chính:** `security/detect.py`, `experiments/`, `data/experiments/*.json`
- **Ghi chú:** không.

## 2026-11-01 · Nam · Dựng pipeline học máy, thực nghiệm và webapp quản lý (PR #1)
- **Sửa gì:** Thêm `pipeline/` (datasets, train, collect, clean, predict, trends, monitor, ghi `pipeline_runs`), `models/sentiment/` (TF-IDF, BiLSTM, ViSoBERT, PhoBERT, bộ tách từ SPM cho ViSoBERT), `models/trend/` (TF-IDF + NMF), `experiments/` (đầu độc dữ liệu, gom chủ đề, DP-SGD, độ bền, LLM, hiệu năng), `security/` (đăng nhập, vai trò, nhật ký truy cập), `api/app_routes.py` và `api/security_mw.py`, và các trang webapp: Tổng quan, Xu hướng, Dữ liệu đã phân tích, Mô hình, Pipeline, Người dùng và nhật ký. Huấn luyện các lần R-01 đến R-10 trên UIT-VSFC và UIT-VSMEC.
- **File chính:** `pipeline/`, `models/`, `experiments/`, `security/`, `api/`, `frontend/src/`, `preprocessing/text.py`
- **Ghi chú:** `storage/migrate.py` ra đời ở lần này; chạy `python -m storage.migrate` sau mỗi lần cập nhật code.

## 2026-10-30 · Nam · Tạo PROJECT.md
- **Sửa gì:** Tạo `PROJECT.md`: tổng quan đề tài, giai đoạn, nghiệp vụ, 49 đầu việc, pipeline, mô hình, quyết định (QD-01 đến QD-06). Sau đó chỉnh TQ-01 và thêm tài liệu dự án.
- **File chính:** `PROJECT.md`
- **Ghi chú:** file này bị thay thế bởi `TONG_QUAN.md` ở mục 2026-11-24.

## 2026-10-29 · Nam · Công cụ quản lý đề tài `pm/`
- **Sửa gì:** Thêm thư mục `pm/` (công cụ quản lý đề tài, tài liệu DOC-001 đến DOC-004, các ứng dụng mẫu APP-001 đến APP-003, khoảng 175 file) và cập nhật chỉ mục.
- **File chính:** `pm/`
- **Ghi chú:** thư mục này về sau không còn trên cây thư mục hiện tại; bản cũ có trong lịch sử git.

## 2026-09-15 · Lâm · Nút bật/tắt thu thập tự động
- **Sửa gì:** Scheduler chạy nền trong tiến trình API, bật/tắt từ giao diện, trạng thái lưu trong bảng `scheduler_state` nên nhớ qua lần khởi động lại. Thêm endpoint `/scheduler` và `/scheduler/toggle`.
- **File chính:** `collector/scheduler.py`, `api/main.py`, `api/schemas.py`, `storage/models.py`, `frontend/src/CollectorConfig.tsx`
- **Ghi chú:** không.

## 2026-09-04 · Lâm · Gắn chủ đề (category) cho bình luận
- **Sửa gì:** Thêm cột `raw_posts.category` (từ khóa hoặc ghi chú của nguồn đã sinh ra bình luận), tham số `--category` cho CLI, endpoint danh sách category và bộ lọc theo category ở bảng dữ liệu thô. Gộp nhánh `main` với bản trên GitHub.
- **File chính:** `collector/pipeline.py`, `collector/__main__.py`, `collector/scheduler.py`, `api/main.py`, `storage/models.py`, `frontend/src/PostsTable.tsx`
- **Ghi chú:** không.

## 2026-09-03 · Nam, Lâm · Tài liệu nghiệp vụ, kiến trúc thu thập, hướng dẫn chạy
- **Sửa gì:** Nam thêm ba tài liệu: phân tích nghiệp vụ và khung khảo sát, thiết kế kiến trúc thu thập động đa nền tảng, giải đáp bài toán crawl và dự đoán xu hướng. Lâm thêm `HUONG_DAN_CHAY.md`, favicon và chỉnh `README.md`, `App.tsx`.
- **File chính:** `docs/`, `HUONG_DAN_CHAY.md`
- **Ghi chú:** các tài liệu này bị xóa ở mục 2026-11-24; nội dung thiết kế mục tiêu (hàng đợi, các tầng thu thập) chưa được cài đặt.

## 2026-08-30 · Lâm · Khởi tạo dự án và module thu thập
- **Sửa gì:** Khung dự án giai đoạn 0 và code nền: cấu hình, PostgreSQL qua Docker, ORM, ẩn danh bằng băm, FastAPI, frontend React + Ant Design, collector YouTube. Cùng ngày: client TikTok (chưa thử với key thật), scheduler định kỳ, tìm video theo từ khóa, chuyển cấu hình video và từ khóa theo dõi từ `.env` sang giao diện và DB (bảng `search_queries`, `tracked_videos`).
- **File chính:** toàn bộ cây thư mục ban đầu, `collector/`, `api/`, `frontend/src/CollectorConfig.tsx`
- **Ghi chú:** không.
