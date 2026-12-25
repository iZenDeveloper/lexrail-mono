# Lexrail Fonts (`lexrail-mono`)

**Zero-JS OpenType GSUB privacy font suite for Vietnamese PII — 5 typeface families, 69 variants across Regular / Medium / SemiBold / Bold / Italic (`Lexrail Sans`, `Lexrail Viet`, `Lexrail Serif`, `Lexrail Code`, `Lexrail Mono`).**

Lexrail biên dịch trực tiếp logic phát hiện thông tin cá nhân nhạy cảm tiếng Việt (họ tên có dấu / không dấu / viết hoa toàn bộ / viết thường 3–4 âm tiết / họ dân tộc thiểu số, số điện thoại, CCCD liền mạch hoặc có khoảng trắng, tài khoản ngân hàng, thẻ thanh toán, email, biển số xe) vào bảng **OpenType GSUB** của chính tệp font (`53–75 KB` WOFF2). Không cần JavaScript, không gọi API, chạy ngay trong bộ dựng chữ (HarfBuzz / CoreText / DirectWrite) của trình duyệt và hệ điều hành.

---

## Bộ 5 họ chữ · 69 biến thể font (`dist/`)

Tất cả **69 biến thể** (5 họ chữ × đầy đủ trọng số & kiểu nghiêng × 3 chế độ `Mask` / `Spoof` / đa chế độ `Default`) đều có metadata OpenType (`name` IDs 1/2/16/17, `OS/2.usWeightClass`, `fsSelection`, `head.macStyle`) chuẩn RIBBI + Typographic và tuân thủ SIL OFL 1.1, cài đặt song song sạch sẽ trên Windows / macOS / Linux:

| Họ chữ | Nguồn gốc (SIL OFL 1.1) | Phong cách & Ứng dụng | Trọng số / Kiểu nét | Số biến thể | Cỡ tệp (`.woff2` / `.ttf`) |
| :--- | :--- | :--- | :--- | :---: | :---: |
| **`Lexrail Sans`** | Inter v4 | Neo-Grotesque UI — web app, dashboard, SaaS, CRM | Regular (400), Medium (500), SemiBold (600), Bold (700), Italic | **15** | 53–67 KB / 575–669 KB |
| **`Lexrail Viet`** | Be Vietnam Pro | Vietnamese Geometric Sans — trang tin, tài liệu hành chính | Regular (400), Medium (500), SemiBold (600), Bold (700), Italic | **15** | 63–71 KB / 628–706 KB |
| **`Lexrail Serif`** | Lora | Editorial & Legal Serif — báo chí, hợp đồng, văn bản pháp lý | Regular (400), Medium (500), SemiBold (600), Bold (700), Italic | **15** | 66–75 KB / 629–707 KB |
| **`Lexrail Code`** | JetBrains Mono | Developer Monospace — IDE, log viewer, code editor hiện đại | Regular (400), Medium (500), SemiBold (600), Bold (700), Italic | **15** | 56–64 KB / 581–658 KB |
| **`Lexrail Mono`** | Liberation Mono | Classic Monospace — terminal, hệ thống tối giản, cột cố định | Regular (400), Bold (700), Italic | **9** | 59–67 KB / 587–662 KB |

### Quy ước đặt tên tệp trong `dist/`

Với mỗi tiền tố `<Prefix>` (`LexrailSans`, `LexrailViet`, `LexrailSerif`, `LexrailCode`, `LexrailMono`) và hậu tố kiểu nét `<Style>` (`Medium`, `SemiBold`, `Bold`, `Italic` — lược bỏ đối với `Regular`):

| Chế độ | Hành vi mặc định (`calt`) | Regular | Trọng số / Kiểu nghiêng khác |
| :--- | :--- | :--- | :--- |
| **`Mask`** | Tự động che `████` (ánh xạ `N→1`, không suy ngược được) | `<Prefix>-Mask.{ttf,woff2}` | `<Prefix>-Mask-<Style>.{ttf,woff2}` |
| **`Spoof`** | Đánh lạc hướng bằng tên/số/email giả VN *(decoy/honeypot)* | `<Prefix>-Spoof.{ttf,woff2}` | `<Prefix>-Spoof-<Style>.{ttf,woff2}` |
| **`Default`** | Gạch chân highlight PII; hỗ trợ `ss01` (Mask) & `ss02` (Spoof) | `<Prefix>.{ttf,woff2}` | `<Prefix>-<Style>.{ttf,woff2}` |

---

