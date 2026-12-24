# Lexrail Mono

**Zero-JS OpenType GSUB privacy monospace font for Vietnamese PII.**

Lexrail Mono biên dịch trực tiếp logic phát hiện thông tin cá nhân nhạy cảm tiếng Việt (họ tên, số điện thoại, CCCD, tài khoản ngân hàng, thẻ thanh toán, email, biển số xe) vào bảng **OpenType GSUB** của chính tệp font (`~37–42 KB` WOFF2). Không cần JavaScript, không gọi API, chạy ngay trong bộ dựng chữ (HarfBuzz / CoreText / DirectWrite) của trình duyệt và hệ điều hành.

---

## Biến thể font (`dist/`)

Cả 3 biến thể đều có tên họ font riêng biệt, có thể cài song song trên Windows / macOS / Linux:

| Tên font | Hành vi mặc định (`calt`) | Desktop (`.ttf`) | Web (`.woff2`) |
| :--- | :--- | :--- | :--- |
| **`Lexrail Mono Mask`** | Tự động che `████` (ánh xạ `N→1`, không suy ngược được ký tự gốc) | [`dist/LexrailMono-Mask.ttf`](dist/LexrailMono-Mask.ttf) (198 KB) | [`dist/LexrailMono-Mask.woff2`](dist/LexrailMono-Mask.woff2) (37 KB) |
| **`Lexrail Mono Spoof`** | Đánh lạc hướng hiển thị bằng tên/số/email giả tiếng Việt giữ nguyên độ rộng *(decoy/honeypot — xem mục Giới hạn bên dưới)* | [`dist/LexrailMono-Spoof.ttf`](dist/LexrailMono-Spoof.ttf) (208 KB) | [`dist/LexrailMono-Spoof.woff2`](dist/LexrailMono-Spoof.woff2) (41 KB) |
| **`Lexrail Mono`** | Gạch chân highlight PII; hỗ trợ bật `ss01` (Mask) hoặc `ss02` (Spoof) bằng CSS | [`dist/LexrailMono.ttf`](dist/LexrailMono.ttf) (209 KB) | [`dist/LexrailMono.woff2`](dist/LexrailMono.woff2) (42 KB) |

---

## Khả năng phát hiện & chống nhận diện nhầm (Tiếng Việt)

- **Họ tên tiếng Việt**: 40 họ phổ biến (~96% dân số) + 1–4 âm tiết viết hoa (kể cả tên 1 chữ cái có dấu như `Nguyễn Thị Như Ý`, `chị Ý`) + đại từ xưng hô (`anh`, `chị`, `ông`, `bà`, `em`, `chú`, `cô`, `bác`, `BS.`, `TS.`). Đã quét kiểm chứng **84.527/84.527 (100.000%)** tổ hợp họ tên tiếng Việt (`0` ca rò rỉ).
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

Hai bản độc lập `Lexrail Mono Mask` và `Lexrail Mono Spoof` **không cần `ss01`/`ss02`**, nhưng bạn **nên luôn khai báo rõ `font-feature-settings: "calt" 1;`** và giữ `letter-spacing: 0;` để tránh việc Chrome tắt `calt` khi kế thừa `letter-spacing != 0` hoặc iOS Safari/WebKit bỏ qua bước shaping phức tạp:

```css
@font-face {
  font-family: "Lexrail Mono Mask";
  src: url("./dist/LexrailMono-Mask.woff2") format("woff2");
  font-display: swap;
}

@font-face {
  font-family: "Lexrail Mono Spoof";
  src: url("./dist/LexrailMono-Spoof.woff2") format("woff2");
  font-display: swap;
}

.privacy-mask {
  font-family: "Lexrail Mono Mask", monospace;
  font-variant-ligatures: contextual common-ligatures;
  font-feature-settings: "calt" 1;
  letter-spacing: 0;
  text-rendering: optimizeLegibility;
}

.privacy-spoof {
  font-family: "Lexrail Mono Spoof", monospace;
  font-variant-ligatures: contextual common-ligatures;
  font-feature-settings: "calt" 1;
  letter-spacing: 0;
  text-rendering: optimizeLegibility;
}
```

Nếu dùng bản đa chế độ `Lexrail Mono`:

```css
.pii-highlight { font-family: "Lexrail Mono", monospace; font-feature-settings: "calt" 1; letter-spacing: 0; }
.pii-mask      { font-family: "Lexrail Mono", monospace; font-feature-settings: "calt" 1, "ss01" 1; letter-spacing: 0; }
.pii-spoof     { font-family: "Lexrail Mono", monospace; font-feature-settings: "calt" 1, "ss02" 1; letter-spacing: 0; }
```

---

## Demo trực tiếp (OpenType GSUB + Làm nhiễu DOM bằng PUA & Split-Stroke)

- **Demo tương tác tự gõ:** [`demo/index.html`](demo/index.html) (nhúng sẵn cả 3 tệp font + mô-đun [`anti-dom/lexrail-cipher.js`](anti-dom/lexrail-cipher.js), chạy offline/mobile/GitHub Pages không cần server).
- **Trang thử nghiệm bot DOM/Vision — Level 2 Split-Stroke (dữ liệu giả lập):** [`challenge.html`](challenge.html) (`0%` JavaScript, đóng gói bằng [`anti-dom/split_stroke.py`](anti-dom/split_stroke.py)).
- **Trang CRM giả lập — Level 2 Split-Stroke (dữ liệu tổng hợp):** [`crm.html`](crm.html).

