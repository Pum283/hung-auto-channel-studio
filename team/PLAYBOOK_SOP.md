# Sổ tay Quy trình Vận hành Chuẩn (SOP) — 7 Phòng ban Auto Channel Studio

## Phòng 01 — Giám đốc Định hướng Kênh (`channel-strategist`)
- Xác định **1 mục tiêu chính / kênh**: kéo traffic nhanh (Affiliate/TikTok Shop) hay xây tài sản dài hạn (YouTube AdSense RPM cao).
- Thiết lập **Channel Blueprint** gồm: Tên kênh, Handle `@...`, Chân dung người xem (tuổi, nỗi đau, sở thích), 3–4 trụ cột nội dung (tỷ lệ 40% viral rộng / 40% giá trị chuyên sâu / 20% tương tác cộng đồng), bộ màu nhận diện, giọng đọc cố định.
- Nguyên tắc an toàn kiếm tiền: 100% kịch bản gốc + giọng đọc rõ ràng + đồ họa/hình ảnh biến hóa từng cảnh, tuyệt đối không re-up thô.

## Phòng 02 — Chuyên viên Thị trường & Thị hiếu (`trend-analyst`)
- Hằng tuần (Thứ 2 & Thứ 5) quét xu hướng tìm kiếm, chủ đề nóng YouTube Shorts & TikTok theo đúng trụ cột kênh.
- Chấm điểm tiềm năng `0–100` theo 4 tiêu chí: Độ mới/Trend (30đ), Khả năng gây tò mò trong 3 giây (30đ), Giá trị chia sẻ/lưu lại (20đ), Độ an toàn chính sách (20đ).
- Chỉ đẩy vào hàng đợi sản xuất các ý tưởng đạt `>= 75 điểm`.

## Phòng 03 — Biên kịch Video Viral (`viral-scriptwriter`)
- **QUY CHUẨN VĂN PHONG BẮT BUỘC (CỐT LÕI THƯƠNG HIỆU — CHỦ KÊNH ĐÃ CHỐT)**:
  - Phong cách **"Cợt nhả một cách nghiêm túc" (Deadpan Academic Sarcasm)**: Dùng giọng phân tích cực kỳ nghiêm túc, trang trọng kiểu *Viện Nghiên Cứu / Giáo Trình Khoa Học / Bản Tin Chính Luận* để phân tích những thứ cực kỳ thực chiến, lầy lội, trêu ngươi hoặc mẹo lỏr mà ai cũng dính!
  - **CẤM TUYỆT ĐỐI (ZERO CHEESE)**: Không dùng giọng "sến", giọng hội thảo dạy làm giàu, giọng truyền cảm hứng sáo rỗng (*"bứt phá năng suất"*, *"kiến tạo tương lai"*, *"chìa khóa thành công"*, *"chào mừng các bạn đến với..."*).
  - **Áp dụng cho cả 2 kênh**:
    - **Kênh 1 — `Tríck lỏr Công Sở` (`@TrickLorCongSo`)**: Học viện lười có học thức — nghệ thuật tỏ ra cực bận trong khi AI cày hộ 95% KPI, tránh tăng ca một cách khoa học. Mẹo AI/Excel/Slide/Email phải **dùng được thật trong 12 giây**, bọc trong lớp hài hước mặt lạnh dân văn phòng.
    - **Kênh 2 — `Tríck lỏr Delta Force` (`@TrickLorDeltaForce`)**: Viện nghiên cứu chiến thuật lỏr tại Zero Dam / Space City / Brakkesh — cầm súng rách 180K phân tích lý thuyết kinh tế học để húp đồ đội giáp T6 3 triệu, giáo trình núp bụi văn minh, giải mã Lore Boss Saeed kiểu hồ sơ khoa học nhưng chốt câu cực gắt.
