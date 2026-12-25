# Chrome Web Store Listing — Lexrail ScreenShield

> Last Updated: 2026-12-25

## Store Listing

**Extension Name** [REQUIRED]
Lexrail ScreenShield

**Short Description** [REQUIRED]
Che hoặc giả lập tên, SĐT, CCCD, STK tiếng Việt 1 chạm khi chia sẻ màn hình, quay demo — xử lý 100% cục bộ.

**Detailed Description** [REQUIRED]
Lexrail ScreenShield giúp bạn che kín hoặc giả lập thông tin cá nhân tiếng Việt ngay trên trang web đang mở chỉ bằng một cú bấm hoặc phím tắt — không sửa dữ liệu gốc và không gửi bất kỳ nội dung nào ra ngoài.

Tính năng chính:
Bốn chế độ hiển thị tức thì: Che kín (████) khi chia sẻ màn hình họp Zoom/Meet hoặc chụp ảnh hỗ trợ khách hàng; Giả lập (tên, SĐT, CCCD, email giả cùng độ dài) khi quay video demo sản phẩm; Soi PII (gạch chân) để kiểm tra nhanh trước khi xuất bản; và Tắt để quay về hiển thị bình thường.
Ba bộ chữ đồng bộ (Sans, Viet, Code) giữ nguyên độ rõ nét và độ thẳng hàng trong khối mã lệnh, cùng khả năng giữ nguyên các biểu tượng giao diện phổ biến.
Chọn vùng bảo vệ linh hoạt: bảo vệ toàn trang hoặc bấm chọn đúng từng cột bảng, thẻ khách hàng cần che chữ và làm mờ riêng cho ảnh đại diện, ảnh chụp giấy tờ.
Tự động bảo vệ theo từng trang web: khi bật "Luôn bảo vệ trang này", tiện ích tự áp dụng ngay lúc tải trang cho đúng tên miền bạn đã chọn và đã cấp quyền.
Phím tắt nhanh: Alt+Shift+P để bật/tắt nhanh, Alt+Shift+M để xoay vòng giữa các chế độ.

Cách sử dụng:
1. Mở trang web cần bảo vệ (CRM, trang quản trị, bảng dữ liệu, email…).
2. Bấm biểu tượng Lexrail ScreenShield trên thanh công cụ (hoặc nhấn Alt+Shift+P).
3. Chọn chế độ Che kín, Giả lập hoặc Soi PII.
4. Tùy chọn bấm "+ Chọn vùng che chữ" hoặc "+ Làm mờ ảnh/vùng" để khoanh đúng phần cần bảo vệ.
5. Bật "Luôn bảo vệ trang này" nếu muốn tiện ích tự động kích hoạt mỗi lần mở lại trang đó.

Quyền riêng tư & Giới hạn:
Mọi thao tác diễn ra hoàn toàn cục bộ trên trình duyệt của bạn, không có máy chủ thu thập dữ liệu, không theo dõi lịch sử duyệt web.
Tiện ích chỉ che ở tầng hiển thị (phù hợp chia sẻ màn hình, quay video, chụp ảnh). Văn bản khi sao chép vẫn là chữ gốc. Với chữ nằm trong ảnh hoặc khung đồ họa, hãy dùng tính năng "+ Làm mờ ảnh/vùng".

Hỗ trợ & Mã nguồn: https://github.com/iZenDeveloper/lexrail-mono

**English Summary (for global review)**
One-click display-layer privacy shield for Vietnamese PII (names, phone numbers, citizen IDs, bank accounts, cards, emails, license plates) during screen sharing, demos, and screenshots. Switch instantly between Mask (solid blocks), Spoof (same-length decoys), Audit (underlined), and Off, or pick specific text regions, table columns, and blur zones for images. All processing runs locally inside the browser with zero network calls or data collection.

**Category** [REQUIRED]
Productivity

**Single Purpose** [REQUIRED]
Visually redact or spoof Vietnamese personal information on the active web page for safe screen sharing, demos, and screenshots.

**Primary Language** [REQUIRED]
Vietnamese

## Graphics & Assets

