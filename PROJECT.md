# PROJECT — Kỹ thuật máy học hiện đại kết hợp an ninh an toàn: thu thập dữ liệu mạng xã hội, nhận diện và phân loại cảm xúc, xu hướng người dùng

<!--
QUY ƯỚC ĐỊNH DẠNG (công cụ `node tools/server.js` đọc/ghi theo đúng quy ước này — sửa tay cũng phải giữ):
1. Mỗi đối tượng là MỘT khối, bắt đầu bằng heading cấp 3: `### <MÃ> <Tên>`, ví dụ `### T-03 Làm sạch dữ liệu`.
   Mã gồm tiền tố + số (T-01, DS-02, M-10…). Mã cố định, KHÔNG BAO GIỜ đánh lại hay dùng lại, kể cả khi bỏ đối tượng.
   Muốn bỏ một đối tượng: đổi Trạng thái thành "Hủy" (model: "Loại" hoặc "Hủy"), không xóa khối.
2. Thuộc tính viết ngay dưới heading, mỗi dòng một thuộc tính, mỗi giá trị trên MỘT dòng:
   `- **Trạng thái:** Đang làm`
3. Sau thuộc tính có thể viết nội dung markdown tự do (đoạn văn, danh sách, bảng nhỏ). Trong khối chỉ dùng heading từ `####` trở xuống.
4. Nhật ký/bình luận nằm cuối khối, sau dòng `**Nhật ký:**`, mỗi mục MỘT dòng, CHỈ THÊM VÀO CUỐI, không sửa/xóa mục cũ:
   `- [Nam · 2026-11-02 14:30] [Vướng mắc] nội dung`
   Loại cho đầu việc: Kết quả / Vướng mắc / Đề xuất điều chỉnh. Các khối khác: Bình luận.
5. Mỗi mục `##` có dòng `<!-- loại: X -->` cho biết đối tượng mới loại X được thêm vào đâu. Không xóa dòng này.
6. Không lưu bảng tổng hợp hay số liệu thống kê (% hoàn thành, đếm theo trạng thái…) trong file — công cụ tự tính.
7. Không có hạn/deadline theo ngày. Tiến độ theo dõi bằng Trạng thái và Giai đoạn (GD-xx = nội dung nghiên cứu trong mục 7 thuyết minh).
   Ngày giờ chỉ ghi sự việc đã xảy ra (nhật ký, ngày chạy huấn luyện, ngày chốt quyết định, khoảng thời gian dữ liệu).
8. Trạng thái chung (đầu việc, bước pipeline, làm sạch, lưu trữ, lần huấn luyện, bài toán): Chưa bắt đầu / Đang làm / Bị chặn / Hoàn thành / Hủy.
   Nguồn dữ liệu: Chưa thu thập / Đang thu thập / Đã thu thập / Dừng / Hủy.
   Model: Đề xuất / Đang thử / Đã đánh giá / Loại / Được chọn / Hủy.
9. Người: Nam, Lâm. Nguồn nội dung: thuyết minh `TM_final.docx`. "(đề xuất)" = nhóm/Claude đề xuất, chưa có trong thuyết minh.
   "(hiện trạng code)" = lấy từ mã nguồn trong repo. "Chưa có trong thuyết minh" = cần bổ sung.
-->

## 1. Tổng quan
<!-- loại: TQ -->

### TQ-01 Giới thiệu đề tài

**Tên đề tài:** Nghiên cứu các kỹ thuật máy học hiện đại kết hợp đảm bảo an ninh an toàn ứng dụng trong phát triển thử nghiệm hệ thống thông tin hỗ trợ thu thập, lưu trữ tự động dữ liệu mạng xã hội để nhận diện và phân loại cảm xúc và xu hướng của người dùng.

**Nói ngắn gọn:** nghiên cứu các kỹ thuật máy học hiện đại (Transformer tiếng Việt, LLM, mô hình chủ đề) **kết hợp an ninh an toàn** (ẩn danh, bảo mật, học máy bảo toàn quyền riêng tư), rồi áp dụng vào một **hệ thống thông tin thử nghiệm** gồm 3 phần:
1. **Thu thập, lưu trữ tự động** dữ liệu mạng xã hội.
2. **Nhận diện và phân loại cảm xúc** của người dùng.
3. **Nhận diện và phân loại xu hướng** của người dùng.

- **Loại đề tài:** KH-CN cấp trường (người học) — Trường ĐH Điện lực, Khoa Điện toán và Công nghệ số năng lượng.
- **Nhóm thực hiện trên repo:** Nam, Lâm · GV hướng dẫn: ThS. Lê Thanh Trà.
- **Điểm mới:** gộp thu thập – phân tích cảm xúc – phân tích xu hướng – an ninh an toàn thành một hệ thống liền mạch cho tiếng Việt, thay vì làm rời từng phần

**Nhật ký:**
- [Nam · 2026-10-30 23:53] [Bình luận] fdf

### TQ-02 Mục tiêu

Đề tài phải trả lời được 5 câu hỏi nghiên cứu:

| Mã | Mục tiêu | Câu hỏi nghiên cứu |
|---|---|---|
| MT1 | Tổng quan, chọn phương pháp | — |
| MT2 | Thu thập và lưu trữ tự động | CH3: kiến trúc nào chạy ổn định, mở rộng được? |
| MT3 | Nhận diện, phân loại cảm xúc | CH1: mô hình nào tốt nhất cho tiếng Việt MXH? |
| MT4 | Phát hiện, phân loại xu hướng | CH2: phát hiện xu hướng theo thời gian thế nào? |
| MT5 | An ninh, an toàn, tuân thủ luật | CH4: bảo vệ dữ liệu mà vẫn giữ được độ chính xác? |
| MT6 | Hệ thống tích hợp + dashboard | CH5: ghép được cả 4 phần không? |
| MT7 | Đánh giá thực nghiệm, đề xuất | — |

### TQ-03 Sản phẩm đầu ra

Đề tài bàn giao 5 nhóm sản phẩm:

- **Phần mềm:** prototype hệ thống (thu thập, lưu trữ, phân tích cảm xúc, xu hướng, dashboard, phân quyền).
- **Dữ liệu:** bộ dữ liệu thô, đã làm sạch, đã gán nhãn và tập train/validation/test, kèm tài liệu quy trình.
- **Kết quả thực nghiệm:** bảng so sánh các mô hình (ML cổ điển, học sâu, Transformer).
- **Báo cáo:** báo cáo tổng kết đề tài.
- **Bài báo:** chưa cam kết — thuyết minh chỉ nói "có thể", tùy kết quả.

## 1.1. Giai đoạn (nội dung nghiên cứu — mục 7 thuyết minh)
<!-- loại: GD -->

### GD-01 Khảo sát, tổng quan và xác định bài toán nghiên cứu
- **Kết quả dự kiến:** Báo cáo tổng quan; xác định bài toán, mục tiêu, phạm vi và hướng nghiên cứu.
- **Người thực hiện (theo thuyết minh):** Vũ Vương Lâm

Nghiên cứu các hệ thống thu thập dữ liệu MXH; khảo sát phương pháp lưu trữ, xử lý dữ liệu lớn; nghiên cứu ML, DL, Transformer trong nhận diện cảm xúc và phát hiện xu hướng.

### GD-02 Nghiên cứu cơ sở lý thuyết và công nghệ
- **Kết quả dự kiến:** Tài liệu cơ sở lý thuyết; lựa chọn công nghệ và phương pháp phù hợp.
- **Người thực hiện (theo thuyết minh):** Nguyễn Viết Doanh

NLP, Text Embedding, Machine Learning, Deep Learning, Transformer; Kafka/RabbitMQ, cơ sở dữ liệu và các công nghệ phục vụ thu thập, xử lý dữ liệu.

### GD-03 Thiết kế kiến trúc hệ thống thử nghiệm
- **Kết quả dự kiến:** Sơ đồ kiến trúc hệ thống; thiết kế các module và luồng xử lý dữ liệu.
- **Người thực hiện (theo thuyết minh):** Vũ Hải Nam

Thiết kế kiến trúc thu thập, truyền tải, tiền xử lý, lưu trữ và phân tích dữ liệu; thiết kế các thành phần xử lý cảm xúc và xu hướng.

### GD-04 Xây dựng module thu thập và lưu trữ dữ liệu mạng xã hội
- **Kết quả dự kiến:** Module thu thập dữ liệu; kho dữ liệu thử nghiệm; dữ liệu được lưu trữ tự động.
- **Người thực hiện (theo thuyết minh):** Vũ Vương Lâm

Cơ chế thu thập tự động; chuẩn hóa dữ liệu; lưu trữ dữ liệu thô và dữ liệu đã xử lý; nghiên cứu cơ chế hàng đợi dữ liệu.

### GD-05 Tiền xử lý và xây dựng Dataset
- **Kết quả dự kiến:** Dataset được tiền xử lý và chuẩn hóa; bộ dữ liệu Train/Validation/Test.
- **Người thực hiện (theo thuyết minh):** Nguyễn Viết Doanh

Làm sạch dữ liệu; loại bỏ trùng lặp; chuẩn hóa văn bản; phát hiện ngôn ngữ; Tokenization; xử lý dữ liệu nhiễu; xây dựng Dataset phục vụ huấn luyện, kiểm thử.

### GD-06 Nghiên cứu và thử nghiệm nhận diện, phân loại cảm xúc
- **Kết quả dự kiến:** Các mô hình nhận diện cảm xúc; kết quả Accuracy, Precision, Recall, F1-score.
- **Người thực hiện (theo thuyết minh):** Vũ Hải Nam

Traditional ML (SVM/Logistic Regression); Deep Learning (LSTM/BiLSTM); Transformer (BERT/PhoBERT).

### GD-07 Nghiên cứu và thử nghiệm phát hiện chủ đề, xu hướng
- **Kết quả dự kiến:** Các nhóm chủ đề; danh sách từ khóa/hashtag nổi bật; kết quả phát hiện xu hướng.
- **Người thực hiện (theo thuyết minh):** Vũ Hải Nam

Phân tích tần suất từ khóa, hashtag; LDA, K-means, Embedding-based Clustering, Transformer Embeddings; biến động chủ đề theo thời gian.

### GD-08 Nghiên cứu giải pháp an ninh, an toàn hệ thống và ML Pipeline
- **Kết quả dự kiến:** Giải pháp bảo mật hệ thống; ML Pipeline có cơ chế kiểm tra và giám sát an toàn.
- **Người thực hiện (theo thuyết minh):** Vũ Vương Lâm

Data Validation, Outlier Detection, Dataset Monitoring, Model Validation, Authentication, Authorization/RBAC, API Security, mã hóa và bảo vệ dữ liệu.

### GD-09 Tích hợp và xây dựng hệ thống thử nghiệm
- **Kết quả dự kiến:** Hệ thống thử nghiệm hoàn chỉnh; Dashboard và các chức năng phân tích.
- **Người thực hiện (theo thuyết minh):** Vũ Hải Nam

Tích hợp các module thu thập, xử lý, lưu trữ, ML, phân tích cảm xúc và xu hướng; xây dựng Dashboard.

### GD-10 Đánh giá, thực nghiệm và so sánh kết quả
- **Kết quả dự kiến:** Bộ kết quả thực nghiệm; bảng so sánh mô hình; đánh giá ưu, nhược điểm và khả năng ứng dụng.
- **Người thực hiện (theo thuyết minh):** Nguyễn Viết Doanh

Đánh giá hiệu năng hệ thống; so sánh các mô hình ML; đánh giá độ chính xác phát hiện cảm xúc và xu hướng; đánh giá các cơ chế an ninh, an toàn.

### GD-11 Hoàn thiện báo cáo và đề xuất hướng phát triển
- **Kết quả dự kiến:** Báo cáo tổng kết; kết luận; các đề xuất và hướng phát triển tiếp theo.
- **Người thực hiện (theo thuyết minh):** Vũ Hải Nam, Vũ Vương Lâm, Nguyễn Viết Doanh

Tổng hợp kết quả; đánh giá mức độ đạt mục tiêu; phân tích hạn chế; đề xuất hướng nghiên cứu tiếp theo.

## 2. Nghiệp vụ
<!-- loại: NV -->

### NV-01 Bối cảnh và bài toán

Người Việt bày tỏ cảm xúc, quan điểm rất nhiều trên mạng xã hội (Facebook, YouTube, TikTok, Zalo). Doanh nghiệp và cơ quan quản lý cần nắm được **dư luận đang tích cực hay tiêu cực** và **chủ đề nào đang nổi lên**, nhưng đọc thủ công thì không xuể.

Bài toán gồm 4 phần, bám theo tên đề tài:
1. **Thu thập, lưu trữ tự động** bình luận công khai, liên tục.
2. **Nhận diện và phân loại cảm xúc**: bình luận tích cực, tiêu cực hay trung tính, và mang cảm xúc cụ thể nào (vui, buồn, giận, sợ, ghê tởm, ngạc nhiên).
3. **Phát hiện và phân loại xu hướng**: chủ đề nào đang nổi, đang tăng hay giảm, cảm xúc của người dùng về chủ đề đó đổi ra sao.
4. **Bảo đảm an ninh an toàn** cho cả hệ thống (bảo mật, phân quyền) lẫn quá trình học máy (ẩn danh, học máy bảo toàn quyền riêng tư, chống tấn công mô hình).

Trọng tâm nghiên cứu là **kỹ thuật máy học hiện đại kết hợp an ninh an toàn** (Transformer tiếng Việt, LLM, mô hình chủ đề, differential privacy); hệ thống thông tin là nơi thử nghiệm các kỹ thuật đó.

Khó khăn riêng của tiếng Việt trên mạng: teencode, viết tắt, không dấu, emoji, trộn tiếng Anh, nói mỉa.

### NV-02 Đối tượng

**Ai được lợi từ hệ thống:**
- Doanh nghiệp, tổ chức — theo dõi phản hồi về sản phẩm, thương hiệu.
- Cơ quan quản lý, đơn vị bảo đảm an ninh mạng — nắm dư luận, phát hiện sớm vấn đề.
- Nhóm nghiên cứu, sinh viên, học viên — mô hình tham khảo.

**Ai dùng hệ thống** (đề xuất — thuyết minh chỉ nói "có phân quyền"):

| Vai trò | Làm được gì |
|---|---|
| Quản trị (Admin) | Quản lý tài khoản, cấu hình nguồn thu thập, quản lý mô hình, xem nhật ký |
| Phân tích viên (Analyst) | Đặt từ khóa/video theo dõi, xem dữ liệu chi tiết, chạy phân tích, xuất báo cáo |
| Người xem (Viewer) | Chỉ xem dashboard tổng hợp |

**Đối tượng bị thu thập dữ liệu:** người dùng mạng xã hội để lại bình luận công khai — cần được ẩn danh (xem NV-09).

### NV-03 Phạm vi

**Làm:**
- Văn bản tiếng Việt (bình luận, bài đăng công khai).
- Thu thập qua API chính thức, theo từ khóa, video/kênh, khoảng thời gian.
- Cảm xúc hai tầng: quan điểm 3 lớp tích cực / tiêu cực / trung tính (mục 6.6 thuyết minh) và cảm xúc chi tiết 7 nhãn theo UIT-VSMEC (đã chốt QD-04).
- Xu hướng: phát hiện chủ đề đang nổi và phân loại xu hướng (mới nổi / đang tăng / đang giảm / ổn định), gắn với cảm xúc. Chỉ phân tích ở mức cộng đồng, không lập hồ sơ từng người dùng (đã chốt QD-05).
- An ninh an toàn 4 lớp (dữ liệu, ứng dụng, API, mô hình) và thử nghiệm học máy bảo toàn quyền riêng tư bằng differential privacy (đã chốt QD-06); federated learning chỉ mô phỏng, tùy chọn.
- Prototype có dashboard.

**Không làm (hướng phát triển sau):** phân tích thời gian thực, video/âm thanh/hình ảnh, cảm xúc theo khía cạnh (ABSA), học liên kết triển khai thật, cảnh báo khủng hoảng.

**Chưa chốt:**
- Nền tảng cụ thể — hiện code làm YouTube (chạy được) và TikTok (chờ key API).
- Lĩnh vực/chủ đề áp dụng (ví dụ giá điện, giá vàng, thương hiệu…).

### NV-04 Khảo sát

**Mục đích:** chốt các yêu cầu thuyết minh còn để ngỏ trước khi thiết kế chi tiết.

**Hỏi ai:** GV hướng dẫn; chuyên gia AI/dữ liệu; đơn vị dự kiến dùng thử (đề xuất).

**Cách làm:** phỏng vấn hoặc phiếu hỏi theo khung 5 nhóm trong `docs/business_analysis_and_survey_framework.md`.