## Khả năng phát hiện & chống nhận diện nhầm (Tiếng Việt)

Cả 5 họ chữ & tất cả trọng số dùng chung bộ máy quy tắc OpenType GSUB đồng nhất (đạt **736/736** ca kiểm thử HarfBuzz + metadata trên 69 biến thể và **100,000%**, `0` ca rò rỉ trên bộ quét tổ hợp họ tên tiếng Việt):

- **Họ tên tiếng Việt (có dấu, không dấu, viết hoa toàn bộ, viết thường & họ dân tộc thiểu số)**: **97 họ Việt Nam** theo kiến trúc 2 tầng — **67 họ Tầng 1** (top 40 + họ mở rộng rõ nghĩa + `Giàng`, `Sùng`, `Thào`) và **30 họ Tầng 2 có khóa ngữ cảnh** (`Quản`, `Tiêu`, `Biện`, `Phí`, `Trình`, `Đàm`, `Hứa`, `Nông`, `Tô`, `Lò`, `Vàng`, `Lầu`, `Mùa`, `Hạng`, `Vừ`... chỉ kích hoạt khi đi kèm tên đệm Việt Nam hoặc tên đệm H'Mông `A` như `Giàng A Páo`, `Lò Văn Sơn`, `TÔ THANH HOA`, `Quản Trọng Nghĩa`, `Đàm Vĩnh Hưng`) + **viết hoa toàn bộ** (`NGUYỄN MINH ĐỨC`, `TÔN THẤT TÙNG`, `GIÀNG A PÁO`) + **tên viết thường 3–4 âm tiết** (`nguyễn minh đức`, `trần thị thu hà`, `phạm hoàng gia bảo` — tự dừng trước hư từ `tại`/`và`/`đang` và không che nhầm địa chỉ viết thường như `đường nguyễn văn linh`, `vương quốc anh`) + **tên không dấu** (`Nguyen Minh Duc`, `Duong Van Tu`, `Truong Van An`, `Quan Van Minh`, `Do Hai Phong`, `Le Thi Hoa`, `Ton That Tung` — không che nhầm tiếng Anh hay cụm UI không dấu) + đại từ xưng hô có ranh giới trái nghiêm ngặt (`CÔNG TY TNHH ABC`, `THÔNG BÁO`, `ĐỒNG Ý` không bị khớp nhầm).
- **Số điện thoại Việt Nam**: 36 đầu số di động (`03x`, `05x`, `07x`, `08x`, `09x`), quốc tế `+84`, máy bàn `(024)` / `(028)` với định dạng `.`, `-`, khoảng trắng hoặc liền mạch (kể cả sau `"Đơn hàng: 0987.654.321"` hay `"Hủy đơn 0987.654.321"`).
- **CCCD 12 chữ số (liền mạch & phân nhóm)**: hỗ trợ cả `079094012839` lẫn các định dạng có khoảng trắng/gạch/chấm (`079 094 012 839`, `079-094-012-839`, `0790 9401 2839`, `079 094 012839`, `079094 012839`), đồng thời vẫn loại trừ đúng `Mã đơn: 079 094 012 839`.
- **Số tài khoản ngân hàng**: 8+ chữ số sau `STK`, `TK`, `VCB`, `MB`, `BIDV`, `ACB`, `TPBank`, `VPBank`, `Techcombank`, `VietinBank`, `Vietcombank`, `Sacombank`, `Agribank`.
- **Thẻ thanh toán 16 số**: Napas (`9704`), Visa (`4xxx`), Mastercard (`51–55`).
- **Email**: lan truyền hai chiều quanh `@` (`sub` + reverse chaining `rsub`), tự giữ nguyên dấu chấm kết câu; chế độ Spoof bảo toàn đuôi `.vn`/`.com`/`.com.vn` và hoán vị nguyên âm/phụ âm riêng biệt.
- **Biển số xe VN**: ô tô (`29A-123.45`, `51G-88888`) và xe máy (`29B1-234.56`).
- **Ức chế ngữ cảnh âm tính, cụm UI/Menu & mở khóa theo vai trò (Negative Context Inhibition + UI Guards + Role Exemptions)**: dùng lớp glyph `.safe` / `.safe_num` và dấu cách ngữ cảnh để:
  - **Không** che nhầm tiêu đề hợp đồng, menu UI, địa danh & cơ quan: `QUAN TRỌNG`, `CÔNG TY TNHH ABC`, `Lương Cơ Bản`, `Tiêu Chí`, `Thái Lan`, `Tong Cong`, `Phạm Vi`, `Nghiêm Cấm`, `Khong Hop Le`, `Quản Lý Hồ Sơ`, `Tiêu Chuẩn`, `Biện Pháp`, `Phí Dịch Vụ`, `Trình Duyệt`, `Dang Nhap`, `ĐÀO TẠO NHÂN VIÊN`, `Lưu Trữ`, `Lý Do`, `Lò Nướng`, `Lò Vi Sóng`, `đường Nguyễn Trãi`, `đường nguyễn văn linh`, `duong Nguyen Trai`, `Truong THPT Le Quy Don`, `ngân hàng Quân Đội`, `công ty Hoàng Long`, `TP. Hồ Chí Minh`, `tại Hải Phòng`, `Hà Nội`, `Minh Bạch`...
  - **Vẫn nhận đúng tên người** ngay sau cụm UI (`Hồ Sơ Nguyễn Văn An`, `Quản Lý Lê Thị Hoa`), sau chức danh/vai trò + tổ chức (`Chủ cửa hàng Lê Thị Hoa`, `CHỦ CỬA HÀNG LÊ THỊ HOA`, `Giám đốc công ty Nguyễn Văn An`), khi tên trùng địa danh nhưng đứng sau họ/tên đệm (`Trần Hải Phòng`, `Do Hai Phong`, `TÔ THANH HOA`, `Thái Lan Anh`, `Nguyễn Việt Nam`, `Nguyễn Thị Hoàng Mai`), và các cụm ngoại lệ (`Khách hàng Trần Quang Huy`, `Thị trường Nguyễn Văn An`, `Lưu Hà Trường Giang`, `Nguyễn Thị Như Ý`).
  - **Không** che nhầm số tham chiếu: `Mã đơn: 079094012839`, `Mã đơn: 079 094 012 839`, `Hóa đơn số 079094012839`, `Hợp đồng số 079094012839`, `vận đơn`, `SKU`, `GD`...
- **Hỗ trợ dấu cách không ngắt dòng (`U+00A0` / `&nbsp;`)**: `@SPACE` khớp cả khoảng trắng thường lẫn `&nbsp;` để giữ nguyên ngữ cảnh trên một dòng.

### Ví dụ đầu ra HarfBuzz

```text
Gốc   : Gặp NGUYỄN MINH ĐỨC, Nguyen Minh Duc, Tôn Thất Tùng, Trần Hải Phòng & Chủ cửa hàng Lê Thị Hoa. CCCD: 079 094 012 839.
Mask  : Gặp ██████ ████ ███, ██████ ████ ███, ███ ████ ████, ████ ███ █████ & Chủ cửa hàng ██ ███ ███. CCCD: ███ ███ ███ ███.
Spoof : Gặp TRƯƠNG TUẤN BẢO, Truong Tuấn Bao, Bùi Khải Phát, Phạm Huy Thành & Chủ cửa hàng Vũ Thu Chi. CCCD: 079 021 749 562.
```

---

## Sử dụng trên Web (CSS đa trọng số)

Các bản độc lập `*-Mask` và `*-Spoof` **không cần `ss01`/`ss02`**, nhưng bạn **nên luôn khai báo rõ `font-feature-settings: "calt" 1;`** và giữ `letter-spacing: 0;` để tránh việc Chrome tắt `calt` khi kế thừa `letter-spacing != 0` hoặc iOS Safari/WebKit bỏ qua bước shaping phức tạp:

```css
/* Khai báo đầy đủ trọng số cho 1 họ chữ (ví dụ Lexrail Sans Mask) */
@font-face {
  font-family: "Lexrail Sans Mask";
  src: url("./dist/LexrailSans-Mask.woff2") format("woff2");
  font-weight: 400; font-style: normal; font-display: swap;
}
@font-face {
  font-family: "Lexrail Sans Mask";
  src: url("./dist/LexrailSans-Mask-Medium.woff2") format("woff2");
  font-weight: 500; font-style: normal; font-display: swap;
}
@font-face {
  font-family: "Lexrail Sans Mask";
  src: url("./dist/LexrailSans-Mask-SemiBold.woff2") format("woff2");
  font-weight: 600; font-style: normal; font-display: swap;
}
@font-face {
  font-family: "Lexrail Sans Mask";
  src: url("./dist/LexrailSans-Mask-Bold.woff2") format("woff2");
  font-weight: 700; font-style: normal; font-display: swap;
}
@font-face {
  font-family: "Lexrail Sans Mask";
  src: url("./dist/LexrailSans-Mask-Italic.woff2") format("woff2");
  font-weight: 400; font-style: italic; font-display: swap;
}

/* Tương tự cho LexrailViet-Mask, LexrailSerif-Mask, LexrailCode-Mask, LexrailMono-Mask */
.privacy-text {
  font-family: "Lexrail Sans Mask", sans-serif;
  font-variant-ligatures: contextual common-ligatures;
  font-feature-settings: "calt" 1;
  letter-spacing: 0;
  text-rendering: optimizeLegibility;
}
```

Nếu dùng bản đa chế độ (`Lexrail Sans`, `Lexrail Viet`, `Lexrail Serif`, `Lexrail Code`, hoặc `Lexrail Mono`):

```css
.pii-highlight { font-family: "Lexrail Serif", serif; font-feature-settings: "calt" 1; letter-spacing: 0; }
.pii-mask      { font-family: "Lexrail Serif", serif; font-feature-settings: "calt" 1, "ss01" 1; letter-spacing: 0; }
.pii-spoof     { font-family: "Lexrail Serif", serif; font-feature-settings: "calt" 1, "ss02" 1; letter-spacing: 0; }
```

---

## Demo trực tiếp (OpenType GSUB + Làm nhiễu DOM bằng PUA & Split-Stroke)

- **Demo tương tác tự gõ (5 họ chữ × Regular/Medium/SemiBold/Bold/Italic):** [`demo/index.html`](demo/index.html) (nhúng sẵn 5 họ chữ Regular chạy offline + tải động các trọng số còn lại từ `dist/`, tích hợp mô-đun [`anti-dom/lexrail-cipher.js`](anti-dom/lexrail-cipher.js)).
- **Trang thử nghiệm bot DOM/Vision — Level 2 Split-Stroke (dữ liệu giả lập):** [`challenge.html`](challenge.html) (`0%` JavaScript, đóng gói bằng [`anti-dom/split_stroke.py`](anti-dom/split_stroke.py)).
- **Trang CRM giả lập — Level 2 Split-Stroke (dữ liệu tổng hợp):** [`crm.html`](crm.html).

Hai mức làm nhiễu tầng font trong `anti-dom/`:
- **Level 1 ([`anti-dom/lexrail-cipher.js`](anti-dom/lexrail-cipher.js)):** hoán vị `cmap` sang vùng PUA (`U+E000–U+E0FF`) động theo phiên ngay trong trình duyệt (`~12–35 ms`), gây khó cho bot đọc `innerText` / ARIA đơn giản (nhưng vẫn bị giải mã bằng so hash `glyf` tĩnh).
- **Level 2 ([`anti-dom/split_stroke.py`](anti-dom/split_stroke.py)):** xóa sạch bảng `cmap` về `0/234` glyph rỗng (0 contour), xóa sạch tên glyph (`post` Format 3.0), cắt chéo mọi ký tự hiển thị bằng Sutherland–Hodgman thành 2 mảnh rời `f1` (`adv=0`) + `f2` kèm biến dạng De Casteljau + micro-jitter, rồi ghép lại ở bước cuối `GSUB LookupType 2` (`calt`/`ccmp`). Kết quả đo: hạ tỷ lệ phá của kịch bản so hash `glyf` 30 dòng, so khớp bbox/contour và OCR từng glyph `cmap` xuống **`0.0%`**.

---

## Tự biên dịch & Kiểm thử từ mã nguồn

Yêu cầu: Python 3.10+, `fonts-liberation` (cho `Lexrail Mono`), các font gốc trong `vendor/` (`Inter`, `BeVietnamPro`, `Lora`, `JetBrainsMono` — đã đi kèm dưới SIL OFL 1.1), và `libharfbuzz-bin` (`hb-shape`) để chạy bộ test.

```bash
pip install -r requirements.txt
python3 compile_font.py                        # Biên dịch song song cả 69 biến thể (.ttf / .woff2) cho 5 họ chữ
python3 compile_font.py serif code bold italic # Hoặc lọc riêng họ chữ / kiểu nét / chế độ (mask, spoof, default)
python3 test_font.py                           # Kiểm thử HarfBuzz + metadata (736/736 ca trên cả 69 biến thể)
python3 test_bulk_names.py                     # Quét 5 × 84.564 tổ hợp họ tên tiếng Việt (bản Regular)
python3 test_bulk_names.py --all-styles        # Quét toàn diện 23 × 84.564 = 1.944.972 tổ hợp (0 rò rỉ)
python3 anti-dom/test_split_stroke.py          # Kiểm thử bảo mật Level 2 Split-Stroke
python3 build_demo.py                          # Đóng gói lại demo/index.html (5 họ chữ + chọn trọng số)
python3 build_challenge.py                     # Đóng gói lại challenge.html (Level 2 Split-Stroke)
python3 build_crm.py                           # Đóng gói lại crm.html (Level 2 Split-Stroke)
```

---

## Giới hạn kỹ thuật & Ranh giới bảo mật (Cần đọc kỹ)

1. **Xuống dòng làm ngắt ngữ cảnh OpenType:** HarfBuzz / CoreText / DirectWrite chỉ chạy GSUB trên từng dòng hiển thị sau khi ngắt dòng. Nếu từ khóa ngữ cảnh (như `STK VCB`, `Mã đơn:`) nằm cuối dòng và dãy số rơi xuống dòng tiếp theo — hoặc họ tên/số thẻ bị cắt đôi giữa dòng — quy tắc ngữ cảnh sẽ không khớp. **Cách xử lý:** bọc trường nhạy cảm trong `white-space: nowrap` (hoặc `white-space: pre`) hay dùng dấu cách không ngắt dòng `&nbsp;` (`U+00A0`) giữa từ khóa và giá trị (`STK&nbsp;VCB&nbsp;0011001234567`).
2. **Ngữ cảnh nhập nhằng tự nhiên (tên người vs tên cơ sở không có chức danh):** các cụm có chức danh/vai trò đứng trước tổ chức như `"Chủ cửa hàng Lê Thị Hoa"`, `"Giám đốc công ty Nguyễn Văn An"`, `"Chủ tịch tập đoàn Phạm Minh Đức"` nay đã được nhận diện và che đúng tên người; còn khi không có chức danh đi trước (như `"tại cửa hàng Lê Thị Hoa"`, `"công ty Hoàng Long"`), font ưu tiên giữ nguyên tên cơ sở để tránh che nhầm.
3. **`letter-spacing != 0` có thể tắt `calt` trên Chrome:** trình duyệt Chromium tự tắt `calt` mặc định khi `letter-spacing` khác `0`. Luôn khai báo rõ `font-feature-settings: "calt" 1;` (và đặt `letter-spacing: 0;` nếu không cần giãn chữ).
4. **`*-Spoof` KHÔNG phải ẩn danh hóa (anonymization):** chế độ `Spoof` đổi chữ số và từ vựng theo bảng ánh xạ 1-1 cố định nằm trong tệp font, nên **có thể suy ngược lại giá trị gốc nếu kẻ tấn công biết font đang dùng và sở hữu tệp font**. Chỉ dùng `Spoof` cho mục đích **đánh lạc hướng / visual decoy / honeypot**; khi cần bảo vệ một chiều không thể suy ngược trên ảnh chụp màn hình, hãy dùng bản **`*-Mask` (`████`)**.
5. **PUA `cmap` & Level 2 Split-Stroke chỉ là làm nhiễu (obfuscation), KHÔNG phải bảo mật mật mã tầng DOM:** dù Level 2 (`anti-dom/split_stroke.py`) đánh bại hoàn toàn kịch bản so khớp `glyf` tĩnh và OCR từng glyph trong `cmap`, kẻ tấn công có chủ đích vẫn có thể chạy chính HarfBuzz/Chromium (hoặc đọc bảng `GSUB LookupType 2` để ghép lại cặp `[f1, f2]`) rồi chạy Vision/OCR trên ảnh dựng (định luật *Analog Hole*). Vì vậy, **tuyệt đối không đưa dữ liệu thật nhạy cảm lên client rồi kỳ vọng obfuscation font sẽ bảo vệ được** — dữ liệu thật phải được che/cắt bỏ ngay ở tầng **backend/API** trước khi gửi về trình duyệt.

---

## Giấy phép

Phát hành theo giấy phép **SIL Open Font License 1.1** (xem [LICENSE](LICENSE)). Dựa trên bộ ký tự gốc của **Inter** (Rasmus Andersson), **Be Vietnam Pro** (BetterGUI / Be Vietnam Authors), **Lora** (Cyreal), **JetBrains Mono** (JetBrains s.r.o.) và **Liberation Mono** (Google / Red Hat) — tất cả đều hỗ trợ 134/134 ký tự tiếng Việt NFC và phát hành theo SIL OFL 1.1.