| Asset | Dimensions | Status | Filename |
|-------|-----------|--------|----------|
| Store Icon [REQUIRED] | 128×128 PNG | ✅ Ready | `icons/icon-128.png` |
| Screenshot 1 [REQUIRED] | 1280×800 or 640×400 | ⬜ Not created | Popup + CRM Mask mode before/after |
| Screenshot 2 [RECOMMENDED] | 1280×800 or 640×400 | ⬜ Not created | Spoof mode demo on realistic table |
| Screenshot 3 [RECOMMENDED] | 1280×800 or 640×400 | ⬜ Not created | Region Picker + table column selection |
| Small Promo Tile [RECOMMENDED] | 440×280 | ⬜ Not created | |
| Marquee Promo Tile | 1400×560 | ⬜ Not created | |

### Screenshot Notes
- Screenshot 1: Show a Vietnamese CRM table (`crm.html` or synthetic fixture) split between Original vs Mask mode with the popup open.
- Screenshot 2: Show Spoof mode transforming names, phone numbers, and citizen IDs into same-length decoy values.
- Screenshot 3: Show the interactive Element Picker highlighting a table column and the Blur Region selector over an avatar/image.

## Permissions Justification

| Permission | Type | Justification |
|------------|------|---------------|
| `activeTab` | permissions | Grants temporary access to the currently active tab only when the user clicks the extension icon or presses the keyboard shortcut, allowing the extension to apply the selected redaction/spoof font without requesting broad access to all websites. |
| `scripting` | permissions | Needed to inject the local privacy stylesheet/font script on the active tab on demand, and to register per-origin auto-protect scripts solely for websites where the user explicitly enables "Luôn bảo vệ trang này" (Auto-Protect). |
| `storage` | permissions | Stores user preferences locally on the device (last selected mode, typeface, indicator/nowrap toggles, and per-domain chosen region selectors). No data is synced externally or transmitted off-device. |
| `https://*/*`, `http://*/*` | optional_host_permissions | Never requested at install time. Requested one specific origin at a time ONLY when the user toggles on "Luôn bảo vệ trang này" for that exact website so redaction can apply immediately on page load without a flash of visible PII. |

## Privacy & Data Use

### Data Collection

**Does the extension collect user data?** No

| Data Type | Collected? | Transmitted Off-Device? | Purpose | Shared with Third Parties? |
|-----------|-----------|------------------------|---------|---------------------------|
| Personally identifiable info | No | No | — | No |
| Health info | No | No | — | No |
| Financial info | No | No | — | No |
| Authentication info | No | No | — | No |
| Personal communications | No | No | — | No |
| Location | No | No | — | No |
| Web history | No | No | — | No |
| User activity | No | No | — | No |
| Website content | No | No | Visually styled locally in-browser only | No |

### Data Use Certification
- [x] Data is NOT sold to third parties
- [x] Data is NOT used for purposes unrelated to the extension's core functionality
- [x] Data is NOT used for creditworthiness or lending purposes

## Privacy Policy

**Privacy Policy URL** [REQUIRED]
Host `extension/PRIVACY.md` publicly (e.g., `https://github.com/iZenDeveloper/lexrail-mono/blob/main/extension/PRIVACY.md` or `https://lexrails.ai/fonts/privacy/`) before submitting.

## Distribution

**Visibility**: Public
**Regions**: All regions

## Developer Info

**Publisher Name** [REQUIRED]
Lexrails (iZenDeveloper)

**Contact Email** [REQUIRED]
*(Fill in monitored contact email before submitting to Chrome Web Store)*

**Support URL / Email** [RECOMMENDED]
https://github.com/iZenDeveloper/lexrail-mono/issues

**Homepage URL** [RECOMMENDED]
https://izendeveloper.github.io/lexrail-mono/

## Version History

| Version | Date | Changes | Status |
|---------|------|---------|--------|
| 0.1.0 | 2026-12-25 | Initial MVP release: 4 modes (Mask/Spoof/Audit/Off), 3 bundled Base typefaces (Sans/Viet/Code), element & blur region picker with table column support, per-domain Auto-Protect, keyboard shortcuts, strict-CSP safe font loading, Shadow DOM support. | Draft |

## Review Notes

### Known Issues / Limitations
- Only affects the visual rendering layer; copied text remains the original text.
- Does not affect text drawn inside `<canvas>` or raster images (users should use the built-in Blur Region picker for those areas).
- Cannot run on restricted browser pages (`chrome://`, `edge://`, Chrome Web Store).
- Wrapped text lines across line breaks may lose contextual matching; mitigated by the optional "Giữ gọn 1 dòng trong bảng" toggle.

### Rejection History
*(None — initial draft)*