| Nhóm | Câu hỏi chính cần chốt |
|---|---|
| Thu thập | Nền tảng nào? Theo từ khóa hay kênh? Bao nhiêu bản ghi/ngày? Quét bao lâu một lần? Có cần xử lý video/âm thanh? |
| Phân tích | Cảm xúc mấy lớp? Mức chính xác tối thiểu? Có cần phát hiện mỉa mai, spam? Thế nào thì gọi là "xu hướng"? |
| Bảo mật, pháp lý | Có cần che thông tin cá nhân trong nội dung? Vai trò người dùng nào? Lưu dữ liệu bao lâu? |
| Lưu trữ, hiệu năng | Có cần CSDL vector? Dashboard tải nhanh cỡ nào? |
| Đầu ra | Dashboard cần biểu đồ gì? Có cần cảnh báo, xuất Excel/PDF? |

**Kết quả cần có:** biên bản trả lời → cập nhật NV-03 Phạm vi, NV-08 Yêu cầu chất lượng và ghi vào Nhật ký quyết định.

### NV-05 Dữ liệu

| Nguồn | Nội dung | Cách lấy | Tình trạng |
|---|---|---|---|
| YouTube | Bình luận công khai dưới video | YouTube Data API v3 | Code chạy được; máy dựng pipeline chưa có API key nên chưa có dữ liệu |
| TikTok | Bình luận công khai | TikTok Research API | Chờ cấp key |
| UIT-VSMEC, UIT-VSFC | Bộ dữ liệu có sẵn nhãn cảm xúc | Tải về | Đã tải: VSFC 16.175 câu, VSMEC 6.927 câu (DS-03, DS-04) |

**Mỗi bản ghi lưu:** nội dung, thời điểm đăng, nền tảng, mã bài; tác giả chỉ lưu dạng đã băm. Cần bổ sung: hashtag, lượt thích, chủ đề/video gốc.

**Chưa chốt:** khối lượng cần thu, cách gán nhãn (ai gán, bao nhiêu mẫu).

### NV-06 Quy trình nghiệp vụ

1. **Cấu hình** — Phân tích viên nhập từ khóa hoặc video cần theo dõi.
2. **Thu thập** — hệ thống định kỳ lấy bình luận mới, băm danh tính tác giả, lưu vào kho.
3. **Làm sạch** — chuẩn hóa chữ, xử lý teencode/emoji, lọc trùng, lọc spam.
4. **Gán nhãn & huấn luyện** — tạo bộ dữ liệu có nhãn, huấn luyện và so sánh mô hình.
5. **Phân tích** — mô hình được chọn gán nhãn cảm xúc cho dữ liệu mới; gom chủ đề theo thời gian.
6. **Theo dõi** — xem dashboard cảm xúc, xu hướng; xuất báo cáo.
7. **Giám sát** — kiểm tra dữ liệu bất thường, ghi nhật ký truy cập.

Chi tiết từng bước kỹ thuật: xem mục 4. Pipeline.

### NV-07 Chức năng

| Mã | Chức năng | Người dùng | Hiện có |
|---|---|---|---|
| UC-01 | Đăng nhập, phân quyền | Tất cả | Có (3 vai trò) |
| UC-02 | Cấu hình nguồn, từ khóa | Phân tích viên | Có |
| UC-03 | Thu thập tự động, theo dõi trạng thái thu thập | Hệ thống, Quản trị | Có (màn hình Pipeline: lịch sử từng lượt chạy) |
| UC-04 | Tìm kiếm, lọc dữ liệu | Phân tích viên | Có (lọc theo chủ đề, quan điểm, cảm xúc, nền tảng, từ khóa) |
| UC-05 | Phân tích cảm xúc | Hệ thống | Có (ViSoBERT, quan điểm + 7 cảm xúc) |
| UC-06 | Phát hiện chủ đề, xu hướng | Hệ thống | Có (bản đầu: TF-IDF + NMF, luật xu hướng) |
| UC-07 | Dashboard | Người xem | Có (phân bố, theo ngày, theo chủ đề, cảnh báo giám sát) |
| UC-08 | Nhật ký hoạt động, giám sát | Quản trị | Có (nhật ký truy cập + giám sát pipeline) |

### NV-08 Yêu cầu chất lượng

| Khía cạnh | Đo bằng |
|---|---|
| Độ chính xác cảm xúc | Accuracy, Precision, Recall, **F1-macro** (vì dữ liệu lệch lớp) |
| Phát hiện xu hướng | Precision/Recall, độ trễ phát hiện |
| Hiệu năng | Thời gian thu thập, throughput, độ trễ, thời gian suy luận, CPU/RAM/GPU |
| Bảo mật | Tỉ lệ phát hiện/ngăn chặn tấn công, báo nhầm/bỏ sót |
| Vận hành | Chạy liên tục ổn định, thêm nền tảng mới dễ dàng |

Con số mục tiêu: thuyết minh cố ý **không đặt trước**, sẽ xác định sau thực nghiệm.

### NV-09 Bảo vệ dữ liệu cá nhân và pháp lý

Người bình luận không biết dữ liệu của họ được thu thập, nên hệ thống phải tự bảo vệ họ:

- **Căn cứ:** Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 (hiệu lực 01/01/2026). Cảm xúc, quan điểm có thể là dữ liệu nhạy cảm.
- **Ẩn danh:** băm danh tính tác giả ngay khi thu thập, không lưu tên hay ID gốc — *đã làm*. Che số điện thoại, email, @tên trong nội dung — *đã làm* (CL-08); tên riêng viết thường trong câu chưa che được.
- **Điều khoản nền tảng:** chỉ lấy dữ liệu công khai qua API chính thức, đúng quota (YouTube 10.000 đơn vị/ngày) và điều khoản của từng nền tảng.
- **Chưa chốt:** cơ sở pháp lý để xử lý (xin đồng ý hay ngoại lệ nghiên cứu), thời gian lưu dữ liệu, cách xử lý yêu cầu xóa.

### NV-10 An ninh hệ thống

| Lớp | Biện pháp | Hiện có |
|---|---|---|
| Truy cập | Đăng nhập, phân quyền theo vai trò | Có: JWT, 3 vai trò, chặn 5 lần đăng nhập sai/10 phút, route mới mặc định chỉ quản trị |
| Dữ liệu | Mã hóa khi truyền (HTTPS) và khi lưu, sao lưu, giữ bí mật API key/salt | Mật khẩu băm PBKDF2-SHA256; bí mật trong `.env`; chưa có HTTPS, mã hóa khi lưu, sao lưu |
| Ứng dụng & API | Kiểm tra đầu vào, chống SQL injection/XSS/CSRF, giới hạn tần suất gọi | Có kiểm tra đầu vào, dùng ORM |
| Lưu vết | Ghi nhật ký ai làm gì, giám sát hệ thống | Có: bảng audit_logs (đăng nhập, thao tác ghi, xem dữ liệu chi tiết, bị từ chối) |
| Mô hình | Kiểm tra dữ liệu đầu vào, phát hiện bất thường, kiểm định mô hình; chống đầu độc dữ liệu, đánh cắp mô hình | Một phần: giám sát trôi phân phối nhãn, độ tin cậy thấp, spam; chưa có kiểm thử tấn công |
| Quyền riêng tư khi học | Thử differential privacy (DP-SGD), đo đánh đổi với độ chính xác; federated learning mô phỏng nếu kịp | Chưa — trong phạm vi theo QD-06, đầu việc T-44, T-48 |

### NV-11 Vấn đề còn mở

Các điểm cần chốt trước khi đi sâu (theo dõi ở T-38, chốt xong ghi vào Nhật ký quyết định):

1. Nền tảng và lĩnh vực áp dụng.
2. Vai trò người dùng và quyền.
3. Cách gán nhãn: ai gán, bao nhiêu mẫu, đo độ đồng thuận thế nào. *(Tập nhãn đã chốt ở QD-04.)*
4. Tiêu chí định lượng thế nào là một xu hướng (ngưỡng tăng trưởng, số người tham gia, khung thời gian). *(Nghĩa của "xu hướng" đã chốt ở QD-05.)*
5. ~~Có làm differential privacy / federated learning không.~~ Đã chốt ở QD-06.
6. Cơ sở pháp lý, thời gian lưu dữ liệu.
7. Phân công lại phần việc thuyết minh giao cho Nguyễn Viết Doanh.
9. Duyệt các quyết định Claude tự chọn khi dựng pipeline (QD-07, QD-08, QD-09).
10. Cấp YOUTUBE_API_KEY cho máy chạy pipeline để có dữ liệu thật.
8. ~~Hiểu "xu hướng của người dùng" theo nghĩa nào.~~ Đã chốt ở QD-05.

## 3. Đầu việc
<!-- loại: T -->

### T-01 Khảo sát các hệ thống thu thập dữ liệu mạng xã hội
- **Mô tả:** Khảo sát các hệ thống/công cụ thu thập, social listening và kiến trúc thu thập (API chính thức, crawler, hàng đợi).
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-01
- **Trạng thái:** Đang làm
- **Liên kết:** MT1, CH3, PL-01

### T-02 Khảo sát phương pháp lưu trữ, xử lý dữ liệu lớn
- **Mô tả:** So sánh các phương án lưu trữ và xử lý dữ liệu lớn phù hợp quy mô đề tài.
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-01
- **Trạng thái:** Đang làm
- **Liên kết:** MT1, CH3, PL-04

### T-03 Khảo sát kỹ thuật ML, DL, Transformer cho cảm xúc và xu hướng
- **Mô tả:** Tổng hợp công trình trong và ngoài nước (PhoBERT, ViSoBERT, UIT-VSMEC, BERTopic, BERTrend…).
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-01
- **Trạng thái:** Chưa bắt đầu
- **Liên kết:** MT1, CH1, CH2

### T-04 Viết báo cáo tổng quan, chốt bài toán, mục tiêu, phạm vi
- **Mô tả:** Báo cáo tổng quan; chốt nền tảng, miền dữ liệu và các mục "Chưa có trong thuyết minh".
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-01
- **Trạng thái:** Chưa bắt đầu
- **Liên kết:** MT1, NV-03

### T-05 Nghiên cứu NLP, Text Embedding, ML, DL, Transformer
- **Mô tả:** Tài liệu cơ sở lý thuyết. Thuyết minh giao Nguyễn Viết Doanh — cần phân công lại cho Nam hoặc Lâm.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-02
- **Trạng thái:** Chưa bắt đầu
- **Liên kết:** MT1

**Nhật ký:**
- [Nam · 2026-11-07 17:54] [Đề xuất điều chỉnh] (Claude thực hiện trên máy của Nam) Gán Nam phụ trách theo đề xuất chia việc QD-10.

### T-06 Nghiên cứu hàng đợi (Kafka/RabbitMQ), CSDL và chọn công nghệ
- **Mô tả:** Lựa chọn công nghệ thu thập, truyền tải, lưu trữ. Thuyết minh giao Nguyễn Viết Doanh — cần phân công lại.
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-02
- **Trạng thái:** Chưa bắt đầu
- **Liên kết:** MT2, CH3, PL-04

**Nhật ký:**
- [Nam · 2026-11-07 17:54] [Đề xuất điều chỉnh] (Claude thực hiện trên máy của Nam) Gán Lâm phụ trách theo đề xuất chia việc QD-10.

### T-07 Thiết kế kiến trúc thu thập, truyền tải, tiền xử lý, lưu trữ, phân tích
- **Mô tả:** Sơ đồ kiến trúc tổng thể và luồng xử lý dữ liệu.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-03
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT6, CH3, CH5

**Nhật ký:**
- [Nam · 2026-11-01 15:01] [Kết quả] (Claude thực hiện trên máy của Nam) Kiến trúc đã hiện thực trong code: thu thập -> PostgreSQL -> pipeline (python -m pipeline) -> API + webapp; còn thiếu sơ đồ kiến trúc cho báo cáo
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) docs/ARCHITECTURE.md: sơ đồ thành phần + luồng dữ liệu, mô hình dữ liệu, an ninh theo lớp, phân quyền, khác biệt so với kiến trúc mục tiêu

### T-08 Thiết kế các module xử lý cảm xúc và xu hướng
- **Mô tả:** Thiết kế thành phần phân tích cảm xúc, xu hướng và cách tích hợp vào pipeline.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-03
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT3, MT4, PL-07

**Nhật ký:**
- [Nam · 2026-11-01 15:01] [Kết quả] (Claude thực hiện trên máy của Nam) Module cảm xúc models/sentiment (train/predict) và xu hướng models/trend/trends.py, nối vào pipeline và webapp

### T-09 Thu thập bình luận YouTube theo video và theo từ khóa
- **Mô tả:** Hiện trạng code: collector/youtube_client.py, collector/pipeline.py; CLI `python -m collector run|search`.
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-04
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT2, PL-01, DS-01

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Vướng mắc] (Claude thực hiện trên máy của Nam) Máy chạy pipeline chưa có YOUTUBE_API_KEY trong .env nên DS-01 chưa có dữ liệu

### T-10 Lập lịch thu thập tự động, cấu hình nguồn qua giao diện
- **Mô tả:** Hiện trạng code: collector/scheduler.py (APScheduler) đọc bảng search_queries, tracked_videos; tab "Cấu hình thu thập" trên frontend.
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-04
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT2, PL-01, UC-02

### T-11 Thu thập TikTok qua Research API
- **Mô tả:** Code đã viết (collector/tiktok_client.py) nhưng chưa kiểm tra bằng key thật; chưa rõ trường định danh tác giả bình luận.
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-04
- **Trạng thái:** Bị chặn
- **Liên kết:** MT2, PL-01, DS-02

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Vướng mắc] (Claude thực hiện trên máy của Nam) Vẫn chưa có key TikTok Research API

### T-12 Chuẩn hóa và lưu dữ liệu thô, dữ liệu đã xử lý
- **Mô tả:** Dữ liệu thô đã lưu (raw_posts); còn thiếu lưu metadata, hashtag và dữ liệu đã xử lý.
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-04
- **Trạng thái:** Đang làm
- **Liên kết:** MT2, PL-04, ST-01

**Nhật ký:**
- [Nam · 2026-11-01 15:01] [Kết quả] (Claude thực hiện trên máy của Nam) Đã lưu dữ liệu đã xử lý (bảng clean_posts, analysis_results); còn thiếu lưu metadata, hashtag khi thu thập

### T-13 Nghiên cứu và thử nghiệm cơ chế hàng đợi dữ liệu
- **Mô tả:** Hàng đợi giữa thu thập và xử lý theo kiến trúc thuyết minh.
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-04
- **Trạng thái:** Chưa bắt đầu
- **Liên kết:** MT2, CH3, PL-04

### T-14 Làm sạch, chuẩn hóa văn bản, phát hiện ngôn ngữ, tokenization
- **Mô tả:** Thực hiện các bước CL-xx. Thuyết minh giao Nguyễn Viết Doanh — cần phân công lại.
- **Người phụ trách:** 
- **Giai đoạn:** GD-05
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT3, PL-02

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) preprocessing/text.py + 10 kiểm thử (python -m unittest preprocessing.test_text)

### T-15 Xử lý dữ liệu nhiễu, spam, bot
- **Mô tả:** Lọc spam, seeding, nội dung trùng lặp. Cần phân công.
- **Người phụ trách:** 
- **Giai đoạn:** GD-05
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT3, PL-02, CL-07

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) Lọc spam theo luật + trùng lặp theo (tác giả băm, nội dung) ở bước clean

### T-16 Gán nhãn dữ liệu
- **Mô tả:** Tạo Labeled Dataset (mục 8). Cách gán nhãn, số mẫu, người gán, đo đồng thuận: Chưa có trong thuyết minh.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-05
- **Trạng thái:** Đang làm
- **Liên kết:** MT3, PL-03

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) Đang dùng nhãn có sẵn của UIT-VSFC/UIT-VSMEC; chưa gán nhãn dữ liệu YouTube tự thu thập
- [Nam · 2026-11-01 15:01] [Vướng mắc] (Claude thực hiện trên máy của Nam) Mô hình học trên UIT-VSFC (phản hồi sinh viên) lệch miền khi chạy trên bình luận MXH: giám sát báo JS=0.32 - cần gán nhãn dữ liệu YouTube thật
- [Nam · 2026-11-07 17:54] [Đề xuất điều chỉnh] (Claude thực hiện trên máy của Nam) Gán Nam phụ trách theo đề xuất chia việc QD-10; cả hai cùng gán nhãn để đo độ đồng thuận.
- [Nam · 2026-11-18 23:31] [Kết quả] (Claude thực hiện trên máy của Nam) Tạm dùng tập MXH giả lập DS-05 (data/datasets/social) để chạy cả chuỗi khi chưa có nhãn thật. Khi gán nhãn xong: ghi đè data/datasets/social/{train,validation,test}.parquet (cột text, clean_text, sentiment, emotion, noise) và chạy python -m pipeline assess --all.
- [Nam · 2026-11-19 00:02] [Kết quả] (Claude thực hiện trên máy của Nam) Thêm hàng đợi gán nhãn chủ động: python -m pipeline label-queue --task sentiment|emotion --n 200 xuất CSV (data/datasets/labeling/, git-ignore; chỉ có clean_text đã che PII) xếp theo biên độ xác suất nhỏ nhất (mô hình phân vân nhất), tối đa 40% mỗi chủ đề, bỏ câu đã gán. Mô phỏng trên DS-05 (experiments/labeling_eval.py, TF-IDF + SVM, mỗi vòng 200 nhãn): chọn câu phân vân nhất đạt F1 MXH của 1000 nhãn ngẫu nhiên chỉ với 600 nhãn ở cả quan điểm (0.764) và cảm xúc (0.765) - tiết kiệm ~40% công gán. Đo lại khi có nhãn thật.

