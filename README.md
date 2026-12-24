# Lexrail Fonts (`lexrail-mono`)

**Zero-JS OpenType GSUB privacy font suite for Vietnamese PII — now in 3 typefaces: Inter-style (`Lexrail Sans`), Be Vietnam Pro-style (`Lexrail Viet`), and Monospace (`Lexrail Mono`).**

Lexrail biên dịch trực tiếp logic phát hiện thông tin cá nhân nhạy cảm tiếng Việt (họ tên, số điện thoại, CCCD, tài khoản ngân hàng, thẻ thanh toán, email, biển số xe) vào bảng **OpenType GSUB** của chính tệp font (`30–43 KB` WOFF2). Không cần JavaScript, không gọi API, chạy ngay trong bộ dựng chữ (HarfBuzz / CoreText / DirectWrite) của trình duyệt và hệ điều hành.

---

## Bộ 3 họ chữ · 9 biến thể font (`dist/`)

Cả **9 biến thể** (3 họ chữ × 3 chế độ `Mask` / `Spoof` / đa chế độ `Default`) đều có tên họ font tuân thủ SIL OFL 1.1 và phân biệt hoàn toàn, có thể cài đặt song song trên Windows / macOS / Linux:

### 1. `Lexrail Sans` — UI Neo-Grotesque (dựa trên Inter)
Phù hợp cho giao diện web app, dashboard, SaaS, CRM, bảng biểu hiện đại.

| Tên font | Hành vi mặc định (`calt`) | Desktop (`.ttf`) | Web (`.woff2`) |
| :--- | :--- | :--- | :--- |
| **`Lexrail Sans Mask`** | Tự động che `████` (ánh xạ `N→1`, không suy ngược được) | [`dist/LexrailSans-Mask.ttf`](dist/LexrailSans-Mask.ttf) (184 KB) | [`dist/LexrailSans-Mask.woff2`](dist/LexrailSans-Mask.woff2) (30 KB) |
| **`Lexrail Sans Spoof`** | Đánh lạc hướng bằng tên/số/email giả VN *(decoy/honeypot)* | [`dist/LexrailSans-Spoof.ttf`](dist/LexrailSans-Spoof.ttf) (194 KB) | [`dist/LexrailSans-Spoof.woff2`](dist/LexrailSans-Spoof.woff2) (34 KB) |
| **`Lexrail Sans`** | Gạch chân highlight PII; hỗ trợ `ss01` (Mask) & `ss02` (Spoof) | [`dist/LexrailSans.ttf`](dist/LexrailSans.ttf) (194 KB) | [`dist/LexrailSans.woff2`](dist/LexrailSans.woff2) (34 KB) |

### 2. `Lexrail Viet` — Vietnamese Geometric Sans (dựa trên Be Vietnam Pro)
Tối ưu dấu tiếng Việt thanh thoát, phù hợp trang tin, tài liệu hành chính, sản phẩm nội địa.

| Tên font | Hành vi mặc định (`calt`) | Desktop (`.ttf`) | Web (`.woff2`) |
| :--- | :--- | :--- | :--- |
| **`Lexrail Viet Mask`** | Tự động che `████` (ánh xạ `N→1`, không suy ngược được) | [`dist/LexrailViet-Mask.ttf`](dist/LexrailViet-Mask.ttf) (232 KB) | [`dist/LexrailViet-Mask.woff2`](dist/LexrailViet-Mask.woff2) (39 KB) |
| **`Lexrail Viet Spoof`** | Đánh lạc hướng bằng tên/số/email giả VN *(decoy/honeypot)* | [`dist/LexrailViet-Spoof.ttf`](dist/LexrailViet-Spoof.ttf) (242 KB) | [`dist/LexrailViet-Spoof.woff2`](dist/LexrailViet-Spoof.woff2) (43 KB) |
| **`Lexrail Viet`** | Gạch chân highlight PII; hỗ trợ `ss01` (Mask) & `ss02` (Spoof) | [`dist/LexrailViet.ttf`](dist/LexrailViet.ttf) (243 KB) | [`dist/LexrailViet.woff2`](dist/LexrailViet.woff2) (43 KB) |

