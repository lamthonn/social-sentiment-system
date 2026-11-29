# Sổ việc của Nam

> Chỉ Nam (và Claude của Nam) sửa file này. Quy tắc: [HUONG_DAN_VIBE_CODE.md](HUONG_DAN_VIBE_CODE.md).
> Trạng thái chính thức và kết quả của từng đầu việc ghi ở `PROJECT.md`; sổ này ghi đang làm gì, làm tiếp gì và ghi chú giữa các phiên.

## Đang làm

| Đầu việc | Nhánh | Ghi chú |
|---|---|---|
| T-34, T-42, T-29 (trên dữ liệu giả lập) | `nam/T-34-mo-phong-chon-mo-hinh` | Giả lập MXH, huấn luyện UIT + MXH, chọn mô hình theo F1 MXH (QD-12), niêm phong artifact, đánh giá cả chuỗi. Chưa commit |
| T-16 (phần công cụ) | `nam/T-16-gan-nhan` (chưa tạo) | Bước kế tiếp: dựng công cụ gán nhãn, không cần chờ dữ liệu |

> **Nút thắt (2026-11-07):** CSDL chưa có dữ liệu thật (`raw_posts` = 0), `.env` chưa có `YOUTUBE_API_KEY`. T-16, T-31, T-34, T-42 đều đang chờ dữ liệu thật.
> **Tạm thời (2026-11-18):** dùng dữ liệu giả lập DS-05 (`python -m pipeline simulate`, `platform='sim'`) để chạy và kiểm chứng cả chuỗi. Số liệu trên dữ liệu giả **không** đưa vào báo cáo như kết quả thật. Khi có nhãn thật: ghi đè `data/datasets/social/`, rồi `python -m pipeline assess --all`, `python -m pipeline simulate --purge`.

## Hàng đợi (làm theo thứ tự)

**A. Làm ngay, không cần dữ liệu**

1. **T-16 (công cụ)** Bảng nhãn riêng, trang "Gán nhãn" trong webapp (mỗi người gán độc lập, không thấy nhãn của người kia), xuất/nhập CSV, tính Cohen's kappa. Viết hướng dẫn gán nhãn 3 lớp + 7 nhãn có ví dụ. Có thể chạy thử với một mẫu nhỏ UIT-VSMEC.
2. **Lấy dữ liệu thật**: đặt `YOUTUBE_API_KEY` trong `.env` máy Nam (key miễn phí ở Google Cloud), chạy thu thập theo các từ khóa sẵn có. Chỉ chạy, không sửa code `collector/` của Lâm. Thu liên tục ít nhất 7 ngày để luật xu hướng 3 ngày / 7 ngày có ý nghĩa.
3. **T-49** Sửa thuyết minh theo QD-04, QD-05, QD-06 (mục 6.6, 6.7, 7).
4. **T-47 → T-38** Soạn danh sách câu hỏi cho GV hướng dẫn (các mục "Chưa có trong thuyết minh"), hỏi xong thì ghi kết quả vào QD.

**B. Khi đã có dữ liệu thật**

5. **T-16 (gán nhãn)** Nam và Lâm cùng gán một tập chung để đo kappa, phần còn lại chia đôi. Cỡ mẫu (đề xuất): khoảng 1.000 bình luận, trong đó 200 bình luận gán chung.
6. **T-34** Đánh giá các mô hình R-01…R-10 trên tập MXH đã gán nhãn; thử fine-tune thêm trên dữ liệu MXH để giảm lệch miền (JS = 0,32).
7. **T-42, T-31** Chạy cả chuỗi trên dữ liệu thật ≥ 7 ngày, đánh giá phân loại xu hướng, ghi kết quả.
8. **T-32** Hoàn thiện dashboard theo những gì thấy khi dùng với dữ liệu thật.

**C. Viết báo cáo**

9. **T-05** Cơ sở lý thuyết NLP, embedding, ML/DL, Transformer.
10. **T-36** Báo cáo tổng kết (lấy số liệu từ `data/experiments/*.json` và các R-xx).

**Dọn dẹp nhỏ**

- `data/backups/` còn 2 bản sao lưu dạng rõ `.sql.gz` (ngày 01/11 và 06/11, trước khi bật mã hóa). Nên xóa và chạy lại `make backup` để có bản `.enc`.
- QD-07, QD-08, QD-09 (Claude chọn khi dựng) vẫn "Chưa duyệt", Nam cần xem và chốt.
- Người phụ trách của T-26…T-30, T-43…T-45, T-48 đang ghi là Lâm (theo thuyết minh), nhưng phần code an ninh do Nam làm và theo QD-10 module `security/` thuộc Nam. Cần chốt cách ghi khi duyệt QD-10.

## Cần người kia (Lâm)