### T-17 Xây dựng bộ Train / Validation / Test
- **Mô tả:** Chia dữ liệu, thống kê phân bố nhãn, lưu phiên bản dataset.
- **Người phụ trách:** 
- **Giai đoạn:** GD-05
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT3, PL-03, ST-04

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) data/datasets/{vsfc,vsmec}/ train/validation/test giữ nguyên chia của bộ gốc

### T-18 Thử nghiệm Traditional ML (SVM, Logistic Regression)
- **Mô tả:** Baseline cho bài toán cảm xúc; ghi mỗi lần chạy thành một R-xx.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-06
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT3, CH1, PL-05, BT-01

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) TF-IDF + LR/SVM cho cả 2 bài toán, chọn C theo F1-macro validation

### T-19 Thử nghiệm Deep Learning (LSTM, BiLSTM)
- **Mô tả:** Mô hình học sâu cho bài toán cảm xúc.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-06
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT3, CH1, PL-05, BT-01

**Nhật ký:**
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) BiLSTM: quan điểm F1 0.757 (R-08), cảm xúc F1 0.503 (R-07) - thấp hơn TF-IDF do ít dữ liệu, embedding học từ đầu

### T-20 Thử nghiệm Transformer (BERT, PhoBERT)
- **Mô tả:** Fine-tune BERT, PhoBERT, ViSoBERT cho BT-01 (quan điểm 3 lớp); ghi mỗi lần chạy thành một R-xx.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-06
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT3, CH1, PL-05, BT-01

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) Đã fine-tune ViSoBERT (tokenizer sentencepiece riêng vì transformers 5.x dựng sai); chưa chạy BERT/PhoBERT
- [Nam · 2026-11-01 15:01] [Kết quả] (Claude thực hiện trên máy của Nam) ViSoBERT quan điểm 3 lớp: F1-macro 0.809, accuracy 0.931 (R-05), hơn baseline 0.763
- [Nam · 2026-11-01 15:01] [Vướng mắc] (Claude thực hiện trên máy của Nam) PhoBERT cần tách từ (VnCoreNLP cần Java); transformers 5.x dựng sai tokenizer ViSoBERT, đã viết tokenizer sentencepiece riêng
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) PhoBERT-base-v2: quan điểm F1 0.831 (cao nhất, được chọn), cảm xúc F1 0.590 (thua ViSoBERT 0.665 do emoji thành <unk>)

### T-21 Đánh giá mô hình cảm xúc (Accuracy, Precision, Recall, F1)
- **Mô tả:** So sánh các lần huấn luyện, chọn model cho BT-01.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-06
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT3, MT7, PL-06, BT-01

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) Bảng model_runs + màn hình Mô hình: Accuracy, F1-macro, P/R theo lớp, ma trận nhầm lẫn

### T-22 Phân tích tần suất từ khóa, hashtag
- **Mô tả:** Thống kê theo thời gian, phát hiện từ khóa/hashtag nổi bật.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-07
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT4, CH2, PL-07, BT-02

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) Có từ khóa đại diện cho từng chủ đề; chưa thống kê hashtag riêng (chưa lưu hashtag khi thu thập - T-13)
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) Trích hashtag ở bước làm sạch (clean_posts.hashtags), thống kê + phân loại xu hướng hashtag ở bước trends, bảng Hashtag nổi bật trên webapp; chờ dữ liệu thật

### T-23 Thử nghiệm LDA, K-means, Embedding-based Clustering
- **Mô tả:** Gom cụm chủ đề, so sánh phương pháp.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-07
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT4, CH2, PL-05, BT-02

**Nhật ký:**
- [Nam · 2026-11-01 15:01] [Đề xuất điều chỉnh] (Claude thực hiện trên máy của Nam) Bản đầu đã dùng TF-IDF + NMF (M-21) trong pipeline; LDA/K-means dùng làm mốc so sánh
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) So sánh gom chủ đề trên UIT-VSFC (nhãn chủ đề người gán): NMF NMI 0.0827, LDA 0.1159, K-means TF-IDF 0.0882, K-means embedding ViSoBERT 0.1378 - cả bốn khớp yếu với chủ đề người gán

### T-24 Phân tích biến động chủ đề theo thời gian
- **Mô tả:** Phát hiện chủ đề mới, mức tăng/giảm quan tâm, kết hợp với cảm xúc.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-07
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT4, CH2, PL-07, BT-02

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) TF-IDF + NMF theo chủ đề thu thập, chuỗi số bài theo ngày (models/trend/trends.py)

### T-25 Ẩn danh định danh người dùng ngay khi thu thập
- **Mô tả:** Hiện trạng code: security/anonymize.py — SHA-256 + salt, gọi trong collector trước khi ghi DB.
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-08
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT5, NV-09, PL-01

### T-26 Xác thực và phân quyền (Authentication, Authorization/RBAC)
- **Mô tả:** Đăng nhập, vai trò, phân quyền API và giao diện.
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-08
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT5, NV-10, UC-01

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) Đăng nhập JWT, 3 vai trò, mặc định route mới chỉ admin (api/security_mw.py)
- [Nam · 2026-11-06 10:34] [Vướng mắc] (Claude thực hiện trên máy của Nam) Phát hiện và đã sửa: GET /posts (danh sách dữ liệu thô) trả nội dung gốc chưa che PII cho cả vai trò analyst - trái quy định chỉ admin xem nội dung gốc. Nay /posts chỉ cho admin (security_mw), tab "Dữ liệu thô" ở trang Thu thập chỉ hiện với admin; analyst vẫn dùng /posts/categories và trang Dữ liệu đã phân tích.

### T-27 Bảo mật API
- **Mô tả:** Input/request validation, rate limiting, CORS, HTTPS.
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-08
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT5, NV-10

**Nhật ký:**
- [Nam · 2026-11-01 15:01] [Kết quả] (Claude thực hiện trên máy của Nam) Mọi route cần đăng nhập + vai trò, kiểm tra dữ liệu vào bằng Pydantic, CORS giới hạn, chặn dò mật khẩu; còn thiếu rate limit chung và HTTPS
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) Đã thêm giới hạn tần suất theo IP (600/phút, đăng nhập 30, chạy pipeline 10) và header bảo mật; còn HTTPS khi triển khai
- [Nam · 2026-11-01 22:36] [Bình luận] (Claude thực hiện trên máy của Nam) Middleware ghi nhật ký cả yêu cầu mang token không dùng được, tách token sai chữ ký (invalid-token, tính là tấn công) với token hết hạn (expired-token, người dùng thật hết phiên) - giảm cảnh báo nhầm khi nhiều người chung IP. Vẫn còn HTTPS.
- [Nam · 2026-11-06 10:34] [Kết quả] (Claude thực hiện trên máy của Nam) HTTPS: security/tls.py sinh chứng chỉ tự ký (ECDSA P-256, SAN localhost/127.0.0.1, thêm IP bằng --host); Vite chạy https khi có data/certs, kèm HSTS; run.py và make api cho API chỉ nghe 127.0.0.1 nên không gọi thẳng API qua HTTP từ máy khác. Kiểm tra: TLS 1.3 (TLS_AES_256_GCM_SHA384), xác minh chứng chỉ đạt, gọi http vào cổng 5500 bị từ chối.
- [Nam · 2026-11-06 10:34] [Bình luận] (Claude thực hiện trên máy của Nam) PostgreSQL và Adminer trong docker-compose đổi sang chỉ nghe 127.0.0.1 (trước đây mở ra cả mạng LAN). Khi triển khai thật cần reverse proxy (nginx/Caddy) với chứng chỉ do CA cấp.

### T-28 Mã hóa và bảo vệ dữ liệu
- **Mô tả:** Mã hóa kết nối và dữ liệu lưu, quản lý bí mật, sao lưu.
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-08
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT5, NV-10, ST-01

**Nhật ký:**
- [Nam · 2026-11-01 15:01] [Kết quả] (Claude thực hiện trên máy của Nam) Mật khẩu băm PBKDF2-SHA256, bí mật (salt, JWT, DB) trong .env; chưa có HTTPS, mã hóa khi lưu, sao lưu DB
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) Sao lưu CSDL: python -m storage.backup (pg_dump, giữ 14 bản); còn mã hóa khi lưu và mã hóa bản sao lưu
- [Nam · 2026-11-06 10:34] [Kết quả] (Claude thực hiện trên máy của Nam) Mã hóa khi lưu: raw_posts.content (nội dung gốc chưa che PII) dùng kiểu EncryptedText (Fernet = AES-128-CBC + HMAC-SHA256), khóa DATA_ENCRYPTION_KEY trong .env; ORM tự mã hóa/giải mã nên thu thập và pipeline không phải đổi. Bản sao lưu cũng được mã hóa (.sql.gz.enc), có lệnh khôi phục tự giải mã. Kiểm thử đầu-cuối 11/11 đạt: CSDL chỉ chứa bản mã, bước clean đọc đúng bản gốc, admin thấy nội dung gốc, analyst chỉ thấy bản đã che PII, khôi phục bản sao lưu vào CSDL nháp thành công.
- [Nam · 2026-11-06 10:34] [Bình luận] (Claude thực hiện trên máy của Nam) Đánh đổi: không tìm kiếm SQL được trên cột đã mã hóa - tìm kiếm chuyển sang văn bản đã làm sạch (clean_text). Mất khóa là mất dữ liệu đã mã hóa: cần cất khóa riêng, không để cùng bản sao lưu. Chưa có: xoay vòng khóa, mã hóa toàn ổ đĩa ở máy chủ.

### T-29 An toàn ML Pipeline (Data Validation, Outlier Detection, Dataset Monitoring, Model Validation)
- **Mô tả:** Cơ chế kiểm tra và giám sát an toàn cho pipeline học máy.
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-08
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT5, NV-10, PL-08

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) Đã có giám sát trôi phân phối nhãn + độ tin cậy thấp (PL-08); chưa có kiểm định đầu độc dữ liệu
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) Kiểm tra dataset khi chuẩn bị (rò rỉ train/test, trùng, nhãn mâu thuẫn - meta.json), giám sát trôi phân phối (PL-08), phòng vệ đầu độc dữ liệu bằng dự đoán chéo (xem T-45)
- [Nam · 2026-11-18 23:31] [Kết quả] (Claude thực hiện trên máy của Nam) Thêm toàn vẹn artifact (security/integrity.py): manifest SHA-256 khi huấn luyện, digest lưu trong model_runs.artifact_digest, kiểm trước mỗi lần nạp mô hình (joblib/pickle chạy mã khi nạp). 10 mô hình cũ đã niêm phong. Thêm cổng kiểm định trước khi chọn mô hình (models/sentiment/validate.py, QD-12); webapp và CLI không cho chọn mô hình chưa qua cổng. Giới hạn đầu vào dự đoán 2000 ký tự.

### T-30 Ghi nhật ký hoạt động (Audit Logging) và giám sát
- **Mô tả:** Theo mục 8 thuyết minh.
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-08
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT5, NV-10, UC-08

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) Bảng audit_logs: đăng nhập, thao tác ghi, xem dữ liệu chi tiết, bị từ chối; màn hình Nhật ký truy cập

### T-31 Tích hợp các module thành hệ thống thử nghiệm
- **Mô tả:** Kết nối thu thập, xử lý, lưu trữ, ML, phân tích cảm xúc và xu hướng.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-09
- **Trạng thái:** Đang làm
- **Liên kết:** MT6, CH5, PL-07

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) Pipeline + webapp chạy end-to-end trên dữ liệu thử; chờ dữ liệu YouTube thật

### T-32 Dashboard trực quan hóa
- **Mô tả:** Hiện trạng code: frontend React + Ant Design mới có số liệu tổng, danh sách dữ liệu, cấu hình thu thập.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-09
- **Trạng thái:** Đang làm
- **Liên kết:** MT6, UC-07

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) Webapp: Tổng quan, Xu hướng, Dữ liệu đã phân tích, Thu thập, Mô hình, Pipeline, Người dùng & nhật ký

### T-33 Đánh giá hiệu năng hệ thống
- **Mô tả:** Thời gian thu thập, throughput, latency, thời gian suy luận, CPU/RAM/GPU. Thuyết minh giao Nguyễn Viết Doanh — cần phân công lại.
- **Người phụ trách:** 
- **Giai đoạn:** GD-10
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT7, NV-08

**Nhật ký:**
- [Nam · 2026-11-01 15:01] [Kết quả] (Claude thực hiện trên máy của Nam) Mới có số liệu thời gian huấn luyện (ViSoBERT 9–18 phút/bài toán trên GTX 1050 Ti); chưa đo throughput/latency
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) Làm sạch 14352 câu/s (CPU); dự đoán TF-IDF 8951 câu/s, ViSoBERT 134 câu/s, PhoBERT 126 câu/s (GTX 1050 Ti); API 4–21 ms. Cần đo lại khi có dữ liệu thật

### T-34 So sánh mô hình và đánh giá độ chính xác cảm xúc, xu hướng
- **Mô tả:** Bảng so sánh mô hình; đánh giá ưu, nhược điểm. Cần phân công.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-10
- **Trạng thái:** Đang làm
- **Liên kết:** MT7, CH1, CH2, PL-06

**Nhật ký:**
- [Nam · 2026-11-01 15:01] [Kết quả] (Claude thực hiện trên máy của Nam) Đã có bảng so sánh 6 lần huấn luyện (R-01…R-06) cho quan điểm và cảm xúc; chưa đánh giá phát hiện xu hướng (cần dữ liệu thật)
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) Đã có bảng so sánh 10 lần huấn luyện (5 mô hình × 2 bài toán) + LLM; chưa đánh giá phát hiện xu hướng trên dữ liệu thật
- [Nam · 2026-11-07 17:54] [Đề xuất điều chỉnh] (Claude thực hiện trên máy của Nam) Gán Nam phụ trách theo đề xuất chia việc QD-10.
- [Nam · 2026-11-23 17:53] [Cập nhật] (Claude thực hiện trên máy của Nam) Quản lý phiên bản mô hình: tên phiên bản = tên thư mục artifact `<bài toán>-<mô hình>-v<số>-<YYYYMMDD-HHMM>` (VD sentiment-visobert-v2-20261118-2308), phiên bản đếm riêng theo cặp (bài toán, mô hình), lưu ở cột model_runs.version. Đã đổi tên 18 lần huấn luyện cũ bằng `python -m models.sentiment.rename_runs` (v1 = học UIT, v2 = học UIT + MXH), cả 18 vẫn qua kiểm tra toàn vẹn; đường dẫn trong R-01..R-10 đã cập nhật. Thêm bảng model_selections (lịch sử đổi mô hình đang dùng: ai, khi nào, từ phiên bản nào), API POST /models/auto (bỏ ghim, admin) và GET /models/selections (analyst), trang Mô hình hiện chế độ tự động/ghim + nút Về chọn tự động + Quay lại phiên bản cũ; trang Pipeline thêm tùy chọn ghép tập MXH, nút Tạo ensemble và Chấm lại tất cả (admin).
- [Nam · 2026-11-23 20:02] [Kết quả] (Claude thực hiện trên máy của Nam) Xong đợt huấn luyện UIT + MXH giả lập (R-11..R-22, 17/22 phiên bản qua cổng kiểm định). Theo QD-12 tự chọn: quan điểm sentiment-visobert-v2-20261118-2308 (F1 MXH 0.907, test UIT 0.818); cảm xúc emotion-ensemble-v1-20261123-1947 = TF-IDF+LR + PhoBERT (F1 MXH 0.858, test UIT 0.662), chỉ hơn ViSoBERT v2 0.001. Ghép dữ liệu MXH nâng F1 MXH quan điểm 0.680 -> 0.907, cảm xúc 0.558 -> 0.858. Điểm yếu chung: câu mỉa mai (accuracy quan điểm 0.577, cảm xúc 0.115) và bỏ dấu (F1 giảm 0.11-0.39). Dữ liệu MXH là giả lập - chỉ so sánh tương đối.

### T-35 Đánh giá các cơ chế an ninh, an toàn
- **Mô tả:** Kịch bản phát hiện → bảo vệ → ghi nhật ký → cảnh báo; tỉ lệ False Positive/Negative. Cần phân công.
- **Người phụ trách:** 
- **Giai đoạn:** GD-10
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT7, CH4