### 3. `Lexrail Mono` — Monospace (dựa trên Liberation Mono)
Phù hợp terminal, log viewer, IDE, code editor và dữ liệu dạng cột cố định.

| Tên font | Hành vi mặc định (`calt`) | Desktop (`.ttf`) | Web (`.woff2`) |
| :--- | :--- | :--- | :--- |
| **`Lexrail Mono Mask`** | Tự động che `████` (ánh xạ `N→1`, không suy ngược được) | [`dist/LexrailMono-Mask.ttf`](dist/LexrailMono-Mask.ttf) (198 KB) | [`dist/LexrailMono-Mask.woff2`](dist/LexrailMono-Mask.woff2) (37 KB) |
| **`Lexrail Mono Spoof`** | Đánh lạc hướng bằng tên/số/email giả VN *(decoy/honeypot)* | [`dist/LexrailMono-Spoof.ttf`](dist/LexrailMono-Spoof.ttf) (208 KB) | [`dist/LexrailMono-Spoof.woff2`](dist/LexrailMono-Spoof.woff2) (42 KB) |
| **`Lexrail Mono`** | Gạch chân highlight PII; hỗ trợ `ss01` (Mask) & `ss02` (Spoof) | [`dist/LexrailMono.ttf`](dist/LexrailMono.ttf) (209 KB) | [`dist/LexrailMono.woff2`](dist/LexrailMono.woff2) (41 KB) |

---

## Khả năng phát hiện & chống nhận diện nhầm (Tiếng Việt)

Cả 3 họ chữ dùng chung bộ máy quy tắc OpenType GSUB đồng nhất (đạt **60/60** ca kiểm thử HarfBuzz trên 9 biến thể và **84.527/84.527 = 100,000%**, `0` ca rò rỉ trên cả 3 họ chữ):

- **Họ tên tiếng Việt**: 40 họ phổ biến (~96% dân số) + 1–4 âm tiết viết hoa (kể cả tên 1 chữ cái có dấu như `Nguyễn Thị Như Ý`, `chị Ý`) + đại từ xưng hô (`anh`, `chị`, `ông`, `bà`, `em`, `chú`, `cô`, `bác`, `BS.`, `TS.`).
- **Số điện thoại Việt Nam**: 36 đầu số di động (`03x`, `05x`, `07x`, `08x`, `09x`), quốc tế `+84`, máy bàn `(024)` / `(028)` với định dạng `.`, `-`, khoảng trắng hoặc liền mạch (kể cả sau `"Đơn hàng: 0987.654.321"` hay `"Hủy đơn 0987.654.321"`).
- **CCCD 12 chữ số**: kiểm tra cấu trúc mã tỉnh/thế kỷ `0xx[0-5]` + 8 số.
- **Số tài khoản ngân hàng**: 8+ chữ số sau `STK`, `TK`, `VCB`, `MB`, `BIDV`, `ACB`, `TPBank`, `VPBank`, `Techcombank`, `VietinBank`, `Vietcombank`, `Sacombank`, `Agribank`.
- **Thẻ thanh toán 16 số**: Napas (`9704`), Visa (`4xxx`), Mastercard (`51–55`).
- **Email**: lan truyền hai chiều quanh `@` (`sub` + reverse chaining `rsub`), tự giữ nguyên dấu chấm kết câu; chế độ Spoof bảo toàn đuôi `.vn`/`.com`/`.com.vn` và hoán vị nguyên âm/phụ âm riêng biệt.
- **Biển số xe VN**: ô tô (`29A-123.45`, `51G-88888`) và xe máy (`29B1-234.56`).
- **Ức chế ngữ cảnh âm tính (Negative Context Inhibition)**: dùng lớp glyph `.safe` / `.safe_num` vô hình để **không** che nhầm:
  - Tên đường, trường, cơ quan, địa danh: `đường Nguyễn Trãi`, `trường THPT Lê Quý Đôn`, `ngân hàng Quân Đội`, `Bệnh Viện Nguyễn Tri Phương`, `Tập Đoàn Trần Anh`, `công ty Hoàng Long`, `quận Hoàng Mai`, `TP. Hồ Chí Minh`, `Hà Nội`, `Minh Bạch`...
  - Vẫn nhận đúng tên người khi đi sau danh từ/xưng hô/tên đệm: `Khách hàng Trần Quang Huy`, `Thị trường Nguyễn Văn An`, `Toàn cầu Nguyễn Văn An`, `Nguyễn Thị Hoàng Mai`, `Nguyễn Tiến Thành Công`, `Lưu Hà Trường Giang`, `Nguyễn Việt Nam`, `Nguyễn Thị Như Ý`.
  - Số không phải PII: `Mã đơn: 079094012839`, `Hóa đơn số 079094012839`, `Hợp đồng số 079094012839`, `vận đơn`, `SKU`, `GD`...
