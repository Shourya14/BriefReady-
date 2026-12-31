# BriefReady API Contract (`API.md`)

Base URL (local): `http://127.0.0.1:8000/api/v1`

> **Skeleton status:** Only `/health/` and `/auth/me/` are live in the base project. All feature endpoints return `501 Not Implemented` with `{ "detail": "...", "status": "stub", "owner": "<team member>" }` while verifying authentication. Build frontend screens against the sample JSON below until each owner implements their endpoint.

## Authentication

All endpoints except `GET /health/` require a valid Supabase access token:

```http
Authorization: Bearer <supabase_access_token>
Content-Type: application/json
```

Django verifies the token signature (JWKS `RS256`/`ES256`, or optional legacy `HS256` secret), resolves `AppUser`, and checks ownership on every query. **One project's data is never returned in another project's endpoint.**

## Standard Error Format

```json
{
  "detail": "Not found."
}
```

Status codes: `400` Bad Request, `401` Unauthorized, `403` Forbidden, `404` Not Found, `501` Not Implemented (stub).

---

## 1. Core & Auth (Owner: Shridhar · `backend/core/`)

### `GET /health/` (public)
Reply `200 OK`:
```json
{
  "status": "ok",
  "service": "briefready-backend",
  "database": "sqlite",
  "supabase_configured": false,
  "gemini_configured": false,
  "gemini_model": "gemini-3.8-flash"
}
```