**Nhật ký:**
- [Nam · 2026-11-01 15:01] [Kết quả] (Claude thực hiện trên máy của Nam) 16 kiểm thử an ninh API đều đạt (chưa đăng nhập, sai vai trò, token giả, dò mật khẩu, route chưa khai báo); chưa đo False Positive/Negative
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) Thêm 4 kiểm thử header/giới hạn tần suất (đạt); thực nghiệm đầu độc + đối kháng (T-41, T-45); chưa đo False Positive/Negative trên lưu lượng thật
- [Nam · 2026-11-01 22:36] [Kết quả] (Claude thực hiện trên máy của Nam) Bộ phát hiện security/detect.py (luật cửa sổ 10 phút + 24 giờ trên audit_logs), chạy trong bước monitor; cảnh báo hiện ở Tổng quan, chi tiết chỉ admin xem. Mô phỏng 5 tuần nhật ký (30 người dùng thật chung 3 IP + 7 kiểu tấn công, 50 đợt mỗi kiểu): Dò mật khẩu nhanh 100%; Dò mật khẩu chậm (né ngưỡng) 100%; Thử mật khẩu trên nhiều tài khoản 100%; Tài khoản bị chiếm dò quyền admin 100%; Gửi token giả 100%; Tải dữ liệu hàng loạt nhanh 100%; Tải dữ liệu hàng loạt chậm (né ngưỡng) 78%. Cảnh báo nhầm/tuần: Bản đầu: chỉ 10 phút 0.2, + cửa sổ 24 giờ 0.2, + tách token hết hạn 0.
- [Nam · 2026-11-01 22:36] [Kết quả] (Claude thực hiện trên máy của Nam) Kiểm thử đầu-cuối trên API (8 kịch bản: dò mật khẩu, SQL injection, thử nhiều tài khoản, dò quyền, token giả, token hết hạn, tải dữ liệu hàng loạt, vượt tần suất): tất cả đều bị chặn hoặc ghi nhật ký, và có cảnh báo khi cần. Tải hàng loạt bằng tài khoản hợp lệ chỉ cảnh báo, không chặn (chủ đích).
- [Nam · 2026-11-01 22:36] [Bình luận] (Claude thực hiện trên máy của Nam) Hạn chế: dữ liệu là mô phỏng; ngưỡng truy xuất hàng loạt (100 lần/10 phút) chọn từ bảng quét ngưỡng của chính mô phỏng nên kết quả lạc quan. Tải chậm dưới cả hai ngưỡng vẫn lọt 22% - hướng phát triển: phát hiện bất thường theo hồ sơ từng người dùng. Chi tiết: webapp > Mô hình > Thực nghiệm bổ sung.

### T-36 Tổng hợp kết quả và viết báo cáo tổng kết
- **Mô tả:** Báo cáo tổng kết; đánh giá mức độ đạt mục tiêu; phân tích hạn chế.
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-11
- **Trạng thái:** Chưa bắt đầu
- **Liên kết:** MT7

### T-37 Đề xuất hướng phát triển
- **Mô tả:** Theo các hướng ở mục 4.3.5 thuyết minh.
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-11
- **Trạng thái:** Chưa bắt đầu
- **Liên kết:** MT7

### T-38 Bổ sung các thông tin còn thiếu trong thuyết minh
- **Mô tả:** (đề xuất) Chốt các vấn đề còn mở ở NV-11 với GV hướng dẫn (qua khảo sát NV-04).
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-01
- **Trạng thái:** Chưa bắt đầu
- **Liên kết:** NV-11, NV-03, NV-09

### T-39 Thử nghiệm nhận diện cảm xúc 7 nhãn trên UIT-VSMEC
- **Mô tả:** PhoBERT, ViSoBERT cho BT-03; so với baseline. (QD-04)
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-06
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT3, CH1, BT-03, PL-05

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) Đã có ViSoBERT + baseline trên UIT-VSMEC 7 nhãn
- [Nam · 2026-11-01 15:01] [Kết quả] (Claude thực hiện trên máy của Nam) UIT-VSMEC 7 nhãn: ViSoBERT F1-macro 0.665 (accuracy 0.701), baseline TF-IDF+LR 0.595 (R-04, R-06)
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) Thêm PhoBERT (0.590) và BiLSTM (0.503); ViSoBERT vẫn tốt nhất cho cảm xúc

### T-40 Thử LLM zero-shot / few-shot cho cảm xúc
- **Mô tả:** Nêu trong CH1 và MT3; ưu tiên LLM chạy local để không gửi dữ liệu ra ngoài. (đề xuất)
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-06
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT3, CH1, M-11, BT-01, BT-03

**Nhật ký:**
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) Qwen2.5-1.5B cục bộ: quan điểm few-shot F1 0.7478 (fine-tune 0.80 trên cùng mẫu), cảm xúc F1 0.2988 (fine-tune 0.68); chậm hơn ~40–56 lần

### T-41 Phân tích lỗi: teencode, emoji, không dấu, mỉa mai
- **Mô tả:** MT3 yêu cầu xử lý các đặc thù này; đo F1 trên từng nhóm lỗi, thử tiền xử lý tương ứng. (đề xuất)
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-06
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT3, CH1, PL-06

**Nhật ký:**
- [Nam · 2026-11-01 15:01] [Đề xuất điều chỉnh] (Claude thực hiện trên máy của Nam) Lớp Trung tính của VSFC yếu (F1 baseline 45.6%, chỉ 4% dữ liệu) - nên phân tích lỗi lớp này trước
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) Bỏ dấu là điểm yếu lớn nhất: PhoBERT quan điểm 0.8314 -> 0.599, ViSoBERT 0.8089 -> 0.7118; chuẩn hóa teencode giữ +0.04–0.05 F1 cho TF-IDF/BiLSTM; câu có emoji khó hơn ở bài toán cảm xúc

### T-42 Phân loại xu hướng (mới nổi / tăng / giảm / ổn định) gắn cảm xúc
- **Mô tả:** Làm BT-04 trên kết quả của BT-02 và BT-01/BT-03. (QD-05)
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-07
- **Trạng thái:** Đang làm
- **Liên kết:** MT4, CH2, BT-04, PL-07

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) Phân loại xu hướng theo luật (Mới nổi/Đang tăng/Đang giảm/Ổn định) + chiều cảm xúc; cần dữ liệu thật ≥ 2 ngày

### T-43 Che thông tin cá nhân trong nội dung bình luận
- **Mô tả:** Thực hiện CL-08 trước khi dữ liệu vào dataset hoặc được công bố. (đề xuất)
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-05
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT5, NV-09, CL-08, PL-02

**Nhật ký:**
- [Nam · 2026-11-01 14:56] [Kết quả] (Claude thực hiện trên máy của Nam) CL-08: che SĐT/email/@tên trước khi phân tích; analyst chỉ thấy bản đã che

### T-44 Thử nghiệm DP-SGD và đánh đổi riêng tư – độ chính xác
- **Mô tả:** Huấn luyện M-19 với vài mức ε, vẽ đường ε – F1-macro. Trả lời trực tiếp CH4. (QD-06)
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-08
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT5, CH4, M-19, PL-05

**Nhật ký:**
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) DP-SGD (Opacus) lớp phân loại trên đặc trưng ViSoBERT đóng băng: quan điểm F1 0.7522 -> 0.6637 (ε=8) -> 0.6058 (ε=1); cảm xúc 0.604 -> 0.3885 -> 0.2592

### T-45 Kiểm thử tấn công mô hình
- **Mô tả:** Biến thể đối kháng (teencode, bỏ dấu), đầu độc dữ liệu huấn luyện, trích xuất mô hình qua API dự đoán. (đề xuất)
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-08
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT5, CH4, NV-10, PL-06

**Nhật ký:**
- [Nam · 2026-11-01 20:10] [Kết quả] (Claude thực hiện trên máy của Nam) Đầu độc 40% nhãn: quan điểm F1 0.7508 -> 0.5465 (phòng vệ 0.5623), cảm xúc 0.5948 -> 0.422 (phòng vệ 0.5025); nhiễu đối kháng xem T-41

### T-46 Rà soát tuân thủ Luật 91/2025/QH15
- **Mô tả:** Đánh giá tác động xử lý dữ liệu; chốt cơ sở pháp lý, thời gian lưu, cách xử lý yêu cầu xóa. (đề xuất)
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-08
- **Trạng thái:** Chưa bắt đầu
- **Liên kết:** MT5, NV-09, NV-11

### T-47 Thực hiện khảo sát yêu cầu
- **Mô tả:** Theo NV-04; ghi kết quả vào Nhật ký quyết định. (đề xuất)
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-01
- **Trạng thái:** Chưa bắt đầu
- **Liên kết:** MT1, NV-04, NV-11

### T-48 Mô phỏng học liên kết (federated learning)
- **Mô tả:** Tùy chọn theo QD-06: chỉ làm nếu còn thời gian; mô phỏng nhiều bên trên một máy (M-20).
- **Người phụ trách:** Lâm
- **Giai đoạn:** GD-08
- **Trạng thái:** Hoàn thành
- **Liên kết:** MT5, CH4, M-20

**Nhật ký:**
- [Nam · 2026-11-01 20:10] [Vướng mắc] (Claude thực hiện trên máy của Nam) Chưa làm: DP-SGD toàn bộ Transformer và học liên kết cần nhiều bộ nhớ hơn GPU 4GB hiện có
- [Nam · 2026-11-01 22:36] [Kết quả] (Claude thực hiện trên máy của Nam) experiments/federated.py: FedAvg 5 bên mô phỏng trên một máy, 40 vòng, lớp tuyến tính trên đặc trưng ViSoBERT gốc đóng băng; chia dữ liệu IID và Non-IID (Dirichlet α = 1; 0.3; 0.1), 3 seed. Quan điểm (VSFC): tập trung 0.7743; FedAvg IID 0.7522; FedAvg lệch nhãn α=0.1 0.6652 (mỗi bên tự học chỉ 0.3194). Cảm xúc (VSMEC): tập trung 0.6182; FedAvg IID 0.5969; FedAvg lệch nhãn α=0.1 0.445 (mỗi bên tự học chỉ 0.1831).
- [Nam · 2026-11-01 22:36] [Bình luận] (Claude thực hiện trên máy của Nam) Nhận xét: dữ liệu càng lệch giữa các bên thì học liên kết càng kém tập trung, nhưng vẫn hơn hẳn mỗi bên tự học. Sau 40 vòng chưa hội tụ hẳn. Học liên kết toàn bộ Transformer và kết hợp DP / tổng hợp an toàn để ở hướng phát triển (GPU 4GB).

### T-49 Cập nhật thuyết minh theo các quyết định đã chốt
- **Mô tả:** Sửa mục 6.6 (thêm cảm xúc 7 nhãn — QD-04), mục 6.7 (định nghĩa xu hướng — QD-05), mục 7 (thêm nội dung differential privacy — QD-06).
- **Người phụ trách:** Nam
- **Giai đoạn:** GD-01
- **Trạng thái:** Chưa bắt đầu
- **Liên kết:** QD-04, QD-05, QD-06, NV-11

## 4. Pipeline
<!-- loại: PL -->

### PL-01 Thu thập
- **Đầu vào:** API nền tảng; từ khóa, video theo dõi cấu hình trên giao diện
- **Đầu ra:** Bản ghi bình luận thô (bảng raw_posts), tác giả đã băm
- **Công cụ/thuật toán:** YouTube Data API v3, httpx, APScheduler (hiện trạng code)
- **Model đang chọn:** Không áp dụng
- **Trạng thái:** Đang làm
- **An ninh an toàn:** Giữ bí mật API key; tôn trọng quota và rate limit; chỉ lấy nội dung công khai; băm danh tính tác giả ngay khi thu thập (đề xuất)

### PL-02 Làm sạch / tiền xử lý
- **Đầu vào:** Bản ghi thô
- **Đầu ra:** Văn bản đã làm sạch, chuẩn hóa (Clean Dataset)
- **Công cụ/thuật toán:** preprocessing/text.py (CL-01…CL-08); bước python -m pipeline clean
- **Model đang chọn:** Không áp dụng
- **Trạng thái:** Hoàn thành
- **An ninh an toàn:** Che thông tin cá nhân trong nội dung (CL-08); lọc spam, bot và dữ liệu bất thường có thể là đầu độc dữ liệu (đề xuất)

### PL-03 Gán nhãn
- **Đầu vào:** Văn bản đã làm sạch
- **Đầu ra:** Labeled Dataset; tập Train / Validation / Test
- **Công cụ/thuật toán:** Dùng nhãn có sẵn của UIT-VSFC, UIT-VSMEC (python -m pipeline datasets). Gán nhãn dữ liệu tự thu thập: chưa làm (T-16)
- **Model đang chọn:** Không áp dụng
- **Trạng thái:** Đang làm
- **An ninh an toàn:** Chỉ người được phân quyền gán nhãn; gán chéo để phát hiện nhãn sai; người gán không thấy danh tính tác giả (đề xuất)

### PL-04 Lưu trữ
- **Đầu vào:** Dữ liệu thô, dữ liệu đã xử lý, nhãn, kết quả phân tích
- **Đầu ra:** Kho dữ liệu thử nghiệm
- **Công cụ/thuật toán:** PostgreSQL 16 (hiện trạng code); hàng đợi Kafka/RabbitMQ theo kiến trúc thuyết minh
- **Model đang chọn:** Không áp dụng
- **Trạng thái:** Hoàn thành
- **An ninh an toàn:** Mã hóa khi truyền và khi lưu; phân quyền truy cập; sao lưu; giới hạn thời gian lưu (đề xuất)

### PL-05 Huấn luyện
- **Đầu vào:** Tập Train / Validation
- **Đầu ra:** Mô hình đã huấn luyện (mỗi lần chạy ghi một R-xx)
- **Công cụ/thuật toán:** scikit-learn (TF-IDF + LR/SVM, chọn C theo validation); PyTorch + transformers (ViSoBERT, GPU); python -m pipeline train
- **Model đang chọn:** M-16 (quan điểm), M-10 (cảm xúc)
- **Trạng thái:** Hoàn thành
- **An ninh an toàn:** Kiểm tra dữ liệu huấn luyện (data validation, outlier); thử huấn luyện với differential privacy (DP-SGD) (đề xuất)

### PL-06 Đánh giá
- **Đầu vào:** Tập Test, mô hình đã huấn luyện
- **Đầu ra:** Accuracy, Precision, Recall, F1 (macro), confusion matrix
- **Công cụ/thuật toán:** Theo mục 6.6, 6.10 thuyết minh
- **Model đang chọn:** M-16 (quan điểm), M-10 (cảm xúc)
- **Trạng thái:** Hoàn thành
- **An ninh an toàn:** Kiểm thử độ bền trước biến thể teencode, không dấu (adversarial); đo đánh đổi riêng tư – độ chính xác (đề xuất)

### PL-07 Dự đoán / ứng dụng
- **Đầu vào:** Bản ghi mới đã làm sạch
- **Đầu ra:** Nhãn cảm xúc (bảng analysis_results), chủ đề và xu hướng, dashboard
- **Công cụ/thuật toán:** python -m pipeline predict (BT-01, BT-03) và trends (BT-02, BT-04: TF-IDF + NMF, luật 3 ngày so với 7 ngày trước)
- **Model đang chọn:** M-16 (quan điểm), M-10 (cảm xúc)
- **Trạng thái:** Đang làm
- **An ninh an toàn:** API dự đoán phải xác thực và giới hạn tần suất (chống trích xuất mô hình); dashboard chỉ hiện số liệu tổng hợp (đề xuất)

### PL-08 Giám sát
- **Đầu vào:** Dữ liệu vào, kết quả dự đoán, nhật ký hệ thống
- **Đầu ra:** Cảnh báo bất thường, báo cáo giám sát
- **Công cụ/thuật toán:** python -m pipeline monitor: tỉ lệ spam/ngôn ngữ, trôi phân phối nhãn (khoảng cách Jensen-Shannon so với dữ liệu huấn luyện), độ tin cậy thấp, lượt chạy lỗi; bảng pipeline_runs
- **Model đang chọn:** Không áp dụng
- **Trạng thái:** Đang làm
- **An ninh an toàn:** Ghi nhật ký truy cập; theo dõi trôi dữ liệu và bất thường; cảnh báo (đề xuất)

## 4.1. Nguồn dữ liệu
<!-- loại: DS -->

### DS-01 YouTube — bình luận công khai
- **Nền tảng:** YouTube
- **Phạm vi:** Video tìm theo từ khóa và video theo dõi cố định, cấu hình trên giao diện (bảng search_queries, tracked_videos)
- **Cách lấy:** API chính thức (YouTube Data API v3)
- **Tần suất:** Mỗi 60 phút (COLLECTOR_POLL_INTERVAL_MINUTES, mặc định)
- **Ghi chú pháp lý:** YouTube API Services Terms; quota 10.000 unit/ngày; chỉ nội dung công khai; tác giả băm SHA-256 + salt
- **Trạng thái:** Chưa thu thập
- **Số bản ghi:** 0 — chưa có YOUTUBE_API_KEY trong .env
- **Khoảng thời gian dữ liệu:** Chưa cập nhật
- **Nơi lưu:** ST-01