- **Hỗ trợ dấu cách không ngắt dòng (`U+00A0` / `&nbsp;`)**: `@SPACE` khớp cả khoảng trắng thường lẫn `&nbsp;` để giữ nguyên ngữ cảnh trên một dòng.

### Ví dụ đầu ra HarfBuzz

```text
Gốc   : Gặp anh Nguyễn Trãi tại đường Nguyễn Trãi. SĐT: 0987.654.321 | CCCD: 079094012839 | Mã đơn: 079094012839 | Email: duc@fpt.vn.
Mask  : Gặp anh ██████ ████ tại đường Nguyễn Trãi. SĐT: ████.███.███ | CCCD: ████████████ | Mã đơn: 079094012839 | Email: ██████████.
Spoof : Gặp anh Trương Khải tại đường Nguyễn Trãi. SĐT: 0980.381.694 | CCCD: 079021749562 | Mã đơn: 079094012839 | Email: gab@vtc.vn.
```

---

## Sử dụng trên Web (CSS bắt buộc)

Các bản độc lập `*-Mask` và `*-Spoof` **không cần `ss01`/`ss02`**, nhưng bạn **nên luôn khai báo rõ `font-feature-settings: "calt" 1;`** và giữ `letter-spacing: 0;` để tránh việc Chrome tắt `calt` khi kế thừa `letter-spacing != 0` hoặc iOS Safari/WebKit bỏ qua bước shaping phức tạp:

```css
/* Kiểu Inter (UI Sans) */
@font-face {
  font-family: "Lexrail Sans Mask";
  src: url("./dist/LexrailSans-Mask.woff2") format("woff2");
  font-display: swap;
}

/* Kiểu Be Vietnam Pro (Vietnamese Geometric Sans) */
@font-face {
  font-family: "Lexrail Viet Mask";
  src: url("./dist/LexrailViet-Mask.woff2") format("woff2");
  font-display: swap;
}

/* Kiểu Monospace (Code / Log) */
@font-face {
  font-family: "Lexrail Mono Mask";
  src: url("./dist/LexrailMono-Mask.woff2") format("woff2");
  font-display: swap;
}

.privacy-sans,
.privacy-viet,
.privacy-mono {
  font-variant-ligatures: contextual common-ligatures;
  font-feature-settings: "calt" 1;
  letter-spacing: 0;
  text-rendering: optimizeLegibility;
}
.privacy-sans { font-family: "Lexrail Sans Mask", sans-serif; }
.privacy-viet { font-family: "Lexrail Viet Mask", sans-serif; }
.privacy-mono { font-family: "Lexrail Mono Mask", monospace; }
```

