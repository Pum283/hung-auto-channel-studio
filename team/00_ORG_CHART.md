# Sơ đồ Tổ chức & Quy trình Vận hành Đội ngũ — 10 Phòng Ban Chuyên Sâu (Hung Media Auto Studio)

**Trụ sở dữ liệu**: `E:\AutoChannelStudio\`  
**Render Farm 0% CPU cục bộ**: GitHub Actions Cloud (`Pum283/hung-auto-channel-studio`)  
**Kho lưu trữ đám mây**: Google Drive (`hung.hr6@gmail.com`)  
**Giám Đốc / Chủ Kênh**: Anh Hùng  
**Văn phong cốt lõi (Cả 2 kênh)**: **“Cợt nhả một cách nghiêm túc” (Deadpan Academic Sarcasm)** — Cấm sến, cấm văn mẫu hội thảo, bắt buộc có minh chứng thực tế khớp từng giây.

---

## 10 Phòng Ban & Chuyên Gia AI Chuyên Biệt

| # | Phòng ban / AI Role | Nhiệm vụ chuyên sâu | Đầu ra bắt buộc |
|---|---|---|---|
| **01** | **Giám đốc Định hướng & Bản sắc Kênh** (`channel-strategist`) | Định vị thương hiệu, bản sắc *"Tríck lỏr"*, trụ cột nội dung xoay vòng, lịch 4 video/ngày/kênh. | `strategy/*.md` + bảng `channels` |
| **02** | **Chuyên viên Thị trường & Thị hiếu** (`trend-analyst`) | Săn chủ đề nóng YouTube/TikTok theo ngày, phân tích đối thủ, lọc ý tưởng `>= 75/100`. | `research/*.md` + bảng `market_trends` |
| **03** | **Biên kịch Video Viral & Hài Mặt Lạnh** (`viral-scriptwriter`) | Viết kịch bản **16–20 cảnh cắt nhanh (`~2.0–3.2s/cảnh`)**, giữ giọng cợt nhả mặt lạnh, tách rõ lời thoại + hành động minh chứng. | `jobs/<video_id>.json` |
| **04** | **Chuyên viên Minh Chứng & Tư Liệu Thật** (`proof-footage-curator`) ★ *MỚI* | **Diệt tận gốc lỗi stock minh họa rời rạc**: đảm bảo 100% cảnh khớp lời thoại (quay màn hình Excel/AI chạy thật cho Kênh 1; gameplay, bản đồ & chỉ số Delta Force thật cho Kênh 2). | Shotlist có `proof_type` & nguồn footage khớp 1-1 |
| **05** | **Đạo diễn & Dựng phim V4/V5** (`video-producer`) | Dựng phim trên GitHub Cloud (Screen-Studio zoom theo chuột cho Công Sở AI; Cinema V4/V5 đa cảnh + Mascot động + Foley SFX + phụ đề bám nhịp). | `output/<video_id>.mp4` |
| **06** | **Editor Ảnh Thumbnail CTR Cao** (`thumbnail-director`) ★ *MỚI* | Thiết kế **Thumbnail kể chuyện 0,2 giây** (ảnh điện ảnh siêu thực có biểu cảm + tương phản nóng-lạnh + tối đa **2–4 từ đắt** + khoanh đỏ/mũi tên gây tò mò, 2 phương án A/B). | `output/<video_id>_thumb.png` (`1280×720`) + bản A/B |
| **07** | **Chuyên viên Content Đóng Gói: Tiêu đề, Mô tả & Hashtag** (`seo-packaging-copywriter`) ★ *MỚI* | Viết **3 phương án Tiêu đề CTR (`45–70` ký tự)** bổ trợ Thumbnail (không lặp chữ), **Mô tả SEO + Comment Bait** kéo bình luận, và **bộ Hashtag 3 tầng (5–8 thẻ)**. | Metadata đóng gói tối ưu CTR & Search SEO |
| **08** | **Tổng Biên Tập & Kiểm Duyệt Khắt Khe QA V2** (`qa-creative-director` + `app/qa.py`) ★ *MỚI* | Chấm điểm thật 3 lớp: (1) Kỹ thuật & Pixel Motion (`>= 12` cảnh, `<= 3.5s/cảnh`, `0` khung đen, `MAE >= 6.0`), (2) Soi bảng 16 khung hình `_qa_sheet.jpg` kiểm tra **minh chứng thật**, (3) Chấm sức hút Thumbnail + Tiêu đề. **Dưới 85/100 → TRẢ VỀ LÀM LẠI!** | Điểm QA V2 (`0–100`) + `output/<id>_qa_sheet.jpg` |
| **09** | **Điều Phối Phát Hành & Hẹn Giờ Đa Kênh** (`publishing-ops` + `app/publisher.py`) ★ *MỚI* | Kiểm tra chéo Channel ID (cấm đăng nhầm kênh), upload tự động qua **YouTube Data API v3** kèm Thumbnail PRO theo khung giờ vàng **8 video/ngày (4 video/kênh)**. | `exports/approved/<id>/` + YouTube Live URL |
| **10** | **Giám đốc Tăng trưởng & Dữ liệu Analytics** (`growth-analyst` + `app/analytics.py`) | Đo CTR, Retention 3 giây đầu, View/Sub sau 24h–72h–7 ngày; chốt bản thắng trong A/B test Thumbnail/Tiêu đề để nhân bản. | `analytics_snapshots` + tối ưu vòng sau |

---

## Dây Chuyền Sản Xuất Chuyên Nghiệp Khép Kín (10 Bước)

```text
[02. Trend] ──▶ [01. Định hướng] ──▶ [03. Biên kịch 16-20 cảnh] ──▶ [04. Minh chứng & Tư liệu thật]
                                                                               │
                                                                               ▼
[08. QA V2 3 Lớp (Soi 16 frame)] ◀── [06. Editor Thumb + 07. SEO Content] ◀── [05. Dựng Cloud V4/V5]
       │ (Đạt >= 85/100 + Khớp minh chứng)
       ▼
[09. Auto-Publish YouTube API (8 vid/ngày)] ──▶ [10. Analytics CTR/Retention] ──▶ Quay lại [02]
```


---

## 11. PHÒNG SĂN NGUỒN HÌNH ẢNH & CLIP THẬT (`source-hunter`) — BẮT BUỘC TRƯỚC MỌI VIDEO
- **Nhiệm vụ duy nhất**: Chăm chỉ săn lùng **8–12 clip/ảnh thật sắc nét KHÁC NHAU** (từ DVIDS, YouTube cộng đồng, wiki chính thức, nguồn công khai) cho **mỗi 1 video** trước khi đưa vào dựng.
- **Luật sắt chống trùng source (đã khóa cứng trong `app/qa.py` + bảng `source_usage_log` trong `studio.db`)**:
  - **Tối đa 1–2 lần/nguồn trong cùng 1 video** (cấm tuyệt đối cắt 1 clip ra 14 cảnh!).
  - **Tối đa 4–5 video/nguồn trong toàn bộ kênh** — quá 5 lần tự động khóa `FAIL QA`.
  - **Cấm zoom ảnh/clip quá đà gây vỡ nét**: dùng chế độ `fit_sharp` (giữ nguyên toàn khung 16:9 sắc nét + Lanczos + unsharp) hoặc `clean_fill` zoom tối đa `<= 1.03x`.