Trạng thái thực tế, số bản ghi và khoảng thời gian cần Lâm cập nhật từ DB.

**Nhật ký:**
- [Nam · 2026-11-23 23:01] [Kết quả] (Claude thực hiện trên máy của Nam) Lần thu thập thật đầu tiên: 6 từ khóa x 6 video (order=viewCount, 30 ngày, tối đa 4 trang) -> 2.970 comment, 2 video tắt bình luận (403) bỏ qua đúng. Làm sạch: 1.422 tiếng Việt dùng được (48%), 35% không phải tiếng Việt (chủ yếu từ khóa iphone 17), 9% spam/emoji. Dự đoán: quan điểm low-conf 4,1% (giả lập 0,9%), cảm xúc low-conf 48,6% (giả lập 26%) -> số F1 trên dữ liệu giả lập lạc quan, nhất là cảm xúc. Phát hiện: bước monitor và trends trộn platform sim với youtube nên che mất độ lệch (đề xuất tách theo platform).
- [Nam · 2026-11-23 23:01] [Ghi chú] (Claude thực hiện trên máy của Nam) (đề xuất) CLI collector search mặc định order=date -> video mới chưa có comment (lần chạy đầu chỉ được 64 comment/20 video); cần tham số --order viewCount|relevance. collector/ là module của Lâm -> ghi vào Cần người kia.

### DS-02 TikTok — bình luận công khai
- **Nền tảng:** TikTok
- **Phạm vi:** Video theo dõi cố định (cấu hình trên giao diện)
- **Cách lấy:** API chính thức (TikTok Research API)
- **Tần suất:** Theo scheduler chung
- **Ghi chú pháp lý:** Cần đăng ký và được duyệt Research API; Research API Terms of Service
- **Trạng thái:** Chưa thu thập
- **Số bản ghi:** 0
- **Khoảng thời gian dữ liệu:** 
- **Nơi lưu:** ST-01

### DS-03 UIT-VSMEC — bộ dữ liệu công khai nhận diện cảm xúc
- **Nền tảng:** Bộ dữ liệu công khai (trích dẫn [6] trong thuyết minh)
- **Phạm vi:** Bình luận MXH tiếng Việt có nhãn cảm xúc
- **Cách lấy:** Tải bản parquet từ huggingface.co/datasets/tridm/UIT-VSMEC
- **Tần suất:** Một lần
- **Ghi chú pháp lý:** Kiểm tra điều kiện sử dụng của nhóm tác giả
- **Trạng thái:** Đã thu thập
- **Số bản ghi:** 6927 (train 5548 / validation 686 / test 693)
- **Khoảng thời gian dữ liệu:** 
- **Nơi lưu:** ST-04 — data/datasets/vsmec/ (phiên bản 98348f6bfc)

### DS-04 UIT-VSFC — bộ dữ liệu công khai phản hồi sinh viên
- **Nền tảng:** Bộ dữ liệu công khai (mục 4.3.2 thuyết minh)
- **Phạm vi:** Phản hồi sinh viên có nhãn cảm xúc
- **Cách lấy:** Tải bản parquet từ huggingface.co/datasets/uitnlp/vietnamese_students_feedback
- **Tần suất:** Một lần
- **Ghi chú pháp lý:** Kiểm tra điều kiện sử dụng của nhóm tác giả
- **Trạng thái:** Đã thu thập
- **Số bản ghi:** 16175 (train 11426 / validation 1583 / test 3166)
- **Khoảng thời gian dữ liệu:** 
- **Nơi lưu:** ST-04 — data/datasets/vsfc/ (phiên bản 5f9a8a1fe3)

### DS-05 Bình luận MXH giả lập — thay thế tạm khi chưa có dữ liệu thật
- **Nền tảng:** Sinh bằng mã (pipeline/simulate.py) (đề xuất)
- **Phạm vi:** 6 chủ đề (giá vàng, giá xăng, đội tuyển bóng đá, bão lũ miền Trung, điện thoại mới, học phí đại học), nhãn quan điểm 3 lớp + cảm xúc 7 nhãn
- **Cách lấy:** python -m pipeline simulate (seed 42); xóa khỏi CSDL: python -m pipeline simulate --purge
- **Tần suất:** Một lần (sinh lại được, cùng seed cho cùng dữ liệu)
- **Ghi chú pháp lý:** Dữ liệu tự sinh, không chứa người thật; SĐT/email trong câu là ngẫu nhiên
- **Trạng thái:** Đã thu thập
- **Số bản ghi:** tập có nhãn 5100 (train 3000 / validation 600 / test 1500) + luồng 1501 bình luận / 21 ngày trong raw_posts (platform='sim')
- **Khoảng thời gian dữ liệu:** 21 ngày gần nhất tính tới lúc sinh
- **Nơi lưu:** data/datasets/social/ + raw_posts (platform='sim')

DỮ LIỆU GIẢ: câu ghép từ mẫu viết tay. Chỉ dùng để kiểm chứng cơ chế (cả chuỗi chạy đúng, tiêu chí chọn mô hình, phát hiện xu hướng), không dùng làm số liệu độ chính xác của đề tài. Mẫu câu chia 2 kho không giao nhau (train/validation: kho A; test + luồng: kho B). Nhiễu cài sẵn: teencode (trong và ngoài từ điển), không dấu, emoji, kéo dài ký tự, viết hoa, @mention, SĐT/email, mỉa mai, 3% nhãn nhiễu; luồng có thêm spam, tiếng Anh, bài trùng và kiểu xu hướng cài sẵn cho từng chủ đề. Khi T-16 có nhãn thật: ghi đè data/datasets/social/ rồi chạy python -m pipeline assess --all.

## 4.2. Làm sạch dữ liệu
<!-- loại: CL -->

### CL-01 Loại bỏ trùng lặp
- **Thuật toán/thư viện:** Ràng buộc duy nhất (nền tảng, mã bình luận) khi ghi DB; trùng nội dung cùng tác giả (đã băm) đánh dấu is_duplicate ở bước clean
- **Tham số:** 
- **Áp dụng cho nguồn:** DS-01, DS-02, DS-03, DS-04 (cùng một hàm preprocessing/text.py:clean_text)
- **Số bản ghi trước:** 
- **Số bản ghi sau:** 
- **Trạng thái:** Hoàn thành

### CL-02 Chuẩn hóa Unicode, chữ hoa/thường
- **Thuật toán/thư viện:** unicodedata NFC; chữ thường; đổi dấu thanh kiểu cũ (hoà -> hòa, thuý -> thúy, giữ "quý")
- **Tham số:** 
- **Áp dụng cho nguồn:** DS-01, DS-02, DS-03, DS-04 (cùng một hàm preprocessing/text.py:clean_text)
- **Số bản ghi trước:** 
- **Số bản ghi sau:** 
- **Trạng thái:** Hoàn thành

### CL-03 Xử lý URL, hashtag, mention, emoji, ký tự đặc biệt
- **Thuật toán/thư viện:** Bỏ URL; che @tên; # -> từ; gộp ký tự/emoji lặp; giữ emoji cho Transformer, đổi emoji -> từ cảm xúc cho baseline
- **Tham số:** 
- **Áp dụng cho nguồn:** DS-01, DS-02, DS-03, DS-04 (cùng một hàm preprocessing/text.py:clean_text)
- **Số bản ghi trước:** 
- **Số bản ghi sau:** 
- **Trạng thái:** Hoàn thành

### CL-04 Xử lý teencode, viết tắt, tiếng lóng, sai chính tả, không dấu
- **Thuật toán/thư viện:** Từ điển teencode ~70 mục (ko -> không, đc -> được…), bỏ nguyên âm kéo dài (quáaa -> quá, nhéee -> nhé)
- **Tham số:** 
- **Áp dụng cho nguồn:** DS-01, DS-02, DS-03, DS-04 (cùng một hàm preprocessing/text.py:clean_text)
- **Số bản ghi trước:** 
- **Số bản ghi sau:** 
- **Trạng thái:** Hoàn thành

### CL-05 Tách từ (tokenization)
- **Thuật toán/thư viện:** ViSoBERT: sentencepiece của mô hình (không cần tách từ); baseline: TF-IDF từ 1-2 gram + ký tự 2-5 gram
- **Tham số:** 
- **Áp dụng cho nguồn:** DS-01, DS-02, DS-03, DS-04 (cùng một hàm preprocessing/text.py:clean_text)
- **Số bản ghi trước:** 
- **Số bản ghi sau:** 
- **Trạng thái:** Hoàn thành

### CL-06 Phát hiện ngôn ngữ
- **Thuật toán/thư viện:** Luật đơn giản: có chữ có dấu tiếng Việt hoặc ≥ 20% từ thông dụng không dấu -> vi; < 2 từ -> unk
- **Tham số:** 
- **Áp dụng cho nguồn:** DS-01, DS-02, DS-03, DS-04 (cùng một hàm preprocessing/text.py:clean_text)
- **Số bản ghi trước:** 
- **Số bản ghi sau:** 
- **Trạng thái:** Hoàn thành

**Nhật ký:**
- [Nam · 2026-11-18 23:31] [Bình luận] (Claude thực hiện trên máy của Nam) Sửa phát hiện ngôn ngữ cho tiếng Việt không dấu: thêm kiểm tra cấu trúc âm tiết (phụ âm đầu + vần + phụ âm cuối), ≥ 75% từ khớp và ≥ 3 từ. Trước đây ~60% bình luận không dấu bị gắn 'other' và bị loại khỏi phân tích (phát hiện qua experiments/e2e_eval trên DS-05). Kiểm lại trên test UIT-VSFC: chỉ 2 câu bị gắn 'other' và đều là câu tiếng Anh thật.

### CL-07 Lọc spam, bot, dữ liệu không phù hợp
- **Thuật toán/thư viện:** Luật: từ khóa quảng cáo kèm URL/SĐT, nhiều URL, hoặc không có chữ -> spam
- **Tham số:** 
- **Áp dụng cho nguồn:** DS-01, DS-02, DS-03, DS-04 (cùng một hàm preprocessing/text.py:clean_text)
- **Số bản ghi trước:** 
- **Số bản ghi sau:** 
- **Trạng thái:** Hoàn thành

### CL-08 Che thông tin cá nhân trong nội dung
- **Thuật toán/thư viện:** Biểu thức chính quy: email -> xxemail, SĐT (0/+84, 9-11 số, có dấu cách/chấm) -> xxsđt, @tên -> xxngườidùng
- **Tham số:** 
- **Áp dụng cho nguồn:** DS-01, DS-02, DS-03, DS-04 (cùng một hàm preprocessing/text.py:clean_text)
- **Số bản ghi trước:** 
- **Số bản ghi sau:** 
- **Trạng thái:** Hoàn thành

## 4.3. Lưu trữ
<!-- loại: ST -->

### ST-01 PostgreSQL — dữ liệu thô
- **Hệ lưu trữ:** PostgreSQL 16 (Docker, container sss_postgres)
- **Định dạng:** Bảng quan hệ
- **Schema:** raw_posts(id, platform, post_id, author_hash, content, posted_at, collected_at); duy nhất theo (platform, post_id)
- **Vị trí:** Docker volume pgdata trên máy chạy
- **Thời gian giữ:** Chưa có trong thuyết minh
- **Sao lưu:** Chưa có
- **Kiểm soát truy cập:** Tài khoản DB trong .env; mọi API cần đăng nhập JWT + vai trò (api/security_mw.py)
- **Ẩn danh:** author_hash = SHA-256(salt + định danh tác giả)
- **Trạng thái:** Đang làm

### ST-02 PostgreSQL — cấu hình thu thập
- **Hệ lưu trữ:** PostgreSQL 16
- **Định dạng:** Bảng quan hệ
- **Schema:** search_queries(id, platform, query, max_videos, published_within_days, enabled, created_at); tracked_videos(id, platform, video_id, label, enabled, created_at)
- **Vị trí:** Cùng CSDL với ST-01
- **Thời gian giữ:** Không giới hạn
- **Sao lưu:** Chưa có
- **Kiểm soát truy cập:** API cấu hình chưa có xác thực
- **Ẩn danh:** Không chứa dữ liệu cá nhân
- **Trạng thái:** Hoàn thành

### ST-03 PostgreSQL — kết quả phân tích cảm xúc
- **Hệ lưu trữ:** PostgreSQL 16
- **Định dạng:** Bảng quan hệ
- **Schema:** analysis_results(id, raw_post_id, task [sentiment|emotion], sentiment_label, sentiment_score, model_name, analyzed_at); duy nhất (raw_post_id, task, model_name)
- **Vị trí:** Cùng CSDL với ST-01
- **Thời gian giữ:** Chưa có trong thuyết minh
- **Sao lưu:** Chưa có
- **Kiểm soát truy cập:** API: viewer chỉ xem số liệu tổng hợp; analyst xem chi tiết (bản đã che PII); admin xem nội dung gốc
- **Ẩn danh:** Liên kết tới raw_posts, không chứa định danh gốc
- **Trạng thái:** Hoàn thành

Bảng đã tạo nhưng chưa có thành phần nào ghi vào.

### ST-04 Bộ dữ liệu huấn luyện (Train / Validation / Test)
- **Hệ lưu trữ:** File parquet + model artifact trên đĩa; chỉ số lưu bảng model_runs
- **Định dạng:** data/datasets/<bộ>/{train,validation,test}.parquet (text, label, clean_text) + meta.json; data/models/<mã lần chạy>/
- **Schema:** 
- **Vị trí:** data/ (git bỏ qua; tái tạo bằng python -m pipeline datasets / train)
- **Thời gian giữ:** Chưa có trong thuyết minh
- **Sao lưu:** 
- **Kiểm soát truy cập:** 
- **Ẩn danh:** Cần che PII trong nội dung (CL-08)
- **Trạng thái:** Hoàn thành

## 4.4. Model
<!-- loại: M -->

### M-01 TF-IDF + Logistic Regression
- **Loại:** Baseline cổ điển
- **Bài toán phù hợp:** BT-01, BT-03
- **Lý do chọn:** Mô hình cơ sở theo mục 6.5 và nội dung 6 của thuyết minh
- **Trạng thái:** Đã đánh giá

### M-02 TF-IDF + SVM
- **Loại:** Baseline cổ điển
- **Bài toán phù hợp:** BT-01, BT-03
- **Lý do chọn:** Mô hình cơ sở theo mục 6.5 và nội dung 6 của thuyết minh
- **Trạng thái:** Đã đánh giá

### M-03 Naive Bayes
- **Loại:** Baseline cổ điển
- **Bài toán phù hợp:** BT-01
- **Lý do chọn:** Nhóm 1 – mô hình truyền thống, mục 6.5
- **Trạng thái:** Đề xuất

### M-04 Random Forest
- **Loại:** Baseline cổ điển
- **Bài toán phù hợp:** BT-01
- **Lý do chọn:** Nhóm 1 – mô hình truyền thống, mục 6.5
- **Trạng thái:** Đề xuất

### M-05 CNN
- **Loại:** Deep learning
- **Bài toán phù hợp:** BT-01
- **Lý do chọn:** Nhóm 2 – Deep Learning, mục 6.5
- **Trạng thái:** Đề xuất

### M-06 LSTM / BiLSTM
- **Loại:** Deep learning
- **Bài toán phù hợp:** BT-01, BT-03
- **Lý do chọn:** Nhóm 2 – Deep Learning, mục 6.5 và nội dung 6
- **Trạng thái:** Đã đánh giá

### M-07 BERT
- **Loại:** Transformer
- **Bài toán phù hợp:** BT-01, BT-03
- **Lý do chọn:** Nhóm 3 – Transformer, mục 6.5 và nội dung 6
- **Trạng thái:** Đề xuất

### M-08 RoBERTa / XLM-R
- **Loại:** Transformer
- **Bài toán phù hợp:** BT-01, BT-03
- **Lý do chọn:** Nhóm 3 – Transformer (mục 6.5); XLM-R đa ngôn ngữ được trích dẫn [3]
- **Trạng thái:** Đề xuất

### M-09 PhoBERT
- **Loại:** Transformer
- **Bài toán phù hợp:** BT-01, BT-03
- **Lý do chọn:** Mô hình tiền huấn luyện cho tiếng Việt, nêu trong CH1, MT3 và nội dung 6
- **Trạng thái:** Đề xuất

### M-10 ViSoBERT
- **Loại:** Transformer
- **Bài toán phù hợp:** BT-01, BT-03
- **Lý do chọn:** Chuyên văn bản MXH tiếng Việt, nêu trong CH1 và MT3
- **Trạng thái:** Được chọn

### M-11 LLM zero-shot / few-shot
- **Loại:** LLM
- **Bài toán phù hợp:** BT-01, BT-02, BT-03
- **Lý do chọn:** Nêu trong CH1 và MT3; đã thử Qwen2.5-1.5B-Instruct chạy cục bộ (Apache-2.0)
- **Trạng thái:** Đã đánh giá

