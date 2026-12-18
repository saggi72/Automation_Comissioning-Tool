# M08 — Production Analyzer & Knowledge Base

## Goal

Hoàn thiện 2 khu vực còn placeholder: **Production Analyzer** (import dữ liệu sản xuất, tính OEE/UPH/MTBF/MTTR, Pareto downtime, xu hướng) và **Knowledge Base** (quản lý tài liệu kỹ thuật với metadata, tag, tìm kiếm, liên kết thiết bị/máy).

## Current state

Baseline v1.0.0 (M00–M07) hoàn tất: 236 tests pass, 7 services, 14 khu vực UI. Production và Knowledge Base là placeholder NOT_IMPLEMENTED.

## Scope

**In scope:**
- Domain: `KnowledgeCategory` enum; entities `ProductionRecord`, `DowntimeEvent`, `KnowledgeDocument`; validation.
- DB: bảng `production_records`, `downtime_events`, `knowledge_documents` + migration `0007`.
- `ProductionService`: import CSV/Excel (production data + downtime events), OEE (Availability × Performance × Quality), UPH, MTBF, MTTR, downtime Pareto, cycle time distribution, trend theo ngày.
- `KnowledgeService`: CRUD tài liệu, attach file (copy vào storage), search text/tag/category, liên kết device/machine.
- UI: Production page (machine selector, import, stat cards, 3 chart QPainter) + Knowledge Base page (search/filter, bảng, detail panel, dialogs) — thay thế placeholder.
- Sample CSV cho production data.
- Tests: unit (OEE math) + integration (import, CRUD, search) + UI smoke.

**Out of scope:**
- Kết nối trực tiếp PLC/SCADA để lấy dữ liệu sản xuất (chỉ import file).
- Full-text search engine (dùng LIKE).

## Requirements

1. Import production data CSV/Excel: Date, Planned Minutes, Run Minutes, Downtime Minutes, Units Produced, Good Units, Ideal Cycle Time (s).
2. Import downtime events: Date, Reason, Duration Minutes.
3. OEE = Availability × Performance × Quality; Availability = run/planned; Performance = (ideal_cycle × units)/run; Quality = good/units.
4. UPH, MTBF, MTTR tính từ dữ liệu thật; chia 0 được xử lý an toàn.
5. Downtime Pareto: nhóm theo reason, sắp xếp giảm dần.
6. Knowledge Base: CRUD + attach file + search text/tag/category + filter theo machine/device.
7. Audit log cho mọi thao tác ghi; sanitize CR/LF.
8. Tests pass; app khởi chạy exit 0.

## Acceptance criteria

- Import sample CSV → stat cards hiển thị OEE đúng công thức.
- Downtime Pareto hiển thị theo reason.
- Tạo knowledge document + attach file → search tìm được theo tag.
- `python -m pytest tests/ -q` pass toàn bộ.

## Risks

- Công thức OEE sai đơn vị → unit test với giá trị tính tay.
- Chart mới → dùng QPainter như các chart hiện có.