Nếu dùng bản đa chế độ (`Lexrail Sans`, `Lexrail Viet`, hoặc `Lexrail Mono`):

```css
.pii-highlight { font-family: "Lexrail Sans", sans-serif; font-feature-settings: "calt" 1; letter-spacing: 0; }
.pii-mask      { font-family: "Lexrail Sans", sans-serif; font-feature-settings: "calt" 1, "ss01" 1; letter-spacing: 0; }
.pii-spoof     { font-family: "Lexrail Sans", sans-serif; font-feature-settings: "calt" 1, "ss02" 1; letter-spacing: 0; }
```

---

## Demo trực tiếp (OpenType GSUB + Làm nhiễu DOM bằng PUA & Split-Stroke)

- **Demo tương tác tự gõ (hỗ trợ chuyển trực tiếp Inter / Be Vietnam / Mono):** [`demo/index.html`](demo/index.html) (nhúng sẵn cả 9 biến thể font + mô-đun [`anti-dom/lexrail-cipher.js`](anti-dom/lexrail-cipher.js), chạy offline/mobile/GitHub Pages không cần server).
- **Trang thử nghiệm bot DOM/Vision — Level 2 Split-Stroke (dữ liệu giả lập):** [`challenge.html`](challenge.html) (`0%` JavaScript, đóng gói bằng [`anti-dom/split_stroke.py`](anti-dom/split_stroke.py)).
- **Trang CRM giả lập — Level 2 Split-Stroke (dữ liệu tổng hợp):** [`crm.html`](crm.html).

Hai mức làm nhiễu tầng font trong `anti-dom/`:
- **Level 1 ([`anti-dom/lexrail-cipher.js`](anti-dom/lexrail-cipher.js)):** hoán vị `cmap` sang vùng PUA (`U+E000–U+E0FF`) động theo phiên ngay trong trình duyệt (`~12–35 ms`), gây khó cho bot đọc `innerText` / ARIA đơn giản (nhưng vẫn bị giải mã bằng so hash `glyf` tĩnh).
- **Level 2 ([`anti-dom/split_stroke.py`](anti-dom/split_stroke.py)):** xóa sạch bảng `cmap` về `0/234` glyph rỗng (0 contour), xóa sạch tên glyph (`post` Format 3.0), cắt chéo mọi ký tự hiển thị bằng Sutherland–Hodgman thành 2 mảnh rời `f1` (`adv=0`) + `f2` kèm biến dạng De Casteljau + micro-jitter, rồi ghép lại ở bước cuối `GSUB LookupType 2` (`calt`/`ccmp`). Kết quả đo: hạ tỷ lệ phá của kịch bản so hash `glyf` 30 dòng, so khớp bbox/contour và OCR từng glyph `cmap` xuống **`0.0%`**.

---

## Tự biên dịch & Kiểm thử từ mã nguồn

Yêu cầu: Python 3.10+, `fonts-liberation` (cho `Lexrail Mono`), font gốc `vendor/Inter-Regular.ttf` và `vendor/BeVietnamPro-Regular.ttf` (đã đi kèm trong repo dưới SIL OFL 1.1), và `libharfbuzz-bin` (`hb-shape`) để chạy bộ test.

```bash
pip install -r requirements.txt
python3 compile_font.py               # Biên dịch cả 9 biến thể (.ttf / .woff2) cho mono, sans, viet
python3 compile_font.py sans viet     # Hoặc chỉ biên dịch riêng họ chữ mong muốn
python3 test_font.py                  # Kiểm thử HarfBuzz (60/60 ca trên cả 3 họ chữ / 9 biến thể)
python3 test_bulk_names.py            # Quét toàn diện 3 × 84.527 tổ hợp họ tên tiếng Việt (0 rò rỉ)
python3 anti-dom/test_split_stroke.py # Kiểm thử bảo mật Level 2 Split-Stroke
python3 build_demo.py                 # Đóng gói lại demo/index.html (nhúng cả 3 họ chữ)
python3 build_challenge.py            # Đóng gói lại challenge.html (Level 2 Split-Stroke)
python3 build_crm.py                  # Đóng gói lại crm.html (Level 2 Split-Stroke)
```

