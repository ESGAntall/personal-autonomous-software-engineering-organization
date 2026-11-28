# Client Brief

> Original requirements below are Client Input from TASK P0-03 (2026-11-28). Interpretation is labeled separately. Do not treat interpretation as a new Client requirement.

## Product vision

**Client Input.** Tên dự án: Personal Autonomous Software Engineering Organization — Orchestration Engine.

**Client Input.** Xây dựng bộ điều phối trung tâm giúp tổ chức AI tự tiếp nhận yêu cầu, phân tích, lập kế hoạch, phân công chuyên gia, theo dõi công việc, tích hợp kết quả, kiểm thử và phục hồi qua nhiều phiên Cursor.

## Business goals / success outcomes

**Client Input.** The organization can take a request through intake, analysis, planning, specialist assignment, tracking, result integration, testing, and recovery across Cursor sessions.

**Interpretation.** Success is an evidence-based orchestration loop inside this repository and Cursor, accountable to the Client. No numeric success metric was supplied.

## Target users

**Client Input.** Client / Product Owner giao mục tiêu và yêu cầu nghiệp vụ. Main Agent đóng vai trò Orchestrator và chịu trách nhiệm kết quả cuối cùng.

## Required capabilities

**Client Input.** Phạm vi:

- Request intake
- Requirement analysis
- Task decomposition
- Task contracts
- Agent dispatch
- Dependency management
- Execution tracking
- Result integration
- Independent QA
- Failure recovery
- Persistent execution state
- Session continuity

## Non-negotiable requirements

**Client Input.** Tiêu chuẩn chất lượng: production-oriented, modular, maintainable, testable, evidence-based.

**Client Input.** AI tự quyết định công nghệ, kiến trúc và giải pháp kỹ thuật trong phạm vi được ủy quyền. Client chỉ tham gia khi có quyết định nghiệp vụ hoặc rủi ro cần phê duyệt.

**Organization constraint, restated by Client.** Không phụ thuộc portfolio-engineering-system.

## Constraints (technology, budget, timeline, legal, privacy, hosting)

**Client Input.** Môi trường: Cursor IDE, sử dụng các cơ chế Rules, Agents, Skills, Commands và những khả năng tích hợp thực tế mà Cursor hỗ trợ.

**Client Input.** Không xây backend/server riêng nếu chưa chứng minh là cần thiết.

**Not specified by Client.** Budget, timeline, hosting target, and legal/privacy regime beyond the organization security rules.

## Preferences (non-binding)

None recorded.

## Explicitly out of scope

**Client Input.**

- Không tạo một nền tảng AI SaaS độc lập.
- Không xây backend/server riêng nếu chưa chứng minh là cần thiết.
- Không phụ thuộc portfolio-engineering-system.
- Không tự động thực hiện hành động production chưa được ủy quyền.

## External services / integrations

**Client Input.** Cursor IDE mechanisms that Cursor actually supports: Rules, Agents, Skills, Commands, and other real integrations.

**Not specified.** No other external service is approved.

## Authorization policy

Aligned to `organization/governance/autonomy-policy.md` and this brief. Defaults below are not new grants.

- Production deployment: not authorized.
- Data migrations: not authorized.
- DNS / domain changes: not authorized.
- Billing / paid services: not authorized. Approved spending limit: not set.
- Destructive operations: not authorized.
- Backup and rollback requirements: not specified by Client. Do not claim backups exist.

## Open business questions

- What observable outcome tells the Client the engine is good enough to leave Discovery?
- Is any external service, other than Cursor itself, in scope?
- What spending limit, if any, is approved?
- Which production actions, if any, will later be authorized for this project?

## Change history

- 2026-11-28: Initial brief recorded from PO task P0-03. Status of this record: Client Input. No engine behavior is implemented.