**Nhật ký:**
- [Nam · 2026-11-01 20:10] [Bình luận] (Claude thực hiện trên máy của Nam) Qwen2.5-1.5B tốt nhất: quan điểm F1 0.7478, cảm xúc F1 0.2988 (mẫu cân bằng) - thua mô hình fine-tune

### M-12 LDA
- **Loại:** Baseline cổ điển
- **Bài toán phù hợp:** BT-02
- **Lý do chọn:** Mô hình chủ đề truyền thống, nội dung 7 thuyết minh
- **Trạng thái:** Đã đánh giá

**Nhật ký:**
- [Nam · 2026-11-01 20:10] [Bình luận] (Claude thực hiện trên máy của Nam) Gom chủ đề UIT-VSFC (k=4): NMI 0.1159, ARI 0.0806

### M-13 K-means / Embedding-based Clustering
- **Loại:** Baseline cổ điển
- **Bài toán phù hợp:** BT-02
- **Lý do chọn:** Gom cụm chủ đề, nội dung 7 thuyết minh
- **Trạng thái:** Đã đánh giá

**Nhật ký:**
- [Nam · 2026-11-01 20:10] [Bình luận] (Claude thực hiện trên máy của Nam) Gom chủ đề UIT-VSFC (k=4): NMI 0.1378, ARI 0.0941

### M-14 BERTopic
- **Loại:** Transformer
- **Bài toán phù hợp:** BT-02, BT-04
- **Lý do chọn:** Nêu trong MT4 và mục 4.3.1; hợp văn bản ngắn, nhiễu
- **Trạng thái:** Đề xuất

### M-15 BERTrend
- **Loại:** Transformer
- **Bài toán phù hợp:** BT-02, BT-04
- **Lý do chọn:** Nêu trong MT4 và mục 4.3.1; phát hiện chủ đề đang nổi
- **Trạng thái:** Đề xuất

### M-16 PhoBERT-base-v2
- **Loại:** Transformer
- **Bài toán phù hợp:** BT-01, BT-03
- **Lý do chọn:** Bản PhoBERT huấn luyện trên nhiều dữ liệu hơn; đầu vào tách từ bằng underthesea. Giấy phép AGPL-3.0 (lưu ý nếu phân phối phần mềm)
- **Trạng thái:** Được chọn

### M-17 Phát hiện bùng nổ trên chuỗi thời gian (z-score, burst detection)
- **Loại:** Baseline cổ điển
- **Bài toán phù hợp:** BT-02, BT-04
- **Lý do chọn:** MT4 nêu "phân tích chuỗi thời gian"; mốc so sánh đơn giản cho phát hiện chủ đề tăng đột biến (đề xuất)
- **Trạng thái:** Đề xuất

### M-18 Mô hình embedding câu tiếng Việt
- **Loại:** Transformer
- **Bài toán phù hợp:** BT-02
- **Lý do chọn:** Thành phần dùng chung cho BERTopic và K-means trên embedding; tên mô hình cụ thể chưa chọn (đề xuất)
- **Trạng thái:** Đã đánh giá

**Nhật ký:**
- [Nam · 2026-11-01 20:10] [Bình luận] (Claude thực hiện trên máy của Nam) Gom chủ đề UIT-VSFC (k=4): NMI 0.1378, ARI 0.0941

### M-19 ViSoBERT / PhoBERT huấn luyện với differential privacy (DP-SGD)
- **Loại:** Transformer
- **Bài toán phù hợp:** BT-01, BT-03
- **Lý do chọn:** Trả lời CH4 và MT5: đo đánh đổi giữa mức bảo vệ quyền riêng tư (ε) và F1-macro (QD-06)
- **Trạng thái:** Đã đánh giá

**Nhật ký:**
- [Nam · 2026-11-01 20:10] [Bình luận] (Claude thực hiện trên máy của Nam) Phiên bản DP cho lớp phân loại trên đặc trưng ViSoBERT đóng băng: quan điểm F1 0.7522 (không DP) -> 0.6637 (ε=8) -> 0.6058 (ε=1)

### M-20 Học liên kết mô phỏng (federated learning)
- **Loại:** Học liên kết (FedAvg) trên lớp phân loại, đặc trưng Transformer đóng băng
- **Bài toán phù hợp:** BT-01, BT-03
- **Lý do chọn:** Nêu trong MT5; chỉ mô phỏng nhiều bên trên một máy, tùy chọn (QD-06)
- **Trạng thái:** Đã đánh giá

**Nhật ký:**
- [Nam · 2026-11-01 22:36] [Kết quả] (Claude thực hiện trên máy của Nam) Quan điểm (VSFC): tập trung 0.7743; FedAvg IID 0.7522; FedAvg lệch nhãn α=0.1 0.6652 (mỗi bên tự học chỉ 0.3194). Cảm xúc (VSMEC): tập trung 0.6182; FedAvg IID 0.5969; FedAvg lệch nhãn α=0.1 0.445 (mỗi bên tự học chỉ 0.1831)

### M-21 TF-IDF + NMF (gom chủ đề) và luật phân loại xu hướng
- **Loại:** Baseline cổ điển
- **Bài toán phù hợp:** BT-02, BT-04
- **Lý do chọn:** Chạy được ngay trên Python 3.14 (BERTopic cần umap/hdbscan chưa có bản), dễ giải thích; xu hướng: 3 ngày gần nhất so với tối đa 7 ngày trước (QD-08)
- **Trạng thái:** Được chọn

**Nhật ký:**
- [Nam · 2026-11-01 20:10] [Đề xuất điều chỉnh] (Claude thực hiện trên máy của Nam) So sánh trên UIT-VSFC: NMF kém nhất (NMI 0.0827); K-means trên embedding ViSoBERT tốt nhất (NMI 0.1378) - nên thay khi có dữ liệu thật

### M-22 Kết hợp mô hình (ensemble) — trung bình xác suất 2-3 họ mô hình
- **Loại:** Kết hợp (đề xuất)
- **Bài toán phù hợp:** BT-01, BT-03
- **Lý do chọn:** Các họ mô hình sai ở chỗ khác nhau (TF-IDF: từ khóa/ký tự; ViSoBERT: âm tiết MXH; PhoBERT: từ đã tách), trung bình xác suất thường ổn định hơn trên câu nhiễu. Thành viên chọn trên validation UIT + MXH (không dùng test), mỗi họ 1 lần tốt nhất, trọng số bằng nhau (models/sentiment/ensemble.py, python -m pipeline ensemble --task ...). Chấm f1_social + cổng kiểm định như mọi mô hình; chỉ được chọn nếu thắng theo QD-12.
- **Trạng thái:** Đang thử

**Nhật ký:**
- [Nam · 2026-11-23 20:02] [Kết quả] (Claude thực hiện trên máy của Nam) R-21 (quan điểm: PhoBERT + TF-IDF SVM + BiLSTM) F1 MXH 0.880, thua ViSoBERT đơn 0.907; R-22 (cảm xúc: TF-IDF LR + PhoBERT) F1 MXH 0.858, ngang ViSoBERT đơn 0.857 và đang được chọn. Hạn chế: validation MXH dùng kho mẫu đã thấy khi huấn luyện nên chọn thành viên bị lệch về TF-IDF (đề xuất) tách thêm một tập validation MXH riêng.

## 4.5. Lần huấn luyện
<!-- loại: R -->

Mỗi lần huấn luyện là một khối R-xx; webapp (mục Mô hình) xem thêm ma trận nhầm lẫn và lịch sử từng epoch.

### R-01 TF-IDF + Logistic Regression — quan điểm 3 lớp (UIT-VSFC)
- **Model:** M-01 TF-IDF + Logistic Regression
- **Dữ liệu:** DS-04 — train 13009, test 3166
- **Phiên bản dữ liệu:** vsfc 5f9a8a1fe3
- **Tham số:** C=2, val_f1_macro=0.7786, features=word 1-2gram + char_wb 2-5gram TF-IDF, emoji->từ, class_weight=balanced
- **Accuracy:** 0.8895
- **F1-macro:** 0.7632
- **Precision:** 0.7518
- **Recall:** 0.7789
- **Theo lớp:** Tiêu cực F1 91.1%; Trung tính F1 45.6%; Tích cực F1 92.2%
- **Ngày chạy:** 2026-11-01
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/sentiment-tfidf-lr-v1-20261101-1425/run.json (máy của Nam, không commit)
- **Nhận xét:**
- **Trạng thái:** Hoàn thành

### R-02 TF-IDF + Linear SVM — quan điểm 3 lớp (UIT-VSFC)
- **Model:** M-02 TF-IDF + SVM
- **Dữ liệu:** DS-04 — train 13009, test 3166
- **Phiên bản dữ liệu:** vsfc 5f9a8a1fe3
- **Tham số:** C=0.25, val_f1_macro=0.786, features=word 1-2gram + char_wb 2-5gram TF-IDF, emoji->từ, class_weight=balanced
- **Accuracy:** 0.8992
- **F1-macro:** 0.7624
- **Precision:** 0.7830
- **Recall:** 0.7490
- **Theo lớp:** Tiêu cực F1 91.8%; Trung tính F1 44.5%; Tích cực F1 92.5%
- **Ngày chạy:** 2026-11-01
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/sentiment-tfidf-svm-v1-20261101-1425/run.json (máy của Nam, không commit)
- **Nhận xét:**
- **Trạng thái:** Hoàn thành

### R-03 TF-IDF + Logistic Regression — cảm xúc 7 nhãn (UIT-VSMEC)
- **Model:** M-01 TF-IDF + Logistic Regression
- **Dữ liệu:** DS-03 — train 6234, test 693
- **Phiên bản dữ liệu:** vsmec 98348f6bfc
- **Tham số:** C=1, val_f1_macro=0.5613, features=word 1-2gram + char_wb 2-5gram TF-IDF, emoji->từ, class_weight=balanced
- **Accuracy:** 0.6089
- **F1-macro:** 0.5954
- **Precision:** 0.5821
- **Recall:** 0.6167
- **Theo lớp:** Buồn bã F1 71.0%; Ghê tởm F1 55.3%; Khác F1 53.7%; Ngạc nhiên F1 55.7%; Sợ hãi F1 69.3%; Tức giận F1 44.9%; Vui vẻ F1 66.9%
- **Ngày chạy:** 2026-11-01
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/emotion-tfidf-lr-v1-20261101-1425/run.json (máy của Nam, không commit)
- **Nhận xét:**
- **Trạng thái:** Hoàn thành

### R-04 TF-IDF + Linear SVM — cảm xúc 7 nhãn (UIT-VSMEC)
- **Model:** M-02 TF-IDF + SVM
- **Dữ liệu:** DS-03 — train 6234, test 693
- **Phiên bản dữ liệu:** vsmec 98348f6bfc
- **Tham số:** C=0.25, val_f1_macro=0.5664, features=word 1-2gram + char_wb 2-5gram TF-IDF, emoji->từ, class_weight=balanced
- **Accuracy:** 0.6147
- **F1-macro:** 0.5880
- **Precision:** 0.5849
- **Recall:** 0.5956
- **Theo lớp:** Buồn bã F1 70.2%; Ghê tởm F1 55.9%; Khác F1 54.7%; Ngạc nhiên F1 52.2%; Sợ hãi F1 66.7%; Tức giận F1 42.7%; Vui vẻ F1 69.3%
- **Ngày chạy:** 2026-11-01
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/emotion-tfidf-svm-v1-20261101-1426/run.json (máy của Nam, không commit)
- **Nhận xét:**
- **Trạng thái:** Hoàn thành

### R-05 ViSoBERT (uitnlp/visobert) — quan điểm 3 lớp (UIT-VSFC)
- **Model:** M-10 ViSoBERT
- **Dữ liệu:** DS-04 — train 11426, test 3166
- **Phiên bản dữ liệu:** vsfc 5f9a8a1fe3
- **Tham số:** base_model=uitnlp/visobert, tokenizer=sentencepiece (XLM-R ids), unk_ratio=0, epochs=4, best_epoch=3, batch_size=16, max_len=128, lr=0.00002, warmup=10% linear, seed=42, device=cuda, gpu=NVIDIA GeForce GTX 1050 Ti
- **Accuracy:** 0.9305
- **F1-macro:** 0.8089
- **Precision:** 0.8495
- **Recall:** 0.7848
- **Theo lớp:** Tiêu cực F1 94.9%; Trung tính F1 52.9%; Tích cực F1 94.9%
- **Ngày chạy:** 2026-11-01
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/sentiment-visobert-v1-20261101-1428/run.json (máy của Nam, không commit)
- **Nhận xét:** Từng được chọn; đã thay bằng PhoBERT-base-v2 (vinai/phobert-base-v2) (F1-macro 0.8314 > 0.8089)
- **Trạng thái:** Hoàn thành

### R-06 ViSoBERT (uitnlp/visobert) — cảm xúc 7 nhãn (UIT-VSMEC)
- **Model:** M-10 ViSoBERT
- **Dữ liệu:** DS-03 — train 5548, test 693
- **Phiên bản dữ liệu:** vsmec 98348f6bfc
- **Tham số:** base_model=uitnlp/visobert, tokenizer=sentencepiece (XLM-R ids), unk_ratio=0.0007, epochs=4, best_epoch=3, batch_size=16, max_len=128, lr=0.00002, warmup=10% linear, seed=42, device=cuda, gpu=NVIDIA GeForce GTX 1050 Ti
- **Accuracy:** 0.7013
- **F1-macro:** 0.6650
- **Precision:** 0.6795
- **Recall:** 0.6545
- **Theo lớp:** Buồn bã F1 76.1%; Ghê tởm F1 69.4%; Khác F1 61.5%; Ngạc nhiên F1 58.0%; Sợ hãi F1 71.9%; Tức giận F1 49.3%; Vui vẻ F1 79.3%
- **Ngày chạy:** 2026-11-01
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/emotion-visobert-v1-20261101-1446/run.json (máy của Nam, không commit)
- **Nhận xét:** Đang được chọn cho BT-03 (F1-macro cao nhất)
- **Trạng thái:** Hoàn thành

### R-07 BiLSTM — cảm xúc 7 nhãn (UIT-VSMEC)
- **Model:** M-06 LSTM / BiLSTM
- **Dữ liệu:** DS-03 — train 5548, test 693
- **Phiên bản dữ liệu:** vsmec 98348f6bfc
- **Tham số:** emb=200, hidden=128, dropout=0.3, max_len=128, vocab_size=2735, epochs=10, best_epoch=8, batch_size=64, lr=0.001, class_weight=nghịch tần suất, embedding=học từ đầu, seed=42, device=cuda
- **Accuracy:** 0.5224
- **F1-macro:** 0.5026
- **Precision:** 0.4953
- **Recall:** 0.5349
- **Theo lớp:** Buồn bã F1 63.5%; Ghê tởm F1 41.5%; Khác F1 44.1%; Ngạc nhiên F1 41.3%; Sợ hãi F1 59.8%; Tức giận F1 37.1%; Vui vẻ F1 64.5%
- **Ngày chạy:** 2026-11-01
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/emotion-bilstm-v1-20261101-1506/run.json (máy của Nam, không commit)
- **Nhận xét:**
- **Trạng thái:** Hoàn thành

### R-08 BiLSTM — quan điểm 3 lớp (UIT-VSFC)
- **Model:** M-06 LSTM / BiLSTM
- **Dữ liệu:** DS-04 — train 11426, test 3166
- **Phiên bản dữ liệu:** vsfc 5f9a8a1fe3
- **Tham số:** emb=200, hidden=128, dropout=0.3, max_len=128, vocab_size=1528, epochs=10, best_epoch=7, batch_size=64, lr=0.001, class_weight=nghịch tần suất, embedding=học từ đầu, seed=42, device=cuda
- **Accuracy:** 0.8778
- **F1-macro:** 0.7566
- **Precision:** 0.7378
- **Recall:** 0.7985
- **Theo lớp:** Tiêu cực F1 89.8%; Trung tính F1 44.9%; Tích cực F1 92.2%
- **Ngày chạy:** 2026-11-01
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/sentiment-bilstm-v1-20261101-1507/run.json (máy của Nam, không commit)
- **Nhận xét:**
- **Trạng thái:** Hoàn thành

### R-09 PhoBERT-base-v2 (vinai/phobert-base-v2) — quan điểm 3 lớp (UIT-VSFC)
- **Model:** M-16 PhoBERT-base-v2
- **Dữ liệu:** DS-04 — train 11426, test 3166
- **Phiên bản dữ liệu:** vsfc 5f9a8a1fe3
- **Tham số:** base_model=vinai/phobert-base-v2, tokenizer=BPE của mô hình, đầu vào tách từ bằng underthesea, unk_ratio=0.0004, epochs=4, best_epoch=2, batch_size=16, max_len=128, lr=0.00002, warmup=10% linear, seed=42, device=cuda, gpu=NVIDIA GeForce GTX 1050 Ti
- **Accuracy:** 0.9384
- **F1-macro:** 0.8314
- **Precision:** 0.8759
- **Recall:** 0.8041
- **Theo lớp:** Tiêu cực F1 95.5%; Trung tính F1 58.5%; Tích cực F1 95.4%
- **Ngày chạy:** 2026-11-01
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/sentiment-phobert-v1-20261101-1508/run.json (máy của Nam, không commit)
- **Nhận xét:** Đang được chọn cho BT-01 (F1-macro cao nhất)
- **Trạng thái:** Hoàn thành