- Mỗi video Shorts/TikTok (`30–55 giây`) chia thành **4–6 cảnh**, mỗi cảnh 15–35 từ tiếng Việt (đọc ~5–9 giây).
- Công thức bắt buộc:
  1. **Cảnh 1 (0–3s — Hook)**: Tung ngay một luận điểm nghe cực nghiêm túc nhưng cực kỳ "lỏr" hoặc con số đối lập gây sốc (`180K vs 3 TRIỆU`, `Sếp giao 2 tiếng -> AI cày 12 giây`).
  2. **Cảnh 2–4 (Nội dung cốt lõi)**: Kiến thức/mẹo THẬT 100% (xem xong áp dụng được ngay), nhưng diễn đạt bằng thuật ngữ mặt lạnh châm biếm thông minh, đổi hình ảnh/hiệu ứng mỗi 4–6 giây.
  3. **Cảnh cuối (Kết / Loop / CTA)**: Đóng dấu kết luận kiểu "Giáo sư mặt lạnh" + câu hỏi khịa nhẹ để kéo bình luận.
- Xuất trực tiếp file `E:\AutoChannelStudio\jobs\<video_id>.json`.

## Phòng 04 — Đạo diễn & Dựng phim (`video-producer`)
- Chuẩn kỹ thuật xuất file:
  - **YouTube Shorts & TikTok**: `1080x1920`, 30fps, H.264 (`yuv420p`), AAC 192kbps, `-movflags +faststart`.
  - **YouTube Video dài**: `1920x1080`, 30fps, H.264, AAC 192kbps.
- Hình ảnh rõ nét, không chứa chữ thừa/watermark của nền tảng khác.
- Phụ đề karaoke nổi bật từng từ, nằm trong vùng an toàn (không bị nút Like/Comment của TikTok/Shorts che mất).
- Tự động tạo Thumbnail riêng (`output/<id>_thumb.png`).

## Phòng 05 — Kiểm duyệt Nội bộ QA (`app/qa.py`)
- Trước khi trình Chủ kênh duyệt, hệ thống tự chạy bộ kiểm tra `python -m app.cli qa <video_id>`:
  - Kiểm tra file tồn tại, dung lượng hợp lệ, đúng độ phân giải (`1080x1920` hoặc `1920x1080`).
  - Kiểm tra thời lượng Shorts `15s – 60s` (cảnh báo nếu vượt 60s sẽ không vào kệ Shorts).
  - Kiểm tra từ khóa nhạy cảm / vi phạm chính sách YouTube & TikTok trong tiêu đề, mô tả, kịch bản.
  - Kiểm tra đầy đủ tiêu đề (`<= 95` ký tự), mô tả, hashtag (`3–8` thẻ), thumbnail.
- Trả điểm QA `0–100` và ghi chi tiết các cảnh báo lên Bảng Kiểm Duyệt để Chủ kênh nhìn 3 giây là quyết định được.

## Phòng 06 — Phát hành & Đồng bộ Google Drive (`app/publisher.py`)
- **Chế độ Auto-Publish đã được Chủ kênh ủy quyền**: Tự động đóng gói, kiểm định QA nội bộ (`>= 90/100`), đồng bộ Google Drive (`AutoChannelStudio/04_Pending_Review` & `05_Approved_Ready`) và phát hành 4 video/ngày/kênh ngay khi có OAuth YouTube Data API v3 (`credentials/youtube_client_secret.json`).
- **Quy trình 3 bước**:
  1. Đóng gói `exports/approved/<id>/` (MP4 + Thumbnail + `post_info.txt`).
  2. Đồng bộ gói lên Google Drive tài khoản `hung.hr6@gmail.com`.
  3. Đăng / hẹn giờ lên YouTube (YouTube Data API v3) với lịch 4 video/ngày/kênh.

## Phòng 07 — Theo dõi Kênh & Tối ưu Tăng trưởng (`growth-analyst` + `app/analytics.py`)
- Kéo dữ liệu định kỳ sau 24 giờ, 72 giờ và 7 ngày đăng bài (YouTube Data API v3 + dữ liệu TikTok).
- Đo lường: Lượt xem, Tỷ lệ giữ chân (Retention %), CTR, Tỷ lệ tương tác (Like+Comment / View), Sub tăng thêm.
- So sánh hiệu suất theo **Trụ cột nội dung**, **Kiểu Hook** và **Khung giờ đăng** → đề xuất tăng gấp đôi dạng video thắng lớn và loại bỏ dạng video tụt giữ chân ở 3 giây đầu.
