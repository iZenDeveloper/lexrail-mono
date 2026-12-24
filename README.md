# Lexrail Mono

**Zero-JS OpenType GSUB privacy monospace font for Vietnamese PII.**

Lexrail Mono biên dịch trực tiếp logic phát hiện thông tin cá nhân nhạy cảm tiếng Việt (họ tên, số điện thoại, CCCD, tài khoản ngân hàng, thẻ thanh toán, email, biển số xe) vào bảng **OpenType GSUB** của chính tệp font (`< 29 KB` WOFF2). Không cần JavaScript, không gọi API, chạy ngay trong bộ dựng chữ (HarfBuzz / CoreText / DirectWrite) của trình duyệt và hệ điều hành.

---

## Biến thể font (`dist/`)

Cả 3 biến thể đều có tên họ font riêng biệt, có thể cài song song trên Windows / macOS / Linux:

| Tên font | Hành vi mặc định (`calt`) | Desktop (`.ttf`) | Web (`.woff2`) |
| :--- | :--- | :--- | :--- |
| **`Lexrail Mono Mask`** | Tự động che `████` ngay khi gõ (không cần `ss01`) | [`dist/LexrailMono-Mask.ttf`](dist/LexrailMono-Mask.ttf) (132.5 KB) | [`dist/LexrailMono-Mask.woff2`](dist/LexrailMono-Mask.woff2) (27.1 KB) |
| **`Lexrail Mono Spoof`** | Tự động giả mạo tên & số tiếng Việt giữ nguyên độ rộng (không cần `ss02`) | [`dist/LexrailMono-Spoof.ttf`](dist/LexrailMono-Spoof.ttf) (136.1 KB) | [`dist/LexrailMono-Spoof.woff2`](dist/LexrailMono-Spoof.woff2) (28.6 KB) |
| **`Lexrail Mono`** | Gạch chân highlight PII; hỗ trợ bật `ss01` (Mask) hoặc `ss02` (Spoof) bằng CSS | [`dist/LexrailMono.ttf`](dist/LexrailMono.ttf) (136.7 KB) | [`dist/LexrailMono.woff2`](dist/LexrailMono.woff2) (28.6 KB) |

---

## Khả năng phát hiện & chống nhận diện nhầm (Tiếng Việt)

- **Họ tên tiếng Việt** (40 họ phổ biến ~96% dân số + 1–4 âm tiết viết hoa + đại từ xưng hô `anh`, `chị`, `ông`, `bà`, `em`, `BS.`, `TS.`)
- **Số điện thoại Việt Nam**: 36 đầu số di động (`03x`, `05x`, `07x`, `08x`, `09x`), quốc tế `+84`, máy bàn `(024)` / `(028)` với định dạng `.`, `-`, khoảng trắng hoặc liền mạch
- **CCCD 12 chữ số**: kiểm tra cấu trúc mã tỉnh/thế kỷ `0xx[0-5]` + 8 số
- **Số tài khoản ngân hàng**: 8+ chữ số sau `STK`, `TK`, `VCB`, `MB`, `BIDV`, `ACB`, `TPBank`, `VPBank`, `Techcombank`, `VietinBank`, `Vietcombank`, `Sacombank`, `Agribank`
- **Thẻ thanh toán 16 số**: Napas (`9704`), Visa (`4xxx`), Mastercard (`51–55`)
- **Email**: lan truyền hai chiều quanh `@` (`sub` + reverse chaining `rsub`), tự giữ nguyên dấu chấm kết câu
- **Biển số xe VN**: ô tô (`29A-123.45`, `51G-88888`) và xe máy (`29B1-234.56`)
- **Ức chế ngữ cảnh âm tính (Negative Context Inhibition)**: dùng lớp glyph `.safe` / `.safe_num` vô hình để **không** che nhầm:
  - Tên đường, trường, cơ quan, địa danh: `đường Nguyễn Trãi`, `trường THPT Lê Quý Đôn`, `TP. Hồ Chí Minh`, `Hà Nội`, `Minh Bạch`, `An Toàn`...
  - Số không phải PII: `Mã đơn: 079094012839`, `vận đơn`, `hóa đơn`, `SKU`, `GD`...

### Ví dụ đầu ra HarfBuzz (không dùng cờ `--features`)

```text
Gốc   : Gặp anh Nguyễn Trãi tại đường Nguyễn Trãi. SĐT: 0987.654.321 | CCCD: 079094012839 | Mã đơn: 079094012839 | Email: duc@fpt.vn.
Mask  : Gặp anh ██████ ████ tại đường Nguyễn Trãi. SĐT: ████.███.███ | CCCD: ████████████ | Mã đơn: 079094012839 | Email: ██████████.
Spoof : Gặp anh Trương Khải tại đường Nguyễn Trãi. SĐT: 0980.381.694 | CCCD: 079021749562 | Mã đơn: 079094012839 | Email: izh@kuy.as.
```

---

## Sử dụng trên Web (CSS)

Chỉ cần khai báo `@font-face` và chọn `font-family` — **không cần JavaScript, không cần `font-feature-settings`**:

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

.privacy-mask  { font-family: "Lexrail Mono Mask", monospace; }
.privacy-spoof { font-family: "Lexrail Mono Spoof", monospace; }
```

Nếu dùng bản đa chế độ `Lexrail Mono`:

```css
.pii-highlight { font-family: "Lexrail Mono", monospace; }
.pii-mask      { font-family: "Lexrail Mono", monospace; font-feature-settings: "ss01" 1; }
.pii-spoof     { font-family: "Lexrail Mono", monospace; font-feature-settings: "ss02" 1; }
```

---

## Demo trực tiếp

[`demo/index.html`](demo/index.html) đã nhúng sẵn cả 3 tệp `.woff2` dạng base64, nên bạn có thể **mở trực tiếp tệp HTML** trên máy tính/điện thoại (hoặc bật GitHub Pages) mà không cần chạy local HTTP server.

---

## Tự biên dịch & Kiểm thử từ mã nguồn

Yêu cầu: Python 3.10+, `fonts-liberation` (font gốc `LiberationMono-Regular.ttf`), và `libharfbuzz-bin` (`hb-shape`) để chạy bộ test.

```bash
pip install -r requirements.txt
python3 compile_font.py
python3 test_font.py
```

---

## Lưu ý về ranh giới bảo mật

Lexrail Mono hoạt động ở **tầng hiển thị (visual shaping layer)**:
- **Bảo vệ tốt cho**: chia sẻ màn hình, quay video demo, ảnh chụp màn hình, và các AI agent chỉ đọc ảnh màn hình (vision-based agents).
- **Không thay đổi dữ liệu nền**: văn bản gốc trong DOM, Clipboard (khi copy-paste), tệp lưu trên đĩa, hoặc API payload vẫn giữ nguyên. Để che giấu dữ liệu thật ở tầng lưu trữ/mạng, hãy kết hợp thêm bộ phát hiện/che dữ liệu ở tầng runtime/backend.

---

## Giấy phép

Phát hành theo giấy phép **SIL Open Font License 1.1** (xem [LICENSE](LICENSE)). Dựa trên bộ ký tự gốc của Liberation Mono (đầy đủ 134/134 ký tự tiếng Việt NFC).
