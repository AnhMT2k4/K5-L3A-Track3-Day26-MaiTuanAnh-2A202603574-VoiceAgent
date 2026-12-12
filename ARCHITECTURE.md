# Voice Agent Architecture Record

Tài liệu mô tả kiến trúc hệ thống Voice Agent cho domain **Hỗ trợ học vụ & Quy chế sinh viên (Phòng Đào tạo)**, cập nhật đồng bộ với mã nguồn trong `src/voice_agent/`.

## 1. System overview

**Domain:** Hỏi đáp học vụ và quy chế sinh viên đại học (Phòng Đào tạo).
**Người dùng mục tiêu:** Sinh viên cần tra cứu nhanh quy định qua giọng nói trên trình duyệt.
**Phạm vi:** 16 chủ đề trong [`knowledge/faq.md`](knowledge/faq.md) gồm đăng ký tín chỉ, số tín chỉ tối thiểu/tối đa, rút học phần, bảo lưu, học lại điểm F, điều kiện dự thi, phúc khảo, hoãn thi, miễn tiếng Anh, cảnh báo học vụ, xét tốt nghiệp, thực tập doanh nghiệp, điểm rèn luyện, học phí, cấp bảng điểm/giấy xác nhận, chuyển ngành. **Ngoài phạm vi:** tin tức chung (giá vàng, thời tiết), wifi ký túc xá, ăn uống gần trường → từ chối lịch sự.

```mermaid
flowchart LR
    U(["🧑 Sinh viên"]) -->|giọng nói| T1["WebRTC"]
    T1 --> VAD["Silero VAD"]
    VAD --> STT["STT"]
    STT --> LLM["LLM"]
    LLM <-->|"search_knowledge"| KB[("📚 knowledge/faq.md<br/>16 mục")]
    LLM --> TTS["TTS"]
    TTS --> T2["WebRTC"] -->|giọng nói| U
    LLM -.->|"on_user/assistant_turn_stopped"| LOG[("📝 logs/transcript-*.jsonl")]
    OBS["TurnLatencyObserver<br/>(latency.py)"] -.->|"latency_s mỗi lượt"| LOG
```

### Tính năng nâng cao đã cài đặt (Bài nâng cao C — Đo latency tự động)

- Thêm [`src/voice_agent/latency.py`](src/voice_agent/latency.py) với `LatencyTracker` và `TurnLatencyObserver` (kế thừa `pipecat.observers.base_observer.BaseObserver`, `observe_every_push=False`).
- Observer gắn vào `PipelineWorker` trong [`src/voice_agent/bot.py`](src/voice_agent/bot.py), tự động đo thời gian từ `UserStoppedSpeakingFrame` đến `BotStartedSpeakingFrame` và ghi bản ghi `role="latency"` (`latency_s`) vào `logs/transcript-<session>.jsonl`.
- Thêm lệnh `voice-agent latency [paths...]` trong [`src/voice_agent/cli.py`](src/voice_agent/cli.py) để thống kê số lượt, trung bình (`Avg`), phân vị 90 (`P90`), `Min` và `Max`.

## 2. Thành phần và cấu hình

| Thành phần | Provider / model | Tham số chính (`.env.example`) | Lý do chọn |
| --- | --- | --- | --- |
| STT | OpenAI `gpt-4o-transcribe` | `AGENT_LANGUAGE=vi` | Hỗ trợ tốt tiếng Việt và thuật ngữ học vụ |
| LLM | OpenAI `gpt-4.1-mini` | `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300` | Phản hồi nhanh, hỗ trợ function calling ổn định |
| TTS | OpenAI `gpt-realtime-2.1-mini` | `TTS_VOICE=marin`, `TTS_SPEED=1.0` | Giọng đọc tự nhiên, hỗ trợ `TTS_INSTRUCTIONS` tiếng Việt |
| VAD / turn-taking | Silero VAD | `VAD_STOP_SECS=0.2`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Hỗ trợ barge-in; có thể tăng `VAD_STOP_SECS` lên `0.6–0.8` nếu bị cắt lời khi ngập ngừng |
| Knowledge base | 16 mục trong `knowledge/faq.md` | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Tìm kiếm n-gram bỏ dấu tiếng Việt có trọng số IDF, phù hợp câu hỏi văn nói |