- Duyệt **QD-10** (chia việc) và **QD-11** (hợp nhất 2 bộ tiền xử lý) trong `PROJECT.md`.
- Thu thập dữ liệu thật là việc mở khóa T-16, T-31, T-34, T-42. Ai có `YOUTUBE_API_KEY` trước thì chạy trước.
- T-27/T-28 đã lên `main`. Trên máy Lâm cần chạy:
  - `python -m security.crypto genkey` → dán vào `.env` dòng `DATA_ENCRYPTION_KEY=...`
  - `python -m security.tls` (nếu muốn chạy HTTPS)
  - `docker compose up -d` để áp dụng cổng chỉ nghe 127.0.0.1
- `run.py` và `docker-compose.yml` (phần của Lâm) đã được Nam sửa nhỏ: tự bật https khi có chứng chỉ, giới hạn cổng ở 127.0.0.1. Lâm xem lại trong PR.
- Gán nhãn cùng Nam cho T-16 (cần 2 người để đo độ đồng thuận).
- Nhánh `nam/T-34-mo-phong-chon-mo-hinh` sửa file dùng chung (ghi trong PR): `storage/models.py` (thêm 3 cột cuối `ModelRun`), `frontend/src/api.ts` (thêm trường cuối `ModelRunInfo`), `CLAUDE.md`. Trên máy Lâm sau khi gộp: `python -m storage.migrate`, rồi `python -m security.integrity seal` nếu có mô hình đã huấn luyện (mô hình chưa niêm phong sẽ bị từ chối nạp).
- Duyệt **QD-12** (tiêu chí chọn mô hình theo F1 trên tập MXH chung + cổng kiểm định).
- Cùng nhánh: thêm cột `ModelRun.version` và bảng mới `ModelSelection` cuối `storage/models.py`, 1 dòng `UPGRADES` trong `storage/migrate.py`, 2 dòng `RULES` trong `api/security_mw.py`, khai báo bổ sung cuối `frontend/src/api.ts`. Trên máy Lâm sau khi gộp: `python -m storage.migrate` rồi `python -m models.sentiment.rename_runs` (đổi tên thư mục mô hình cũ sang `<bài toán>-<mô hình>-v<số>-<ngày giờ>`; chạy `--dry-run` trước để xem).
- Thêm tham số `--order viewCount|relevance` cho `python -m collector search` (hiện cố định `order=date` → video mới chưa có comment; lần thử đầu chỉ được 64 comment/20 video). Nam tạm gọi `search_videos(order="viewCount")` từ script riêng, không sửa `collector/`.

## Đã xong gần đây

- T-35 đánh giá an ninh, T-48 học liên kết (commit `57a8fc2`).
- T-27 HTTPS, T-28 mã hóa khi lưu, sửa lỗ hổng `/posts` lộ nội dung gốc cho analyst, HUONG_DAN_SU_DUNG.md, thư mục `team/` (commit `10d6dde`, đã lên `main`).

## Nhật ký phiên

<!-- Mỗi phiên một dòng, thêm vào cuối: - YYYY-MM-DD: làm gì, kết quả, còn dở gì -->
- 2026-11-06: T-27, T-28, sửa quyền `/posts`, viết HUONG_DAN_SU_DUNG.md. Gộp `main` mới của Lâm (cleaner/teencode/tokenizer, run.py) vào nhánh.
- 2026-11-07: Lập quy trình làm việc 2 người (thư mục `team/`, QD-10, QD-11, `.gitattributes`).
- 2026-11-07: Rà tình trạng. 26/26 kiểm thử qua, CSDL rỗng dữ liệu thật, 10 mô hình đã huấn luyện, 8 file kết quả thực nghiệm. Sắp lại hàng đợi: làm công cụ gán nhãn trước, chờ dữ liệu sau.
- 2026-11-23: (T-34, nhánh nam/T-34-mo-phong-chon-mo-hinh) Đổi tên phiên bản mô hình sang `<bài toán>-<mô hình>-v<số>-<ngày giờ>` (18 lần đổi, vẫn toàn vẹn); thêm lịch sử đổi mô hình, nút về chọn tự động / quay lại phiên bản cũ, huấn luyện + ensemble + chấm lại từ webapp. 40 kiểm thử qua, build frontend qua. Còn dở: PhoBERT ×2 (UIT + MXH) bị ngắt giữa chừng, chưa chạy ensemble/predict/thực nghiệm sau huấn luyện, chưa ghi R-11+.
- 2026-11-23: Huấn luyện xong PhoBERT v2 ×2, ensemble ×2, dự đoán 2820 kết quả, chạy 4 thực nghiệm, xuất 2 hàng đợi gán nhãn (200 câu mỗi bài toán), sao lưu mã hóa, 40 kiểm thử qua. Ghi R-11..R-22. Đã về chọn tự động cho quan điểm (bỏ ghim phobert-v1).
- 2026-11-23: Thu thập YouTube thật lần đầu: 2.970 comment / 36 video / 6 chủ đề, chạy clean → predict → trends → monitor. 1.422 câu tiếng Việt dùng được. Cảm xúc low-conf 48,6% (giả lập 26%), quan điểm 4,1%. Phát hiện monitor/trends trộn dữ liệu `sim` với `youtube`. Còn dở: gán nhãn mẫu thật để đo F1 thật.
