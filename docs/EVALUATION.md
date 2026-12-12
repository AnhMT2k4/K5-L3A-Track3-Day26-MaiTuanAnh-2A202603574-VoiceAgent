# Đánh giá end-to-end

Tài liệu đánh giá cho domain **Hỗ trợ học vụ & Quy chế sinh viên (Phòng Đào tạo)**.

## 1. Retrieval offline

Chạy lệnh `.\.venv\Scripts\voice-agent.exe eval` trên [`knowledge/faq.md`](../knowledge/faq.md) (16 mục) và [`eval/questions.json`](../eval/questions.json) (20 câu, gồm 16 câu trong phạm vi và 4 câu ngoài phạm vi):

```text
Retrieval accuracy: 100% (20/20)
```

## 2. Kết quả bằng giọng nói

> Ghi chú: Chưa thực hiện phiên hỏi đáp trực tiếp bằng micro trên `http://localhost:7860/client` do môi trường hiện tại chưa có `OPENAI_API_KEY` trong `.env`. Sau khi chạy `voice-agent run`, lấy dữ liệu thật từ `logs/transcript-*.jsonl` điền vào bảng dưới đây.

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Chưa chạy phiên giọng nói thực tế | Chưa có transcript | Chưa có transcript | Chưa đo | Cần điền `.env` và chạy `voice-agent run` |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Retrieval offline (`voice-agent eval`) | 20 / 20 (100%) |
| Trả lời đúng tài liệu (trong phạm vi, giọng nói) | Chưa đo (cần chạy phiên WebRTC) |
| Từ chối đúng (ngoài phạm vi, giọng nói) | Chưa đo (cần chạy phiên WebRTC) |
| Câu bịa thông tin | Chưa đo |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | Chưa đo |
| Latency trung bình / P90 (s) | Chưa đo (dùng `voice-agent latency logs/transcript-*.jsonl` sau khi chạy thật) |

## 4. Phân tích lỗi & Cải tiến (Bài nâng cao C)

1. **Đo latency tự động (đã cài đặt):** Đã triển khai `TurnLatencyObserver` trong [`src/voice_agent/latency.py`](../src/voice_agent/latency.py) và lệnh `voice-agent latency` để tránh việc phải bấm giờ thủ công khi đánh giá cấu hình. Đã kiểm chứng bằng 5 unit tests trong [`tests/test_latency.py`](../tests/test_latency.py) (kiểm tra giả lập `UserStoppedSpeakingFrame` -> `BotStartedSpeakingFrame`, tính `Avg` và `P90`).
2. **Chất lượng retrieval offline:** Với 16 mục FAQ viết theo ngôn ngữ nói tự nhiên và 20 câu eval (gồm câu không dấu và từ đồng nghĩa gần), bộ tìm kiếm n-gram bỏ dấu đạt 100% (20/20), với 4 câu ngoài phạm vi đều đạt điểm `0.00` (< `KB_MIN_SCORE=0.2`).
3. **Rủi ro cần kiểm chứng khi chạy giọng nói thật:** Các từ viết tắt tiếng Anh như `IELTS`, `TOEFL iBT`, `GPA` có thể bị STT phiên âm khác khi nói tiếng Việt; cần chạy thực tế để kiểm tra và bổ sung cách viết vào heading/FAQ nếu STT nhận dạng lệch.