## 3. Grounding và an toàn

- **System prompt ([`src/voice_agent/prompts.py`](src/voice_agent/prompts.py)):** Bắt buộc trả lời bằng tiếng Việt, không dùng markdown/emoji/bảng/gạch đầu dòng, tối đa 3 câu ngắn, bắt buộc gọi `search_knowledge` cho mọi câu hỏi kiến thức và chỉ dùng dữ liệu tool trả về.
- **Xử lý `found=false`:** Tool `search_knowledge` trả về `{"found": false, "results": []}`; prompt ép bot trả lời `"Xin lỗi, mình chưa có thông tin này trong tài liệu."` và gợi ý chủ đề khác, không tự suy đoán.
- **Bảo mật log:** [`TranscriptLogger`](src/voice_agent/transcript.py) chỉ ghi text lượt hội thoại và `latency_s`; không ghi audio, không ghi API key. File `.env` và `logs/*` nằm trong `.gitignore`.

## 4. Thí nghiệm tuning

> Lưu ý: Môi trường hiện tại chưa có `OPENAI_API_KEY` thật và chưa chạy phiên WebRTC qua micro, nên bảng dưới đây ghi nhận các cấu hình dự kiến thử nghiệm; cột số đo thực tế sẽ được cập nhật sau khi chạy `voice-agent run` và thống kê bằng `voice-agent latency logs/transcript-*.jsonl`.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`.env.example`, `VAD_STOP_SECS=0.2`) | Chưa đo | Chưa đo | Chưa đo | Cấu hình mặc định |
| 1 | `VAD_STOP_SECS=0.8` | Chưa đo | Chưa đo | Chưa đo | Giảm nguy cơ cắt lời khi sinh viên ngập ngừng |
| 2 | #1 + `LLM_MAX_TOKENS=150`, `LLM_TEMPERATURE=0.2` | Chưa đo | Chưa đo | Chưa đo | Câu trả lời ngắn hơn, bám tài liệu hơn |
| 3 | #2 + `KB_TOP_K=2` | Chưa đo | Chưa đo | Chưa đo | Giảm độ dài context truyền cho LLM |

Kết luận cấu hình chốt và trade-off: Chưa chốt do chưa có số đo thực tế từ phiên chạy WebRTC (cần bổ sung API key và test trực tiếp qua micro).

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Đã kiểm tra offline: 4/4 câu ngoài phạm vi trong `eval/questions.json` trả `expect=None` (điểm 0.00) |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | Đã cấu hình trong `prompts.py` quy tắc 6; chưa kiểm tra qua micro |
| Người dùng ngắt lời | Bot dừng nói và nghe câu mới (`ALLOW_INTERRUPTIONS=true`) | Đã cấu hình trong `bot.py`; chưa kiểm tra qua micro |
| Provider lỗi 401/429/timeout | `voice-agent check --online` phát hiện và báo lỗi rõ ràng | Đã có logic kiểm tra trong `cli.py`; chưa chạy online do chưa có API key |
| Người dùng im lặng lâu | Chờ lượt nói tiếp theo theo VAD | Mặc định Pipecat WebRTC |

## 6. Reproducibility

- **Môi trường:** Python `3.12.4`, `pipecat-ai 1.18.0`, Windows (`win_amd64`).
- **Lệnh kiểm tra offline:**
  - `.\.venv\Scripts\ruff.exe check .`
  - `.\.venv\Scripts\python.exe -m pytest -q` (58 tests passed, gồm 5 unit tests mới trong `tests/test_latency.py`)
  - `.\.venv\Scripts\voice-agent.exe eval` (`Retrieval accuracy: 100% (20/20)`)
- **Lệnh chạy thực tế & thống kê latency (khi đã điền `.env`):**
  - `voice-agent check --online`
  - `voice-agent run` (mở `http://localhost:7860/client`)
  - `voice-agent latency logs/transcript-*.jsonl`