Hai mức làm nhiễu tầng font trong `anti-dom/`:
- **Level 1 ([`anti-dom/lexrail-cipher.js`](anti-dom/lexrail-cipher.js)):** hoán vị `cmap` sang vùng PUA (`U+E000–U+E0FF`) động theo phiên ngay trong trình duyệt (`< 20 ms`), gây khó cho bot đọc `innerText` / ARIA đơn giản (nhưng vẫn bị giải mã bằng so hash `glyf` tĩnh).
- **Level 2 ([`anti-dom/split_stroke.py`](anti-dom/split_stroke.py)):** xóa sạch bảng `cmap` về `0/234` glyph rỗng (0 contour), xóa sạch tên glyph (`post` Format 3.0), cắt chéo mọi ký tự hiển thị bằng Sutherland–Hodgman thành 2 mảnh rời `f1` (`adv=0`) + `f2` (`adv=1229`) kèm biến dạng De Casteljau + micro-jitter, rồi ghép lại ở bước cuối `GSUB LookupType 2` (`calt`/`ccmp`). Kết quả đo: hạ tỷ lệ phá của kịch bản so hash `glyf` 30 dòng, so khớp bbox/contour và OCR từng glyph `cmap` xuống **`0.0%`**.

---

## Tự biên dịch & Kiểm thử từ mã nguồn

Yêu cầu: Python 3.10+, `fonts-liberation` (font gốc `LiberationMono-Regular.ttf`), và `libharfbuzz-bin` (`hb-shape`) để chạy bộ test.

```bash
pip install -r requirements.txt
python3 compile_font.py               # Biên dịch 3 biến thể .ttf / .woff2
python3 test_font.py                  # Kiểm thử HarfBuzz (20/20 ca test trên cả 3 biến thể)
python3 test_bulk_names.py            # Quét toàn diện 84.527 tổ hợp họ tên tiếng Việt (0 rò rỉ)
python3 anti-dom/test_split_stroke.py # Kiểm thử bảo mật Level 2 Split-Stroke
python3 build_demo.py                 # Đóng gói lại demo/index.html
python3 build_challenge.py            # Đóng gói lại challenge.html (Level 2 Split-Stroke)
python3 build_crm.py                  # Đóng gói lại crm.html (Level 2 Split-Stroke)
```

---

## Giới hạn kỹ thuật & Ranh giới bảo mật (Cần đọc kỹ)

1. **Xuống dòng làm ngắt ngữ cảnh OpenType:** HarfBuzz / CoreText / DirectWrite chỉ chạy GSUB trên từng dòng hiển thị sau khi ngắt dòng. Nếu từ khóa ngữ cảnh (như `STK VCB`, `Mã đơn:`) nằm cuối dòng và dãy số rơi xuống dòng tiếp theo — hoặc họ tên/số thẻ bị cắt đôi giữa dòng — quy tắc ngữ cảnh sẽ không khớp. **Cách xử lý:** bọc trường nhạy cảm trong `white-space: nowrap` (hoặc `white-space: pre`) hay dùng dấu cách không ngắt dòng `&nbsp;` (`U+00A0`) giữa từ khóa và giá trị (`STK&nbsp;VCB&nbsp;0011001234567`).
2. **Ngữ cảnh nhập nhằng tự nhiên (tên người vs tên cơ sở):** các cụm như `"Chủ cửa hàng Lê Thị Hoa"` có thể là tên cửa hàng *Lê Thị Hoa* hoặc tên chủ cửa hàng; font ưu tiên không che nhầm tên cửa hàng sau `"cửa hàng"`.
3. **`letter-spacing != 0` có thể tắt `calt` trên Chrome:** trình duyệt Chromium tự tắt `calt` mặc định khi `letter-spacing` khác `0`. Luôn khai báo rõ `font-feature-settings: "calt" 1;` (và đặt `letter-spacing: 0;` nếu không cần giãn chữ).
4. **`Lexrail Mono Spoof` KHÔNG phải ẩn danh hóa (anonymization):** chế độ `Spoof` đổi chữ số và từ vựng theo bảng ánh xạ 1-1 cố định nằm trong tệp font, nên **có thể suy ngược lại giá trị gốc nếu kẻ tấn công biết font đang dùng và sở hữu tệp font**. Chỉ dùng `Spoof` cho mục đích **đánh lạc hướng / visual decoy / honeypot**; khi cần bảo vệ một chiều không thể suy ngược trên ảnh chụp màn hình, hãy dùng **`Lexrail Mono Mask` (`████`)**.
5. **PUA `cmap` & Level 2 Split-Stroke chỉ là làm nhiễu (obfuscation), KHÔNG phải bảo mật mật mã tầng DOM:** dù Level 2 (`anti-dom/split_stroke.py`) đánh bại hoàn toàn kịch bản so khớp `glyf` tĩnh và OCR từng glyph trong `cmap`, kẻ tấn công có chủ đích vẫn có thể chạy chính HarfBuzz/Chromium (hoặc đọc bảng `GSUB LookupType 2` để ghép lại cặp `[f1, f2]`) rồi chạy Vision/OCR trên ảnh dựng (định luật *Analog Hole*). Vì vậy, **tuyệt đối không đưa dữ liệu thật nhạy cảm lên client rồi kỳ vọng obfuscation font sẽ bảo vệ được** — dữ liệu thật phải được che/cắt bỏ ngay ở tầng **backend/API** trước khi gửi về trình duyệt.

---

## Giấy phép

Phát hành theo giấy phép **SIL Open Font License 1.1** (xem [LICENSE](LICENSE)). Dựa trên bộ ký tự gốc của Liberation Mono (đầy đủ 134/134 ký tự tiếng Việt NFC).