---

## Giới hạn kỹ thuật & Ranh giới bảo mật (Cần đọc kỹ)

1. **Xuống dòng làm ngắt ngữ cảnh OpenType:** HarfBuzz / CoreText / DirectWrite chỉ chạy GSUB trên từng dòng hiển thị sau khi ngắt dòng. Nếu từ khóa ngữ cảnh (như `STK VCB`, `Mã đơn:`) nằm cuối dòng và dãy số rơi xuống dòng tiếp theo — hoặc họ tên/số thẻ bị cắt đôi giữa dòng — quy tắc ngữ cảnh sẽ không khớp. **Cách xử lý:** bọc trường nhạy cảm trong `white-space: nowrap` (hoặc `white-space: pre`) hay dùng dấu cách không ngắt dòng `&nbsp;` (`U+00A0`) giữa từ khóa và giá trị (`STK&nbsp;VCB&nbsp;0011001234567`).
2. **Ngữ cảnh nhập nhằng tự nhiên (tên người vs tên cơ sở):** các cụm như `"Chủ cửa hàng Lê Thị Hoa"` có thể là tên cửa hàng *Lê Thị Hoa* hoặc tên chủ cửa hàng; font ưu tiên không che nhầm tên cửa hàng sau `"cửa hàng"`.
3. **`letter-spacing != 0` có thể tắt `calt` trên Chrome:** trình duyệt Chromium tự tắt `calt` mặc định khi `letter-spacing` khác `0`. Luôn khai báo rõ `font-feature-settings: "calt" 1;` (và đặt `letter-spacing: 0;` nếu không cần giãn chữ).
4. **`*-Spoof` KHÔNG phải ẩn danh hóa (anonymization):** chế độ `Spoof` đổi chữ số và từ vựng theo bảng ánh xạ 1-1 cố định nằm trong tệp font, nên **có thể suy ngược lại giá trị gốc nếu kẻ tấn công biết font đang dùng và sở hữu tệp font**. Chỉ dùng `Spoof` cho mục đích **đánh lạc hướng / visual decoy / honeypot**; khi cần bảo vệ một chiều không thể suy ngược trên ảnh chụp màn hình, hãy dùng bản **`*-Mask` (`████`)**.
5. **PUA `cmap` & Level 2 Split-Stroke chỉ là làm nhiễu (obfuscation), KHÔNG phải bảo mật mật mã tầng DOM:** dù Level 2 (`anti-dom/split_stroke.py`) đánh bại hoàn toàn kịch bản so khớp `glyf` tĩnh và OCR từng glyph trong `cmap`, kẻ tấn công có chủ đích vẫn có thể chạy chính HarfBuzz/Chromium (hoặc đọc bảng `GSUB LookupType 2` để ghép lại cặp `[f1, f2]`) rồi chạy Vision/OCR trên ảnh dựng (định luật *Analog Hole*). Vì vậy, **tuyệt đối không đưa dữ liệu thật nhạy cảm lên client rồi kỳ vọng obfuscation font sẽ bảo vệ được** — dữ liệu thật phải được che/cắt bỏ ngay ở tầng **backend/API** trước khi gửi về trình duyệt.

---

## Giấy phép

Phát hành theo giấy phép **SIL Open Font License 1.1** (xem [LICENSE](LICENSE)). Dựa trên bộ ký tự gốc của **Inter** (Rasmus Andersson), **Be Vietnam Pro** (BetterGUI / Be Vietnam Authors) và **Liberation Mono** (Google / Red Hat) — tất cả đều hỗ trợ 134/134 ký tự tiếng Việt NFC và phát hành theo SIL OFL 1.1.
