# Kinh nghiệm thiết kế giao diện BidNexus AI

Tài liệu này ghi lựa chọn đang dùng, cách triển khai và những lỗi đã gặp khi làm mới web. Mã trong `src/app/` là nguồn xác định hành vi; bằng chứng kiểm thử và bản deploy ở [progress.md](../../docs/progress.md).

## Workspace nghiệp vụ

Tại `/#workspace`, giao diện theo thứ tự hồ sơ và bằng chứng, phương án vận hành, danh mục và duyệt. Các bước đọc chung tender ID và scenario version qua API. Giữ cảnh báo `UNKNOWN`, lý do chọn hoặc loại, tuần thiếu nguồn lực, dự toán và trạng thái duyệt gần số liệu liên quan. Đưa các trường định mức và giả định mở rộng vào nhóm riêng. Khi đổi workload, so hai phiên bản bằng các thẻ cùng chiều rộng. Bản xem trước chỉ được tải DOCX sau khi phiên bản đã duyệt. [Workspace UI](src/app/Workflow.tsx) · [Kịch bản kiểm giao diện](../../docs/PROGRESS.md#demo-xuyên-suốt-trên-web-local)

## 1. Thứ làm giao diện tốt lên

Đợt làm mới 23/12/2026 theo các mẫu người dùng chọn. Code viết riêng cho repo, không sao chép mã nguồn của mẫu:

| Mẫu | Áp dụng |
| --- | --- |
| Liquid Glass của suraj-xd (21st.dev) | `GlassFilter` và `GlassSurface` trong [glass.tsx](src/app/glass.tsx): lớp khúc xạ bằng `feDisplacementMap`, lớp phủ sáng và viền bắt sáng. Dùng cho sidebar và thanh tính danh mục. |
| Sidebar của manuarora700 (21st.dev) | [Sidebar.tsx](src/app/Sidebar.tsx): thanh icon 71 px, mở 233 px khi rê chuột hoặc focus bàn phím, đè lên nội dung nên trang không xê dịch. Có nút ghim, lưu lựa chọn trong `localStorage`. Mobile dùng menu thả từ thanh trên. |
| CleanShot X, Help Scout | Một việc chính mỗi màn hình, vùng thả tệp lớn, ít viền và bóng. |

Hai chi tiết riêng của nghiệp vụ: đoạn trích hồ sơ nằm trên nền giấy vàng nhạt kèm nhãn trang, và dấu đỏ "Đã duyệt" chỉ hiện khi phiên bản có trạng thái `APPROVED`. Không dùng màu dấu đỏ này cho việc khác. Lợi nhuận ở bước duyệt hiện ngay giá trị thật, không chạy số.

Không gian làm việc dùng nền xám xanh nhạt, xanh lá đậm và một điểm nhấn chất lỏng ở khối lợi nhuận. Một quầng xanh nằm sau sidebar để lớp kính có nền lấy mẫu. Bảng và thẻ dữ liệu giữ nền đặc. Kính dành cho lớp điều hướng và điều khiển nổi để người xem nhận ra thứ có thể thao tác.

| Nguồn | Điều học và áp dụng |
| --- | --- |
| [Refero Styles](https://styles.refero.design/) và các bản tham khảo người dùng gửi | Monopo Saigon: ánh sáng lỏng và bố cục yên; Apple España: khoảng thở, thứ bậc chữ và nút; AI for Business: điểm nhấn mint và vật thể có chiều sâu. Dùng như tham chiếu, điều chỉnh theo dashboard tiếng Việt. |
| [Apple Materials](https://developer.apple.com/design/human-interface-guidelines/materials) | Liquid Glass cho lớp chức năng nổi, dùng tiết chế và giữ khả năng đọc. Web mô phỏng bằng CSS/SVG; không có shader hay khúc xạ nền của hệ điều hành Apple. |
| [Apple Motion](https://developer.apple.com/design/human-interface-guidelines/motion) | Chuyển động giải thích thay đổi trạng thái; phản hồi bắt đầu ngay, có thể đổi hướng khi thao tác tiếp. |
| `frontend-design`, `anthropic-frontend-design`, `interface-design`, `apple-design` | Chốt bố cục, vật liệu, font, khoảng cách và tính nhất quán. Skill là hướng dẫn cho việc thiết kế và viết code. |
| `improve-animations` và UI Skills `baseline-ui`, `fixing-motion-performance` | Rà timing, easing, focus, vùng chạm và chi phí chuyển động. |
| `improve-react` / React Doctor | Rà cấu trúc React, nhãn điều khiển và bundle; đối chiếu cảnh báo với hành vi thực tế trước khi sửa. |

Đợt Liquid Glass này không dùng Figma MCP hay sinh ảnh AI. Giọt nước là SVG nguyên bản trong [glass.tsx](src/app/glass.tsx). App Expo vẫn dùng ảnh `tide.jpg` riêng; web đã thay ảnh trang trí cũ bằng SVG. Ảnh README là ảnh chụp giao diện đang chạy.

## 2. Font, chữ và khoảng cách

- Nội dung dùng **Be Vietnam Pro** 400/500/600, có dấu tiếng Việt; tiêu đề và số lớn dùng **Manrope**. Web self-host qua Fontsource, giấy phép tại `/font-licenses.txt`.
- Cỡ nền 15 px, line-height 1,6. Chỉ làm tiêu đề và chỉ số chính nổi bật; nhãn phụ dùng màu nhẹ hơn. Số liệu dùng tabular numerals để dễ so sánh.
- Rút lời giải thích lặp lại khỏi card. Đặt đơn vị sát số, giữ nhãn nút cụ thể và hiển thị lý do khi không khả thi. Nội dung cần cho quyết định vẫn phải đọc được.
- Nhìn giao diện ở 390 px trước khi tăng trang trí. Kiểm dấu tiếng Việt, xuống dòng, trạng thái rỗng, lỗi và nội dung dài bằng dữ liệu thật của demo.
- Đặt hai kết quả so sánh trong thẻ bo góc độc lập cùng chiều rộng, cách nhau 1 rem. Container query đưa chúng về một cột khi vùng kết quả hẹp. Liên danh dùng thẻ riêng cho từng tổ hợp, đường phân cách cho danh sách đối chiếu và một phần Shapley riêng.
- Dùng cùng chiều cao và bán kính cho ô PDF và ô từ khóa. Chỉnh padding của nút chọn tệp bên trong, giữ trình chọn tệp gốc của trình duyệt.

## 3. Vật liệu và chiều sâu

Các giá trị gốc nằm trong [styles.css](src/app/styles.css); sửa token trước khi thêm ngoại lệ.

| Thuộc tính | Giá trị / cách dùng |
| --- | --- |
| Canvas / chữ / hành động | `#eff3f0` / `#18241f` / `#1f5a44`; màu gauge `#39735a`. |
| Panel / điều khiển | Radius 20 px / 10 px; segmented control dùng dạng pill. |
| `--shadow-card` | Bóng sát cạnh xác định tiếp xúc, bóng rộng nhẹ tách card khỏi nền. |
| `--shadow-raised` | Độ nổi lớn hơn cho lớp được nâng; tránh để mọi khối cùng nổi mạnh. |
| `--shadow-glass` | Viền cạnh mỏng, bóng tiếp xúc và bóng môi trường. Viền sáng nằm ở `.glass-rim`. |
| Sidebar nổi | Lớp phủ trắng 77–90%, backdrop blur 9 px, saturation 1,5 và khúc xạ SVG; có nền đặc dự phòng. Trình duyệt không áp được bộ lọc SVG lên backdrop vẫn còn blur và lớp phủ. |
| Nền quầng xanh | Một radial gradient cố định phía sau sidebar. Không có canvas, animation blur hoặc vòng lặp JavaScript. |
| Nút / thanh thao tác | Màu đặc, highlight mảnh bên trên. Thanh tính danh mục dùng kính; thanh thao tác trong form Kịch bản dùng nền đặc. |

Một tấm trắng trong suốt cộng blur chưa tạo cảm giác kính. Cần nền phía sau có biến thiên, viền bắt sáng, độ dày và bóng tương ứng với vị trí. Tránh phủ kính lên bảng dữ liệu vì chữ và trạng thái nghiệp vụ cần độ tương phản ổn định.

Nền quầng đặt ở `body::before`, phía sau layout và bỏ qua pointer. Sidebar lấy màu nền qua backdrop filter. Tắt quầng và dùng nền đặc khi người dùng yêu cầu giảm trong suốt hoặc tăng tương phản. Nút mũi tên trên khối lợi nhuận dùng chữ/icon xanh đậm trên kính sáng.

Banner README ở `docs/assets/banner.gif` dùng xám bạc và chút xanh xám ở vùng tối. Đổi trực tiếp bảng màu GIF giữ nguyên dữ liệu khung hình, alpha, disposal, thời gian và loop. Xem thử trên cả nền sáng và nền tối của GitHub.

Giọt nước dùng nhiều lớp vector: thân trong, mép dày, highlight hẹp, phản chiếu màu lạnh, ánh sáng hội tụ và bóng dưới. Chuyển cả SVG bằng transform để giữ chi tiết; filter blur nhỏ là tĩnh. Chữ trong khối lợi nhuận có lớp nền bảo vệ tương phản riêng.

## 4. Chuyển động có mục đích

| Tương tác | Cấu hình đang dùng |
| --- | --- |
| Nhấn nút | 120 ms, scale 0,97; phản hồi nhẹ, không làm thay đổi bố cục. |
| Chuyển màn hình | Opacity và dịch 5 px, 220 ms, ease-out `[.23, 1, .32, 1]`. |
| Nav / segmented control | Shared layout spring stiffness 420, damping 34; nền lựa chọn trượt giữa các vị trí. |
| Chuyển số | Spring 125/25; screen reader đọc ngay giá trị đích. |
| Cột biểu đồ | `scaleY`, spring 140/22; neo đáy cột. |
| Giọt nước / ánh sáng theo chuột | Spring 220/30, biên dịch 10 px cho giọt nước; góc xoay tối đa khoảng 4°. Touch bỏ qua hiệu ứng rê chuột. |

Dùng Motion values thay cho `setState` trong mỗi `pointermove`. Đọc kích thước một lần lúc chuột đi vào; giới hạn tọa độ và đưa vật thể về tâm khi rời hoặc hủy pointer. Ánh sáng là gradient tĩnh được dịch bằng transform. Không cập nhật tâm gradient, blur hoặc bóng mỗi khung hình.

`LazyMotion` tải tính năng layout từ `motion-features.ts`; component dùng `motion/react-m`. Trong build kiểm tra, entry chunk giảm từ khoảng 502 xuống 437 kB, nhưng có thêm chunk tính năng khoảng 116 kB: đây là tách entry, không phải giảm tương ứng tổng JavaScript.

Không thêm hiệu ứng xuất hiện lại trên mọi card khi chuyển trang. Điều khiển dùng thường xuyên cần phản hồi nhanh và cho phép thao tác liên tục. Chỉ dùng chuyển động lặp khi có trạng thái đang chờ thực sự, như skeleton tải dữ liệu.

## 5. Những lỗi đã gặp và cách tránh

1. **Lớp chữ phủ lên hình làm giọt nước không nhận pointer.** Gắn handler vào cả khối lợi nhuận rồi truyền Motion values xuống artwork; xác minh bằng rê chuột thật.
2. **Một `<label>` bọc cả `<output>` và `<input>`.** Hai phần tử đều có thể nhận label. Tách nhãn, dùng `htmlFor` trỏ đúng slider và để output bên cạnh.
3. **Bóng, blur và gradient đều quá mạnh.** Phân ba lớp: nền, nội dung, điều khiển nổi. Dữ liệu giữ sạch, chỉ một vùng có vật thể nổi bật.
4. **Chuyển động ở quá nhiều nơi.** Bỏ stagger card lặp và animation đổi độ rộng lưới; giữ một lần chuyển trang ngắn và chuyển trạng thái ở đúng điều khiển.
5. **Chụp màn hình khi số đang chạy.** Chờ font tải xong và số đạt đích, chẳng hạn 205 triệu, rồi mới chụp ảnh tài liệu.
6. **Sửa theo điểm audit mà chưa đọc nguyên nhân.** Hash route và API tính thử không lưu dữ liệu có thể bị scanner cảnh báo. Sửa lỗi có tác động thật; ghi rõ giới hạn thay vì tắt cảnh báo hàng loạt.
7. **Self-host font nhưng vẫn bị CSP chặn.** Vite có thể nhúng font subset nhỏ thành `data:` URL, trái với `font-src 'self'`. Cấu hình `assetsInlineLimit` trong `vite.config.ts` để mọi font xuất thành file riêng, rồi kiểm cả CSS build và console trên cloud.

## 6. Quy trình dùng lại

1. Chọn một hướng thị giác, viết rõ vai trò từng tham chiếu. Giữ bộ font/màu/khoảng cách nhất quán.
2. Hoàn thiện bố cục tĩnh và nội dung ngắn gọn với dữ liệu demo. Kiểm mobile, trạng thái chờ/lỗi/không khả thi.
3. Thêm vật liệu, viền và bóng theo lớp. Đặt một điểm nhấn thị giác phù hợp sản phẩm.
4. Thêm chuyển động vào thay đổi trạng thái. Ưu tiên transform/opacity và xử lý thao tác liên tục, chuột rời, touch, bàn phím.
5. Chạy lint, typecheck và build. Thử browser ở 390/820/1440 px, menu Escape, tab, PDF tải lên, tính lại và duyệt/xuất.
6. Kiểm qua Nginx trên Compose và cập nhật ảnh nếu đã đổi luồng màn hình. Khi được giao deploy Modal, chạy smoke synthetic trên URL mới và ghi bằng chứng riêng trong PROGRESS.

Tôn trọng giảm chuyển động, tăng tương phản và giảm trong suốt. Có CSS nền đặc khi không hỗ trợ backdrop filter. `useReducedMotion` trong phiên bản Motion hiện dùng đọc tùy chọn lúc khởi tạo; tải lại trang sau khi đổi tùy chọn hệ thống. Đã kiểm chế độ giảm chuyển động và tăng tương phản qua trình duyệt. Kiểm trực tiếp tùy chọn giảm trong suốt trên hệ điều hành và đo độ mượt trên thiết bị yếu còn chờ.

## Cài các công cụ tham khảo

Các skill cài ở môi trường Codex cá nhân, không phải dependency production. Lệnh CLI có thể thay đổi theo phiên bản upstream.

```powershell
npx --yes skills add https://github.com/emilkowalski/skills --skill improve-animations apple-design --global --agent codex --yes
npx --yes skills add https://github.com/millionco/react-doctor --skill improve-react --global --agent codex --yes
npx --yes ui-skills get baseline-ui
npx --yes ui-skills get fixing-motion-performance
```

Frontend Design của Anthropic được cài với tên `anthropic-frontend-design` để giữ skill `frontend-design` có sẵn. Nếu chưa có skill trùng tên, có thể dùng lệnh người dùng yêu cầu:

```powershell
npx skills add https://github.com/anthropics/skills --skill frontend-design
npx --yes react-doctor@latest --json
```