### R-10 PhoBERT-base-v2 (vinai/phobert-base-v2) — cảm xúc 7 nhãn (UIT-VSMEC)
- **Model:** M-16 PhoBERT-base-v2
- **Dữ liệu:** DS-03 — train 5548, test 693
- **Phiên bản dữ liệu:** vsmec 98348f6bfc
- **Tham số:** base_model=vinai/phobert-base-v2, tokenizer=BPE của mô hình, đầu vào tách từ bằng underthesea, unk_ratio=0.0189, epochs=4, best_epoch=3, batch_size=16, max_len=128, lr=0.00002, warmup=10% linear, seed=42, device=cuda, gpu=NVIDIA GeForce GTX 1050 Ti
- **Accuracy:** 0.6522
- **F1-macro:** 0.5896
- **Precision:** 0.6439
- **Recall:** 0.5722
- **Theo lớp:** Buồn bã F1 69.7%; Ghê tởm F1 69.2%; Khác F1 59.8%; Ngạc nhiên F1 38.5%; Sợ hãi F1 59.8%; Tức giận F1 44.4%; Vui vẻ F1 71.4%
- **Ngày chạy:** 2026-11-01
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/emotion-phobert-v1-20261101-1529/run.json (máy của Nam, không commit)
- **Nhận xét:**
- **Trạng thái:** Hoàn thành

### R-11 TF-IDF + Logistic Regression — quan điểm 3 lớp (UIT-VSFC + MXH giả lập)
- **Model:** M-01 TF-IDF + Logistic Regression
- **Dữ liệu:** DS-04 + DS-05 — train 16609, test 3166 (test UIT)
- **Phiên bản dữ liệu:** 5f9a8a1fe3+d54531765e
- **Tham số:** phiên bản sentiment-tfidf-lr-v2-20261118-2304; C=2.0, val_f1_macro=0.9009, features=word 1-2gram + char_wb 2-5gram TF-IDF, emoji->từ, class_weight=balanced
- **Accuracy:** 0.8923
- **F1-macro:** 0.7550
- **Precision:** 0.7562
- **Recall:** 0.7542
- **Theo lớp:** Tiêu cực F1 91.1%; Trung tính F1 43.0%; Tích cực F1 92.4%
- **Ngày chạy:** 2026-11-18
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/sentiment-tfidf-lr-v2-20261118-2304/run.json (máy của Nam, không commit)
- **Nhận xét:** F1-macro trên tập MXH chung (test giả lập, kho mẫu B) 0.7908; cổng kiểm định ĐẠT; số liệu trên MXH là dữ liệu GIẢ LẬP, chỉ để so sánh tương đối.
- **Trạng thái:** Hoàn thành

### R-12 TF-IDF + Linear SVM — quan điểm 3 lớp (UIT-VSFC + MXH giả lập)
- **Model:** M-02 TF-IDF + SVM
- **Dữ liệu:** DS-04 + DS-05 — train 16609, test 3166 (test UIT)
- **Phiên bản dữ liệu:** 5f9a8a1fe3+d54531765e
- **Tham số:** phiên bản sentiment-tfidf-svm-v2-20261118-2306; C=0.5, val_f1_macro=0.9159, features=word 1-2gram + char_wb 2-5gram TF-IDF, emoji->từ, class_weight=balanced
- **Accuracy:** 0.9040
- **F1-macro:** 0.7662
- **Precision:** 0.7999
- **Recall:** 0.7468
- **Theo lớp:** Tiêu cực F1 92.2%; Trung tính F1 44.9%; Tích cực F1 92.7%
- **Ngày chạy:** 2026-11-18
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/sentiment-tfidf-svm-v2-20261118-2306/run.json (máy của Nam, không commit)
- **Nhận xét:** F1-macro trên tập MXH chung (test giả lập, kho mẫu B) 0.7617; cổng kiểm định ĐẠT; số liệu trên MXH là dữ liệu GIẢ LẬP, chỉ để so sánh tương đối.
- **Trạng thái:** Hoàn thành

### R-13 TF-IDF + Logistic Regression — cảm xúc 7 nhãn (UIT-VSMEC + MXH giả lập)
- **Model:** M-01 TF-IDF + Logistic Regression
- **Dữ liệu:** DS-03 + DS-05 — train 9834, test 693 (test UIT)
- **Phiên bản dữ liệu:** 98348f6bfc+d54531765e
- **Tham số:** phiên bản emotion-tfidf-lr-v2-20261118-2306; C=4.0, val_f1_macro=0.7827, features=word 1-2gram + char_wb 2-5gram TF-IDF, emoji->từ, class_weight=balanced
- **Accuracy:** 0.6032
- **F1-macro:** 0.5831
- **Precision:** 0.5991
- **Recall:** 0.5739
- **Theo lớp:** Buồn bã F1 67.6%; Ghê tởm F1 54.2%; Khác F1 52.9%; Ngạc nhiên F1 47.6%; Sợ hãi F1 71.0%; Tức giận F1 46.8%; Vui vẻ F1 68.1%
- **Ngày chạy:** 2026-11-18
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/emotion-tfidf-lr-v2-20261118-2306/run.json (máy của Nam, không commit)
- **Nhận xét:** F1-macro trên tập MXH chung (test giả lập, kho mẫu B) 0.7802; cổng kiểm định ĐẠT; số liệu trên MXH là dữ liệu GIẢ LẬP, chỉ để so sánh tương đối.
- **Trạng thái:** Hoàn thành

### R-14 TF-IDF + Linear SVM — cảm xúc 7 nhãn (UIT-VSMEC + MXH giả lập)
- **Model:** M-02 TF-IDF + SVM
- **Dữ liệu:** DS-03 + DS-05 — train 9834, test 693 (test UIT)
- **Phiên bản dữ liệu:** 98348f6bfc+d54531765e
- **Tham số:** phiên bản emotion-tfidf-svm-v2-20261118-2307; C=0.25, val_f1_macro=0.7885, features=word 1-2gram + char_wb 2-5gram TF-IDF, emoji->từ, class_weight=balanced
- **Accuracy:** 0.6104
- **F1-macro:** 0.5836
- **Precision:** 0.5927
- **Recall:** 0.5826
- **Theo lớp:** Buồn bã F1 68.5%; Ghê tởm F1 56.2%; Khác F1 52.9%; Ngạc nhiên F1 47.6%; Sợ hãi F1 70.0%; Tức giận F1 44.4%; Vui vẻ F1 68.9%
- **Ngày chạy:** 2026-11-18
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/emotion-tfidf-svm-v2-20261118-2307/run.json (máy của Nam, không commit)
- **Nhận xét:** F1-macro trên tập MXH chung (test giả lập, kho mẫu B) 0.8075; cổng kiểm định ĐẠT; số liệu trên MXH là dữ liệu GIẢ LẬP, chỉ để so sánh tương đối.
- **Trạng thái:** Hoàn thành

### R-15 BiLSTM — quan điểm 3 lớp (UIT-VSFC + MXH giả lập)
- **Model:** M-06 LSTM / BiLSTM
- **Dữ liệu:** DS-04 + DS-05 — train 14426, test 3166 (test UIT)
- **Phiên bản dữ liệu:** 5f9a8a1fe3+d54531765e
- **Tham số:** phiên bản sentiment-bilstm-v2-20261118-2307; emb=200, hidden=128, dropout=0.3, max_len=128, vocab_size=1782, epochs=10, best_epoch=7, batch_size=64, lr=0.001, class_weight=nghịch tần suất, embedding=học từ đầu, seed=42, device=cuda
- **Accuracy:** 0.8860
- **F1-macro:** 0.7576
- **Precision:** 0.7475
- **Recall:** 0.7711
- **Theo lớp:** Tiêu cực F1 91.1%; Trung tính F1 44.6%; Tích cực F1 91.6%
- **Ngày chạy:** 2026-11-18
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/sentiment-bilstm-v2-20261118-2307/run.json (máy của Nam, không commit)
- **Nhận xét:** F1-macro trên tập MXH chung (test giả lập, kho mẫu B) 0.6791; cổng kiểm định ĐẠT; số liệu trên MXH là dữ liệu GIẢ LẬP, chỉ để so sánh tương đối.
- **Trạng thái:** Hoàn thành

### R-16 BiLSTM — cảm xúc 7 nhãn (UIT-VSMEC + MXH giả lập)
- **Model:** M-06 LSTM / BiLSTM
- **Dữ liệu:** DS-03 + DS-05 — train 8548, test 693 (test UIT)
- **Phiên bản dữ liệu:** 98348f6bfc+d54531765e
- **Tham số:** phiên bản emotion-bilstm-v2-20261118-2308; emb=200, hidden=128, dropout=0.3, max_len=128, vocab_size=2887, epochs=10, best_epoch=10, batch_size=64, lr=0.001, class_weight=nghịch tần suất, embedding=học từ đầu, seed=42, device=cuda
- **Accuracy:** 0.5584
- **F1-macro:** 0.5215
- **Precision:** 0.5345
- **Recall:** 0.5209
- **Theo lớp:** Buồn bã F1 59.4%; Ghê tởm F1 52.8%; Khác F1 46.2%; Ngạc nhiên F1 43.8%; Sợ hãi F1 63.8%; Tức giận F1 33.8%; Vui vẻ F1 65.2%
- **Ngày chạy:** 2026-11-18
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/emotion-bilstm-v2-20261118-2308/run.json (máy của Nam, không commit)
- **Nhận xét:** F1-macro trên tập MXH chung (test giả lập, kho mẫu B) 0.7337; cổng kiểm định ĐẠT; số liệu trên MXH là dữ liệu GIẢ LẬP, chỉ để so sánh tương đối.
- **Trạng thái:** Hoàn thành

### R-17 ViSoBERT (uitnlp/visobert) — quan điểm 3 lớp (UIT-VSFC + MXH giả lập)
- **Model:** M-10 ViSoBERT
- **Dữ liệu:** DS-04 + DS-05 — train 14426, test 3166 (test UIT)
- **Phiên bản dữ liệu:** 5f9a8a1fe3+d54531765e
- **Tham số:** phiên bản sentiment-visobert-v2-20261118-2308; base_model=uitnlp/visobert, tokenizer=sentencepiece (XLM-R ids), unk_ratio=0.0, epochs=4, best_epoch=4, batch_size=16, max_len=128, lr=2e-05, warmup=10% linear, seed=42, device=cuda, gpu=NVIDIA GeForce GTX 1050 Ti
- **Accuracy:** 0.9340
- **F1-macro:** 0.8179
- **Precision:** 0.8559
- **Recall:** 0.7942
- **Theo lớp:** Tiêu cực F1 95.3%; Trung tính F1 55.0%; Tích cực F1 95.0%
- **Ngày chạy:** 2026-11-18
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/sentiment-visobert-v2-20261118-2308/run.json (máy của Nam, không commit)
- **Nhận xét:** F1-macro trên tập MXH chung (test giả lập, kho mẫu B) 0.9066; cổng kiểm định ĐẠT; ĐANG ĐƯỢC CHỌN (tự động theo QD-12); số liệu trên MXH là dữ liệu GIẢ LẬP, chỉ để so sánh tương đối.
- **Trạng thái:** Hoàn thành

### R-18 ViSoBERT (uitnlp/visobert) — cảm xúc 7 nhãn (UIT-VSMEC + MXH giả lập)
- **Model:** M-10 ViSoBERT
- **Dữ liệu:** DS-03 + DS-05 — train 8548, test 693 (test UIT)
- **Phiên bản dữ liệu:** 98348f6bfc+d54531765e
- **Tham số:** phiên bản emotion-visobert-v2-20261118-2331; base_model=uitnlp/visobert, tokenizer=sentencepiece (XLM-R ids), unk_ratio=0.0007, epochs=4, best_epoch=4, batch_size=16, max_len=128, lr=2e-05, warmup=10% linear, seed=42, device=cuda, gpu=NVIDIA GeForce GTX 1050 Ti
- **Accuracy:** 0.6840
- **F1-macro:** 0.6544
- **Precision:** 0.6605
- **Recall:** 0.6497
- **Theo lớp:** Buồn bã F1 77.2%; Ghê tởm F1 64.5%; Khác F1 58.1%; Ngạc nhiên F1 58.3%; Sợ hãi F1 75.6%; Tức giận F1 46.8%; Vui vẻ F1 77.6%
- **Ngày chạy:** 2026-11-18
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/emotion-visobert-v2-20261118-2331/run.json (máy của Nam, không commit)
- **Nhận xét:** F1-macro trên tập MXH chung (test giả lập, kho mẫu B) 0.8568; cổng kiểm định ĐẠT; số liệu trên MXH là dữ liệu GIẢ LẬP, chỉ để so sánh tương đối.
- **Trạng thái:** Hoàn thành

### R-19 PhoBERT-base-v2 (vinai/phobert-base-v2) — quan điểm 3 lớp (UIT-VSFC + MXH giả lập)
- **Model:** M-16 PhoBERT-base-v2
- **Dữ liệu:** DS-04 + DS-05 — train 14426, test 3166 (test UIT)
- **Phiên bản dữ liệu:** 5f9a8a1fe3+d54531765e
- **Tham số:** phiên bản sentiment-phobert-v2-20261123-1907; base_model=vinai/phobert-base-v2, tokenizer=BPE của mô hình, đầu vào tách từ bằng underthesea, unk_ratio=0.0004, epochs=4, best_epoch=4, batch_size=16, max_len=128, lr=2e-05, warmup=10% linear, seed=42, device=cuda, gpu=NVIDIA GeForce GTX 1050 Ti
- **Accuracy:** 0.9419
- **F1-macro:** 0.8352
- **Precision:** 0.8881
- **Recall:** 0.8049
- **Theo lớp:** Tiêu cực F1 95.8%; Trung tính F1 59.0%; Tích cực F1 95.7%
- **Ngày chạy:** 2026-11-23
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/sentiment-phobert-v2-20261123-1907/run.json (máy của Nam, không commit)
- **Nhận xét:** F1-macro trên tập MXH chung (test giả lập, kho mẫu B) 0.8890; cổng kiểm định ĐẠT; số liệu trên MXH là dữ liệu GIẢ LẬP, chỉ để so sánh tương đối.
- **Trạng thái:** Hoàn thành

### R-20 PhoBERT-base-v2 (vinai/phobert-base-v2) — cảm xúc 7 nhãn (UIT-VSMEC + MXH giả lập)
- **Model:** M-16 PhoBERT-base-v2
- **Dữ liệu:** DS-03 + DS-05 — train 8548, test 693 (test UIT)
- **Phiên bản dữ liệu:** 98348f6bfc+d54531765e
- **Tham số:** phiên bản emotion-phobert-v2-20261123-1930; base_model=vinai/phobert-base-v2, tokenizer=BPE của mô hình, đầu vào tách từ bằng underthesea, unk_ratio=0.0189, epochs=4, best_epoch=4, batch_size=16, max_len=128, lr=2e-05, warmup=10% linear, seed=42, device=cuda, gpu=NVIDIA GeForce GTX 1050 Ti
- **Accuracy:** 0.6522
- **F1-macro:** 0.6383
- **Precision:** 0.6397
- **Recall:** 0.6395
- **Theo lớp:** Buồn bã F1 69.6%; Ghê tởm F1 61.4%; Khác F1 57.9%; Ngạc nhiên F1 60.9%; Sợ hãi F1 70.2%; Tức giận F1 55.4%; Vui vẻ F1 71.4%
- **Ngày chạy:** 2026-11-23
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/emotion-phobert-v2-20261123-1930/run.json (máy của Nam, không commit)
- **Nhận xét:** F1-macro trên tập MXH chung (test giả lập, kho mẫu B) 0.8269; cổng kiểm định ĐẠT; số liệu trên MXH là dữ liệu GIẢ LẬP, chỉ để so sánh tương đối.
- **Trạng thái:** Hoàn thành