### `GET /auth/me/`
Reply `200 OK`:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "supabase_user_id": "a1b2c3d4-0000-4000-8000-000000000001",
  "email": "priya@example.com",
  "display_name": "Priya Nair",
  "avatar_url": ""
}
```

---

## 2. Profiles (Owner: Shourya · `backend/profiles/`)

### `GET /profiles/me/`
Reply `200 OK`:
```json
{
  "id": "p-001",
  "skills": ["Logo design", "Brand identity", "Adobe Illustrator"],
  "services": ["Graphic design", "Print collateral"],
  "rate_type": "hourly",
  "hourly_rate": "1200.00",
  "min_project_price": "5000.00",
  "currency": "INR",
  "weekly_available_hours": 20,
  "booked_dates": [{"start": "2027-01-10", "end": "2027-01-14", "note": "Bakery brochure"}],
  "past_work": ["Artisan Coffee Rebrand", "Sweet Crumb Packaging"],
  "tools": ["Illustrator", "Figma"],
  "reference_links": {"upwork": "", "fiverr": ""}
}
```

> **Expanded `Profile` fields (database ready, not returned by the API until `ProfileSerializer` is updated):**
> `headline`, `about`, `skill_items`, `languages`, `portfolio`, `experience`, `education`, `certificates`, `packages`, `time_zone`, `working_days`, `start_time`, `end_time`, `breaks` (all optional; see `CONNECT_LATER.md` for JSON shapes).

### `PUT /profiles/me/`
Request: same fields as `GET /profiles/me/` (without `id`). Reply `200 OK`: updated profile.

### `POST /profiles/parse/`
Request:
```json
{
  "text": "Freelance graphic designer, 4 years experience. ₹1,200/hr, min project ₹5,000. Available 20 hrs/week."
}
```
Reply `200 OK` (proposal only; user approves before saving):
```json
{
  "proposed_profile": {
    "skills": ["Graphic design"],
    "rate_type": "hourly",
    "hourly_rate": "1200.00",
    "min_project_price": "5000.00",
    "currency": "INR",
    "weekly_available_hours": 20
  },
  "warnings": ["No booked dates found in the pasted text."]
}
```

---

## 3. Projects, Chats, Messages & Sources (Owner: Shridhar · `backend/projects/`)

Valid `project_type` values: `software`, `hardware`, `mechanical`, `graphic_design`, `marketing`, `content`, `other`.

### `GET /projects/`
Reply `200 OK`:
```json
[
  {
    "id": "proj-001",
    "name": "Cake Shop Logo",
    "client_name": "Meera's Bakery",
    "project_type": "graphic_design",
    "status": "active",
    "completeness_score": 40,
    "created_at": "2026-12-31T08:00:00Z",
    "updated_at": "2026-12-31T09:15:00Z"
  }
]
```

### `POST /projects/`
Request:
```json
{
  "name": "Cake Shop Logo",
  "client_name": "Meera's Bakery",
  "project_type": "graphic_design"
}
```
Reply `201 Created`: created project object.

### `GET /projects/{project_id}/`
Reply `200 OK`: single project object.

### `PATCH /projects/{project_id}/`
Request: subset of `name`, `client_name`, `project_type`, `status`. Reply `200 OK`.

### `DELETE /projects/{project_id}/`
Request (requires explicit user confirmation):
`{ "confirm": true }`.
Reply `204 No Content` (atomically deletes the project and all its owned chats, messages, sources, files, points, questions, briefs, changes, and tasks; returns `400` if `confirm` is not `true`).

### `GET /chats/` (stub — unassigned home chats)
Reply `200 OK`:
```json
[
  {
    "id": "chat-010",
    "project_id": null,
    "title": "New chat",
    "created_at": "2026-12-31T08:00:00Z",
    "updated_at": "2026-12-31T08:00:00Z"
  }
]
```

### `POST /chats/` (stub — create unassigned home chat)
Request: `{ "title": "New chat" }`.
Reply `201 Created`: created chat object with `"project_id": null`.

### `GET /projects/{project_id}/chats/`
Reply `200 OK`:
```json
[
  {
    "id": "chat-001",
    "project_id": "proj-001",
    "title": "Initial client request",
    "created_at": "2026-12-31T08:05:00Z",
    "updated_at": "2026-12-31T09:10:00Z"
  }
]
```

### `POST /projects/{project_id}/chats/`
Request: `{ "title": "Follow-up on colours" }`. Reply `201 Created`: chat object.

### `GET /chats/{chat_id}/messages/`
Reply `200 OK`:
```json
[
  {
    "id": "msg-001",
    "chat_id": "chat-001",
    "project_id": "proj-001",
    "role": "user",
    "content": "Design a simple, modern logo for my cake shop soon.",
    "action_type": "analyse_request",
    "metadata": {},
    "created_at": "2026-12-31T08:05:00Z"
  }
]
```

### `POST /chats/{chat_id}/messages/`
Request:
```json
{
  "content": "Need it by 20 January, PNG is fine, budget ₹3,000.",
  "action_type": "analyse_request"
}
```
Reply `201 Created`: saved message object.

### `GET /projects/{project_id}/sources/`
Reply `200 OK`:
```json
[
  {
    "id": "src-001",
    "project_id": "proj-001",
    "source_type": "paste",
    "title": "First WhatsApp message",
    "raw_text": "Design a simple, modern logo for my cake shop soon.",
    "file_name": "",
    "received_at": "2026-12-31T08:05:00Z"
  }
]
```

### `POST /projects/{project_id}/sources/`
Request:
```json
{
  "source_type": "paste",
  "title": "Client reply",
  "raw_text": "Need it by 20 January, PNG is fine, budget ₹3,000."
}
```
Reply `201 Created`: created source object.

### `POST /chats/{chat_id}/suggest-project/` (Cross-chat memory · Shourya)
Request: `{ "message": "Can we make the cake shop logo pink?" }`.
Reply `200 OK`:
```json
{
  "suggested_project_id": "proj-001",
  "suggested_project_name": "Cake Shop Logo",
  "confidence": 0.91,
  "reason": "Matches client job 'Cake Shop Logo'.",
  "requires_confirmation": true
}
```

### `POST /chats/{chat_id}/assign-project/`
Request (requires explicit user confirmation):
`{ "project_id": "proj-001", "confirm": true }`.
Reply `200 OK`: updated chat object. Returns `400` if `confirm` is not `true` or if the chat already belongs to a different project.

---

## 4. AI Analysis, Fit & Checks (Owner: Om · `backend/ai/`)

### `POST /projects/{project_id}/analyze/`
Request:
```json
{
  "source_id": "src-001",
  "raw_text": "Design a simple, modern logo for my cake shop soon.",
  "project_type": "graphic_design"
}
```
Reply `200 OK`:
```json
{
  "project_id": "proj-001",
  "completeness_score": 40,
  "points": [
    {
      "id": "pt-001",
      "category": "deliverable",
      "label": "confirmed",
      "text": "Logo for a cake shop",
      "quote": "logo for my cake shop",
      "quote_verified": true,
      "flagged": false,
      "edited_by": "ai",
      "checklist_key": "deliverable"
    },
    {
      "id": "pt-002",
      "category": "deadline",
      "label": "unclear",
      "text": "Deadline is vague ('soon')",
      "quote": "soon",
      "quote_verified": true,
      "flagged": true,
      "edited_by": "ai",
      "checklist_key": "deadline"
    },
    {
      "id": "pt-003",
      "category": "budget",
      "label": "missing",
      "text": "Budget not mentioned",
      "quote": "",
      "quote_verified": false,
      "flagged": false,
      "edited_by": "ai",
      "checklist_key": "budget"
    }
  ],
  "conflicts": []
}
```

### `POST /projects/{project_id}/fit/`
Request:
```json
{
  "estimated_hours": 6
}
```
Reply `200 OK`:
```json
{
  "completeness_score": 40,
  "skills": { "status": "match", "note": "Matches Graphic design and Logo design." },
  "budget": { "status": "underpriced", "client_budget": 3000, "expected_min": 7200, "difference": -4200, "currency": "INR" },
  "deadline": { "status": "achievable", "due_date": "2027-01-20", "available_hours": 20 },
  "risks": ["Client budget is ₹4,200 below your hourly estimate (6 hrs × ₹1,200/hr)."],
  "suggestion": "ask_first"
}
```

### `POST /projects/{project_id}/promise-check/`
Request: `{ "draft_reply": "Sure, I'll include unlimited revisions and a menu card." }`.
Reply `200 OK`:
```json
{
  "flags": [
    { "phrase": "unlimited revisions", "reason": "Revisions are marked To be confirmed in the brief." },
    { "phrase": "menu card", "reason": "Not listed in agreed deliverables." }
  ]
}
```

### `POST /projects/{project_id}/status-draft/`
Request: `{ "tone": "friendly" }`.
Reply `200 OK`:
```json
{
  "done": ["Initial logo concept"],
  "pending": ["Final colour approval from client"],
  "draft_message": "Hi Meera, the initial logo concept is ready. Please share your preferred colour palette so I can finalize the PNG and SVG files."
}
```

---

## 5. Points, Questions & Briefs (Owner: Om · `backend/briefs/`)

### `GET /projects/{project_id}/points/`
Reply `200 OK`: array of point objects (same shape as inside `/analyze/`).

### `PATCH /projects/{project_id}/points/{point_id}/`
Request: `{ "label": "confirmed", "text": "Logo delivered in SVG and PNG", "edited_by": "user" }`.
Reply `200 OK`: updated point object.

### `GET /projects/{project_id}/questions/`
Reply `200 OK`:
```json
[
  {
    "id": "q-001",
    "point_id": "pt-003",
    "text": "What is your budget range for this logo?",
    "priority": "price_deadline",
    "category": "budget",
    "answer": "",
    "status": "open"
  }
]
```

### `POST /projects/{project_id}/questions/`
Request: `{ "text": "How many revision rounds do you need?", "priority": "scope", "category": "revisions" }`.
Reply `201 Created`: created question object.

### `PATCH /projects/{project_id}/questions/{question_id}/`
Request: `{ "answer": "2 revision rounds.", "status": "answered" }`.
Reply `200 OK`: updated question object.

### `GET /projects/{project_id}/briefs/`
Reply `200 OK`:
```json
[
  {
    "id": "br-001",
    "project_id": "proj-001",
    "version": 1,
    "is_agreed": false,
    "agreed_at": null,
    "content": {
      "goal": "Create a simple, modern logo for Meera's cake shop.",
      "deliverables": ["Cake shop logo (file formats: To be confirmed)"],
      "features": [],
      "out_of_scope": ["To be confirmed"],
      "materials": ["To be confirmed"],
      "deadline": "To be confirmed",
      "price": "To be confirmed",
      "revisions": "To be confirmed",
      "done_tests": ["Logo delivered as agreed file formats, approved by client (proposal)"],
      "open_points": ["Budget", "File formats", "Colour palette"],
      "workflow_steps": ["Clarify open points", "Concept sketch", "Client feedback", "Final delivery"]
    }
  }
]
```

### `POST /projects/{project_id}/briefs/`
Reply `201 Created`: newly generated draft brief version.

### `PATCH /projects/{project_id}/briefs/{brief_id}/`
Request: `{ "content": { ... } }`. Fails with `400` if `is_agreed` is `true` (locked).

### `POST /projects/{project_id}/briefs/{brief_id}/agree/`
Reply `200 OK`: brief object with `"is_agreed": true` and `"agreed_at"` timestamp.

---

## 6. Changes & Status (Owner: Shridhar · `backend/changes/`)

### `GET /projects/{project_id}/changes/`
Reply `200 OK`:
```json
[
  {
    "id": "chg-001",
    "project_id": "proj-001",
    "base_brief_id": "br-001",
    "source_id": "src-002",
    "change_type": "added",
    "summary": "Client requested a menu card in addition to the logo.",
    "quote": "Can you also do a menu card?",
    "estimated_hours": "4.00",
    "estimated_charge": "4800.00",
    "approval_status": "pending",
    "resulting_brief_id": null
  }
]
```

### `POST /projects/{project_id}/changes/`
Request (provide `raw_text`, `source_id`, or both; `base_brief_id` is optional and defaults to the latest agreed brief):
```json
{ "base_brief_id": "br-001", "raw_text": "Can you also do a menu card?" }
```
Reply `201 Created`:
```json
{
  "changes": [
    {
      "id": "chg-001",
      "project_id": "proj-001",
      "base_brief_id": "br-001",
      "source_id": "src-002",
      "change_type": "added",
      "summary": "Client requested a menu card in addition to the logo.",
      "quote": "Can you also do a menu card?",
      "estimated_hours": null,
      "estimated_charge": null,
      "approval_status": "pending",
      "resulting_brief_id": null
    }
  ],
  "is_placeholder": false
}
```
If no changes are found, returns `200 OK` with `{"changes": [], "is_placeholder": false, "detail": "No changes found compared with the agreed brief."}`.
Returns `503` if `GEMINI_API_KEY` is missing, or `502` if Gemini fails or returns unverified quotes.

### `PATCH /projects/{project_id}/changes/{change_id}/`
Request: `{ "estimated_hours": "4.00", "estimated_charge": "4800.00" }`.
Reply `200 OK`: updated change object (`400` if already `approved`).

### `POST /projects/{project_id}/changes/{change_id}/approve/`
Request (optional `updated_content` is required when a `removed` or `changed` item cannot be matched safely; `conflict` changes return `400` until resolved):
`{}` or `{ "updated_content": { ... } }`.
Reply `200 OK`: `{ "change": { ... }, "new_brief_version": 2 }`.

### `GET /projects/{project_id}/status/`
Reply `200 OK`:
```json
{
  "project_id": "proj-001",
  "tasks": [
    { "id": "t-001", "title": "Logo concept", "status": "in_progress" },
    { "id": "t-002", "title": "Colour palette confirmation", "status": "waiting_for_client" }
  ]
}
```

### `PATCH /projects/{project_id}/status/`
Request (update an existing task with `task_id`, or create a new task with `title`):
`{ "task_id": "t-001", "status": "done" }` or `{ "title": "Logo concept", "status": "in_progress" }`.
Reply `200 OK`: `{ "project_id": "proj-001", "task": { ... }, "tasks": [ ... ] }`.

---

## 7. Files (Owner: Shridhar · `backend/files/`)

### `POST /projects/{project_id}/files/pdf/`
`multipart/form-data` with field `file` (`.pdf` with selectable text or `.txt`, max 10 MB, max 50 PDF pages).
Reply `201 Created`:
```json
{
  "source_id": "src-003",
  "file_name": "client-brief.pdf",
  "source_type": "pdf",
  "extracted_text": "...",
  "has_readable_text": true,
  "received_at": "2026-12-31T13:00:00Z"
}
```
Scanned PDF reply `400 Bad Request`:
```json
{
  "detail": "This PDF looks scanned and has no readable text. Please paste the text instead.",
  "has_readable_text": false
}
```
Empty, damaged, password-protected, oversized (>10 MB), >50-page, or unsupported file types also return `400 Bad Request` with `"detail"`.

### `GET /projects/{project_id}/questions/export-pdf/`
Reply `200 OK`: `application/pdf` attachment (`Content-Disposition: attachment; filename="briefready-questions.pdf"`).