### R-21 Kết hợp: PhoBERT-base-v2 + TF-IDF + Linear SVM + BiLSTM — quan điểm 3 lớp (UIT-VSFC + MXH giả lập)
- **Model:** M-22 Kết hợp mô hình (ensemble)
- **Dữ liệu:** DS-04 + DS-05 — train không huấn luyện thêm (kết hợp mô hình đã có), test 3166 (test UIT)
- **Phiên bản dữ liệu:** 5f9a8a1fe3+d54531765e
- **Tham số:** phiên bản sentiment-ensemble-v1-20261123-1946; members=sentiment-phobert-v2-20261123-1907+sentiment-tfidf-svm-v2-20261118-2306+sentiment-bilstm-v2-20261118-2307, weights=bằng nhau, val_score=0.9506, combos_tried=10
- **Accuracy:** 0.9296
- **F1-macro:** 0.8075
- **Precision:** 0.8566
- **Recall:** 0.7805
- **Theo lớp:** Tiêu cực F1 94.6%; Trung tính F1 52.8%; Tích cực F1 94.9%
- **Ngày chạy:** 2026-11-23
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/sentiment-ensemble-v1-20261123-1946/run.json (máy của Nam, không commit)
- **Nhận xét:** F1-macro trên tập MXH chung (test giả lập, kho mẫu B) 0.8804; cổng kiểm định ĐẠT; thành viên chọn trên validation UIT + MXH (điểm 0.9506); mô hình đơn có điểm validation cao nhất sentiment-tfidf-svm-v2-20261118-2306 0.9823 - validation MXH dùng kho mẫu A đã thấy khi huấn luyện nên điểm của TF-IDF quá lạc quan; số liệu trên MXH là dữ liệu GIẢ LẬP, chỉ để so sánh tương đối.
- **Trạng thái:** Hoàn thành

### R-22 Kết hợp: TF-IDF + Logistic Regression + PhoBERT-base-v2 — cảm xúc 7 nhãn (UIT-VSMEC + MXH giả lập)
- **Model:** M-22 Kết hợp mô hình (ensemble)
- **Dữ liệu:** DS-03 + DS-05 — train không huấn luyện thêm (kết hợp mô hình đã có), test 693 (test UIT)
- **Phiên bản dữ liệu:** 98348f6bfc+d54531765e
- **Tham số:** phiên bản emotion-ensemble-v1-20261123-1947; members=emotion-tfidf-lr-v2-20261118-2306+emotion-phobert-v2-20261123-1930, weights=bằng nhau, val_score=0.8642, combos_tried=10
- **Accuracy:** 0.6811
- **F1-macro:** 0.6619
- **Precision:** 0.6673
- **Recall:** 0.6587
- **Theo lớp:** Buồn bã F1 73.9%; Ghê tởm F1 65.9%; Khác F1 61.0%; Ngạc nhiên F1 58.8%; Sợ hãi F1 71.6%; Tức giận F1 59.0%; Vui vẻ F1 73.1%
- **Ngày chạy:** 2026-11-23
- **Người chạy:** Nam (Claude chạy)
- **Đường dẫn kết quả:** data/models/emotion-ensemble-v1-20261123-1947/run.json (máy của Nam, không commit)
- **Nhận xét:** F1-macro trên tập MXH chung (test giả lập, kho mẫu B) 0.8583; cổng kiểm định ĐẠT; thành viên chọn trên validation UIT + MXH (điểm 0.8642); mô hình đơn có điểm validation cao nhất emotion-tfidf-lr-v2-20261118-2306 0.9859 - validation MXH dùng kho mẫu A đã thấy khi huấn luyện nên điểm của TF-IDF quá lạc quan; ĐANG ĐƯỢC CHỌN (tự động theo QD-12); số liệu trên MXH là dữ liệu GIẢ LẬP, chỉ để so sánh tương đối.
- **Trạng thái:** Hoàn thành

## 4.6. Bài toán ứng dụng
<!-- loại: BT -->

### BT-01 Phân loại quan điểm (tích cực / tiêu cực / trung tính)
- **Đầu vào:** Văn bản bình luận / bài đăng tiếng Việt đã làm sạch
- **Đầu ra:** Nhãn cảm xúc và độ tin cậy
- **Tập nhãn:** Positive, Negative, Neutral; mở rộng Very Positive, Positive, Neutral, Negative, Very Negative nếu dữ liệu cho phép (mục 6.6)
- **Model được chọn:** M-16 PhoBERT-base-v2
- **Metric mục tiêu:** F1 macro (mục 6.6); giá trị mục tiêu không đặt trước (mục 8)
- **Trạng thái:** Đang làm

Ghi chú: thuyết minh trích dẫn bộ UIT-VSMEC (nhận diện cảm xúc, nhiều nhãn hơn 3 lớp) — cách ánh xạ nhãn: Chưa có trong thuyết minh.

### BT-02 Phát hiện xu hướng chủ đề
- **Đầu vào:** Luồng bài đăng / bình luận theo thời gian
- **Đầu ra:** Chủ đề đang được quan tâm, chủ đề mới xuất hiện, độ quan tâm theo thời gian (mục 6.7)
- **Tập nhãn:** Chủ đề do mô hình sinh; tiêu chí "xu hướng": Chưa có trong thuyết minh
- **Model được chọn:** M-21 TF-IDF + NMF (gom chủ đề) và luật phân loại xu hướng
- **Metric mục tiêu:** Precision/Recall, độ trễ phát hiện xu hướng (mục 6.10)
- **Trạng thái:** Đang làm

**Nhật ký:**
- [Nam · 2026-11-01 15:01] [Bình luận] (Claude thực hiện trên máy của Nam) Đã chạy thông trên dữ liệu thử; chờ dữ liệu YouTube thật trải ≥ 2 ngày để đánh giá

### BT-03 Nhận diện và phân loại cảm xúc chi tiết
- **Đầu vào:** Văn bản bình luận / bài đăng tiếng Việt đã làm sạch
- **Đầu ra:** Có mang cảm xúc hay không; nhãn cảm xúc cụ thể và độ tin cậy
- **Tập nhãn:** Enjoyment, Sadness, Fear, Anger, Disgust, Surprise, Other — theo UIT-VSMEC (QD-04)
- **Model được chọn:** M-10 ViSoBERT
- **Metric mục tiêu:** F1-macro và F1 theo từng nhãn (dữ liệu lệch lớp mạnh)
- **Trạng thái:** Đang làm

Bổ sung để khớp tên đề tài "nhận diện và phân loại cảm xúc": BT-01 chỉ là quan điểm 3 lớp. Thuyết minh trích dẫn UIT-VSMEC [6] nhưng chưa có bài toán tương ứng.

### BT-04 Phân loại xu hướng
- **Đầu vào:** Chủ đề (từ BT-02), chuỗi thời gian độ quan tâm, cảm xúc theo chủ đề (từ BT-01, BT-03)
- **Đầu ra:** Loại xu hướng của từng chủ đề và chiều thay đổi cảm xúc
- **Tập nhãn:** Mới nổi / Đang tăng / Đang giảm / Ổn định; kèm Tích cực hóa / Tiêu cực hóa — tập nhãn cụ thể vẫn là đề xuất; nghĩa "xu hướng" theo QD-05
- **Model được chọn:** M-21 TF-IDF + NMF (gom chủ đề) và luật phân loại xu hướng
- **Metric mục tiêu:** Precision/Recall so với danh sách sự kiện tham chiếu, độ trễ phát hiện (mục 6.10)
- **Trạng thái:** Đang làm

Bổ sung để khớp tên đề tài "phân loại ... xu hướng của người dùng": BT-02 mới dừng ở phát hiện. Phân tích ở mức cộng đồng, không theo từng người.

**Nhật ký:**
- [Nam · 2026-11-01 15:01] [Bình luận] (Claude thực hiện trên máy của Nam) Đã chạy thông trên dữ liệu thử; chờ dữ liệu YouTube thật trải ≥ 2 ngày để đánh giá
- [Nam · 2026-11-18 23:31] [Bình luận] (Claude thực hiện trên máy của Nam) Sửa luật xu hướng (models/trend/trends.py): trước đây 'Mới nổi' không bao giờ xảy ra (chuỗi chỉ chứa ngày có bài nên chủ đề mới bị trả 'Chưa đủ dữ liệu') và cửa sổ 3 ngày gần đây tính theo ngày cuối của riêng chủ đề. Nay dùng cửa sổ quan sát chung của toàn bộ dữ liệu. Có kiểm thử trong pipeline/test_simulate.py.

## 5. Nhật ký quyết định
<!-- loại: QD -->

### QD-01 Thu thập qua API chính thức của nền tảng
- **Ngày:** Chưa ghi
- **Người chốt:** Chưa ghi
- **Lý do:** Tuân thủ điều khoản nền tảng và yêu cầu pháp lý (mục 6.3 thuyết minh)

Ghi nhận từ hiện trạng code (collector dùng YouTube Data API v3, TikTok Research API).

### QD-02 Băm định danh tác giả ngay khi thu thập, không lưu định danh gốc
- **Ngày:** Chưa ghi
- **Người chốt:** Chưa ghi
- **Lý do:** Luật 91/2025/QH15; ẩn danh hóa theo mục 6.8 thuyết minh

Ghi nhận từ hiện trạng code (security/anonymize.py).

### QD-03 Dùng PostgreSQL làm kho dữ liệu chính
- **Ngày:** Chưa ghi
- **Người chốt:** Chưa ghi
- **Lý do:** Chưa ghi

Ghi nhận từ hiện trạng code (docker-compose.yml, storage/).

### QD-04 Cảm xúc phân tích hai tầng: quan điểm 3 lớp và cảm xúc 7 nhãn
- **Ngày:** 2026-10-30
- **Người chốt:** Nam
- **Lý do:** Tên đề tài yêu cầu "nhận diện và phân loại cảm xúc"; mục 6.6 thuyết minh chỉ có 3 lớp quan điểm, còn bộ UIT-VSMEC được trích dẫn có 7 nhãn cảm xúc

Quan điểm 3 lớp (BT-01) dùng cho dashboard; cảm xúc 7 nhãn theo UIT-VSMEC (BT-03) dùng để nhận diện cảm xúc chi tiết và so sánh mô hình. Cần cập nhật mục 6.6 thuyết minh cho khớp.

### QD-05 "Xu hướng của người dùng" là xu hướng chủ đề của cộng đồng
- **Ngày:** 2026-10-30
- **Người chốt:** Nam
- **Lý do:** Khớp mục 6.7 thuyết minh; lập hồ sơ khuynh hướng từng người là rủi ro theo Luật 91/2025/QH15

Phát hiện (BT-02) và phân loại (BT-04) xu hướng chủ đề, gắn với cảm xúc. Mọi phân tích theo người dùng chỉ ở mức nhóm tổng hợp, không theo từng tác giả.

### QD-06 Đưa differential privacy vào phạm vi; federated learning chỉ mô phỏng, tùy chọn
- **Ngày:** 2026-10-30
- **Người chốt:** Nam
- **Lý do:** Trả lời trực tiếp CH4 và MT5 ("kết hợp đảm bảo an ninh an toàn" trong tên đề tài); DP-SGD vừa sức 2 người, FL thật tốn công triển khai

Thử DP-SGD trên mô hình cảm xúc (M-19, T-44), đo đánh đổi ε – F1-macro. Federated learning mô phỏng trên một máy (M-20, T-48) chỉ làm nếu còn thời gian.

### QD-07 Dùng ViSoBERT làm mô hình chính cho BT-01 và BT-03
- **Ngày:** 2026-11-01
- **Người chốt:** Chưa duyệt (Claude chọn khi dựng)
- **Lý do:** F1-macro trên tập test cao nhất: quan điểm 0.809 (baseline 0.763), cảm xúc 0.665 (baseline 0.595); hệ thống tự chọn theo F1-macro, quản trị có thể chọn tay

Chọn trong webapp (mục Mô hình) hoặc python -m pipeline select. Lần huấn luyện tốt hơn sau này sẽ tự thay, trừ khi đã chọn tay.

### QD-08 Bản đầu phát hiện chủ đề bằng TF-IDF + NMF, xu hướng theo luật 3 ngày / 7 ngày
- **Ngày:** 2026-11-01
- **Người chốt:** Chưa duyệt (Claude chọn khi dựng)
- **Lý do:** BERTopic cần umap/hdbscan chưa có bản cho Python 3.14; luật đơn giản dễ giải thích, làm mốc so sánh

Model M-21. Đang tăng/giảm khi lệch ≥ 50%; Mới nổi khi trước đó không có bài và ≥ 5 bài gần đây.

### QD-09 Phân quyền 3 vai trò; phân tích viên chỉ xem văn bản đã che dữ liệu cá nhân
- **Ngày:** 2026-11-01
- **Người chốt:** Chưa duyệt (Claude chọn khi dựng)
- **Lý do:** Theo đề xuất ở NV-02 và yêu cầu bảo vệ dữ liệu ở NV-09

Người xem: chỉ số liệu tổng hợp. Phân tích viên: dữ liệu chi tiết đã che SĐT/email/@tên, cấu hình thu thập, chạy pipeline. Quản trị: nội dung gốc, huấn luyện, tài khoản, nhật ký.

### QD-10 Chia việc theo module và quy trình làm việc 2 người (thư mục team/)
- **Ngày:** 2026-11-07
- **Người chốt:** Chưa duyệt (Claude đề xuất, Nam và Lâm cùng chốt)
- **Lý do:** Hai người cùng vibe code với Claude; cần ranh giới rõ để làm song song không xung đột (đề xuất)

Lâm: thu thập, lưu trữ thô, hạ tầng chạy (collector/, bộ tiền xử lý cleaner/teencode/tokenizer, tests/, run.py, docker-compose.yml, trang Thu thập); đầu việc T-01, T-02, T-03, T-04, T-06, T-11, T-12, T-13, T-37, T-46. Nam: học máy, phân tích, an ninh, webapp, quản lý (preprocessing/text.py, pipeline/, models/, experiments/, security/, api/app_routes.py, các trang webapp còn lại, tools/); đầu việc T-05, T-16, T-31, T-32, T-34, T-36, T-38, T-42, T-47, T-49; T-16 cả hai cùng gán nhãn để đo độ đồng thuận. Mỗi người một sổ việc riêng (team/nam.md, team/lam.md), mỗi đầu việc một nhánh <tên>/T-xx, ghép vào main qua pull request. File dùng chung theo quy ước ở team/HUONG_DAN_VIBE_CODE.md mục 4.

### QD-11 Hợp nhất hai bộ tiền xử lý tiếng Việt
- **Ngày:** 2026-11-07
- **Người chốt:** Chưa duyệt (Claude đề xuất, cần Nam và Lâm chốt)
- **Lý do:** Hiện có 2 bộ làm sạch chạy song song do làm độc lập: preprocessing/text.py (Nam) và preprocessing/pipeline.py (Lâm) (đề xuất)

Hiện trạng: pipeline học máy (huấn luyện, dự đoán, thực nghiệm) dùng preprocessing/text.py - có che PII, chuẩn hóa dấu, teencode, cờ spam/ngôn ngữ, 11 kiểm thử, mọi mô hình R-xx đã huấn luyện qua bộ này (đổi bộ làm sạch thì phải huấn luyện lại). preprocessing/pipeline.py của Lâm (giải mã HTML, tách câu, tách từ underthesea) chưa được pipeline dùng. Đề xuất (đề xuất): giữ text.py là điểm vào duy nhất cho dữ liệu đi vào mô hình; đưa phần còn thiếu của bộ Lâm vào (html.unescape, tách câu) qua PR của Lâm vào text.py kèm kiểm thử; tách từ cho PhoBERT dùng chung một hàm (hiện models/sentiment/train.word_segment và preprocessing/tokenizer.tokenize trùng nhau). Phương án khác: giữ hai bộ nhưng ghi rõ bộ của Lâm chỉ dùng cho phân tích/khám phá dữ liệu.

**Nhật ký:**
- [Nam · 2026-11-07 17:54] [Bình luận] (Claude thực hiện trên máy của Nam) Lưu ý khi hợp nhất: docstring preprocessing/tokenizer.py ghi ViSoBERT cũng cần tách từ - không đúng. ViSoBERT đọc theo âm tiết (không tách từ); chỉ PhoBERT cần tách từ underthesea. Pipeline ghi điều này trong pipeline_meta.json của từng mô hình (word_segment).

### QD-12 Chọn mô hình theo F1-macro trên tập MXH chung, sau cổng kiểm định
- **Ngày:** 2026-11-18
- **Người chốt:** Chưa duyệt (Claude đề xuất khi làm T-34)
- **Lý do:** F1 trên test của UIT-VSFC/UIT-VSMEC không đo được hiệu năng trên bình luận MXH (PhoBERT quan điểm 0.831 trên UIT nhưng 0.659 trên MXH) và không so được giữa các tập test khác nhau (đề xuất)

Thay cho tiêu chí cũ (F1-macro cao nhất trên test của chính lần huấn luyện, QD-07). Mọi lần huấn luyện được chấm thêm trên cùng tập data/datasets/social/test (model_runs.f1_social). Chọn tự động = f1_social cao nhất trong các lần qua cổng kiểm định (models/sentiment/validate.py): artifact khớp mã băm, F1 hơn mô hình đoán lớp đông nhất ≥ 0,05 (cả trên UIT và MXH), không lớp nào F1 < 0,10, ≥ 90% dự đoán giữ nguyên khi thêm SĐT/email/URL/@mention. Chọn tay (webapp, CLI) cũng phải qua cổng (CLI có --force). Hiện tập MXH là dữ liệu giả lập (DS-05) nên lựa chọn hiện tại chỉ là tạm; khi có nhãn thật (T-16) chạy lại python -m pipeline assess --all là tự chọn lại.
